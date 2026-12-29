"""Offline scoring for paired 512-token Strata placement tests."""
from pathlib import Path
from statistics import median
from zipfile import ZipFile, ZIP_DEFLATED
from html import escape
import json
from .expert_trial import LONG, FRESH, TARGET, admissible
from .experts import PROTOCOL, PLANS, PROFILE, inspect_profile

LABELS={"online":"原服务","hot":"热点预载","resident":"常驻优先","swift":"减少等待",
        "balanced":"混合调度","restored":"恢复默认"}


def records(root):
    def read(file):
        return json.loads((root/file).read_text(encoding="utf-8"))
    profile=read("profile.json")
    if inspect_profile((root/PROFILE).read_bytes())!=profile:
        raise ValueError("热点文件与统计不一致")
    return dict(protocol=PROTOCOL,profile=profile,plans=PLANS,
                records={key:read(f"{key}-512.json") for key in (*LABELS,"fresh")})


def summarize(data):
    if data.get("protocol")!=PROTOCOL or json.loads(json.dumps(data["plans"]))!=json.loads(json.dumps(PLANS)):
        raise ValueError("实验配置版本不符")
    model=data["records"]["online"]["model"]
    if not isinstance(model,str) or not model:
        raise ValueError("Missing model")
    rows=[]
    for key in (*LABELS,"fresh"):
        run=data["records"][key]
        raw=run["rows"]
        hw=run["engine"]
        n,chunk,*_=PLANS.get(key,(18,4096))
        if not (run["label"]==key and run["output"]==512 and run["model"]==model and
                hw["threads"]==n and hw["chunk"]==chunk and hw["experts"]==5 and hw["total"]==15360 and
                0<hw["slots"]<=15360 and [r["seed"] for r in raw]==list(FRESH if key=="fresh" else LONG)
                and all(admissible(r,512) for r in raw)):
            raise ValueError(f"{key} 计时、权重标识或配置不匹配")
        rates=[r["server_decode_tps"] for r in raw]
        first=[round(r["first_text_ms"]/1000,5) for r in raw]
        peaks=[r["vram_peak_mib"] for r in raw if r.get("vram_peak_mib")]
        rows.append(dict(key=key,n=n,slots=hw["slots"],chunk=chunk,decode=rates,minimum=min(rates),
                         median=median(rates),above=sum(v>TARGET for v in rates),stable=min(rates)>TARGET,
                         first=first,first_s=median(first),peak=max(peaks,default=None),
                         end=median(r["end_to_end_tps"] for r in raw),
                         duration=median(r["elapsed_to_last_s"] for r in raw),
                         checks=run.get("checks")==[True,True]))
    fresh=rows.pop()
    pre,post=rows[0],rows[-1]
    for row in rows:
        row["first_delta_s"]=round(row["first_s"]-post["first_s"],4)
        row["first_vs_online_s"]=round(row["first_s"]-pre["first_s"],4)
        row["gain_pct"]=round(100*(row["median"]/post["median"]-1),2)
        row["paired_faster"]=sum(a>b for a,b in zip(row["decode"],post["decode"]))
        row["paired_earlier"]=sum(a<b for a,b in zip(row["first"],post["first"]))
    candidates=[r for r in rows[1:-1] if r["checks"]]
    best=max(candidates,key=lambda x:x["median"],default=None)
    first=min(candidates,key=lambda x:x["first_s"],default=None)
    # A faster prefill alone does not justify sacrificing long-generation throughput.
    both=[r for r in candidates if r["stable"] and r["first_s"]<min(pre["first_s"],post["first_s"])]
    reliable=[r for r in both if r["paired_faster"]>=2 and r["paired_earlier"]>=2 and
              r["end"]>1.03*max(pre["end"],post["end"]) and pre["checks"] and post["checks"]]
    selected=max(reliable,key=lambda x:x["end"],default=post)
    return dict(rows=rows,fresh=fresh,best_decode=best["key"] if best else None,
                best_first=first["key"] if first else None,
                stable=[r["key"] for r in candidates if r["stable"]],
                both=[r["key"] for r in both],recommend=selected["key"])


