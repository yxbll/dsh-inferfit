"""Temporary, reversible Strata overrides for the configured user unit only."""
import os
import signal
from .profile import ROOT, TARGET
from .trial import (UNIT,PORT,CONFIG,BASE,MODEL,ORDER,ctl,measure,actual,loaded,ensure_idle,
                    check_host,auto,valid,SEEDS)
import json
import time
from pathlib import Path

LOG=CONFIG.with_suffix(".log")
COMMAND=f"{BASE}/.venv/bin/python {BASE}/serve/server.py --engine strata --config {CONFIG} --port {PORT}"


def folder():
    return Path("/run/user")/str(os.getuid())/"systemd/user"/(UNIT+".d")


def override():
    name="90-inferfit-v08.conf" if Path.cwd().name.startswith("v08.") else "90-inferfit-v07.conf"
    return folder()/name


def config_for(original,n):
    if not isinstance(n,int) or n<=0 or original["args"]!=original["args_written"] or "--cpu-threads" in original["args"] or original.get("user_args"):
        raise RuntimeError("Unexpected Strata configuration")
    args=original["args"]+["--cpu-threads",str(n)]
    return dict(original,args=args,args_written=args)


def wait_ready(n,offset):
    deadline=time.monotonic()+300
    while time.monotonic()<deadline:
        if loaded():
            with LOG.open("rb") as f:
                if f.seek(0,2)>offset:
                    f.seek(offset)
                else:
                    f.seek(0)
                log=f.read().decode(errors="replace")
            seen=actual(log)
            if seen is not None:
                print("ready",seen,"requested",n,flush=True)
                if seen!=n:
                    raise RuntimeError("Thread count mismatch")
                return log
        time.sleep(3)
    raise RuntimeError("Timed out waiting for verified Strata engine")


def install(n,original):
    return activate(n,config_for(original,n),str(n),{})


def activate(n,config,tag,env):
    ensure_idle()
    if not loaded():
        raise RuntimeError("Strata unavailable")
    cfg=Path.cwd()/f"temp-{tag}.json"
    if cfg.exists():
        raise RuntimeError("Use a fresh working directory")
    auto.atomic(cfg,config)
    lane="smt" if n>TARGET["physical_cores"] else "cores"
    command=COMMAND.replace(str(CONFIG),str(cfg))
    drop=override()
    drop.parent.mkdir(parents=True,exist_ok=True)
    content=f"# InferFit {Path.cwd()}\n[Service]\nEnvironment=STRATA_DS4_CPU_LANE={lane}\nExecStart=\nExecStart={command}\n"
    content+="".join(f"Environment={key}={value}\n" for key,value in env.items())
    staging=drop.with_suffix(".staging")
    staging.write_text(content)
    if drop.exists() and not drop.read_text().startswith(f"# InferFit {Path.cwd()}\n"):
        raise RuntimeError("Conflicting override")
    os.replace(staging,drop)
    ctl("daemon-reload")
    if str(cfg) not in ctl("show",UNIT,"-p","ExecStart","--value"):
        raise RuntimeError("Override not effective")
    ensure_idle()
    offset=LOG.stat().st_size
    print(time.ctime(),"reloading",n,flush=True)
    ctl("restart",UNIT)
    return wait_ready(n,offset)


def restore():
    drop=override()
    marker=Path("restore.pending")
    if not marker.exists():
        return
    if drop.exists():
        if not drop.read_text().startswith(f"# InferFit {Path.cwd()}\n"):
            raise RuntimeError("Foreign override")
        drop.unlink()
    ctl("daemon-reload")
    if COMMAND not in ctl("show",UNIT,"-p","ExecStart","--value"):
        raise RuntimeError("Original command changed")
    print(time.ctime(),"restoring original",flush=True)
    offset=LOG.stat().st_size
    ctl("restart",UNIT)
    wait_ready(ORDER[0],offset)
    marker.unlink()
    for n in ORDER:
        (Path.cwd()/f"temp-{n}.json").unlink(missing_ok=True)
    print("restored",flush=True)


def verified(d,n):
    return (d.get("model")==MODEL and d.get("actual")==n and d.get("threads")==n
            and [r.get("seed") for r in d["rows"]]==list(SEEDS)
            and all(valid(r) for r in d["rows"]))


def scan():
    import fcntl
    os.umask(0o077)
    check_host()
    lock=(ROOT/"v07.lock").open("a")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if (not loaded() or ctl("show",UNIT,"-p","DropInPaths","--value") or
        COMMAND not in ctl("show",UNIT,"-p","ExecStart","--value") or
        Path.cwd().parent!=ROOT or not Path.cwd().name.startswith("v07.") or
        not Path.cwd().name[4:].isalnum()):
        raise RuntimeError("Unexpected service or directory")
    original=json.loads(CONFIG.read_text())
    config_for(original,ORDER[1])
    log=LOG.read_text(errors="replace")[-250000:]
    measure(ORDER[0],log,"base.json")
    if not verified(json.loads(Path("base.json").read_text()),ORDER[0]):
        raise RuntimeError("Invalid baseline")
    ensure_idle()
    signal.signal(signal.SIGTERM,lambda *_:raise_stop())
    Path("restore.pending").touch(exist_ok=False)
    try:
        for n in ORDER[1:]:
            log=install(n,original)
            d=measure(n,log,f"run-{n}.json")
            if not verified(d,n):
                raise RuntimeError(f"Incomplete timing for {n}")
    finally:
        signal.signal(signal.SIGTERM,signal.SIG_IGN)
        restore()
    if original!=json.loads(CONFIG.read_text()):
        raise RuntimeError("Original config differs")
    measure(ORDER[0],LOG.read_text(errors="replace")[-250000:],"recheck.json")


def raise_stop():
    raise SystemExit(1)
