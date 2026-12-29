"""Single-stream benchmark of an already running local OpenAI-compatible service."""
import argparse
from contextvars import ContextVar
from . import custom
from contextlib import contextmanager
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import statistics
import sys
import tempfile
import time
import zipfile
from datetime import datetime

from .i18n import text as tr, language_help
from .platforms import exclusive
from .profile import TARGET, ROOT, matches
from .diagnosis import analyze, panel
from . import core, probes, telemetry, localize, __version__

PLAN = [(0, 128, 3)] + [(2048 << i, 512, 5) for i in range(5)]
QUICK = [(2048,128,3),(4096,128,3)]
SCHEMA = "strata-local-v1"


class Failed(Exception):
    """Only predefined diagnostics, never raw server replies."""


LOG_SINK=ContextVar("log_sink",default=None)


def log(*args, end="\n"):
    sink=LOG_SINK.get()
    if sink:
        sink(" ".join(map(str,args))+end)
    else:
        print(*args, file=sys.stderr, flush=True, end=end)


def valid(x):
    return type(x) in (int, float) and math.isfinite(x) and x > 0


def tokens(x):
    return x if type(x) is int and x > 0 else None


def public_id(x):
    return re.split(r"[/\\]", x.split("?")[0].split("#")[0].rstrip("/"))[-1][:140]


@contextmanager
def request(port, path, payload=None):
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode()
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5 if body is None else 300)
    try:
        conn.request("GET" if body is None else "POST", "/v1/" + path,
                     body, {"Content-Type": "application/json"})
        res = conn.getresponse()
        if res.status != 200:
            err = res.read(4096).decode(errors="replace").lower()
            if res.status == 413 or re.search(
                    r"context.{0,40}(?:exceed|full|limit|length|size|overflow)|too (?:many tokens|long)|n_ctx|上下文.{0,8}超", err):
                raise Failed("context_limit")
            raise Failed("HTTP_" + str(res.status))
        with res:
            yield res
    finally:
        conn.close()


def models(port):
    with request(port, "models") as res:
        data = json.loads(res.read(1024*1024))["data"]
    return [item["id"] for item in data if isinstance(item,dict)
            and isinstance(item.get("id"),str) and item["id"]]


def decode_stream(res, start, calibration=False):
    first = last = None
    usage, times = {}, {}
    count, done, finish = 0, False, None
    for raw in res:
        if time.monotonic()-start > 900:
            raise Failed("timeout")
        if not raw.startswith(b"data:"):
            continue
        line = raw[5:].strip()
        if line == b"[DONE]":
            done = True
            break
        if not line:
            continue
        packet = json.loads(line)
        if packet.get("error"):
            raise Failed("stream_error")
        usage.update(packet.get("usage") or {})
        times.update(packet.get("timings") or {})
        for choice in packet.get("choices") or []:
            delta = choice.get("delta") or {}
            if any(delta.get(k) for k in ("content", "reasoning", "reasoning_content")):
                last = time.monotonic()
                first = first or last
                count += 1
            if choice.get("finish_reason"):
                f = choice["finish_reason"]
                finish = f if f in ("length","stop","content_filter") else "other"
    if calibration and done:
        return {"prompt_tokens": tokens(usage.get("prompt_tokens"))}
    if not done or first is None:
        raise Failed("incomplete_stream")
    prompt = tokens(usage.get("prompt_tokens"))
    output = tokens(usage.get("completion_tokens"))
    source = "usage" if output else None
    if not output and tokens(times.get("predicted_n")):
        output, source = times["predicted_n"], "timings"
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
    server = times.get("predicted_per_second")
    # Use one time base for both values. A single SSE packet can contain the
    # entire answer, so first and last may be exactly the same instant.
    first_ms=round((first-start)*1000,2)
    elapsed=round((last-start)*1000,2)/1000
    return dict(first_text_ms=first_ms, chunks=count, finish=finish,
                prompt_tokens=prompt, completion_tokens=output, output_source=source,
                cached_tokens=cached if type(cached) is int and cached >= 0 else None,
                prompt_evaluated=tokens(times.get("prompt_n")),
                server_decode_tps=round(server, 3) if valid(server) else None,
                end_to_end_tps=round(output/(last-start),3) if output and last>start else None,
                elapsed_to_last_s=elapsed)