def export(data,out):
    data["summary"]=summarize(data)
    key=data["summary"]["recommend"]
    preset=dict(model=data["records"]["online"]["model"],action="retain_default",apply=False)
    if key in PLANS:
        n,chunk,reserve,env=PLANS[key]
        preset.update(action="review_candidate",candidate=key,threads=n,chunk=chunk,reserve=reserve,
                      profile=PROFILE,profile_readonly=True,environment=dict(env,STRATA_DS4_CPU_LANE="smt" if n>18 else "cores"))
    from .views import tuning_page
    payload={"report.html":tuning_page(data,render(data),expert=True)}
    for k,v in (("experts.json",data),("recommendation.json",preset)):
        payload[k]=json.dumps(v,ensure_ascii=False,allow_nan=False,indent=2)
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    path=out/"InferFit-experts.zip"
    with ZipFile(path,"w",ZIP_DEFLATED) as z:
        for name,content in payload.items():
            z.writestr(name,content)
            (out/name).write_text(content,encoding="utf-8")
    return path


def worker():
    from .experts import sweep
    sweep()
    export(records(Path.cwd()),Path("result"))


def render(data):
    s=data["summary"]
    rows=s["rows"]
    profile=data["profile"]
    def names(keys):
        return "、".join(LABELS[k] for k in keys) or "无"
    def section(cols,table):
        return '<div class="scroll"><table><thead><tr>'+''.join(f"<th>{k}</th>" for k in cols.split("|"))+"</tr></thead><tbody>"+table+"</tbody></table></div>"
    stats=""
    details=""
    bars=""
    for r in rows:
        k=r["key"]
        peak="—" if r["peak"] is None else f'{r["peak"]:,.0f}'
        rates=" / ".join(f"{x:.1f}" for x in r["decode"])
        stats+=f"""<tr><th>{LABELS[k]}</th><td>{rates}</td><td><b>{r['median']:.1f}</b></td>
<td>{r['above']}/3</td><td>{r['first_s']:.3f}</td><td>{r['end']:.2f}</td><td>{r['duration']:.2f}</td>
<td>{'通过' if r['checks'] else '待核查'}</td></tr>"""
        _,_,reserve,env=PLANS.get(k,(18,4096,600,{}))
        details+=f"""<tr><th>{LABELS[k]}</th><td>{int(r['n'])}</td><td>{int(r['slots'])}</td><td>{peak}</td>
<td>{int(r['chunk'])}</td><td>{reserve}</td><td>{env.get('DS4_SETTLE_MS',800)}</td>
<td>{env.get('DS4_RECENT',8)}</td><td>{env.get('DS4_RING_MB',192)}</td></tr>"""
        span=max(row["first_s"] for row in rows)
        bars+=f"""<div class="line"><span>{LABELS[k]}</span><div class="rail"><i style="width:{100*r['first_s']/span:.2f}%"></i></div><strong>{r['first_s']:.3f} s</strong></div>"""
    speed=section("方案|三轮解码 token/s|中位数|严格超过 16|首段 s|端到端 t/s|总耗时 s|两题检查",stats)
    config=section("方案|专家线程|驻卡专家数|显存峰值 MiB|输入分块|预留 MiB|调度等待 ms|近期槽上限|传输环 MiB",details)
    advice="保留自动配置" if s["recommend"]=="restored" else "建议复核"+LABELS[s["recommend"]]
    top=next((r for r in rows if r["key"]==s["best_first"]),None)
    quick=(f'{LABELS[top["key"]]}的首段中位数为 {top["first_s"]:.3f} 秒，相对恢复默认值变化 {top["first_delta_s"]:+.3f} 秒，相对原服务变化 {top["first_vs_online_s"]:+.3f} 秒。' if top else "没有通过基础答案检查的候选项。")
    fresh=s["fresh"]
    speeds=" / ".join(f"{x:.1f}" for x in fresh["decode"])
    stamp=escape(str(data["records"]["online"]["started"]))
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>InferFit · 专家调度实测</title>
<style>
body{{margin:auto;max-width:1120px;background:#eef3f6;color:#163343;font:16px/1.72 system-ui,sans-serif;padding:3vw;font-variant-numeric:tabular-nums}}
header,section{{background:white;padding:clamp(14px,3vw,32px);border-radius:15px;margin:16px 0}}header{{background:#0f3545;color:white}}
header b{{color:#92e7cc}}h1,h2,p{{margin:.45em 0}}h1{{font-size:clamp(24px,3vw,34px)}}
.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap}}td,th{{padding:11px 9px;text-align:right;border-bottom:1px solid #dce9ec}}
th{{background:#e6f3f1}}tr th:first-child{{text-align:left;position:sticky;left:0}}td b,strong{{color:#007565}}small{{color:#476574}}
.line{{display:grid;grid-template-columns:5em 1fr 6em;gap:8px;align-items:center;margin:8px 0;font-size:14px}}.rail{{background:#edf2f3}}i{{display:block;height:14px;background:#0e8075}}strong{{text-align:right}}
@media print{{body{{padding:0}}section{{break-inside:avoid}}*{{print-color-adjust:exact}}}}
</style><header>INFERFIT　/　0.8　　Strata　　{stamp}
<h1>DeepSeek 专家调度与显存实测</h1>
<p>三轮解码均超过 16 token/s 的候选　<b>{names(s['stable'])}</b><br>
同时缩短两组基线首段等待的达标候选　<b>{names(s['both'])}</b></p><p>{advice}。本报告不会应用参数。</p></header>
<section><h2>持续生成速度</h2>{speed}
<p>每轮输入 2,057 token，输出 512 token，单并发，温度 0。使用三组固定提示，服务报告提示缓存命中为零。首段计入推理文字，解码使用后端计时。各项分别取中位数。</p>
<small>原服务已运行一段时间，恢复默认组与四个候选都从重新加载模型开始。三轮均超过 16 是本次短期标准，无法代表所有输入或长时间并发。</small></section>
<section><h2>首段等待时间</h2>{bars}<p>{quick}</p>
<small>首段等待包括输入处理、调度和第一段生成。等待预算表示允许调度专家的上限，实际耗时随负载变化。</small></section>
<section><h2>默认配置追加验证</h2><p>原服务恢复并完成对照组后，继续测试三条新输入。解码速度为 {speeds} token/s，其中 {fresh['above']}/3 次超过 16，首段等待中位数 {fresh['first_s']:.3f} 秒。基础答案检查{'通过' if fresh['checks'] else '待核查'}。</p><small>三条追加输入均为同类合成提示，使用独立种子。输入内容及模型热状态与主实验不同，不参与候选排名。</small></section>
<section><h2>实测显存与调度参数</h2>{config}
<p>仅候选方案读取同一份只读热点统计。校准请求与计时输入分离，前 40 层中每层最常用的 20 个专家合计占校准调用的 {float(profile["top20_per_layer_pct"]):.1f}%。这是校准分布，不代表实际显存命中率。</p>
<p>驻卡数量来自引擎加载日志，显存峰值为采样值。其余列为调度配置，超过 18 线程时使用 SMT。候选涉及多项参数，无法单独归因。</p>
<small>保持 {escape(data["records"]["online"]["model"])}、每 Token 5 个专家和 262144 上下文配置。检查整数运算及编号提取，仅能发现明显异常。没有做完整能力评测。</small></section>
<section><h2>推荐规则</h2><p>只有基础检查通过、三次均超过 16、首段中位数短于两组基线，且解码速度和首段等待各有至少两次优于恢复默认组，端到端中位速度比两组基线都快 3% 以上，才建议复核对应方案。3% 为经验阈值。</p></section></html>"""
