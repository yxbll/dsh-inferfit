"""Validate raw CPU trials before comparing medians or rendering any speedup."""
import csv
import json
from html import escape
from pathlib import Path
import re
from zipfile import ZipFile, is_zipfile
from .cpu_bench import PROTOCOL, checked


def load(path):
    if is_zipfile(path):
        with ZipFile(path) as archive:
            doc=json.loads(archive.read("cpu.json"))
    else:
        doc=json.loads(Path(path).read_text(encoding="utf-8"))
    if doc.get("protocol")!=PROTOCOL or not doc.get("finished"):
        raise ValueError("Missing or incomplete CPU measurement")
    for key in ("engine_sha256","model_sha256"):
        if not re.fullmatch("[0-9a-f]{64}",doc.get(key,"")):
            raise ValueError("Missing digest "+key)
    seen=set()
    for result in doc["results"]:
        n=result["threads"]
        if type(n)!=int or not 1<=n<=doc["logical"] or n in seen:
            raise ValueError("Invalid thread group")
        seen.add(n)
        result.update(checked(json.dumps(result["records"]),n))
    expected={min(6,doc["logical"]),min(12,doc["logical"]),doc["physical"]}
    if seen!=expected:
        raise ValueError("Incomplete CPU thread sweep")
    return doc


def paired(left,right):
    for field in ("model_sha256","engine_sha256","protocol"):
        if left[field]!=right[field]:
            raise ValueError("Mismatched "+field)
    fields=("model_n_params","model_size","type_k","type_v","flash_attn","use_mmap",
            "n_batch","n_ubatch","no_kv_offload","embeddings","poll")
    configs={tuple(row.get(k) for k in fields) for d in (left,right)
             for run in d["results"] for row in run["records"]}
    if len(configs)!=1:
        raise ValueError("Different benchmark settings")
    return [{r["threads"]:r for r in doc["results"]} for doc in (left,right)]


def median_rate(r,key):
    return r["metrics"][key]["median"]


def best(rows,key):
    return max(rows.values(),key=lambda r:median_rate(r,key))


