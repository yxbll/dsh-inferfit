"""Explicit loopback-only tests for Linux and Windows."""
import argparse
import json
import platform
from pathlib import Path
import sys
from datetime import datetime
from zipfile import ZipFile, ZIP_DEFLATED

from . import auto, core, profile, telemetry, custom, __version__
from .i18n import text, language_help
from .platforms import exclusive


def options(p):
    p.add_argument("mode", nargs="?", default="auto", choices=("auto","scan","memory"),
                   help=text("推理、只读设备清单或内存复制","Inference, read-only inventory or memory copy"))
    action=p.add_mutually_exclusive_group()
    action.add_argument("--run",action="store_true",help=text("在此电脑实际运行","Execute on this computer"))
    action.add_argument("--dry-run",action="store_true",help=text("只预览，不探测设备","Preview without probing devices"))
    p.add_argument("--port",type=int,help=text("本机推理服务端口","Loopback API port"))
    p.add_argument("--model",help=text("服务返回的模型 ID","Model ID returned by the server"))
    p.add_argument("--profile",type=Path,help=text("可选的本机校验配置","Optional local identity constraints"))
    p.add_argument("--series",help=text("复用指定名称的进度，默认新建","Resume this series; default starts a fresh run"))
    p.add_argument("--out",type=Path,help=text("新结果目录","New output directory"))
    plan=p.add_mutually_exclusive_group()
    plan.add_argument("--custom",type=Path,help=text("自定义 JSON 测试计划","Custom benchmark JSON file"))
    plan.add_argument("--quick",action="store_true",help=text("2K 和 4K（默认）","2K and 4K (default)"))
    plan.add_argument("--full",action="store_true",help=text("完整测试至 32K","Full sweep through 32K"))
    language_help(p)


def execute(args):
    try:
        target=profile.load(args.profile) if args.profile else profile.TARGET
        if target["hostname"] and target["hostname"]!=platform.node():
            raise ValueError(text("配置不属于本机，未启动。","This profile targets another host."))
        if sys.platform not in ("win32","linux"):
            raise ValueError(text("仅支持 Windows 和 Linux","Windows and Linux only"))
        recipe=custom.read(args.custom) if args.custom else None
        if recipe is not None:
            if args.mode!="auto" or args.series:
                raise ValueError("--custom requires auto without --series")
            if args.port is None:
                args.port=recipe.get("port")
            if not args.model:
                args.model=recipe.get("model")
            print(custom.describe(recipe))
        port=target["port"] if args.port is None else args.port
        profile.require(1<=port<=65535,"port")
        if args.mode!="auto" and (args.full or args.quick or args.port is not None or args.model or args.series):
            raise ValueError(text("这些参数仅供推理使用","Inference flags require auto mode"))
        label={"auto":text("推理","Inference"),"memory":text("内存复制","Memory copy"),
               "scan":text("设备清单","Inventory")}[args.mode]
        print(text("本机","Local"),platform.system(),platform.node(),label,
              f"127.0.0.1:{port}" if args.mode=="auto" else "",flush=True)
        if not args.run:
            print(text("仅预览。加 --run 才会执行。","Preview only. Add --run to execute."))
            return 0
        now=datetime.now().astimezone()
        stamp=now.strftime("%Y%m%d-%H%M%S-%f")
        out=args.out or Path.cwd()/f"InferFit-{args.mode}-{stamp}"
        identity=dict(target,hostname=platform.node())
        if args.mode=="auto":
            opts=argparse.Namespace(port=port,model=args.model or target["model"] or None,
                                    quick=not args.full and not recipe,custom=recipe,series=args.series or stamp,no_copy=True,
                                    local_target=identity,send=False,local_out=out)
            return auto.live(opts,Path.home()/target["work_dir"]/"local")
        from .views import local_page
        root=Path.home()/target["work_dir"]/"local"
        root.mkdir(parents=True,exist_ok=True)
        with exclusive(root/"session.lock"):
            if out.exists():
                raise FileExistsError(out)
            hw=core.hardware()
            if not profile.matches(identity,hw["cpu"],[g["name"] for g in hw["gpus"] if "index" in g]):
                raise ValueError(text("设备与配置不符","Hardware mismatch"))
            data=dict(version=__version__,platform=platform.system(),started=now.isoformat(),
                      hardware=hw,mode=args.mode)
            if args.mode=="memory":
                data["copy"]=telemetry.copy_benchmark()
            out.mkdir(parents=True,exist_ok=False)
            report=local_page(data)
            raw=json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)
            (out/"report.html").write_text(report,encoding="utf-8")
            (out/"local.json").write_text(raw,encoding="utf-8")
            with ZipFile(out/"InferFit-local.zip","w",ZIP_DEFLATED) as z:
                z.writestr("report.html",report)
                z.writestr("local.json",raw)
            print(text("报告","Report"),(out/"report.html").resolve())
            return int(args.mode=="memory" and data["copy"]["status"]!="ok")
    except (ValueError,OSError) as exc:
        print(text("本机测试未完成","Local run failed"),exc,file=sys.stderr)
        return 2


def main(argv):
    p=argparse.ArgumentParser(description=text("显式选择本机测试","Select a local test"))
    options(p)
    return execute(p.parse_args(argv))
