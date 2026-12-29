"""Offline validation, comparison summaries, and standalone reports."""
from datetime import datetime
from html import escape
from statistics import median,mean,stdev
from pathlib import Path
from tempfile import TemporaryDirectory
import csv,json,math,re
from multistep import settings

METRICS={
 "end_tps":("端到端","End-to-end","tok/s"),"first_ms":("首段等待","First text","ms"),
 "duration_s":("总耗时","Duration","s"),"decode_tps":("解码","Decode","tok/s"),
 "prefill_tps":("预填充","Prefill","tok/s")
}

def valid(ok):
    if not ok:
        raise ValueError("Invalid comparison / 对比报告不完整")

def label(v,size=512):
    return isinstance(v,str) and len(v)<=size and v.strip() and v.isprintable()

def analyze(doc):
    valid(doc["schema"]=="inferfit-compare-v1" and isinstance(doc["created"],str))
    datetime.fromisoformat(doc["created"].replace("Z","+00:00"))
    p=doc["plan"]
    targets=doc["targets"]
    valid(isinstance(targets,list) and 2<=len(targets)<=8 and label(p["model"]))
    native=p["mode"]=="gguf"
    params=["mode","model","repeats","output","warmup"]+(["threads","input"] if native else ["temperature","seed"])
    settings({key:p[key] for key in params})
    if native:
        valid(p["gpu_layers"]==0 and p["batch"]==512)
        for k in ("model_sha256","engine_sha256"):
            valid(re.fullmatch("[a-f0-9]{64}",doc["identity"][k]))
        valid(type(doc["identity"]["size"]) is int and doc["identity"]["size"]>0)
    else:
        valid(p["top_p"]==1 and p["prompt_type"] in ("literal","generated") and doc["identity"]=={})
    metrics=["prefill_tps","decode_tps"] if native else ["end_tps","first_ms","duration_s","decode_tps"]
    labels=set()
    rows=[]
    signatures={}
    for target in targets:
        name=target["label"]
        valid(label(name,64) and name not in labels)
        labels.add(name)
        hw=target["hardware"]
        valid(all(isinstance(hw[k],str) and len(hw[k])<8192 for k in ("cpu","gpu")))
        valid(hw["ram_gib"] is None or type(hw["ram_gib"]) in (float,int) and 0<=hw["ram_gib"]<1e9)
        trials=target["trials"]
        valid(isinstance(trials,list) and len(trials)==p["repeats"])
        for i,trial in enumerate(trials,1):
            valid(trial["run"]==i)
            for k in metrics:
                x=trial[k]
                if not native and k=="decode_tps" and x is None:
                    continue
                valid(type(x) in (int,float) and 0<=x<1e12 and (k=="first_ms" or x>0))
            if not native:
                valid(trial["finish"] in ("stop","length"))
                valid(type(trial["prompt_tokens"]) is int and trial["prompt_tokens"]>0)
                valid(type(trial["output_tokens"]) is int and 0<trial["output_tokens"]<=p["output"])
                valid(trial["first_ms"]<=trial["duration_s"]*1000+.02)
                valid(math.isclose(trial["end_tps"]*trial["duration_s"],trial["output_tokens"],rel_tol=.001))
                for k in ("cached_tokens","prompt_evaluated"):
                    valid(trial[k] is None or type(trial[k]) is int and trial[k]>=0)
        if native:
            spec=target["backend"]
            signatures.setdefault("backend",set()).add(tuple(spec[k] for k in ("type_k","type_v","flash_attn","build_commit")))
        else:
            for k,fields in (("tokens",["prompt_tokens","output_tokens"]),("cache",["cached_tokens","prompt_evaluated"]),("finish",["finish"])):
                signatures.setdefault(k,set()).add(tuple(tuple(t[f] for f in fields) for t in trials))
        stats={}
        for k in metrics:
            values=[r[k] for r in trials]
            stats[k]=None if None in values else dict(median=median(values),low=min(values),high=max(values),
                 cv=100*stdev(values)/mean(values) if len(values)>1 and mean(values)>0 else None)
        rows.append(dict(label=name,stats=stats))
    reasons=[k for k,v in signatures.items() if len(v)>1]
    leaders={}
    for k in metrics:
        if reasons or any(not r["stats"][k] for r in rows):
            continue
        best=min if k in ("duration_s","first_ms") else max
        top=best(r["stats"][k]["median"] for r in rows)
        leaders[k]=[r["label"] for r in rows if r["stats"][k]["median"]==top]
    return dict(rows=rows,matched=not reasons,reasons=reasons,metrics=metrics,leaders=leaders)

