"""Rank matched Strata trials, without autonomously changing production defaults."""
from statistics import median
from html import escape
from .trial import SEEDS, valid

PROTOCOL="inferfit-strata-v07"
LIMIT=0.03


def summarize(data):
    if data.get("protocol")!=PROTOCOL:
        raise ValueError("不是 v0.7 线程报告")
    records=data["records"]
    order=data.get("order",[18,12,8,16,24,36])  # v0.7 archives did not store the order
    if not isinstance(order,list) or len(order)<2 or any(type(x)!=int or x<=0 for x in order) or len(set(order))!=len(order):
        raise ValueError("Invalid thread order")
    default=order[0]
    expected=[*map(str,order),"recheck"]
    reference=records[str(default)]["rows"]
    model=records[str(default)].get("model")
    if not model or set(records)!=set(expected):
        raise ValueError("Incomplete thread sweep")
    rows=[]
    for key in expected:
        run=records[key]
        n=default if key=="recheck" else int(key)
        raw=run["rows"]
        if not (run.get("actual")==run.get("threads")==n and run["model"]==model
                and [r.get("seed") for r in raw]==list(SEEDS) and all(valid(r) for r in raw)
                and [r["prompt_tokens"] for r in raw]==[b["prompt_tokens"] for b in reference]):
            raise ValueError(f"{key} 测量不可比，未推荐配置")
        speeds=[r["server_decode_tps"] for r in raw]
        rows.append(dict(key=key,threads=n,observed=run["actual"],samples=speeds,
                         median=median(speeds),first_s=round(median(r["first_text_ms"] for r in raw)/1000,3),
                         end_tps=median(r["end_to_end_tps"] for r in raw),
                         elapsed_s=round(median(r["elapsed_to_last_s"] for r in raw),3),
                         above14=sum(x>14 for x in speeds)))
    start,finish=rows[0],rows[-1]
    baseline=[(a+b)/2 for a,b in zip(start["samples"],finish["samples"])]
    reference_speed=median(baseline)
    for r in rows:
        r["pct_vs_start"]=round(100*(r["median"]/start["median"]-1),2)
        r["paired_pct"]=[round(100*(x/b-1),2) for x,b in zip(r["samples"],baseline)]
        r["wins"]=sum(x>0 for x in r["paired_pct"])
    # The initial server may have accumulated a different expert cache. Only
    # compare freshly loaded models to select the winning thread count.
    for r in rows:
        r["pct_vs_restart"]=round(100*(r["median"]/finish["median"]-1),2)
    fresh=[finish,*rows[1:-1]]
    best=max(fresh,key=lambda r:r["median"])
    fastest_end=max(fresh,key=lambda r:r["end_tps"])
    ties=[r["threads"] for r in fresh if r["median"]==best["median"]]
    drift=abs(finish["median"]/start["median"]-1)
    # Only suggest replacing automatic mode with a clearly separated, repeatable result.
    switches=(len(ties)==1 and best["threads"]!=default and best["median"]>max(start["median"],finish["median"])*(1+LIMIT)
              and best["wins"]==len(SEEDS) and drift<=LIMIT)
    return dict(rows=rows,tied_threads=ties,
                above14_all=[r["threads"] for r in fresh if r["above14"]==len(SEEDS)],
                fastest_vs_default_pct=best["pct_vs_restart"],
                fastest_vs_initial_pct=best["pct_vs_start"],fastest=best["threads"],fastest_tps=best["median"],
                fastest_end=fastest_end["threads"],reference_tps=round(reference_speed,3),
                drift_pct=round(drift*100,2),recommend=best["threads"] if switches else default,
                recommend_auto=not switches,threshold_pct=LIMIT*100)


