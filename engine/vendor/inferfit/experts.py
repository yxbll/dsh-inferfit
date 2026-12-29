"""expert placement sweep. Only scheduling, scratch, and residency flags can change."""
from pathlib import Path
import json
import os
import signal
import struct
import time
from .profile import ROOT, TARGET, for_run
from . import trial, tune_host as host, auto
from .expert_trial import LOG, bench, info, admissible, LONG, FRESH

# n, prompt chunk, GPU reserve MiB, explicit engine overrides.
PLANS={
    "hot":(18,4096,600,{}),
    "resident":(22,2304,512,{"DS4_RECENT":0,"DS4_SETTLE_MS":200}),
    "swift":(20,2304,512,{"DS4_RECENT":0,"DS4_SETTLE_MS":0,"DS4_RING_MB":384}),
    "balanced":(24,2304,512,{"DS4_RECENT":2,"DS4_SETTLE_MS":80}),
}

PROFILE="hot-experts.bin"
TRAIN="capture.bin"
TAGS=("capture",*PLANS)
PROTOCOL="inferfit-experts-v08"


def configure(original,tag,root):
    # Never modify the source document, --experts, DSpark, context or weights.
    a=original["args"]
    if a!=original["args_written"] or original.get("user_args") or not isinstance(a,list):
        raise ValueError("Unexpected user overrides")
    expected={"--model","--max-context","--eos","--engram","--dspark-gguf","--dspark","--mmproj","--vision-mode"}
    if len(a)!=16 or set(a[::2])!=expected or dict(zip(a[::2],a[1::2]))["--max-context"]!="262144":
        raise ValueError("Original arguments changed")
    if tag=="capture":
        extra=["--expert-profile",str(root/TRAIN)]
        n,env=18,{}
    else:
        n,chunk,reserve,env=PLANS[tag]
        extra=["--expert-profile",str(root/PROFILE),"--profile-readonly"]
        if tag!="hot":
            extra+=["--cpu-threads",str(n),"--prefill-chunk",str(chunk),"--reserve-mib",str(reserve)]
    return n,dict(original,args=a+extra,args_written=a+extra),env


def inspect_profile(raw):
    if len(raw)%1536 or not 40*1536<=len(raw)<=44*1536:
        raise ValueError(f"Bad expert profile size: {len(raw)}")
    counters=struct.unpack_from("<15360I",raw)
    total=sum(counters)
    if not total:
        raise ValueError("Expert profile is empty")
    hot=sum(sum(sorted(counters[i:i+384],reverse=True)[:20]) for i in range(0,15360,384))
    return dict(size=len(raw),total=total,active=sum(v>0 for v in counters),
                top20_per_layer_pct=round(100*hot/total,2))


def start(tag,source):
    n,cfg,env=configure(source,tag,Path.cwd())
    print("loading",tag,time.ctime(),flush=True)
    log=host.activate(n,cfg,tag,env)
    hw=info(log)
    expected=PLANS[tag][1] if tag!="capture" else 4096
    if (hw["experts"]!=5 or hw["chunk"]!=expected or hw["free"]<250 or
        "not read, the experts start unranked" in log):
        raise RuntimeError(f"Bad load {tag} {hw}")
    return log


def train(source):
    if Path(TRAIN).exists() or Path(PROFILE).exists():
        raise ValueError("Use an empty job directory")
    log=start("capture",source)
    print("calibrate",info(log),flush=True)
    # Disjoint calibration. Never train on any timed prompt.
    for i,lines in enumerate([0,64,120]):
        trial.ensure_idle()
        auto.chat(trial.PORT,trial.MODEL,auto.prompt(lines,8600+i,i+8),192)
    time.sleep(1)
    raw=Path(TRAIN).read_bytes()
    stat=inspect_profile(raw)
    Path(PROFILE).write_bytes(raw)
    auto.atomic(Path("profile.json"),stat)
    print("profile",stat,flush=True)


def recover():
    host.restore()
    if not Path("restore.pending").exists():
        for key in TAGS:
            Path(f"temp-{key}.json").unlink(missing_ok=True)


def sweep(resume_baseline=False,resume_hot=False):
    import fcntl
    for_run(TARGET,"experts")
    trial.check_host()
    os.umask(0o077)
    lock=(ROOT/"v07.lock").open("a")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if (not trial.loaded() or trial.ctl("show",trial.UNIT,"-p","DropInPaths","--value") or
        host.COMMAND not in trial.ctl("show",trial.UNIT,"-p","ExecStart","--value") or
        Path.cwd().parent!=ROOT or not Path.cwd().name.startswith("v08.") or
        not Path.cwd().name[4:].isalnum()):
        raise RuntimeError("Wrong service or directory")
    source=trial.CONFIG.read_bytes()
    original=json.loads(source)
    configure(original,"capture",Path.cwd())
    if not resume_baseline:
        bench("online",LOG.read_text(errors="replace")[-250000:],512,quiz=True)
    base=json.loads(Path("online-512.json").read_text())
    if (base["engine"]["threads"]!=18 or [r["seed"] for r in base["rows"]]!=list(LONG)
        or not all(admissible(r,512) for r in base["rows"]) or "checks" not in base):
        raise ValueError("Invalid baseline")
    trial.ensure_idle()
    signal.signal(signal.SIGTERM,lambda *_:host.raise_stop())
    Path("restore.pending").touch(exist_ok=False)
    try:
        if resume_hot:
            recorded=json.loads(Path("hot-512.json").read_text())
            if (inspect_profile(Path(PROFILE).read_bytes())!=json.loads(Path("profile.json").read_text())
                or len(recorded["rows"])!=3 or not all(admissible(r,512) for r in recorded["rows"])):
                raise ValueError("Inconsistent checkpoint")
        else:
            train(original)
        for tag in PLANS:
            if tag=="hot" and resume_hot:
                continue
            if trial.CONFIG.read_bytes()!=source:
                raise ValueError("Original changed")
            log=start(tag,original)
            bench(tag,log,512,quiz=True)
    finally:
        signal.signal(signal.SIGTERM,signal.SIG_IGN)
        recover()
    if trial.CONFIG.read_bytes()!=source or trial.ctl("show",trial.UNIT,"-p","DropInPaths","--value"):
        raise RuntimeError("Original not restored")
    bench("restored",LOG.read_text(errors="replace")[-250000:],512,quiz=True)
    bench("fresh",LOG.read_text(errors="replace")[-250000:],512,warm=False,quiz=True,seeds=FRESH)
    print("v08 complete",flush=True)
