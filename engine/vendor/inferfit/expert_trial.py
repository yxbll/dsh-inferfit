"""Paired request timing with unchanged generation settings and independent short quality checks."""
import json
import re
import time
from datetime import datetime
from pathlib import Path
from . import auto, trial, telemetry

TARGET=16
SHORT=(701,702,703)
LONG=(821,822,823)
FRESH=(824,825,826)
CHECKS=(("只输出算式的整数答案。37 乘以 19 等于多少？","703"),
        ("只输出第二个设备编号。设备编号依次为 HX17、RS52、VK39。","RS52"))
LOG=trial.CONFIG.with_suffix(".log")


def info(text):
    def last(pattern):
        matches=re.findall(pattern,text)
        if not matches:
            raise ValueError("Missing engine evidence: "+pattern)
        return matches[-1]
    slots,total,free=last(r"CUDA0 layers .*?\((\d+) of (\d+) in VRAM\).*? (\d+) MiB free")
    return dict(threads=trial.actual(text),experts=int(last(r"experts per word: (\d+)")),
                slots=int(slots),total=int(total),free=int(free),
                chunk=int(last(r"prompts in chunks of (\d+)\b")))


def quality():
    checks=[]
    for prompt,target in CHECKS:
        trial.ensure_idle()
        body=dict(model=trial.MODEL,stream=True,temperature=0,max_tokens=256,
                  stream_options={"include_usage":True},messages=[dict(role="user",content=prompt)])
        answer=[]
        with auto.request(trial.PORT,"chat/completions",body) as res:
            for line in res:
                if not line.startswith(b"data:"):
                    continue
                item=line[5:].strip()
                if item==b"[DONE]":
                    break
                if item:
                    for c in json.loads(item).get("choices",[]):
                        answer.append((c.get("delta") or {}).get("content") or "")
        checks.append("".join(answer).strip().strip("。.")==target)
    return checks


def admissible(r,n):
    return (r.get("completion_tokens")==n and r.get("prompt_tokens")==2057 and
            r.get("cached_tokens")==0 and all(auto.valid(r.get(k)) for k in
            ("first_text_ms","end_to_end_tps","server_decode_tps","elapsed_to_last_s")))


def bench(label,log,n=128,warm=True,quiz=False,seeds=None):
    trial.check_host()
    hw=info(log)
    if not trial.loaded() or auto.models(trial.PORT)!=[trial.MODEL] or hw["experts"]!=5 or hw["total"]!=15360:
        raise RuntimeError("Model or expert count changed")
    trial.ensure_idle()
    print("test",label,n,hw,flush=True)
    if warm:
        auto.chat(trial.PORT,trial.MODEL,auto.prompt(0,0,0),32)
    d=dict(label=label,output=n,model=trial.MODEL,engine=hw,
           started=datetime.now().astimezone().isoformat(),rows=[])
    path=Path(f"{label}-{n}.json")
    for i,seed in enumerate(seeds or (LONG if n==512 else SHORT)):
        trial.ensure_idle()
        with telemetry.Monitor(dict(index=0)) as mon:
            r=auto.chat(trial.PORT,trial.MODEL,auto.prompt(124,seed,i+1),n,mon)
        r.update(seed=seed,vram_peak_mib=mon.peaks.get("vram_mib"),temp_peak_c=mon.peaks.get("temp_c"))
        d["rows"].append(r)
        auto.atomic(path,d)
        print(label,seed,r["prompt_tokens"],r["completion_tokens"],r["cached_tokens"],
              r["first_text_ms"],r["server_decode_tps"],r["vram_peak_mib"],flush=True)
        if not admissible(r,n):
            raise RuntimeError("Unmatched timings")
    if quiz:
        d["checks"]=quality()
        print("checks",d["checks"],flush=True)
        auto.atomic(path,d)
    return d
