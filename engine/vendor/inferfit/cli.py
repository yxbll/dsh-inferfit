"""Standalone PYZ entry point."""
import sys
from . import __version__
from .i18n import invoke, text


def dispatch(argv):
    cmd=argv[0] if argv else "--help"
    if cmd in ("--help","-h"):
        print(f"InferFit {__version__}   ·   --lang zh-CN | en")
        print(text("本机与远程推理测试  ·  local 默认仅预览", "Local and SSH benchmarks  ·  local defaults to preview"))
        for name,description in [
            ("studio",text("Qt 桌面应用（Windows EXE 内置）","Qt studio (included in Windows EXE)")),
            ("monitor",text("只读硬件监控","Read-only telemetry")),
            ("models",text("扫描本地模型","Discover local models")),
            ("desktop",text("双语桌面控制台","Bilingual desktop console")),
            ("local",text("本机 scan / memory / auto，执行需 --run","Local scan / memory / auto, add --run to execute")),
            ("remote",text("使用 SSH 档案，支持 --dry-run","SSH profile, supports --dry-run")),
            ("auto",text("使用 Linux 目标档案测试，或离线分析","Linux profile benchmark or offline analysis")),
            ("cpu",text("Linux 纯 CPU 推理及双机对比","Linux CPU-only benchmark and comparison")),
            ("memory",text("Linux 多线程内存测试","Linux multi-thread memory test")),
            ("tune",text("Strata 线程扫描（重载服务）","Strata thread sweep (restarts service)")),
            ("experts",text("专家调度实验（重载服务）","Expert placement (restarts service)"))]:
            print(f"  {name:<12} {description}")
        print("python InferFit-Auto.pyz local auto --dry-run")
        print("python InferFit-Auto.pyz auto --help")
        return 0
    if cmd=="--version":
        print(__version__)
        return 0
    if cmd=="monitor":
        from .observer import main
        return main(argv[1:])
    if cmd=="watch":
        from .observer import agent
        return agent(argv[1:])
    if cmd=="studio":
        try:
            from .studio.app import main
        except ImportError:
            print(text("请运行 Windows 版 InferFit.exe，或安装 PySide6-Essentials。",
                       "Run the Windows EXE or install PySide6-Essentials."),file=sys.stderr)
            return 2
        return main(argv[1:])
    if cmd=="models":
        from .catalog import main
        return main(argv[1:])
    if cmd=="desktop":
        from .desktop import main
        return main(argv[1:])
    if cmd=="local":
        from .local import main
        return main(argv[1:])
    if cmd=="remote":
        from .remote import main
        return main(argv[1:])
    if cmd in ("tune","experts"):
        from .tune import main
        return main(argv[1:],expert=cmd=="experts")
    if cmd=="cpu":
        from .cpu_bench import main
        return main(argv[1:])
    if cmd=="memory":
        from .memory import main
        return main(argv[1:])
    from .auto import main
    return main(argv=argv[1:] if cmd=="auto" else argv)


def main(argv=None):
    try:
        return invoke(sys.argv[1:] if argv is None else argv,dispatch)
    except (ValueError,OSError) as exc:
        print("InferFit",exc,file=sys.stderr)
        return 2