def render(data):
    s=data["summary"]
    rows=s["rows"]
    default=rows[0]["threads"]
    original=data["records"][str(default)]
    rec=f"保留 Strata 自动配置（本机 {default} 线程）" if s["recommend_auto"] else f'建议复核 {int(s["recommend"])} 线程'
    winners="、".join(str(int(n)) for n in s["tied_threads"])
    peak=max(r["median"] for r in rows)
    tr=[]
    for r in rows:
        label=f"{default} · 恢复后" if r["key"]=="recheck" else (f"{default} · 原始" if r["threads"]==default else str(int(r["threads"])))
        meters=100*r["median"]/peak
        tr.append(f"""<tr><th>{label}</th><td>{' / '.join(f'{v:.1f}' for v in r['samples'])}</td>
        <td><b>{r['median']:.2f}</b><i style="width:{meters:.2f}%"></i></td>
        <td>{r['pct_vs_restart']:+.1f}%</td><td>{r['above14']}/3</td><td>{r['first_s']:.2f}</td>
        <td>{r['end_tps']:.2f}</td><td>{r['elapsed_s']:.2f}</td></tr>""")
    length=original["rows"][0]["prompt_tokens"]
    ctrl=rows[-1]
    all_fast="、".join(map(str,s["above14_all"]))
    threshold=f"重载后三次都超过 14 token/s 的档位为 {all_fast} 线程。" if all_fast else "重载后的所有档位中，没有一档三次都超过 14 token/s。"
    lead=f"最快档相对重载 {default} 线程为 {s['fastest_vs_default_pct']:+.1f}%，相对最初在线服务为 {s['fastest_vs_initial_pct']:+.1f}%。"
    return f"""<!doctype html><html lang=zh-CN><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>InferFit · Strata 线程实测</title>
<style>
body{{background:#f0f5f6;color:#173747;font:16px/1.7 system-ui,sans-serif;max-width:1130px;margin:auto;padding:3vw;font-variant-numeric:tabular-nums}}
header,section{{border-radius:14px;margin:18px 0;padding:clamp(14px,2.5vw,32px);background:white}}
header{{background:#103948;color:#fff}}h1,h2,p{{margin:.5em 0}}h1{{line-height:1.3}}header b{{color:#8ce5d0}}
table{{border-collapse:collapse;width:100%;white-space:nowrap}}td,th{{font-size:14px;text-align:right;padding:12px 9px;border-bottom:1px solid #dfebee}}
th{{background:#e5f3f1}}tr th:first-child{{text-align:left;position:sticky;left:0}}td:nth-child(3){{color:#007562;min-width:105px}}i{{display:block;height:5px;background:#128675;border-radius:4px}}small{{color:#50717c}}
</style>
<header>INFERFIT　/　0.7　　Strata
<h1>重载后最快解码　<b>{s['fastest_tps']:.2f} token/s</b> · {winners} 线程</h1>
<p>{rec}。原始中位数 {rows[0]['median']:.2f}，恢复后 {ctrl['median']:.2f} token/s。端到端速度最高为 {s['fastest_end']} 线程。</p>
{escape(str(original['model']))}　·　{escape(str(original['started']))}</header>
<section><h2>每档三次，按实际测试顺序排列</h2>
<div style="overflow:auto"><table><thead><tr><th>专家线程</th><th>三次解码 t/s</th><th>解码中位 t/s</th><th>较重载 {default}</th><th>超过 14</th><th>首段 s</th><th>端到端 t/s</th><th>总耗时 s</th></tr></thead>
<tbody>{''.join(tr)}</tbody></table></div>
<p>首段、端到端速度和总耗时均为中位数。端到端从发请求计至最后一段文字，解码取服务端计时。排名采用重载后以同一流程预热的各组。首次测量的 {default} 线程运行时间更长，只作原服务参考。</p>
<small>输入约 {int(length)} token，输出 128 token，单并发，温度 0。每档先预热再使用同一组三个固定种子的提示，服务报告的提示缓存命中数为零，专家驻留状态仍可能变化。按引擎启动日志确认实际线程数。高于 {default} 线程的档位启用同核第二线程，结果包含调度方式的影响。</small></section>
<section><h2>如何选择配置</h2><p>{threshold}{lead}</p><p>原始和恢复后两组中位数相差 {s['drift_pct']:.1f}%。候选项需比两组中位数都快 3% 以上，三次均超过同提示的前后基线均值，且基线漂移不超过 3%，才建议改用候选项。3% 为经验门槛。</p>
<p>若并列，优先保留自动配置。单次扫描不能排除加载顺序、外部请求或温度变化。不同模型、上下文、并发或输出长度需要重新测量。建议仅适用于这次工作负载。</p></section></html>"""
