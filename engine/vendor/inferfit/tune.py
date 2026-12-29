"""Run a recoverable sweep in the InferFit systemd user manager, or rebuild offline."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile
from .i18n import LANG, text, language_help
from .trial import ORDER, check_host
from .profile import TARGET, ROOT, for_run
from .tune_report import PROTOCOL, render, summarize


def records(root):
    def get(name):
        return json.loads((root/name).read_text(encoding="utf-8"))
    return {"protocol":PROTOCOL,"order":list(ORDER),"records":{
        str(ORDER[0]):get("base.json"),**{str(n):get(f"run-{n}.json") for n in ORDER[1:]},
        "recheck":get("recheck.json")}}


def export(data,out):
    data["summary"]=summarize(data)
    from .views import tuning_page
    report=tuning_page(data,render(data))
    raw=json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    (out/"report.html").write_text(report,encoding="utf-8")
    (out/"tuning.json").write_text(raw,encoding="utf-8")
    path=out/"InferFit-tuning.zip"
    with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("report.html",report)
        z.writestr("tuning.json",raw)
    return path


def worker():
    from .tune_host import scan
    scan()
    export(records(Path.cwd()),Path("result"))


def launch(expert=False):
    mode="experts" if expert else "tune"
    if sys.platform!="linux":
        raise ValueError(text("仅支持 Linux","Linux only"))
    for_run(TARGET,mode)
    check_host()
    src=Path(sys.argv[0]).resolve()
    if not zipfile.is_zipfile(src):
        raise ValueError(f"实测请用 python3 InferFit-Auto.pyz {mode} --run")
    root=ROOT
    root.mkdir(mode=0o700,exist_ok=True)
    # Use a private copy, independent of the SSH session and subsequent builds.
    import uuid
    task=("v08." if expert else "v07.")+uuid.uuid4().hex[:12]
    folder=root/task
    folder.mkdir(mode=0o700)
    shutil.copyfile(src,folder/"scan.pyz")
    settings=folder/"target.json"
    settings.write_text(json.dumps({"target":TARGET}),encoding="utf-8")

    log=folder/"trial.log"
    log.touch(mode=0o600)
    print("InferFit",folder,file=sys.stderr,flush=True)
    args=["systemd-run","--user","--wait","--collect","--unit=ifit-"+task.replace(".","-"),
          f"--working-directory={folder}",f"--setenv=INFERFIT_PROFILE={settings}",f"--setenv=INFERFIT_LANG={LANG.get()}","--property=TimeoutStopSec=540",
          "--property=RuntimeMaxSec=3600",f"--property=StandardOutput=append:{log}",
          f"--property=StandardError=append:{log}",
          f"--property=ExecStopPost=/usr/bin/python3 -u scan.pyz {mode} --recover",
          "/usr/bin/python3","-u","scan.pyz",mode,"--worker"]
    with subprocess.Popen(args,stdout=sys.stderr) as proc,log.open(encoding="utf-8",errors="replace") as stream:
        while True:
            text=stream.read()
            if text:
                print(text,end="",file=sys.stderr,flush=True)
            if proc.poll() is not None:
                break
            time.sleep(2)
        print(stream.read(),end="",file=sys.stderr)
    if proc.returncode:
        raise RuntimeError(f"扫描中止，核对服务和日志 {log}")
    return folder/"result"/("InferFit-experts.zip" if expert else "InferFit-tuning.zip")


def options(p,expert=False):
    language_help(p)
    p.set_defaults(expert=expert)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--run",action="store_true",help=text("InferFit 实测，临时重启 Strata 并恢复原配置","Run a sweep with temporary Strata restarts and restoration"))
    g.add_argument("--analyze",type=Path,help=text("离线读取结果 JSON 或 ZIP","Read a saved JSON or ZIP"))
    g.add_argument("--collect",type=Path,help=text("从已完成的扫描目录生成结果","Collect from a finished scan directory"))
    g.add_argument("--worker",action="store_true",help=argparse.SUPPRESS)
    g.add_argument("--recover",action="store_true",help=argparse.SUPPRESS)
    p.add_argument("--out",type=Path,help=text("离线导出新目录","New export directory"))
    p.add_argument("--send",action="store_true",help=text("启动器接收 ZIP","Return ZIP to the launcher"))


def execute(args):
    experiment=getattr(args,"expert",False)
    if experiment:
        from . import expert_report as impl
    else:
        impl=sys.modules[__name__]
    try:
        if args.worker or args.recover:
            for_run(TARGET,"experts" if experiment else "tune")
            if args.worker:
                check_host()
            if Path.cwd().parent!=ROOT or not Path.cwd().name.startswith("v08." if experiment else "v07."):
                raise ValueError(text("非扫描目录","Unexpected scan directory"))
            if args.worker:
                impl.worker()
            elif experiment:
                from .experts import recover
                recover()
            else:
                from .tune_host import restore
                restore()
            return 0
        if args.send and sys.stdout.isatty():
            raise ValueError(text("--send 仅用于启动器","--send is for the launcher only"))
        if args.run:
            if args.out:
                raise ValueError(text("--out 只用于离线操作","--out is for offline use only"))
            path=launch(experiment)
        else:
            if args.collect:
                data=impl.records(args.collect)
            elif zipfile.is_zipfile(args.analyze):
                with zipfile.ZipFile(args.analyze) as z:
                    data=json.loads(z.read("experts.json" if experiment else "tuning.json"))
            else:
                data=json.loads(args.analyze.read_text(encoding="utf-8"))
            path=impl.export(data,args.out or Path("InferFit-experts" if experiment else "InferFit-tuned"))
        print(text("报告","Report"),path,file=sys.stderr)
        if args.send:
            sys.stdout.buffer.write(path.read_bytes())
        return 0
    except (RuntimeError,ValueError,OSError,KeyError,TypeError,AttributeError,subprocess.SubprocessError,zipfile.BadZipFile) as exc:
        print("InferFit",exc,file=sys.stderr)
        return 2


def main(argv=None,expert=False):
    p=argparse.ArgumentParser(description=text("Strata · 专家调度与显存优化","Strata expert placement and VRAM") if expert else text("Strata DeepSeek · CPU 线程扫描","Strata CPU thread sweep"))
    options(p,expert)
    return execute(p.parse_args(argv))
