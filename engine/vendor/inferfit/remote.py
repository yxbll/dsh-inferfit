"""OpenSSH transport. Forward target settings only, never the local SSH section."""
import argparse
import io
import json
import os
from pathlib import Path
import re
import subprocess
import shlex
import sys
import uuid
import zipfile
from .i18n import LANG, text, language_help
from .profile import validate,for_run,require,NAME
from . import password_ssh,custom

MODES={"cpu":("cpu","cpu.json"),"auto":("", "results.json"),"memory":("memory", "memory.json"),
       "tune":("tune --run","tuning.json"),"experts":("experts --run","experts.json")}


def program_bytes():
    """The one-file Windows build carries a Linux-compatible, source-only PYZ."""
    if getattr(sys,"frozen",False):
        program=Path(sys._MEIPASS)/"agent"/"InferFit-Auto.pyz"
    else:
        program=Path(sys.argv[0])
    require(zipfile.is_zipfile(program),"run the packaged .pyz or exe")
    return program.read_bytes()


def prepare(profile,mode,quick=False,interval=2,recipe=None):
    require(mode in MODES or mode=="watch","mode")
    require(type(interval) is int and interval in (1,2,5),"interval")
    doc=json.loads(Path(profile).read_text(encoding="utf-8-sig"))
    target=validate(doc)
    for_run(target,mode)
    require(not quick or mode=="auto","--quick requires auto")
    if recipe is not None:
        require(mode=="auto" and not quick,"--custom requires auto without --quick")
        recipe=custom.normalize(recipe)
    ssh=doc.get("ssh",{})
    require(isinstance(ssh,dict) and not set(ssh)-{"user","host","port","identities","auth","fingerprint"},"ssh")
    host,user=ssh.get("host",""),ssh.get("user","")
    require(all(isinstance(x,str) and re.fullmatch(NAME,x) for x in (host,user))
            and not host.endswith(".invalid"), "ssh.host and ssh.user")
    port=ssh.get("port",22)
    require(type(port) is int and 1<=port<=65535,"ssh.port")
    identities=ssh.get("identities",[])
    require(isinstance(identities,list) and all(isinstance(i,str) and i for i in identities),"identities")
    auth=ssh.get("auth","key")
    require(auth in ("key","password"),"ssh.auth")
    node=None
    if auth=="password":
        node=password_ssh.Endpoint.from_ssh(ssh)
        require(node.fingerprint and not identities,"ssh.fingerprint (use Studio to sign in)")
    else:
        require("fingerprint" not in ssh,"key authentication uses known_hosts")
    args=["ssh","-T","-p",str(port),"-o","StrictHostKeyChecking=yes","-o","BatchMode=yes",
          "-o","UpdateHostKeys=no","-o","PreferredAuthentications=publickey","-o","ConnectTimeout=15",
          "-o","ServerAliveInterval=20","-o","ServerAliveCountMax=6"]
    if identities:
        args+=["-o","IdentitiesOnly=yes"]
        for identity in identities:
            args+=["-i",str(Path(identity).expanduser())]
    # hostname has passed the restricted NAME grammar. stdin contains a one-line
    # JSON document, followed by the unmodified program archive.
    action=f"watch --interval {interval}" if mode=="watch" else MODES[mode][0]
    script=(
        'set -eu; umask 077; test "$(hostname)" = "'+target["hostname"]+'"; '
        'mkdir -p "$HOME/.local/share/inferfit"; '
        'cd "$(mktemp -d "$HOME/.local/share/inferfit/job.XXXXXXXX")"; '
        'IFS= read -r settings; printf "%s" "$settings" > target.json; '
        'cat > app.pyz; export INFERFIT_PROFILE="$PWD/target.json"; '
        'exec python3 -u app.pyz --lang '+LANG.get()+' '+action+(' --quick' if quick else '')+' --send')
    wire={"target":target}
    if recipe is not None:
        # One JSON frame over SSH stdin. Only the target profile goes to disk.
        wire["recipe"]=recipe
        action="auto --custom -"
    if mode=="watch" or recipe is not None:
        # A monitor is stateless. Use an automatically cleaned temporary directory
        # instead of leaving a new job, PYZ and target profile on every connection.
        helper=(
            "import os,sys,tempfile,runpy,pathlib,json,io\n"
            "with tempfile.TemporaryDirectory(prefix='inferfit-watch-') as tmp:\n"
            "    root=pathlib.Path(tmp)\n"
            "    request=json.loads(sys.stdin.buffer.readline())\n"
            "    (root/'settings.json').write_text(json.dumps({'target':request['target']}))\n"
            "    (root/'agent.pyz').write_bytes(sys.stdin.buffer.read())\n"
            "    os.environ['INFERFIT_PROFILE']=str(root/'settings.json')\n"
            "    sys.stdin=io.StringIO(json.dumps(request.get('recipe')))\n"
            "    runpy.run_path(str(root/'agent.pyz'),run_name='__main__')\n")
        script=('set -eu; umask 077; test "$(hostname)" = "'+target["hostname"]+'"; '
                'exec python3 -u -c '+shlex.quote(helper)+' --lang '+LANG.get()+' '+action+' --send')
    return args+[user+"@"+host,script],(json.dumps(wire,ensure_ascii=False)+"\n").encode(),node