def cell(value):
    return "'"+value if isinstance(value,str) and value.lstrip().startswith(("=","-","+","@")) else value

def write_csv(path,rows):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        for line in rows:
            writer.writerow([cell(v) for v in line])

def export(doc,folder,lang="zh-CN"):
    stats=analyze(doc)
    folder=Path(folder)
    if folder.exists():
        raise FileExistsError("Output exists")
    folder.parent.mkdir(parents=True,exist_ok=True)
    plan=doc["plan"]
    metrics=stats["metrics"]
    fields=["run",*metrics] + (["prompt_tokens","output_tokens","finish","cached_tokens","prompt_evaluated"] if plan["mode"]=="api" else [])
    summary=[["target","matched","model","mode","repeats",*[k+"_"+s for k in metrics for s in ("median","min","max","cv_pct")]]]
    samples=[["target","matched",*fields]]
    for row,target in zip(stats["rows"],doc["targets"]):
        summary.append([row["label"],stats["matched"],plan["model"],plan["mode"],plan["repeats"],
                        *[(row["stats"][k] or {}).get(key) for k in metrics for key in ("median","low","high","cv")]])
        samples.extend([[row["label"],stats["matched"],*[r[k] for k in fields]] for r in target["trials"]])
    with TemporaryDirectory(dir=folder.parent,prefix=".writing-") as d:
        tmp=Path(d)/"out"
        tmp.mkdir()
        write_csv(tmp/"summary.csv",summary)
        write_csv(tmp/"trials.csv",samples)
        (tmp/"comparison.json").write_text(json.dumps(doc,allow_nan=False,ensure_ascii=False,indent=2),encoding="utf-8")
        (tmp/"report.html").write_text(render(doc,stats,lang),encoding="utf-8")
        tmp.rename(folder)
    return stats

def render(doc,stats,lang):
    en=lang=="en"
    p=doc["plan"]
    text=['<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>InferFit</title>',
        '<style>body{font:16px/1.6 system-ui;margin:4vw auto;padding:0 4vw;max-width:960px;color:#17324a;overflow-wrap:anywhere}article{border:1px solid #cbd7df;border-radius:16px;padding:16px;margin-top:16px;break-inside:avoid}meter{width:100%}b{float:right}</style>',
        '<h1>InferFit · '+escape(p["model"])+'</h1>',escape(doc["created"])+f' · {p["mode"].upper()} · {p["repeats"]} '+("runs" if en else "轮")]
    if not stats["matched"]:
        text.append("<h3>"+("Different workloads or settings. No rankings." if en else "工作量或配置不同，不做排名。")+"</h3>")
    for k in stats["metrics"]:
        cn,title,unit=METRICS[k]
        text.append("<article><h2>"+(title if en else cn)+" · "+unit+"</h2>")
        ceiling=max([1e-12]+[r["stats"][k]["median"] for r in stats["rows"] if r["stats"][k]])
        for row in stats["rows"]:
            s=row["stats"][k]
            text.append("<div>"+escape(row["label"]))
            if s:
                text.append(f'<b>{s["median"]:.3f}</b><meter min="0" max="{ceiling}" value="{s["median"]}"></meter><small>{s["low"]:.3f} – {s["high"]:.3f}</small>')
            else:
                text.append(" —")
            text.append("</div>")
        text.append("</article>")
    return "\n".join(text)