def chat(port, model, text, n, monitor=None, temperature=0):
    body = dict(model=model, stream=True, max_tokens=n, temperature=temperature,
                stream_options={"include_usage": True},
                messages=[{"role":"user","content":text}])
    start = monitor.begin() if monitor else time.monotonic()
    with request(port, "chat/completions", body) as res:
        return decode_stream(res,start,calibration=n == 1 and monitor is None)


def prompt(lines, seed, index):
    if not lines:
        return f"第{index}组。请用中文分十点详述计算机内存带宽对本地大模型推理的影响，每点不少于50字。"
    rng = random.Random(seed)
    records = [f"批次{rng.randrange(100000,1000000)}。下列是虚构的设备记录。"]
    for _ in range(lines):
        records.append(f"节点{rng.randrange(100,1000)} 内存{rng.choice((32,64,96))}GB "
                       f"带宽{rng.randrange(10,99)}GB/s 延迟{rng.randrange(100,900)}ms。")
    records.append("无需逐条复述。请结合这些记录，用中文分二十点详述内存带宽如何影响本地大模型推理，每点不少于80字。")
    return "\n".join(records)


def adjust(lines, target, actual):
    return min(32768, max(1, round(lines * max(target-85,1) / max(actual-85,1))))


def discover(data, args):
    for port in [args.port or TARGET["port"]]:
        probe = {"port":port}
        data["services"].append(probe)
        try:
            ids = models(port)
            probe["model_count"] = len(ids)
            if args.model and args.model in ids:
                model = args.model
            elif len(ids)==1 and not args.model:
                model = ids[0]
            else:
                probe["error"] = "select_model"
                continue
            settings=getattr(args,"custom",None)
            if settings and not settings["warmup"]:
                data.update(port=port,model=public_id(model),warmup=None)
                log(tr("已选择模型","Model selected"),port,data["model"])
                return port,model
            warm = chat(port,model,prompt(0,0,0),min(32,settings["output"]) if settings else 128)
            data.update(port=port,model=public_id(model),warmup=warm)
            log(tr("预热完成","Warmup complete"),port,data["model"])
            return port,model
        except Exception as e:
            probe["error"]=reason(e)
    raise Failed("no_compatible_service")


def reason(e):
    return str(e) if isinstance(e,Failed) else type(e).__name__


def atomic(path,obj):
    with tempfile.NamedTemporaryFile("w",dir=path.parent,delete=False,encoding="utf-8") as f:
        json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
    os.replace(f.name,path)


def power(gpu):
    if not gpu:
        return {}
    fields = probes.smi("power.limit,utilization.gpu,clocks.sm",gpu["index"])
    if fields and len(fields[0])==3:
        return dict(zip(("power_limit_w","utilization_pct","sm_mhz"),map(probes.number,fields[0])))
    return {}


def summary(rows, plan=PLAN):
    groups = []
    for target,out,n in plan:
        group = [r for r in rows if r['target']==target]
        usable = [r for r in group if r["status"]=="ok"]
        s = dict(target=target,planned=n,output_limit=out,valid=len(usable),
                 samples=len(group),issues=[r["status"] for r in group if r["status"]!="ok"])
        for key in ("prompt_tokens","completion_tokens","first_text_ms","end_to_end_tps","server_decode_tps"):
            values = [r[key] for r in usable if valid(r.get(key))]
            if values:
                s[key] = dict(n=len(values),min=min(values),max=max(values),
                              median=round(statistics.median(values),3),
                              mean=round(statistics.mean(values),3),
                              cv_pct=round(100*statistics.stdev(values)/statistics.mean(values),2)
                              if len(values)>1 else None)
        s["peaks"]={}
        for r in group:
            for k,v in r.get("peaks",{}).items():
                s["peaks"][k]=max(s["peaks"].get(k,v),v)
        groups.append(s)
    return groups