def command(profile,mode,quick=False,interval=2):
    return prepare(profile,mode,quick,interval)[:2]


def login_for(node,login=None):
    if login is not None:
        require(node==login.endpoint,"SSH address, account or host key changed")
        return login
    if node is None:
        return None
    if not sys.stdin or not sys.stdin.isatty():
        raise password_ssh.LoginError("Use Studio or an interactive terminal for password login")
    import getpass
    return password_ssh.Login(node,getpass.getpass(node.display+" · Password: "))


def archive(mode,raw,folder):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if MODES[mode][1] not in z.namelist() or z.testzip() is not None:
            raise ValueError("Incomplete result archive")
    folder.mkdir(parents=True,exist_ok=True)
    out=folder/f"InferFit-{mode}-{uuid.uuid4().hex[:12]}.zip"
    with out.open("xb") as f:
        f.write(raw)
    return out


def password_task(prepared,login,mode,folder,progress=None):
    args,settings,node=prepared
    require(node is not None,"ssh.auth")
    _,code,raw=password_ssh.execute(login_for(node,login),args[-1],settings+program_bytes(),
                                    timeout=3600,progress=progress)
    if not raw:
        raise ValueError(f"SSH task exited with status {code}")
    return code,archive(mode,raw,folder)



def key_task(prepared,mode,out,stderr=None):
    cmd,settings,node=prepared
    require(node is None,"public key mode")
    result=subprocess.run(cmd,input=settings+program_bytes(),stdout=subprocess.PIPE,stderr=stderr,
                          creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if result.returncode and not result.stdout:
        raise ValueError(text("SSH 或测试退出码","SSH or benchmark exit status")+f" {result.returncode}")
    return result.returncode,archive(mode,result.stdout,out)


def verify(path,login=None):
    """Check one selected host without uploading the agent or touching services."""
    args,wire,node=prepare(path,"auto")
    hostname=json.loads(wire)["target"]["hostname"]
    session=login_for(node,login)
    if session:
        _,data=password_ssh.identify(session)
        require(data["hostname"]==hostname,"hostname")
        return hostname+" · Python "+ ".".join(map(str,data["version"]))
    check=('test "$(hostname)" = "'+hostname+'" && python3 --version')
    result=subprocess.run([*args[:-1],check],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL,timeout=20,text=True,errors="replace",
                          creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if result.returncode:
        raise ValueError(text("无法验证 SSH 身份、主机名或 Python 环境","Check SSH login, hostname and Python"))
    version=re.search(r"Python (\d+)\.(\d+)(?:\.\d+)?",result.stdout)
    if not version or (int(version[1]),int(version[2]))<(3,10):
        raise ValueError("Python 3.10+")
    return hostname+" · "+version[0]


def main(argv=None):
    p=argparse.ArgumentParser(description=text("通过 SSH 远程测试","Run a packaged benchmark through OpenSSH"))
    language_help(p)
    plan=p.add_mutually_exclusive_group()
    plan.add_argument("--custom",type=Path,help=text("自定义 JSON 测试计划","Custom benchmark JSON file"))
    plan.add_argument("--quick",action="store_true",help=text("快速推理测试","Quick inference test"))
    p.add_argument("mode",choices=MODES)
    p.add_argument("--profile",type=Path,required=True)
    p.add_argument("--dry-run",action="store_true",help=text("只在本地检查配置","Validate locally without connecting"))
    p.add_argument("--out",type=Path,default=Path.cwd())
    a=p.parse_args(argv)
    try:
        recipe=custom.read(a.custom) if a.custom else None
        cmd,settings,node=prepare(a.profile,a.mode,a.quick,recipe=recipe)
        if recipe:
            print(custom.describe(recipe))
        print(f"{a.mode} → {cmd[-2]} / {json.loads(settings)['target']['hostname']}",flush=True)
        if a.dry_run:
            return 0
        if node:
            code,out=password_task((cmd,settings,node),login_for(node),a.mode,a.out)
            print(out)
            return code
        code,out=key_task((cmd,settings,node),a.mode,a.out)
        print(out)
        return code
    except (ValueError,OSError,zipfile.BadZipFile) as exc:
        print(text("远程任务失败","Remote run failed"),exc,file=sys.stderr)
        return 2
