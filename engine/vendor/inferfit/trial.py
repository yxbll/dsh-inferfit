"""Strata CPU lane trial. Paired, reproducible prompts; no generated text retained."""
from datetime import datetime
from pathlib import Path
import json
import re
import subprocess
import urllib.request
from . import auto
from .profile import TARGET, matches, verify_cpus, for_run

MODEL=TARGET["model"]
UNIT=TARGET["unit"]
BASE=Path(TARGET["terminal"])
CONFIG=BASE/(TARGET["config_name"] or "unconfigured.json")
PORT=TARGET["port"]
ORDER=tuple(TARGET["thread_order"])
SEEDS=(701,702,703)


def ctl(*args):
    return subprocess.check_output(["systemctl","--user",*args],text=True,timeout=180).strip()


def loaded():
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
            f"http://127.0.0.1:{PORT}/health",timeout=4) as stream:
            health=json.load(stream)
        return health.get("loaded") is True and health.get("model")==MODEL and health.get("status")=="ok"
    except (ValueError,OSError):
        return False


def check_host():
    for_run(TARGET,"tune")
    if not matches(TARGET,Path("/proc/cpuinfo").read_text(),[r[0] for r in auto.probes.smi("name") if r]):
        raise RuntimeError("Target identity mismatch")
    verify_cpus(TARGET)


def ensure_idle():
    if subprocess.check_output(["ss","-Htn","state","established",f"( sport = :{PORT} )"]).strip():
        raise RuntimeError("Service has active clients, stop tests")


def actual(log):
    found=re.findall(r"routed experts on the CPU lane[^\n]*; (\d+) threads",log)
    return int(found[-1]) if found else None


def valid(r):
    return (r.get("completion_tokens")==128 and 1946 <= (r.get("prompt_tokens") or 0) <= 2150
            and r.get("cached_tokens")==0 and auto.valid(r.get("server_decode_tps"))
            and auto.valid(r.get("end_to_end_tps")) and auto.valid(r.get("first_text_ms")))


def measure(n,log,out):
    check_host()
    if not loaded() or auto.models(PORT)!=[MODEL] or actual(log)!=n:
        raise RuntimeError(f"Unexpected model or thread count for {n}")
    ensure_idle()
    print("warmup",n,flush=True)
    auto.chat(PORT,MODEL,auto.prompt(0,0,0),32)
    d=dict(threads=n,actual=actual(log),model=MODEL,started=datetime.now().astimezone().isoformat(),rows=[])
    for i,seed in enumerate(SEEDS):
        ensure_idle()
        r=auto.chat(PORT,MODEL,auto.prompt(124,seed,i+1),128)
        r.update(seed=seed,valid=valid(r))
        print(n,seed,r["prompt_tokens"],r["completion_tokens"],r["cached_tokens"],r["server_decode_tps"],r["end_to_end_tps"],r["valid"],flush=True)
        d["rows"].append(r)
        auto.atomic(Path(out),d)
    return d