def run(data,args,root):
    plan = data["plan"]
    settings=getattr(args,"custom",None)
    literal=settings and settings["prompt"]
    hw = core.hardware()
    data["hardware"] = hw
    cards = [g for g in hw["gpus"] if "index" in g]
    gpu = cards[0] if len(cards)==1 else None
    target=getattr(args,"local_target",TARGET)
    if not matches(target,hw["cpu"],[g["name"] for g in cards]) or (not gpu and not hasattr(args,"local_target") and not settings):
        raise Failed("hardware_mismatch")
    data["idle"] = {**probes.host_sample(), **probes.gpu_sample(gpu), **power(gpu)}
    if not args.no_copy:
        data["copy_benchmark"] = telemetry.copy_benchmark()
    port,model = discover(data,args)
    identity = [SCHEMA, __version__,args.series,port,model,plan,hw["cpu"],hw["ram_gib"],
                hw["board"],[(g.get("name"),g.get("pci"),g.get("driver")) for g in hw["gpus"]]]
    key = hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:24]
    state = root / (key+".json")
    if not settings and state.exists():
        old = json.loads(state.read_text())
        data["rows"] = [row for row in old if row["status"] in ("ok","short_output")]
        log(tr("续测，复用已完成的请求数","Resumed requests"),len(data["rows"]))
    rows = data["rows"]
    completed = {(r["target"],r["repeat"]) for r in rows}
    fatal = None
    for target,out,n in plan:
        label = custom.label(target,tr("原文","Prompt") if literal else tr("短提示","Short"))
        missing=[i for i in range(1,n+1) if (target,i) not in completed]
        if not missing:
            continue
        if fatal:
            data["skipped"][str(target)]=fatal
            continue
        if model not in models(port):
            raise Failed("model_changed")
        lines=0
        if target:
            # Calibrate the full chat prompt, including service template, using usage.
            lines=max(1,round((target-85)/21))
            for attempt in range(4):
                cal=dict(target=target,lines=lines)
                data["calibration"].append(cal)
                try:
                    result=chat(port,model,prompt(lines,os.urandom(12),0),1)
                except Failed as e:
                    cal["status"]=reason(e)
                    if str(e)=="context_limit" and attempt<2:
                        lines=int(lines*0.87)
                        continue
                    if str(e)=="context_limit":
                        fatal="context_limit"
                        break
                    if str(e) in ("HTTP_400","HTTP_422"):
                        break
                    raise
                actual=cal["prompt_tokens"]=result["prompt_tokens"]
                if not actual or abs(actual-target)<=target*0.02:
                    break
                if actual < 0.65 * target and attempt >= 1:
                    break
                lines=adjust(lines,target,actual)
            if fatal:
                data["skipped"][str(target)]=fatal
                continue
            log(label,tr("输入校准","Calibration"),cal.get("prompt_tokens") or "?", "tokens")
        for i in missing:
            text=literal or prompt(lines,os.urandom(12),i)
            row=dict(target=target,repeat=i,max_tokens=out,at=datetime.now().astimezone().isoformat())
            log(label, f"{i}/{n}",tr("输出上限","Output limit"),out,end="  ")
            mon=telemetry.Monitor(gpu)
            try:
                with mon:
                    row.update(chat(port,model,text,out,mon,temperature=settings["temperature"] if settings else 0))
                actual=row["prompt_tokens"]
                if target and actual and abs(actual-target)>0.05*target:
                    row["status"]="off_target"
                    lines=adjust(lines,target,actual)
                elif literal and (not actual or not row["completion_tokens"]):
                    row["status"]="unverified"
                elif literal and row["completion_tokens"]<out and row.get("finish")=="stop":
                    row["status"]="ok"
                elif row["completion_tokens"] and row["completion_tokens"]!=out:
                    row["status"]="short_output"
                elif (target and not actual) or not row["completion_tokens"]:
                    row["status"]="unverified"
                else:
                    row["status"]="ok"
                log(tr("输入","Input"),actual or "?",tr("输出","Output"),row["completion_tokens"] or "?",
                    tr("首段","First text"),row["first_text_ms"],"ms",tr("端到端","End-to-end"),
                    row["end_to_end_tps"] or "-",tr("解码","Decode"),row["server_decode_tps"] or "-","t/s",row["status"])
            except Exception as e:
                row["status"]=reason(e)
                log(tr("失败","Failed"),row["status"])
                if row["status"]=="context_limit":
                    fatal="context_limit"
                elif row["status"] not in ("HTTP_400","HTTP_422"):
                    fatal="service_error"
            row.update(peaks=mon.peaks,sensor_samples=len(mon.samples),
                       timeline=mon.samples, sensor_source=mon.source)
            rows.append(row)
            if not settings:
                atomic(state,rows)
            if row["status"]=="off_target" and row["prompt_tokens"] < target * 0.65:
                fatal="input_truncated"
            if fatal or row["status"] in ("HTTP_400","HTTP_422"):
                data["skipped"][str(target)]=row["status"]
                break
    data["status"]="complete" if sum(r["status"]=="ok" for r in rows)==sum(p[2] for p in plan) else "partial"