def render(left,right):
    a,b=paired(left,right)
    records=""
    charts=""
    for key,title in (("tg","生成 128 个 token"),("pp","处理 512 个输入 token")):
        va,vb=[median_rate(best(t,key),key) for t in (a,b)]
        peak=max(va,vb)
        winner=left if va>=vb else right
        note=f'{escape(winner["host"])} 快 {(peak/min(va,vb)-1)*100:.1f}%' if va!=vb else "速度相同"
        charts+=f'<section><h2>{title}</h2><p>各自最佳档 · {note}</p>'
        for label,t in (("A",a),("B",b)):
            for n,r in sorted(t.items()):
                value=median_rate(r,key)
                charts+=f'<div class="bar"><span>{label} · {n} 线程</span><div><i class="{label}" style="width:{value/peak*100:.3f}%"></i></div><b>{value:.2f}</b></div>'
        charts+='</section>'
    for label,table in (("A",a),("B",b)):
        for nt,result in sorted(table.items()):
            for row in result["records"]:
                key="pp" if row["n_prompt"] else "tg"
                metrics=result["metrics"][key]
                records+=f'<tr><th>{label} · {nt} 线程</th><td>{key.upper()}</td>'
                records+="".join(f"<td>{v:.3f}</td>" for v in row["samples_ts"])
                records+=f'<td><b>{metrics["median"]:.3f}</b></td><td>{metrics["cv"]*100:.2f}%</td></tr>'
    same=""
    for n in sorted(a.keys() & b.keys()):
        rates=[]
        for key in ("pp","tg"):
            x,y=[median_rate(t[n],key) for t in (a,b)]
            rates.append(f'<td>{x:.2f}</td><td>{y:.2f}</td><td>{(y/x-1)*100:+.1f}%</td>')
        same+=f'<tr><th>{n} 线程</th>{"".join(rates)}</tr>'
    physical=[]
    for tag,doc,table in (("A",left,a),("B",right,b)):
        n=doc["physical"]
        run=table[n]
        physical.append(f'<tr><th>{tag} · {n} 线程</th><td>{median_rate(run,"pp"):.2f}</td>'
                        f'<td>{median_rate(run,"tg"):.2f}</td><td>{128/median_rate(run,"tg"):.2f} 秒</td></tr>')
    labels="".join(f'<p><b>{tag}　{escape(d["host"])}</b>　{escape(d["cpu"])} · {d["physical"]} 核 {d["logical"]} 线程</p>'
                   for tag,d in (("A",left),("B",right)))
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>InferFit · 双机 CPU 推理对照</title><style>
body{{font:16px/1.6 system-ui,sans-serif;background:#edf2f5;color:#1a3545;max-width:1080px;margin:auto;padding:3vw;font-variant-numeric:tabular-nums}}
header,section{{padding:clamp(15px,3vw,28px);background:white;border-radius:15px;margin-bottom:16px;overflow:auto}}
header{{background:#102f43;color:white}}header span{{color:#90ecd7;font-weight:700}}p,h1,h2{{margin:.3em 0}}h1{{font-size:clamp(20px,4vw,34px);overflow-wrap:anywhere}}h2{{font-size:20px}}
main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(370px,100%),1fr));gap:0 16px}}
.bar{{display:grid;grid-template-columns:84px 1fr 65px;align-items:center;gap:4px;margin-top:12px;font-size:14px}}
.bar div{{background:#edf3f7}}.bar b{{text-align:right}}i{{display:block;height:15px;border-radius:3px}}.A{{background:#4766ae}}.B{{background:#068475}}
table{{white-space:nowrap;width:100%;border-collapse:collapse;text-align:right}}th,td{{padding:9px 12px;border-bottom:1px solid #dfebef}}th:first-child{{text-align:left}}thead{{background:#eef6f7}}code{{overflow-wrap:anywhere}}small{{color:#476473}}
@media print{{section,header{{break-inside:avoid}}*{{print-color-adjust:exact}}}}</style>
<header><span>INFERFIT · {escape(left["version"])}　/　纯 CPU 实测</span><h1>{escape(left["model"])}</h1>{labels}</header>
<main>{charts}</main>
<section><h2>每个物理核心使用一个线程</h2>
<table><thead><tr><th>主机</th><th>输入 token/s</th><th>生成 token/s</th><th>生成 128 token</th></tr></thead>{"".join(physical)}</table>
<small>耗时按生成速度中位数折算，不包含模型加载或输入处理。</small></section>
<section><h2>相同线程数 · token/s</h2><p>各档取三次中位数，变化量按 B 相对 A 计算。</p>
<table><thead><tr><th>线程</th><th>输入 A</th><th>输入 B</th><th>变化</th><th>生成 A</th><th>生成 B</th><th>变化</th></tr></thead>{same}</table>
<small>两台均优先使用独立物理核心。超过物理核心数时，同一核心会同时使用多个逻辑线程。</small></section>
<section><h2>全部正式样本 · token/s</h2>
<table><thead><tr><th>主机与线程</th><th>阶段</th><th>第 1 次</th><th>第 2 次</th><th>第 3 次</th><th>中位数</th><th>变异系数</th></tr></thead>{records}</table>
<p>llama-bench 将输入处理（PP512）和逐 token 生成（TG128）分开计时，使用合成 token。默认预热不计入样本，未测聊天端到端耗时或首段延迟。批量与微批量均为 512，GPU 卸载层数为 0。最佳档仅指本次测试覆盖的线程数。</p>
<small>模型 SHA-256　<code>{left["model_sha256"]}</code><br>程序 SHA-256　<code>{left["engine_sha256"]}</code><br>UTC 起始时间　{escape(left["started"])} / {escape(right["started"])}</small></section></html>"""


def compare(paths,out):
    docs=[load(p) for p in paths]
    from .views import language_page, block, table, fmt
    rows=[]
    for group,doc in zip(("A","B"),docs):
        for r in doc["results"]:
            for record in r["records"]:
                key="pp" if record["n_prompt"] else "tg"
                m=r["metrics"][key]
                rows.append([group,doc["host"],doc["cpu"],r["threads"],key.upper(),
                             *[fmt(x,3) for x in record["samples_ts"]],fmt(m["median"],3),fmt(100*m["cv"])])
    a,b=paired(*docs)
    common=[]
    for n in sorted(a.keys() & b.keys()):
        for key in ("pp","tg"):
            x,y=median_rate(a[n],key),median_rate(b[n],key)
            common.append((n,key.upper(),fmt(x),fmt(y),fmt(100*(y/x-1))))
    en=f'<header>INFERFIT / CPU · {escape(docs[0]["model"])}</header>'
    en+=block("Matched thread counts",table("Threads|Phase|A t/s|B t/s|Change %",common))
    en+=block("All trials",table("Group|Host|CPU|Threads|Phase|Run 1|Run 2|Run 3|Median t/s|CV %",rows))
    en+="<p>PP512 and TG128 are timed independently. Measurements exclude transport and model loading.</p>"
    html=language_page(render(*docs),en)
    out.mkdir(parents=True,exist_ok=False)
    (out/"report.html").write_text(html,encoding="utf-8")
    with (out/"samples.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["host","threads","workload","tps1","tps2","tps3","median_tps","cv_pct"])
        for doc in docs:
            for result in doc["results"]:
                for row in result["records"]:
                    k="pp" if row["n_prompt"] else "tg"
                    m=result["metrics"][k]
                    writer.writerow([doc["host"],result["threads"],k,*row["samples_ts"],m["median"],round(100*m["cv"],3)])
    return 0
