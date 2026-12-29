"""One headless Studio instance, connected to its authenticated DSH parent by stdio."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import time

if sys.version_info < (3, 10):
    raise SystemExit(76)
ENGINE = Path(__file__).resolve().parent
ARCHIVE = ENGINE / "vendor"
if not (ARCHIVE / "__main__.py").is_file():
    raise SystemExit(69)
os.environ.pop("INFERFIT_PROFILE", None)
sys.path[:0] = [str(ENGINE), str(ARCHIVE)]

from inferfit import (__version__, bridge, catalog, core, gguf,
                      observer, password_ssh, platforms, profile, providers, remote)
from inferfit.i18n import LANG
from inferfit.studio.store import Store as CoreStore, atomic, scope
import multi as compare
import billing as energy
import agent
import records
import access
from jobs import Jobs, require, tag
remote.program_bytes = agent.program_bytes

class Store(CoreStore):
    def __init__(self, root):
        super().__init__(root)
        raw = json.loads(self.path.read_text(encoding='utf-8-sig')) if self.path.exists() else {}
        self.doc.update(electricity_rate=energy.tariff(raw.get("electricity_rate")),
                        fixed_watts={k:v for k,v in raw.get("fixed_watts",{}).items() if energy.valid(v,100000)})


def port(value):
    require(type(value) is int and 1 <= value <= 65535, "端口 / Port 1–65535")
    return value


def printable(value, limit=100):
    require(isinstance(value, str) and value.strip() and value.isprintable()
            and len(value) <= limit, "请检查文本 / Invalid text")
    return value.strip()


def local_path(value):
    value = printable(value, 2048)
    # No UNC or device paths. Profile files contain references, never key material.
    require(not value.startswith(("//", "\\\\")), "请填写本机路径 / Local path required")
    path = Path(value).expanduser()
    require(path.is_absolute(), "请填写绝对路径 / Enter an absolute path")
    return path.resolve()


def read_profile(value):
    path = local_path(value)
    require(path.is_file() and path.suffix.lower() == ".json" and path.stat().st_size <= 65536,
            "请选择有效的 InferFit 档案 / Select an InferFit profile")
    return json.loads(path.read_text(encoding="utf-8-sig"))


class Studio:
    def __init__(self, root):
        self.store = Store(root)
        self.lock = threading.RLock()
        self.gate = threading.Lock()
        self.review = os.environ.get("INFERFIT_REVIEW") == "1"
        self.strata = not self.review and os.environ.get("INFERFIT_ALLOW_STRATA") == "1"
        self.consent = access.Consent()
        self.timeline = observer.Timeline()
        self.uid = self.store.doc["active"]
        if self.uid not in {s["id"] for s in self.store.doc["servers"]}:
            self.uid = "local"
        self.timeline.reset(self.uid)
        self.ledger = energy.Ledger(self.store.root)
        self.catalog = {}
        self.api = bridge.Bridge(self.store, self.timeline, lambda:self.catalog)
        self.monitor = None
        self.stop = threading.Event()
        self.monitor_error = ""
        self.sequence = 0
        self.recording = None
        self.jobs = Jobs(self)
        self.verified = {}
        self.closed = False
        self.last_contact = time.monotonic()

    @staticmethod
    def explain(exc):
        if isinstance(exc, compare.CheckFailed):
            return compare.explain(str(exc))
        if isinstance(exc, password_ssh.LoginError):
            return str(exc)
        if isinstance(exc, providers.ProviderError):
            return "提供商 / Provider · " + str(exc)
        if isinstance(exc, (KeyError, TypeError, IndexError, AttributeError, StopIteration,
                            json.JSONDecodeError, UnicodeError, RecursionError)):
            return "参数或文件格式不正确 / Check parameters or file format"
        if isinstance(exc, FileNotFoundError):
            return "未找到文件或依赖 / File or dependency missing"
        if isinstance(exc, OSError):
            return "系统或连接错误 / System or connection error · " + type(exc).__name__
        if isinstance(exc, ValueError):
            return str(exc)[:420] or "Invalid data"
        return type(exc).__name__

    def spec(self, uid):
        if uid == "local":
            return dict(id="local", name="Local", hostname=platform.node(), port=8080, model="")
        entry = self.store.server(uid)
        source = read_profile(entry["path"])
        ssh = source["ssh"]
        args, wire, node = remote.prepare(entry["path"], "auto")
        target = json.loads(wire)["target"]
        require(entry["hostname"] == target["hostname"] and entry["destination"] == args[-2],
                "档案已修改，请重新导入 / Profile changed")
        fingerprint = hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest()
        return dict(id=uid, name=entry["name"], path=entry["path"], hostname=target["hostname"],
                    destination=entry["destination"], port=target["port"], model=target["model"],
                    auth="password" if node else "key", sshPort=ssh.get("port",22), version=fingerprint)

    def login(self, spec):
        if not spec.get("path") or spec["auth"] == "key":
            return None
        login = self.store.session(self.store.server(spec["id"]))
        require(login is not None, "ssh_password")
        return login

    def host(self, spec, live=False):
        if not spec.get("path"):
            return compare.Host()
        return compare.Host(Path(spec["path"]), self.login(spec) if live else None,
                            spec["destination"], spec["hostname"])

    def settings(self):
        doc = self.store.doc
        hosts = []
        for entry in doc["servers"]:
            item = {k:entry[k] for k in ("id","name")}
            try:
                s = self.spec(entry["id"])
                item.update({k:s[k] for k in ("port","model","auth","sshPort")})
                item["needsPassword"] = s["auth"] == "password" and not (
                    s["id"] in self.store.sessions or entry.get("password_box"))
                item["verified"] = bool(self.verified.get(s["id"]))
            except Exception:
                item["invalid"] = True
            hosts.append(item)
        sources = []
        for rec in doc["providers"]:
            item = {k:rec[k] for k in ("id","name","protocol","url","models")}
            item["keyState"] = "protected" if rec.get("protected") else (
                "session" if self.store.keys.get(scope(rec)) else "empty")
            sources.append(item)
        return dict(version=__version__, python=platform.python_version(), platform=platform.system(),
                    grants=sorted(self.consent.granted),strata=self.strata,
                    openssh=bool(shutil.which("ssh")), password=bool(importlib.util.find_spec("paramiko")),
                    review=self.review, target=self.uid, servers=hosts, providers=sources,
                    folders=doc["folders"], lang=doc["lang"],
                    rate=doc["electricity_rate"], fixed=doc["fixed_watts"].get(self.uid,0),
                    interval=doc["interval"], records=records.listing(self.store.root))

    def summary(self):
        doc = self.store.doc
        with self.lock:
            stats = {}
            for channel in ("gpu", "fixed"):
                stats[channel] = {}
                for period in ("session", "day", "month", "all"):
                    usage = self.ledger.stats(self.uid, channel, period)
                    stats[channel][period] = dict(asdict(usage), average=usage.average_w,
                                                 daily=usage.daily_projection(doc["electricity_rate"]))
            snap = self.timeline.snapshot()
            samples = snap.pop("samples")
            cores = samples[-1].get("cores", {}) if samples else {}
            readings = [{k:v for k,v in s.items() if k!="cores"} for s in samples]
            return dict(**snap, samples=readings, cores=cores, sequence=self.sequence,
                        monitor=self.live(), error=self.monitor_error, ledger=stats,
                        recording=self.recording, ledger_error=self.ledger.error,
                        job=self.jobs.state(), api=dict(running=bool(self.api.server),
                        port=getattr(self.api,"port",18765), inference=self.api.inference))

    def live(self):
        return bool(self.monitor and self.monitor.is_alive() and not self.stop.is_set())

    def pause(self):
        self.stop.set()
        if self.monitor and self.monitor.is_alive():
            self.monitor.join(1.2)
        with self.lock:
            self.ledger.pause()
            self.recording = None

    def select(self, uid):
        require(not self.jobs.busy(), "busy")
        self.spec(uid)
        if uid != self.uid:
            self.pause()
            with self.lock:
                self.jobs.ticket = None
                self.store.update(active=uid)
                self.uid = uid
                self.timeline.reset(uid)
                self.monitor_error = ""
                self.sequence = 0

    def watch(self, args):
        require(args["target"] == self.uid, "目标已改变 / Target changed")
        interval = args.get("interval", 2)
        require(type(interval) is int and interval in (1,2,5), "interval")
        require(not self.live(), "busy")
        if self.monitor and self.monitor.is_alive():
            raise ValueError("正在结束上一轮采样 / Previous sampler is stopping")
        spec = self.spec(self.uid)
        login = self.login(spec)
        self.store.update(interval=interval)
        self.monitor_error = ""
        self.stop = stop = threading.Event()
        self.recording = tag() if args.get("record") is True else None
        self.monitor = threading.Thread(target=self.observe, args=(spec, login, interval, stop, self.recording), daemon=True)
        self.monitor.start()

    def observe(self, spec, login, interval, stop, record):
        stream = None
        try:
            if record:
                out = self.store.root/"results"/record
                out.mkdir(parents=True, mode=0o700)
                atomic(out/"studio.json", dict(title=spec["name"]+" · 监控 / Monitor",target=spec["id"]))
                stream = (out/"telemetry.jsonl").open("x", encoding="utf-8")
            def emit(frame):
                with self.lock:
                    if stop.is_set() or self.uid != spec["id"]:
                        return
                    if "sample" in frame:
                        self.sequence += 1
                        doc = self.store.doc
                        self.ledger.feed(self.uid, frame["sample"], interval, doc["electricity_rate"],
                                         doc["fixed_watts"].get(self.uid,0))
                    self.timeline.add(frame)
                    if stream:
                        stream.write(json.dumps(frame,ensure_ascii=False,allow_nan=False)+"\n")
                        stream.flush()
                        if stream.tell() > 31*1024**2:
                            raise ValueError("已保存 31 MiB，采样暂停 / Recording limit")
            if spec.get("path"):
                observer.watch_remote(spec["path"], stop, interval, emit, login)
            else:
                observer.stream(stop, interval, emit)
        except Exception as exc:
            if not stop.is_set():
                self.monitor_error = self.explain(exc)
        finally:
            if stream:
                stream.close()
            with self.lock:
                if self.stop is stop:
                    self.ledger.pause()
                    self.recording = None
                    stop.set()

    def energy_settings(self, args):
        require(args.get("target") == self.uid, "Target changed")
        rate, fixed = args["rate"], args["fixed"]
        require(energy.valid(rate,9999) and energy.valid(fixed,100000), "费率或功率超出范围 / Rate or watts")
        with self.lock:
            fixed_map = dict(self.store.doc["fixed_watts"])
            if fixed_map.get(self.uid,0) != fixed:
                self.ledger.pause()
            if fixed:
                fixed_map[self.uid] = fixed
            else:
                fixed_map.pop(self.uid,None)
            self.store.update(electricity_rate=rate, fixed_watts=fixed_map)

    def servers(self, op, args):
        uid = args.get("id")
        if uid:
            self.store.server(uid)
        if op == "server.check":
            node = self.spec(uid)
            return {k:v for k,v in node.items() if k not in ("path","version")}
        if op == "server.addresses":
            return {s["id"]: s["destination"] for s in self.store.doc["servers"]}
        if op == "server.verify":
            node = self.spec(uid)
            self.verified[uid] = remote.verify(node["path"], self.login(node))
            return self.verified[uid]
        if op == "server.unlock":
            node = self.spec(uid)
            _, _, endpoint = remote.prepare(node["path"],"auto")
            require(endpoint is not None, "ssh.auth")
            login = password_ssh.Login(endpoint, args["password"])
            self.verified[uid] = remote.verify(node["path"], login)
            self.store.sessions[uid] = login
            return self.verified[uid]
        if op == "server.edit":
            doc = read_profile(self.store.server(uid)["path"])
            return dict(ssh=doc["ssh"],target={k:v for k,v in doc["target"].items() if k not in
                        ("unit","terminal","config_name","allow_restart","thread_order")})
        require(not self.jobs.busy() and not self.live(), "请先暂停监控和任务 / Stop monitoring and tasks first")
        self.jobs.ticket = None
        if op == "server.remove":
            require(uid, "server")
            if uid == self.uid:
                self.select("local")
            self.store.unlink(uid)
            self.verified.pop(uid,None)
            return
        name = printable(args["name"], 64)
        require(name.casefold() not in ("local", "本机"), "请区分本机和服务器 / Reserved name")
        login = None
        if op == "server.import":
            doc = json.loads(args["profile"])
            require(isinstance(doc,dict) and isinstance(doc.get("ssh"),dict) and
                    len(args["profile"]) <= 65536, "ssh")
            profile.validate(doc)
            # No implicit consent for service restarts is transferred from a file.
            if not self.strata or args.get("allowRestart") is not True:
                doc["target"]["allow_restart"] = False
        elif op == "server.save":
            ssh = dict(host=printable(args["host"],253), user=printable(args["user"],100),
                       port=port(args["sshPort"]))
            target = dict(work_dir=args.get("work_dir") or "InferFit", port=port(args["port"]),
                          hostname=args.get("hostname",""), model=args.get("model",""),
                          cpu=args.get("cpu",""), gpu=args.get("gpu",""), allow_restart=False,
                          physical_cores=args.get("physical_cores") or None,
                          logical_cpus=args.get("logical_cpus") or None)
            if args.get("auth") == "password":
                ssh["fingerprint"] = args.get("fingerprint","")
                endpoint = password_ssh.Endpoint.from_ssh(ssh)
                login = password_ssh.Login(endpoint,args["password"])
                pin, info = password_ssh.identify(login)
                if target["hostname"]:
                    require(target["hostname"] == info["hostname"], "hostname")
                target.update({k:info[k] for k in ("hostname","cpu","physical_cores","logical_cpus")})
                login = password_ssh.Login(endpoint.pinned(pin), args["password"])
                ssh = login.endpoint.settings()
            else:
                ssh["identities"] = args.get("identities",[])
            doc = dict(ssh=ssh, target=target)
        else:
            raise ValueError("server")
        for identity in doc.get("ssh",{}).get("identities",[]):
            local_path(identity)
        if uid:
            self.store.server(uid)
        new_id = self.store.save_server(name,doc,uid,login,remember=args.get("remember") is True)
        self.verified.pop(new_id,None)
        if new_id == self.uid:
            self.ledger.pause()
            self.timeline.reset(self.uid)
            self.sequence = 0
        return new_id

    def provider(self, op, args):
        pid = args.get("id")
        if op == "provider.delete":
            self.store.delete_provider(pid)
            return
        if op == "provider.save":
            record = args["record"]
            key = args.get("key","")
            if args.get("keep") and pid:
                old = self.store.provider(pid)
                cleaned = providers.validate(record)
                require(scope(old) == scope(cleaned), "更改地址或协议后请重新输入密钥 / Re-enter key for new origin")
                key = self.store.secret(old)
            require(isinstance(record.get("models"),list) and len(record["models"])<=4096, "models")
            self.store.save_provider(record, key, args.get("remember") is True, pid)
            return record["id"]
        if op == "provider.models":
            draft = providers.validate(args["record"])
            key = args.get("key","")
            if pid and args.get("keep"):
                old = self.store.provider(pid)
                require(scope(old)==scope(draft), "请重新输入密钥 / Re-enter key for new origin")
                key = self.store.secret(old)
            return providers.fetch_models(draft["protocol"],draft["url"],key)
        if op == "provider.chat":
            require(args.get("confirm") is True and not self.review, "review")
            record = self.store.provider(pid)
            require(args["model"] in record["models"] and 0 < len(args["prompt"]) <= 8192, "model / prompt")
            return providers.complete(record["protocol"], record["url"], self.store.secret(record),
                                      args["model"], args["prompt"], max_tokens=args.get("limit",128),
                                      delta=(lambda part:None) if args.get("stream") is True else None)
        raise ValueError("provider")

    def models(self, op, args):
        if op == "models.paths":
            paths = args["folders"]
            require(isinstance(paths,list) and len(paths)<=32, "folders")
            folders = []
            for value in paths:
                path = local_path(value)
                require(path.is_dir() and path.parent != path, "请选择模型子目录 / Select a model directory")
                if str(path) not in folders:
                    folders.append(str(path))
            self.store.update(folders=folders)
            return
        if op == "models.scan":
            mode = args["mode"]
            require(mode in {"all","files","services"}, "mode")
            roots = self.store.doc["folders"]
            p = port(args["port"])
            if mode == "all":
                result = catalog.discover(roots, p)
            elif mode == "files":
                result = dict(catalog.inventory([*catalog.standard_roots(),*roots]),services=[])
            else:
                result = dict(services=providers.local_services(p),files=[],visited=0,skipped=0,truncated=False)
            self.catalog = result
            return result
        if op == "models.current":
            return self.catalog
        if op == "models.capacity":
            meta = None
            weights, kv = args.get("weights"), args.get("kv")
            if args.get("file"):
                f = next(f for f in self.catalog["files"] if f["path"]==args["file"])
                require(f["complete"] is not False, "模型分片不完整 / Incomplete weights")
                weights = f["bytes"] / 1024**3
                if args.get("auto"):
                    require(f["kind"]=="GGUF" and f["files"]==1, "仅支持单文件 GGUF / Single GGUF only")
                    meta = gguf.estimate(Path(f["path"]), args["context"])
                    kv = meta["kv_gib"]
            require(all(type(v) in (int,float) for v in (weights,kv,args["ram"],args["vram"],args["reserve"])),
                    "GiB")
            return dict(core.capacity(weights,args["ram"],args["vram"],kv,args["reserve"]), meta=meta)
        raise ValueError("models")

    def dispatch(self, op, args):
        LANG.set(self.store.doc["lang"])
        self.last_contact = time.monotonic()
        if op == "heartbeat":
            return bool(self.live() or self.api.server)
        if op == "snapshot":
            return self.summary()
        if not self.gate.acquire(blocking=False):
            raise ValueError("busy")
        try:
            require(not self.closed,"disposed")
            if op == "access.list":
                return sorted(self.consent.granted)
            if op == "access.answer":
                return self.consent.answer(args)
            if op == "access.reset":
                self.jobs.ticket = None
                self.consent.reset()
                self.pause()
                self.api.stop()
                return []
            if op in {"prepare","execute","api.start","provider.chat"}:
                require(not self.review,"review")
            if op in {"prepare","preview"} and args.get("mode") in {"tune","experts"}:
                require(self.strata,"strata_disabled")
            self.consent.check(access.required(op,args,self))
            if op == "init":
                return dict(settings=self.settings(), snapshot=self.summary(), catalog=self.catalog)
            if op == "language":
                require(args["lang"] in ("zh-CN","en"),"lang")
                self.store.update(lang=args["lang"])
            elif op == "select":
                self.select(args["target"])
            elif op == "monitor.start":
                self.watch(args)
            elif op == "monitor.stop":
                self.pause()
            elif op == "monitor.clear":
                require(not self.live(), "busy")
                self.timeline.reset(self.uid)
                self.sequence = 0
                self.monitor_error = ""
            elif op == "energy.update":
                self.energy_settings(args)
            elif op == "energy.export":
                with tempfile.TemporaryDirectory(prefix="inferfit-bill-") as temp:
                    file = Path(temp)/"electricity.csv"
                    with self.lock:
                        self.ledger.export(self.uid, file)
                    return records.attachment(file)
            elif op == "preview":
                return self.jobs.preview(args)
            elif op == "prepare":
                return self.jobs.preview(args,prepare=True)
            elif op == "dismiss":
                if self.jobs.ticket and args.get("ticket") == self.jobs.ticket[0]:
                    self.jobs.ticket = None
            elif op == "execute":
                return self.jobs.consume(args)
            elif op == "cancel":
                self.jobs.cancel()
            elif op == "api.start":
                require(args.get("confirm") is True and not self.review, "review")
                self.api.start(port(args["port"]),inference=args.get("inference") is True)
            elif op == "api.token":
                require(self.api.server and args.get("confirm") is True,"api")
                return self.api.token
            elif op == "api.stop":
                self.api.stop()
            elif op.startswith("server."):
                return self.servers(op,args)
            elif op.startswith("provider."):
                return self.provider(op,args)
            elif op.startswith("models."):
                return self.models(op,args)
            elif op == "history.open":
                return records.open_record(self.store.root, args["id"])
            elif op == "history.upload":
                return records.parse_upload(args)
            elif op == "history.download":
                return records.download(self.store.root, args["id"], args["file"])
            else:
                raise ValueError("unknown")
            return None
        finally:
            self.gate.release()

    def close(self):
        self.closed = True
        self.pause()
        self.jobs.stop.set()
        self.jobs.ticket = None
        self.consent.reset()
        self.api.stop()

    def idle_check(self):
        if not self.gate.acquire(blocking=False):
            return
        try:
            self.jobs.expire()
            self.consent.expire()
            if time.monotonic() - self.last_contact > 150:
                if self.live():
                    self.pause()
                    self.monitor_error = "工作台已断开，采样自动暂停 / Studio disconnected. Monitoring paused."
                if self.api.server:
                    self.api.stop()
        finally:
            self.gate.release()


def serve(root):
    # Protocol output is separate from CLI logging, including in background workers.
    channel, sys.stdout = sys.stdout, sys.stderr
    sys.argv[0] = str(ARCHIVE)
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    send = threading.Lock()
    def reply(msg):
        line = json.dumps(msg, allow_nan=False, ensure_ascii=False, separators=(",",":"))
        with send:
            channel.write(line + "\n")
            channel.flush()
    def handle(frame):
        ident = frame["id"]
        try:
            result = studio.dispatch(frame["op"], frame["args"])
            reply(dict(id=ident,ok=True,value=result))
        except access.NeedsConsent as exc:
            reply(dict(id=ident,ok=False,error="permission_required",scopes=exc.scopes,request=exc.key))
        except password_ssh.UnknownHost as exc:
            reply(dict(id=ident,ok=False,error="ssh_unknown",fingerprint=exc.fingerprint))
        except Exception as exc:
            reply(dict(id=ident,ok=False,error=studio.explain(exc)))
    with platforms.exclusive(root/"workspace.lock"):
        studio = Studio(root)
        done = threading.Event()
        def maintain():
            while not done.wait(5):
                studio.idle_check()
        threading.Thread(target=maintain, daemon=True).start()
        with ThreadPoolExecutor(max_workers=4) as pool:
            try:
                for line in sys.stdin:
                    frame = json.loads(line)
                    pool.submit(handle, frame)
            finally:
                done.set()
                studio.close()


if __name__ == "__main__":
    try:
        serve(Path(sys.argv[1]).resolve())
    except BlockingIOError:
        raise SystemExit(75) from None
    except PermissionError:
        raise SystemExit(77) from None
    except (ValueError, TypeError, KeyError, AttributeError):
        raise SystemExit(78) from None
    except OSError:
        raise SystemExit(74) from None