def html(data):
    from html import escape
    def fmt(x):
        return f"{x:,.2f}" if isinstance(x,(int,float)) else "—"
    rows=[]
    for g in data["summary"]:
        t = g["target"]
        title=custom.label(t,"原文" if data.get("custom") else "短提示")
        peaks=g["peaks"]
        def metric(name,field="median"):
            return fmt(g.get(name,{}).get(field))
        notice = ", ".join(sorted(set(g["issues"]))) or data["skipped"].get(str(t),"")
        cells = [title, f"{g['valid']} / {g['planned']}",metric("prompt_tokens"),
                 str(g["output_limit"]),metric("completion_tokens"),metric("first_text_ms"),metric("end_to_end_tps"),
                 metric("server_decode_tps"),metric("server_decode_tps","cv_pct"),
                 fmt(peaks.get("power_w")),fmt(peaks.get("temp_c")),notice]
        rows.append("<tr>"+"".join(f"<td>{escape(c)}</td>" for c in cells)+"</tr>")
    model=escape(data.get("model","未识别"))
    status=escape(data.get("error",data["status"]))
    return f"""<!doctype html><html lang=zh-CN><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>InferFit | 本地推理实测</title>
<style>
body{{margin:auto;max-width:1250px;padding:5vw 4vw;background:#f1f5f6;color:#123142;font:16px/1.65 system-ui,sans-serif}}
h1{{font-size:30px;line-height:1.35;overflow-wrap:anywhere}}header{{color:#007363;letter-spacing:2px;font-weight:bold}}
section{{background:white;border-radius:12px;overflow:auto;border:1px solid #d9e5e7;margin:26px 0}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:14px}}
td,th{{text-align:right;padding:14px 10px;border-bottom:1px solid #e4eff1;white-space:nowrap}}
th{{background:#133b4a;color:white;font-weight:500}}td:first-child,td:nth-child(6){{font-weight:bold;color:#007363}}
td:first-child,th:first-child{{text-align:left;padding-left:18px}}p{{color:#496672}}code{{color:#005949}}
</style><header>INFERFIT　/　{__version__}　·　单并发推理测试</header><h1>{model}</h1>
{escape(data['started'])}　·　端口 {escape(str(data.get('port','—')))}　·　状态 <code>{status}</code>
{panel(data['analysis'])}
{localize.render(data['analysis'])}
<section><table><thead><tr><th>目标输入</th><th>有效轮次</th><th>实测输入</th><th>输出上限</th><th>实测输出</th><th>首段 ms</th>
<th>端到端 t/s</th><th>解码 t/s</th><th>解码 CV %</th><th>峰值 W</th><th>峰值 °C</th><th>备注</th>
</tr></thead><tbody>{''.join(rows)}</tbody></table></section>
<p>表中输入、延迟和速度均为有效轮次中位数。合成输入要求输出达到上限。自填提示词允许正常提前结束。长提示实测输入须在目标 ±5% 内。输出未满、计数缺失或请求失败会单独记录。缺少服务端速度时显示 —。</p>
<p>首段包含推理文本。端到端速度从发出请求算到最后一个文本片段。解码速度取服务端计时。功耗与温度取各档请求期间整卡采样峰值。服务可能复用缓存，详情见 JSON。</p>
<p>complete 表示全部计数达标。partial 表示仅有部分数据。context_limit 表示服务拒绝超长请求。off_target 表示输入偏离目标。short_output 表示输出不足。unverified 表示无法核对计数。</p>
</html>"""


