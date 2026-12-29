"""Lockstep requests for explicitly selected DSH targets."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from dataclasses import dataclass,field
import json
import secrets
import shlex
import subprocess
import threading
import agent
from multistep import CheckFailed, check, handle, settings
from inferfit import auto, remote, password_ssh, __version__
from inferfit.i18n import text

program_bytes=agent.program_bytes
RECEIVER="""import io,json,pathlib,platform,sys,tempfile
req=json.loads(sys.stdin.buffer.readline())
assert platform.node()==req['target']['hostname']
with tempfile.TemporaryDirectory(prefix="inferfit-group-") as folder:
    app=pathlib.Path(folder)/"app.pyz"
    app.write_bytes(sys.stdin.buffer.read())
    sys.path.insert(0,str(app))
    from multistep import handle
    print(json.dumps(handle(req["message"],req["target"]),allow_nan=False))
"""
ERRORS={
 "linux_required":("需要 Linux 与 taskset","Requires Linux with taskset"),
 "engine":("检查 llama-bench 与依赖","Check llama-bench and libraries"),
 "weights":("请选择一个完整 GGUF 文件","Select a single unsharded GGUF"),
 "wrong_host":("配置与实际设备不符","Host verification failed"),
 "memory":("剩余内存不足","Insufficient free memory"),
 "changed":("目标、模型或程序已变化","Target, model or binary changed"),
 "counts":("模型响应缺少有效的 token 计数","Missing token counts"),
 "duplicate":("目标重复","Duplicate host"),
 "count":("请选择 2–8 个不同目标","Select 2–8 distinct targets"),
 "shared":("请指定所有目标共有的模型 ID","Choose one common model ID"),
 "unavailable":("无法读取模型或完整响应","No model or incomplete response"),
 "mismatch":("权重或引擎 SHA-256 不一致","Weight or engine hashes do not match"),
 "cancelled":("任务已取消","Cancelled"),
 "ssh":("SSH 未完成，请核对连接和目标身份","Check SSH access and target identity"),
 "busy":("目标正在执行其他任务","Target busy"),
 "timeout":("目标超时","Target timed out"),
}

def explain(code):
    return text(*ERRORS[code]) if code in ERRORS else text("请检查参数","Check parameter")+" · "+str(code)[:80]

@dataclass
class Host:
    path:object=None
    login:object=field(default=None,repr=False)
    destination:str|None=None
    hostname:str|None=None
    frozen:object=field(default=None,repr=False)

    def prepare(self):
        if not self.path:
            return None
        command,wire,node=remote.prepare(self.path,"watch")
        t=json.loads(wire)["target"]
        target={k:t[k] for k in ("hostname","cpu","gpu","work_dir","port")}
        check(command[-2]==self.destination and t["hostname"]==self.hostname,"changed")
        spec=(command[:-1],target,node)
        check(not self.frozen or spec==self.frozen,"changed")
        self.frozen=spec
        return spec

    def execute(self,message,package):
        if not self.path:
            return handle(message)
        cmd,t,node=self.prepare()
        payload=json.dumps(dict(target=t,message=message)).encode()+b"\n"+package
        runner="umask 077; exec python3 -I -u -c "+shlex.quote(RECEIVER)
        try:
            if node:
                session=remote.login_for(node,self.login)
                _,rc,raw=password_ssh.execute(session,runner,payload,timeout=2100,maximum=2**21)
            else:
                p=subprocess.run([*cmd,runner],input=payload,stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL,timeout=2100,
                                 creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                rc,raw=p.returncode,p.stdout
            check(rc==0 and len(raw)<=2**21,"ssh")
            return json.loads(raw)
        except (OSError,subprocess.SubprocessError,json.JSONDecodeError,password_ssh.LoginError):
            raise CheckFailed("ssh") from None

def preview(hosts,options):
    p=settings(options)
    check(2<=len(hosts)<=8,"count")
    names=set()
    for host in hosts:
        spec=host.prepare()
        names.add(spec[1]["hostname"].casefold() if spec else None)
    check(len(names)==len(hosts),"duplicate")
    return p

def source_payload():
    return program_bytes()

def execute(hosts,options,*,progress=None,stop=None,probe_only=False,labels=None):
    p=preview(hosts,options)
    count=len(hosts)
    names=labels or [chr(65+i) for i in range(count)]
    check(len(names)==count and len(set(names))==count,"duplicate")
    event=stop or threading.Event()
    binary=source_payload() if any(h.path for h in hosts) else b""
    def group(phase,title,**extra):
        check(not event.is_set(),"cancelled")
        ordered=[None]*count
        failures=[]
        if progress:
            progress(title,0,count)
        wire=dict(phase=phase,plan=p if phase=="run" else dict(p,prompt=""),**extra)
        with ThreadPoolExecutor(max_workers=count) as pool:
            waiting={pool.submit(h.execute,wire,binary):i for i,h in enumerate(hosts)}
            for n,future in enumerate(as_completed(waiting),1):
                i=waiting[future]
                result=future.result()
                if "ok" not in result:
                    failures.append(names[i]+" · "+explain(result.get("error","unavailable")))
                else:
                    ordered[i]=result["ok"]
                if progress:
                    progress(title,n,count)
        check(not event.is_set(),"cancelled")
        if failures:
            raise ValueError("\n".join(failures))
        return ordered

    checks=group("probe",text("核对模型","Checking models"),nonce=secrets.token_hex(12))
    check(len({r["node"] for r in checks})==count,"duplicate")
    gguf=p["mode"]=="gguf"
    shared={k:p[k] for k in ("mode","output","repeats","warmup")}
    if gguf:
        identity=checks[0]["identity"]
        check(all(x["identity"]==identity for x in checks),"mismatch")
        shared.update(model=checks[0]["model"],input=p["input"],threads=p["threads"],batch=512,gpu_layers=0)
    else:
        identity={}
        common=set.intersection(*(set(x["models"]) for x in checks))
        if p["model"]:
            common.intersection_update([p["model"]])
        check(len(common)==1,"shared")
        p=settings(dict(p,model=common.pop()))
        shared.update(model=auto.public_id(p["model"]),seed=p["seed"],temperature=p["temperature"],
                      top_p=1,prompt_type="literal" if p["prompt"] else "generated")
    targets=[dict(label=name,hardware=r["hardware"],trials=[]) for name,r in zip(names,checks)]
    report=dict(schema="inferfit-compare-v1",version=__version__,created=datetime.now(timezone.utc).isoformat(),
                identity=identity,plan=shared,targets=targets)
    if not probe_only:
        if gguf:
            for r,v in zip(targets,group("run","GGUF",identity=identity)):
                r.update(v)
        else:
            for i in range(0 if p["warmup"] else 1,p["repeats"]+1):
                results=group("run",f"{i}/{p['repeats']}" if i else text("预热","Warmup"),run=i)
                if i:
                    for r,v in zip(targets,results):
                        r["trials"].append(v)
        from reports import analyze
        analyze(report)
    return report
