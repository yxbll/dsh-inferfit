"""Standalone InferFit memory test. No service calls or changes to OS tuning."""
import argparse


import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from importlib.resources import files
from pathlib import Path
from statistics import median
from zipfile import ZipFile, ZIP_DEFLATED

from .i18n import text, language_help
from .profile import TARGET, ROOT, matches
from . import __version__, probes

THREADS = (1,2,4,6,8,12,16,18,24,36)
OPS = ("read","write","copy","triad")
SCHEMA = "inferfit-memory-v1"


def firmware(raw):
    records = {}
    for index,key,value in re.findall(
        r"(?m)^MEMORY_DEVICE_(\d+)_(LOCATOR|TYPE|SIZE|SPEED_MTS|CONFIGURED_SPEED_MTS|RANK)=(.*)$",raw):
        if key not in ("LOCATOR","TYPE"):
            if not value.isdecimal():
                continue
            value = int(value)
        records.setdefault(int(index),{})[key.lower()] = value
    return [r for i,r in sorted(records.items()) if r.get("size",0)>0]


def edac(base=Path("/sys/devices/system/edac/mc")):
    slots = []
    for p in sorted(base.glob("mc[0-9]*/dimm[0-9]*")):
        loc = probes.read(p/"dimm_location")
        ch = re.search(r"channel\s+(\d+)",loc)
        size = probes.read(p/"size")
        if not size.isdigit() or int(size)==0:
            continue
        slots.append(dict(controller=p.parent.name,channel=int(ch[1]) if ch else None,
                          location=loc,mib=int(size),kind=probes.read(p/"dimm_mem_type"),
                          ce=probes.read(p/"dimm_ce_count"),ue=probes.read(p/"dimm_ue_count")))
    return slots


def processor_order():
    groups = {}
    for cpu in sorted(os.sched_getaffinity(0)):
        base=Path(f"/sys/devices/system/cpu/cpu{cpu}/topology")
        key=tuple(int((base/k).read_text()) for k in ("physical_package_id","core_id"))
        groups.setdefault(key,[]).append(cpu)
    if ((TARGET["physical_cores"] and len(groups)!=TARGET["physical_cores"]) or
        (TARGET["logical_cpus"] and sum(map(len,groups.values()))!=TARGET["logical_cpus"])):
        raise ValueError("CPU topology does not match target")
    return [pair[k] for k in range(max(map(len,groups.values()))) for pair in groups.values() if k<len(pair)]


