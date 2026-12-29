"""Paired llama-bench CPU runs. Model and executable stay on each Linux host."""
import argparse
from .i18n import text,language_help
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from . import __version__, memory, profile, runner

PROTOCOL="inferfit-cpu-v1"
REPEATS=3


def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(4<<20),b""):
            h.update(chunk)
    return h.hexdigest()


def checked(raw,threads):
    parsed=runner.parse(raw,dict(threads=threads,layers=0,depth=0,repeats=REPEATS))
    for row in parsed["records"]:
        if row.get("backends")!="CPU" or row.get("gpu_info") or not row.get("samples_ts"):
            raise ValueError("Requires a CPU-only llama-bench with per-trial timings")
        if (row.get("n_batch"),row.get("n_ubatch"))!=(512,512):
            raise ValueError("Unexpected batch settings")
    return {"records": parsed["records"], "metrics": {k: parsed[k] for k in ("pp", "tg")}}


def info():
    text=Path("/proc/meminfo").read_text()
    result={line.split(":")[0]:int(line.split()[1])//1024 for line in text.splitlines()
            if line.startswith(("MemAvailable:", "SwapFree:"))}
    return dict(result,load1=os.getloadavg()[0])


def run(send):
    import fcntl
    t=profile.TARGET
    profile.for_run(t,"cpu")
    cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
             if s.startswith("model name"))
    if platform.node()!=t["hostname"] or not t["cpu"] or t["cpu"] not in cpu:
        raise ValueError("CPU or hostname mismatch")
    profile.verify_cpus(t)
    order=memory.processor_order()
    counts=list(dict.fromkeys([min(6,len(order)),min(12,len(order)),t["physical_cores"]]))
    home=profile.ROOT/"cpu082"
    models=list(home.glob("*.gguf"))
    if len(models)!=1:
        raise ValueError("Place one GGUF in "+str(home))
    model=models[0]
    binary=home/"llama-bench"
    if not shutil.which("taskset") or not os.access(binary,os.X_OK):
        raise ValueError("Missing taskset or executable llama-bench")
    with (home/"run.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if info()["MemAvailable"]<model.stat().st_size//1048576+2048:
            raise ValueError("Insufficient available memory")
        out=home/datetime.now(timezone.utc).strftime("cpu-%Y%m%dT%H%M%S%fZ")
        out.mkdir(mode=0o700)
        print("CPU benchmark",out,file=sys.stderr,flush=True)
        doc=dict(protocol=PROTOCOL,version=__version__,host=t["hostname"],cpu=cpu,
                 physical=t["physical_cores"],logical=len(order),model=model.name,
                 started=datetime.now(timezone.utc).isoformat(),model_sha256=digest(model),
                 engine_sha256=digest(binary),results=[])
        for nt in counts:
            affinity=order[:nt]
            args=["taskset","-c",",".join(map(str,affinity)),str(binary),"-m",model.name,
                  "-ngl","0","-t",str(nt),"-b","512","-ub","512","-p","512","-n","128",
                  "-r",str(REPEATS),"-o","json"]
            before=info()
            print("Starting",nt,"threads",affinity,file=sys.stderr,flush=True)
            env=dict(os.environ,CUDA_VISIBLE_DEVICES="",OMP_NUM_THREADS=str(nt))
            libraries=profile.ROOT/"toolchain/usr/lib/x86_64-linux-gnu"
            if (libraries/"libgomp.so.1").is_file():
                env["LD_LIBRARY_PATH"]=str(libraries)
            proc=subprocess.run(args,cwd=home,capture_output=True,text=True,timeout=900,env=env)
            if proc.returncode:
                raise ValueError(proc.stderr[-800:] or "llama-bench failed")
            (out/f"t{nt}.json").write_text(proc.stdout,encoding="utf-8")
            result=checked(proc.stdout,nt)
            result.update(threads=nt,affinity=affinity,before=before,after=info())
            doc["results"].append(result)
            print(nt,"threads",result["metrics"],file=sys.stderr,flush=True)
            (out/"cpu.json").write_text(json.dumps(doc,indent=2,allow_nan=False),encoding="utf-8")
        doc["finished"]=datetime.now(timezone.utc).isoformat()
        (out/"cpu.json").write_text(json.dumps(doc,indent=2,allow_nan=False),encoding="utf-8")
        archive=out/"InferFit-cpu.zip"
        with ZipFile(archive,"w",ZIP_DEFLATED) as z:
            for file in out.glob("*.json"):
                z.write(file,file.name)
        if send:
            sys.stdout.buffer.write(archive.read_bytes())
        return 0


def options(p):
    language_help(p)
    p.add_argument("--compare",nargs=2,type=Path,metavar=("A","B"),help=text("两份 CPU ZIP 或 JSON","Two CPU ZIPs or JSON files"))
    p.add_argument("--out",type=Path,help=text("新报告目录","A new local report directory"))
    p.add_argument("--send",action="store_true",help=text("返回压缩包","Return ZIP to the Windows launcher"))


def execute(args):
    if args.compare:
        if args.send or not args.out:
            raise ValueError("Use --compare A B --out NEW_DIRECTORY")
        from .cpu_report import compare
        return compare(args.compare,args.out)
    if args.out:
        raise ValueError("--out requires --compare")
    if sys.platform!="linux" or (args.send and sys.stdout.isatty()):
        raise ValueError("Run on a profiled Linux host. --send requires redirected stdout.")
    return run(args.send)


def main(argv=None):
    p=argparse.ArgumentParser(description="CPU-only PP512 and TG128")
    options(p)
    try:
        return execute(p.parse_args(argv))
    except (ValueError, OSError, subprocess.SubprocessError, KeyError, TypeError) as exc:
        p.error(str(exc))
