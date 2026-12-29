"""One side of a Studio comparison. Runs locally or inside the temporary SSH helper."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time
from inferfit import auto,profile,observer

DEFAULT=dict(mode="api",model="",port=0,threads=6,folder="cpu082",temperature=0,
             input=512,output=128,prompt="",seed=42,repeats=3,warmup=True)

class CheckFailed(ValueError):
    pass

def check(value,code):
    if not value:
        raise CheckFailed(code)

def settings(raw):
    check(isinstance(raw,dict) and raw.keys()<=DEFAULT.keys(),"settings")
    p={**DEFAULT,**raw}
    check(p["mode"] in ("gguf","api") and type(p["warmup"]) is bool,"mode")
    for name,minimum,maximum in (("port",0,65535),("input",1,8192),("output",2,8192),
                                 ("threads",1,1024),("repeats",1,20),("seed",0,2**31-1)):
        x=p[name]
        check(type(x) is int and minimum<=x<=maximum,name)
    check(type(p["temperature"]) in (int,float) and 0<=p["temperature"]<=2,"temperature")
    prompt=p["prompt"]
    check(isinstance(prompt,str) and len(prompt)<=65536 and (not prompt or prompt.strip()),"prompt")
    check(isinstance(p["model"],str) and len(p["model"])<=512,"model")
    p["model"]=p["model"].strip()
    check(not p["model"] or p["model"].isprintable(),"model")
    check(isinstance(p["folder"],str) and len(p["folder"])<=100 and re.fullmatch(profile.NAME,p["folder"]),"folder")
    if p["mode"]=="gguf":
        check(not p["model"] or (p["model"].lower().endswith(".gguf") and
              not re.search(r"[/\\]",p["model"])),"model")
        check(all(p[k]==DEFAULT[k] for k in ("temperature","seed","prompt","port","warmup")),"settings")
    else:
        check(all(p[k]==DEFAULT[k] for k in ("folder","input","threads")),"settings")
    return p

def hash_file(path):
    h=hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda:fp.read(2**22),b""):
            h.update(chunk)
    return h.hexdigest()

def gguf(p,t,identity):
    check(sys.platform=="linux" and shutil.which("taskset"),"linux_required")
    base=Path.home()/t["work_dir"]/p["folder"]
    exe=base/"llama-bench"
    check(exe.is_file() and not exe.is_symlink() and os.access(exe,os.X_OK),"engine")
    candidates=[base/p["model"]] if p["model"] else list(base.glob("*.gguf"))
    check(len(candidates)==1 and candidates[0].is_file(),"weights")
    file=candidates[0]
    check(not re.search(r"-\d{5}-of-\d{5}\.gguf$",file.name,re.I),"weights")
    cpus=sorted(os.sched_getaffinity(0))
    check(len(cpus)>=p["threads"],"threads")
    size=file.stat().st_size
    from inferfit.cpu_bench import info
    # cpu_bench.info returns MiB, while st_size is measured in bytes.
    check(info().get("MemAvailable",0)*1024**2>=size+2*1024**3,"memory")
    meta=dict(size=size,model_sha256=hash_file(file),engine_sha256=hash_file(exe))
    if identity is None:
        return dict(identity=meta,model=file.name)
    check(meta==identity,"changed")
    from inferfit import platforms
    env=dict(os.environ,CUDA_VISIBLE_DEVICES="",OMP_NUM_THREADS=str(p["threads"]))
    libs=base.parent/"toolchain/usr/lib/x86_64-linux-gnu"
    if (libs/"libgomp.so.1").is_file():
        env["LD_LIBRARY_PATH"]=str(libs)
    args=["taskset","-c",",".join(str(x) for x in cpus[:p["threads"]]),str(exe),"-m",str(file),
          "-ngl","0","-t",str(p["threads"]),"-b","512","-ub","512","-p",str(p["input"]),
          "-n",str(p["output"]),"-r",str(p["repeats"]),"-o","json"]
    with platforms.exclusive(base/"run.lock"):
        proc=subprocess.run(args,cwd=base,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=1800)
    check(proc.returncode==0,"engine")
    output=json.loads(proc.stdout)
    check(isinstance(output,list) and len(output)==2,"bench")
    values={}
    backend=None
    for row in output:
        check(row.get("n_threads")==p["threads"] and row.get("n_gpu_layers")==0 and
              row.get("n_batch")==row.get("n_ubatch")==512 and not row.get("gpu_info")
              and row.get("backends")=="CPU","bench")
        samples=row["samples_ts"]
        check(len(samples)==p["repeats"] and all(auto.valid(n) for n in samples),"bench")
        a,b=row["n_prompt"],row["n_gen"]
        check((a,b) in ((p["input"],0),(0,p["output"])),"bench")
        values["prefill_tps" if a else "decode_tps"]=samples
        spec={k:row.get(k) for k in ("build_commit","type_k","type_v","flash_attn")}
        check(not backend or spec==backend,"bench")
        backend=spec
    check(len(values)==2,"bench")
    return dict(backend=backend,trials=[dict(run=i+1,**{k:v[i] for k,v in values.items()}) for i in range(p["repeats"])])

def generate(port,p,run):
    check(p["model"] in auto.models(port),"changed")
    payload=dict(model=p["model"],temperature=p["temperature"],seed=p["seed"],top_p=1,
                 messages=[dict(role="user",content=p["prompt"] or auto.prompt(0,0,run))],
                 stream=True,stream_options={"include_usage":True},max_tokens=p["output"] if run else min(16,p["output"]))
    def verified(frames):
        for frame in frames:
            if frame.startswith(b"data:") and frame[5:].strip() not in (b"",b"[DONE]"):
                item=json.loads(frame[5:])
                check(not item.get("model") or item["model"]==p["model"],"changed")
            yield frame
    start=time.monotonic()
    with auto.request(port,"chat/completions",payload) as response:
        x=auto.decode_stream(verified(response),start)
    if not run:
        return {}
    elapsed=x["elapsed_to_last_s"]
    count=x["completion_tokens"]
    check(x["finish"] in ("stop","length") and x["prompt_tokens"] and count and count<=p["output"] and elapsed>0,"counts")
    return dict(run=run,prompt_tokens=x["prompt_tokens"],output_tokens=count,first_ms=x["first_text_ms"],
                duration_s=elapsed,end_tps=round(count/elapsed,6),decode_tps=x["server_decode_tps"],
                finish=x["finish"],cached_tokens=x["cached_tokens"],prompt_evaluated=x["prompt_evaluated"])

def perform(message,t=None):
    p=settings(message["plan"])
    config=t or profile.DEFAULTS
    port=p["port"] or config["port"]
    if message["phase"]=="probe":
        hw=observer.host()
        if t:
            check(profile.matches(t,hw["cpu"],[g["name"] for g in hw["gpus"]]),"wrong_host")
        detail=dict(cpu=hw["cpu"],gpu=" / ".join(g["name"] for g in hw["gpus"]),ram_gib=hw.get("ram_gib"))
        node=hashlib.sha256((message["nonce"]+platform.node().casefold()).encode()).hexdigest()
        found=gguf(p,config,None) if p["mode"]=="gguf" else dict(models=auto.models(port))
        return dict(node=node,hardware=detail,**found)
    check(message["phase"]=="run","settings")
    if p["mode"]=="gguf":
        check(isinstance(message.get("identity"),dict),"changed")
        return gguf(p,config,message["identity"])
    return generate(port,p,message["run"])

def handle(message,t=None):
    try:
        return {"ok":perform(message,t)}
    except CheckFailed as exc:
        return {"error":str(exc)}
    except (subprocess.TimeoutExpired,TimeoutError):
        return {"error":"timeout"}
    except BlockingIOError:
        return {"error":"busy"}
    except Exception:
        return {"error":"unavailable"}