def load_result(source):
    if zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            raw = z.read("results.json")
    else:
        raw = source.read_bytes()
    data = json.loads(raw)
    if data.get("protocol")==custom.SCHEMA:
        if not custom.validate_saved(data):
            raise ValueError(tr("自定义报告的参数或测试计划无效","Invalid custom benchmark archive"))
    elif data.get("protocol") != SCHEMA or data.get("plan") not in [list(map(list, p)) for p in (PLAN, QUICK)]:
        raise ValueError(tr("仅支持 InferFit Auto 的 strata-local-v1 标准或快速测试计划","Expected a strata-local-v1 standard or quick benchmark"))
    data["summary"] = summary(data["rows"],data["plan"])
    data["analysis"] = analyze(data)
    return data


def offline(source, out, baseline=None):
    data = load_result(source)
    if baseline:
        data["analysis"]["baseline"] = localize.compare(data, load_result(baseline))
    out.mkdir(parents=True, exist_ok=False)
    (out/"analysis.json").write_text(json.dumps(data["analysis"], ensure_ascii=False, indent=2,
                                                allow_nan=False), encoding="utf-8")
    from .views import inference_page
    (out/"report.html").write_text(inference_page(data), encoding="utf-8")
    log(tr("离线报告","Offline report"), (out/"report.html").resolve())
    return 0


def options(p):
    language_help(p)
    plan=p.add_mutually_exclusive_group()
    plan.add_argument("--custom",type=Path,help=tr("自定义 JSON 测试计划","Custom benchmark JSON file"))
    plan.add_argument("--quick",action="store_true",help=tr("快速验证，2K 和 4K 各 3 轮，输出 128 token","Three runs each at 2K and 4K with 128 output tokens"))
    p.add_argument("--baseline", type=Path, help=tr("与 --analyze 同用，指定基线 ZIP 或 JSON","Baseline archive for --analyze"))
    p.add_argument("--no-copy", action="store_true", help=tr("跳过单线程内存复制测试","Skip the copy test"))
    p.add_argument("--analyze", type=Path, help=tr("离线分析 推理结果 ZIP 或 results.json","Rebuild a report from a ZIP or results.json"))
    p.add_argument("--out", type=Path, help=tr("离线报告的新目录","New directory for offline report"))
    p.add_argument("--port",type=int,help=tr("固定本地端口，默认使用配置中的端口","Loopback port, defaults to profile"))
    p.add_argument("--model",help=tr("指定服务返回的一个模型 ID","Model ID returned by server"))
    p.add_argument("--series",default="baseline",help=tr("换一个名称可重新测量","Use a fresh name to repeat a benchmark"))
    p.add_argument("--send",action="store_true",help=tr("仅供 Windows 启动器用，将归档输出至标准输出","Transport only: write ZIP to stdout"))