def snapshot():
    info=probes.read(Path("/proc/meminfo"))
    mem={k:int(v)//1024 for k,v in re.findall(r"(?m)^(MemAvailable|SwapFree|MemFree):\s+(\d+)",info)}
    busy=probes.smi("utilization.gpu",0)
    mem["gpu_pct"]=probes.number(busy[0][0]) if busy and busy[0] else None
    mem["load1"]=os.getloadavg()[0]
    return mem


def parse(raw,counts=THREADS):
    import math
    trials={n:{k:[] for k in OPS} for n in counts}
    latency=[]
    for line in raw.splitlines():
        key,nt,val=line.split()
        x=float(val)
        if not math.isfinite(x) or x<=0:
            raise ValueError(text("无效计时","Invalid timing"))
        if key=="latency":
            latency.append(x)
        else:
            trials[int(nt)][key].append(x)
    if len(latency)!=5 or any(len(v)!=7 for row in trials.values() for v in row.values()):
        raise ValueError(text("内存测试数据不完整","Incomplete memory measurements"))
    return dict(latency_ns=latency, trials={str(k):v for k,v in trials.items()})


def summarize(d):
    slots=d["edac"]
    channels=len({(x["controller"],x["channel"]) for x in slots if x["channel"] is not None})
    dimms=d["firmware"]
    speeds={r.get("configured_speed_mts") for r in dimms}
    speed=next(iter(speeds)) if len(speeds)==1 and len(dimms)==len(slots) else None
    if speed not in range(800,6401):
        speed=None
    table=[]
    counts=[n for n in THREADS if str(n) in d["runs"][0]["trials"]]
    if len(d["runs"])!=2 or not counts or any(set(run["trials"])!=set(map(str,counts)) for run in d["runs"]):
        raise ValueError("Inconsistent thread groups")
    for n in counts:
        row={"threads":n}
        for op in OPS:
            seq=[median(run["trials"][str(n)][op]) for run in d["runs"]]
            row[op]=round(median(seq),3)
            row[op+"_runs"]=seq
        table.append(row)
    peak=max(table,key=lambda row:row["read"])
    best=peak["read"]
    low=min(max(row["read_runs"][i] for row in table) for i in range(len(d["runs"])))
    near=next(r["threads"] for r in table if r["read"]>=.95*best)
    theoretical=round(speed*8*channels/1000,3) if speed and channels else None
    return dict(channels=channels,speed=speed,theoretical=theoretical,table=table,
                read=best,best_threads=peak["threads"],near_threads=near,
                achieved=round(100*best/theoretical,2) if theoretical else None,
                above_three=bool(speed and channels==4 and low>speed*8*3/1000),
                latency_ns=[round(median(r["latency_ns"]),2) for r in d["runs"]])


def run():
    cpu=probes.read(Path("/proc/cpuinfo"))
    if (sys.platform!="linux" or "avx2" not in cpu or " fma " not in cpu or
            not matches(TARGET,cpu,[r[0] for r in probes.smi("name") if r])):
        raise ValueError("CPU features or target mismatch")
    if not shutil.which("gcc"):
        raise ValueError(text("需要 GCC 和 OpenMP，未安装任何软件","GCC and OpenMP are required"))
    order=processor_order()
    d=dict(protocol=SCHEMA,version=__version__,started=datetime.now().astimezone().isoformat(),
           cpu=next((x.split(":",1)[1].strip() for x in cpu.splitlines() if x.startswith("model name")),"CPU"),
           host=TARGET["hostname"],reference_mts=TARGET["reference_mts"],affinity=order,edac=edac(),
           firmware=firmware(probes.query(["udevadm","info","-q","property","-p","/sys/devices/virtual/dmi/id"])),
           runs=[])
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(tmp)/"ifmem.c"
        source.write_bytes(files("inferfit").joinpath("memory_kernel.c").read_bytes())
        exe=Path(tmp)/"ifmem"
        for size in (192,256):
            env=dict(os.environ,OMP_WAIT_POLICY="PASSIVE",OMP_PROC_BIND="false")
            env.pop("IF_DESCENDING",None)
            if size==256:
                env["IF_DESCENDING"]="1"
            subprocess.run(["gcc","-O3","-fopenmp","-mavx2","-mfma",f"-DARRAY_MIB={size}",
                            str(source),"-o",str(exe)],check=True,timeout=30)
            before=snapshot()
            if before.get("MemAvailable",0)<4096 or (before.get("gpu_pct") or 0)>10:
                raise ValueError(text("主机可用内存不足 4 GiB 或 GPU 正忙，暂停内存测试","Less than 4 GiB available or GPU busy"))
            print(f"InferFit · {size} MiB × 3 · {min(36,len(order))}", text("线程上限","max threads"),file=sys.stderr,flush=True)
            test=subprocess.run([str(exe),*map(str,order)],env=env,check=True,text=True,
                                stdout=subprocess.PIPE,timeout=180)
            d["runs"].append(dict(array_mib=size,descending=size==256,before=before,after=snapshot(),
                                  **parse(test.stdout,[n for n in THREADS if n<=len(order)])))
    d["edac_after"]=edac()
    d["summary"]=summarize(d)
    d["finished"]=datetime.now().astimezone().isoformat()
    return d


def options(p):
    language_help(p)
    p.add_argument("--send",action="store_true",help=text("向 Windows 启动器返回 ZIP","Stream ZIP to the launcher"))
    p.add_argument("--out",type=Path,help=text("新建报告目录","New report directory"))
    p.add_argument("--analyze",type=Path,help=text("从已有 memory.json 离线生成报告","Rebuild from memory.json offline"))


def execute(args):
    from .memory_report import render
    try:
        if args.send and sys.stdout.isatty():
            raise ValueError(text("--send 仅供启动器使用","--send is for the launcher only"))
        if args.analyze:
            d=json.loads(args.analyze.read_text(encoding="utf-8"))
            if d["protocol"]!=SCHEMA:
                raise ValueError(text("不支持的内存报告","Unsupported memory report"))
            d["summary"]=summarize(d)
        else:
            if sys.platform!="linux":
                raise ValueError(text("请使用 Memory.cmd 在 Linux 上运行","Use local memory --run for a portable copy test or Memory.cmd for Linux"))
            import fcntl
            root=ROOT
            root.mkdir(exist_ok=True,mode=0o700)
            with (root/"memory-v06.lock").open("a") as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                d=run()
        out=args.out or (Path.cwd() if args.analyze else ROOT)/datetime.now().strftime("memory-%Y%m%d-%H%M%S-%f")
        from .views import memory_page
        html=memory_page(d,render(d))
        out.mkdir(parents=True,mode=0o700,exist_ok=False)
        (out/"memory.json").write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
        (out/"report.html").write_text(html,encoding="utf-8")
        path=out/"InferFit-memory.zip"
        with ZipFile(path,"w",ZIP_DEFLATED) as z:
            for name in ("memory.json","report.html"):
                z.write(out/name,name)
        print(text("报告","Report"),path,file=sys.stderr)
        if args.send:
            sys.stdout.buffer.write(path.read_bytes())
        return 0
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as exc:
        print(text("内存测试未完成","Memory test failed"),exc,file=sys.stderr)
        return 2


def main(argv=None):
    p=argparse.ArgumentParser(description=text("InferFit 内存子系统测试","InferFit memory benchmark"))
    options(p)
    return execute(p.parse_args(argv))
