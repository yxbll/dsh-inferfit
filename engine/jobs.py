"""InferFit jobs. Review and execution are separate operations. No general command endpoint."""
from argparse import Namespace
from collections import deque
from datetime import datetime
import json
import os
import platform
import secrets
import subprocess
import sys
import threading
import time

from inferfit import auto, custom, profile, remote
import multi as compare
import reports as compare_report
from inferfit.i18n import LANG
from inferfit.studio.store import atomic

MODES = {"quick", "full", "custom", "scan", "copy", "cpu", "memory", "tune", "experts"}
RESTART = {"tune", "experts"}
INFERENCE = {"quick", "full", "custom"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def tag():
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f")


def plan_options(request, is_remote):
    mode = request["mode"]
    require(mode in MODES, "mode")
    valid = INFERENCE | ({"memory", "cpu", "tune", "experts"} if is_remote else {"scan", "copy"})
    require(mode in valid, "该目标不支持此任务 / Task not available on this target")
    if mode not in INFERENCE:
        return {}, []
    opts = request.get("settings", {})
    require(isinstance(opts, dict), "settings")
    if mode == "custom":
        if "prompt" in opts:
            require(isinstance(opts["prompt"], str) and opts["prompt"].strip(),
                    "请填写提示词 / Enter a prompt")
        cleaned = custom.normalize(opts)
        return cleaned, custom.plan(cleaned)
    require(not set(opts) - {"port", "model"}, "settings")
    limited = custom.normalize(opts)
    settings = {k: limited[k] for k in ("port", "model") if k in limited}
    return settings, auto.QUICK if mode == "quick" else auto.PLAN


class Jobs:
    def __init__(self, studio):
        self.studio = studio
        self.ticket = None
        self.stop = threading.Event()
        self.guard = threading.RLock()
        self.current = {}
        self.lines = deque(maxlen=180)
        self.thread = None

    def write(self, message):
        if isinstance(message, bytes):
            message = message.decode("utf-8", errors="replace")
        with self.guard:
            self.lines.extend(line[:400] for line in message.strip().splitlines() if line.strip())

    def state(self):
        with self.guard:
            return dict(self.current, log=list(self.lines)) if self.current else None

    def busy(self):
        return bool(self.thread and self.thread.is_alive())

    def plan(self, request):
        mode = request["mode"]
        group = mode in {"compare", "probe"}
        ids = request["targets"] if group else [request["target"]]
        require(isinstance(ids, list) and 1 <= len(ids) <= 8 and len(set(ids)) == len(ids),
                "请选择不同目标 / Select distinct targets")
        if not group:
            require(ids[0] == self.studio.uid, "目标已切换 / Target changed")
        specs = [self.studio.spec(uid) for uid in ids]
        names = [s["name"] for s in specs]
        require(len(set(names)) == len(names), "请区分目标名称 / Distinct names required")
        overview = dict(mode=mode, names=names, restart=mode in RESTART, count=0, steps=[])
        if group:
            hosts = [self.studio.host(s) for s in specs]
            config = compare.preview(hosts, request["settings"])
            overview["named"] = request.get("named") is True
            if config["mode"] == "gguf" and "local" in ids and sys.platform != "linux":
                overview["linuxOnly"] = True
            overview.update(model=config["model"], protocol=config["mode"], output=config["output"],
                            repeats=config["repeats"], warmup=config["warmup"], threads=config["threads"],
                            input=config["input"], temperature=config["temperature"], seed=config["seed"],
                            folder=config["folder"], literal=bool(config["prompt"]),
                            ports=[config["port"] or s["port"] for s in specs],
                            count=config["repeats"] * len(ids) if mode == "compare" else 0)
        else:
            server = specs[0]
            config, steps = plan_options(request, bool(server.get("path")))
            if server.get("path"):
                remote.prepare(server["path"], "auto" if mode in INFERENCE else mode,
                               quick=mode == "quick", recipe=config if mode == "custom" else None)
            if mode in INFERENCE:
                config.setdefault("port", server["port"])
                config.setdefault("model", server["model"])
                overview.update(model=config["model"], ports=[config["port"]], steps=steps,
                                warmup=config.get("warmup",True), literal=bool(config.get("prompt")),
                                temperature=config.get("temperature",0), count=sum(r[2] for r in steps))
        return specs, config, overview

    def preview(self, request, prepare=False):
        self.ticket = None
        specs, settings, summary = self.plan(request)
        if not prepare:
            return dict(summary=summary)
        if summary["restart"]:
            summary["hostname"]=specs[0]["hostname"]
        token = secrets.token_hex(16)
        self.ticket = (token, time.monotonic() + 120, specs, settings, summary, self.studio.uid)
        return dict(ticket=token, summary=summary)

    def expire(self):
        if self.ticket and time.monotonic() > self.ticket[1]:
            self.ticket = None

    def consume(self, args):
        require(not self.busy(), "busy")
        ticket, self.ticket = self.ticket, None
        require(ticket and args.get("confirm") is True and args.get("ticket") == ticket[0]
                and time.monotonic() <= ticket[1], "预检已过期，请重新预检 / Preview expired")
        _, _, specs, config, summary, uid = ticket
        require(not self.studio.review, "预览保护已开启 / Review mode")
        require(not summary.get("linuxOnly"), "本机不是 Linux，无法执行 GGUF 对比 / GGUF requires Linux")
        require(self.studio.uid == uid and [self.studio.spec(s["id"]) for s in specs] == specs,
                "目标已变化，请重新预检 / Target changed")
        if summary["restart"]:
            require(self.studio.strata and args.get("host") == specs[0]["hostname"], "请核对重启目标 / Confirm hostname")
        for s in specs:
            if s.get("path"):
                self.studio.login(s)
        self.stop = threading.Event()
        with self.guard:
            self.lines.clear()
            self.current = dict(id=tag(), mode=summary["mode"], names=summary["names"],
                                started=datetime.now().isoformat(timespec="seconds"), status="running")
        self.thread = threading.Thread(target=self.run, args=(specs, config, summary, LANG.get()), daemon=True)
        self.thread.start()
        return self.state()

    def cancel(self):
        require(self.busy() and self.current["mode"] in ("compare", "probe"), "no_group")
        self.stop.set()
        self.write("将在当前步骤结束后停止 / Stopping after current step")

    def run(self, specs, settings, summary, language):
        LANG.set(language)
        mode = summary["mode"]
        folder = self.studio.store.root / "results" / self.current["id"]
        sink = auto.LOG_SINK.set(self.write)
        result = {}
        try:
            folder.parent.mkdir(parents=True, exist_ok=True)
            self.write(" · ".join(summary["names"]))
            if mode in ("compare", "probe"):
                def progress(title, done, total):
                    self.write(f"{title} · {done}/{total}")
                hosts = [self.studio.host(s, live=True) for s in specs]
                doc = compare.execute(hosts, settings, progress=progress, stop=self.stop,
                                      probe_only=mode=="probe", labels=summary["names"] if summary["named"] else None)
                result["model"] = doc["plan"]["model"]
                self.write("Model · " + result["model"])
                if mode == "compare":
                    stats = compare_report.export(doc, folder, lang=language)
                    self.write("可比 / Matched" if stats["matched"] else "条件不同，隐藏排名 / Unmatched")
                else:
                    result["probe"] = dict(targets=doc["targets"], identity=doc["identity"])
                code = 0
            elif specs[0].get("path"):
                code = self.remote_task(specs[0], mode, settings, folder)
            elif mode in INFERENCE:
                opts = Namespace(port=settings["port"], model=settings.get("model") or None,
                                 quick=mode=="quick", series=self.current["id"],
                                 custom=settings if mode=="custom" else None, no_copy=True,
                                 local_target=dict(profile.DEFAULTS, hostname=platform.node()),
                                 send=False, local_out=folder)
                code = auto.live(opts, self.studio.store.root/"work")
            else:
                # Fixed CLI, no user-supplied executable or custom argv. Keep the worker protocol separate.
                sub = "scan" if mode == "scan" else "memory"
                process = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", sys.argv[0],
                                          "--lang", language, "local", sub, "--run", "--out", str(folder)],
                                         cwd=self.studio.store.root, stdin=subprocess.DEVNULL,
                                         capture_output=True, timeout=180, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                code = process.returncode
                self.write(process.stdout)
            if folder.is_dir():
                atomic(folder/"studio.json", dict(title=" · ".join([mode, *summary["names"]]),
                       aliases=summary["names"] if mode=="compare" and not summary["named"] else []))
                result["record"] = folder.name
            result["status"] = "done" if code == 0 else "partial" if code == 1 else "failed"
        except Exception as exc:
            result["status"] = "cancelled" if self.stop.is_set() else "failed"
            self.write(self.studio.explain(exc))
        finally:
            auto.LOG_SINK.reset(sink)
            with self.guard:
                self.current.update(result, ended=datetime.now().isoformat(timespec="seconds"))

    def remote_task(self, server, mode, settings, folder):
        task = "auto" if mode in INFERENCE else mode
        cmd, wire, node = remote.prepare(server["path"], task, quick=mode=="quick",
                                         recipe=settings if mode=="custom" else None)
        if task == "auto":
            request = json.loads(wire)
            request["target"].update(port=settings["port"], model=settings["model"])
            wire = (json.dumps(request, ensure_ascii=False)+"\n").encode()
        prepared = (cmd, wire, node)
        if node:
            code, _ = remote.password_task(prepared, self.studio.login(server), task, folder, self.write)
        else:
            # Preserve the SSH setup from InferFit, route progress back to Studio.
            with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as proc:
                def drain():
                    for line in proc.stderr:
                        self.write(line)
                log = threading.Thread(target=drain, daemon=True)
                log.start()
                try:
                    proc.stdin.write(wire + remote.program_bytes())
                    proc.stdin.close()
                    raw = proc.stdout.read(256*1024*1024+1)
                    require(len(raw) <= 256*1024*1024, "archive too large")
                    code = proc.wait(timeout=30)
                    log.join(timeout=1)
                    require(raw, "SSH 未返回结果 / No SSH result")
                    remote.archive(task, raw, folder)
                finally:
                    if proc.poll() is None:
                        proc.terminate()
        return code