def main(args=None,argv=None):
    if args is None:
        parser=argparse.ArgumentParser(description=tr("InferFit 本地推理自动测试","InferFit model benchmark"))
        options(parser)
        args=parser.parse_args(argv)
    if args.custom:
        if args.analyze or args.baseline or args.out or args.series!="baseline":
            raise ValueError(tr("自定义测试不能与离线分析同时使用","Cannot combine --custom and offline options"))
        args.custom=custom.read(args.custom)
        if args.port is None:
            args.port=args.custom.get("port")
        if not args.model:
            args.model=args.custom.get("model")
        args.no_copy=True
    if args.analyze:
        try:
            return offline(args.analyze, args.out or args.analyze.with_suffix(".analysis"), args.baseline)
        except FileExistsError:
            log(tr("输出目录已存在，请用 --out 指定新目录","Output directory exists. Select a new --out directory."))
            return 2
        except (ValueError, TypeError, KeyError, AttributeError, OSError, zipfile.BadZipFile) as e:
            log(tr("无法分析结果文件","Unable to analyze results"), str(e))
            return 2
    if args.baseline or args.out:
        log(tr("--baseline 和 --out 需要配合 --analyze 使用","--baseline and --out require --analyze"))
        return 2
    if sys.platform != "linux":
        log(tr("实时采样需要 Linux，请在 Windows 使用 Run.cmd 或 --analyze","Use local auto --run for local tests, remote for SSH, or --analyze offline"))
        return 2
    if args.port is not None and not 1<=args.port<=65535:
        raise ValueError(tr("端口须为 1–65535","Port must be between 1 and 65535"))
    if args.send and sys.stdout.isatty():
        raise ValueError("请省略 --send")
    if not TARGET["hostname"]:
        log(tr("请先设置 INFERFIT_PROFILE 或使用 local auto --run","Set INFERFIT_PROFILE first or use local auto --run"))
        return 2
    args.port=args.port or TARGET["port"]
    args.model=args.model or TARGET["model"] or None
    return live(args,ROOT/"auto-v05")


def live(args,root):
    try:
        root.mkdir(mode=0o700,parents=True,exist_ok=True)
        with exclusive(root/"session.lock"):
            out=getattr(args,"local_out",None)
            if out:
                out.mkdir(parents=True,exist_ok=False)
            return run_locked(args,root,out)
    except BlockingIOError:
        log(tr("已有任务正在运行","Another test is running"))
        return 3
    except OSError as exc:
        log(tr("无法打开输出目录","Cannot open output directory"),exc)
        return 2


def run_locked(args,root,out):
    from .views import inference_page
    data=dict(protocol=SCHEMA,version=__version__,status="failed",started=datetime.now().astimezone().isoformat(),
              plan=QUICK if args.quick else PLAN,rows=[],services=[],calibration=[],skipped={},
              method="Single stream, T=0. First text includes reasoning. End-to-end through last text. "
                     "Only reported token counts. Valid if requested output met and long prompt within 5%. "
                     "Short prompt matches pilot. Calibration and warm-up excluded. Prior successes may be resumed.")
    if getattr(args,"custom",None):
        settings=args.custom
        data.update(protocol=custom.SCHEMA,plan=custom.plan(settings),custom=custom.metadata(settings),
                    method="Custom single stream. Reported counts only. No resumption or stored prompts. "
                           "Verbatim prompts allow normal early stop. Synthetic input tolerance: 5%.")
        log(custom.describe(settings))
    try:
        run(data,args,root)
    except KeyboardInterrupt:
        data["status"]="interrupted"
    except Exception as e:
        data["error"]=reason(e)
        log(tr("测试未完成","Test failed"),data["error"],data.get("services",[]))
    data["summary"]=summary(data["rows"],data["plan"])
    data["analysis"]=analyze(data)
    data["finished"]=datetime.now().astimezone().isoformat()
    data["execution"]="local" if out else ("ssh" if args.send else "profile")
    document=inference_page(data)
    raw=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)
    if out:
        (out/"report.html").write_text(document,encoding="utf-8")
        (out/"results.json").write_text(raw,encoding="utf-8")
    with tempfile.NamedTemporaryFile(dir=out or root,delete=False) as f:
        with zipfile.ZipFile(f,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("results.json",raw)
            z.writestr("report.html",document)
    path=(out or root)/"InferFit-results.zip"
    os.replace(f.name,path)
    log(tr("本轮状态","Status"),data["status"],tr("· 结果","· Result"),path)
    if args.send:
        with path.open("rb") as src:
            shutil.copyfileobj(src,sys.stdout.buffer)
            sys.stdout.buffer.flush()
    return {"complete":0, "partial":1, "interrupted":130}.get(data["status"],2)
