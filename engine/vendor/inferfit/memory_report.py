"""Portable self-contained report for the InferFit memory probe."""
from html import escape
from statistics import median


def render(d):
    s=d["summary"]
    t=s["theoretical"]
    def fmt(v):
        return "—" if v is None else str(v)
    def row(*items):
        return "<tr>"+"".join("<td>"+escape(fmt(x))+"</td>" for x in items)+"</tr>"
    def grid(cols,rows):
        return '<div class="scroller"><table><thead><tr>'+''.join("<th>"+i+"</th>" for i in cols.split("|"))+"</tr></thead><tbody>"+rows+"</tbody></table></div>"
    fw=grid("插槽|类型|GiB|Rank|Speed · MT/s|Configured · MT/s","".join(
        row(x.get("locator"),x.get("type"),x["size"]/2**30,x.get("rank"),x.get("speed_mts"),
            x.get("configured_speed_mts")) for x in d["firmware"]))
    topology=grid("控制器|通道与插槽|GiB|类型|可纠正错误|不可纠正错误","".join(
        row(x["controller"],x["location"],x["mib"]/1024,x["kind"],x["ce"],x["ue"]) for x in d["edac_after"]))
    data=grid("线程|读取 A|读取 B|读取汇总|写入|复制|Triad","".join(
        row(x["threads"],*(f"{v:.2f}" for v in x["read_runs"]),
            *(f"{x[k]:.2f}" for k in ("read","write","copy","triad"))) for x in s["table"]))
    bars=""
    for x in s["table"]:
        width=100*x["read"]/max(s["read"],t or 0)
        mark="best" if x["threads"]==s["best_threads"] else ""
        bars+=f'<div class="bar {mark}"><span>{int(x["threads"])} 线程</span><div><i style="width:{width:.2f}%"></i></div><b>{x["read"]:.2f}</b></div>'
    verdict="四个内存通道均有内存" if s["channels"]==4 else f'EDAC 识别到 {s["channels"]} 个已装内存的通道'
    if not s["channels"]:
        verdict="内核未提供可用的 EDAC 通道记录"
        topology="<p>通道数未知。固件插槽和实测带宽可用于交叉判断。</p>"
    rate=f'固件配置 {int(s["speed"])} MT/s，按每通道 64 位有效数据计算，理论带宽 {t:.2f} GB/s，实测达到 {s["achieved"]:.1f}%。' if t else "缺少一致的配置速率或通道信息，无法计算利用率。"
    if s["above_three"]:
        rate+=f'两组的最佳读取中位数均超过同速三通道上限 {s["speed"]*8*3/1000:.2f} GB/s，支持四通道在工作。'
    ref=d.get("reference_mts")
    if type(ref) is int and ref>0 and s["channels"]:
        theory=ref*8*s["channels"]/1000
        rate+=f' 对照速率 {ref} MT/s，理论值为 {theory:.2f} GB/s，达到 {s["read"]/theory*100:.1f}%。'
    latency=grid("轮次|每个数组|方向|随机延迟|可用内存 MiB 前 → 后|可用交换 MiB 前 → 后","".join(
        row("AB"[i],str(r["array_mib"])+" MiB","递减" if r["descending"] else "递增",
            f'{median(r["latency_ns"]):.2f} ns',*(f'{r["before"].get(k)} → {r["after"].get(k)}' for k in ("MemAvailable","SwapFree")))
        for i,r in enumerate(d["runs"])))
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>InferFit · 内存子系统实测</title>
<style>
body{{background:#edf3f4;color:#163341;margin:0 auto;max-width:1020px;padding:4vw;font:16px/1.7 system-ui,sans-serif;font-variant-numeric:tabular-nums}}
section,header{{padding:clamp(16px,3vw,34px);margin:20px 0;background:white;border-radius:14px}}
header{{background:#103948;color:white}}h1,h2,p{{margin:.5em 0}}header b{{color:#84ebd4;font-size:1.7em}}
small{{color:#50707c}}.bar{{display:grid;grid-template-columns:64px 1fr 60px;align-items:center;gap:12px;margin:8px 0;font-size:14px}}
.bar div{{background:#ecf2f4}}i{{display:block;height:16px;background:#107e76}}.best i{{background:#c97918}}.bar b{{text-align:right}}
.scroller{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;text-align:right;font-size:14px}}
td,th{{padding:9px;white-space:nowrap;border-bottom:1px solid #dce9ea}}th{{background:#e5f4f1;color:#084e51}}td:first-child,th:first-child{{text-align:left}}
@media print{{section{{break-inside:avoid}}body{{padding:0}}*{{print-color-adjust:exact}}}}
</style>
<header>INFERFIT　/　{escape(str(d.get("version") or "—"))}　　{escape(str(d.get("cpu","CPU")))}　　{escape(str(d["started"]))}
<h1>{verdict}</h1><b>{s["read"]:.2f} GB/s</b>　最佳连续读取 · {int(s["best_threads"])} 线程<p>{rate}</p></header>
<section><h2>读取带宽随线程数的变化</h2><p>从 {int(s["near_threads"])} 线程起首次达到最佳读取带宽的 95%。橙色为最佳档，单位 GB/s。</p>{bars}
<small>优先使用独立物理核心，每个可用物理核心分配一次后再使用同核的其余线程。内存微基准的最佳线程数不能直接套用到模型推理。</small></section>
<section><h2>内存配置</h2>{fw}<p>Speed 与 Configured 来自固件记录。Configured 表示固件报告的配置速率，未经实时频率计验证。不同的 Speed 值不足以判定哪条内存限制了速率。</p>
<h2>内核识别的物理通道</h2>{topology}<p>按控制器和通道号组合去重。此表与上方固件表独立读取，未假定两表顺序对应。错误计数来自测试结束时的 EDAC 记录。</p>
<small>没有取得各通道独立流量计数，无法判断各通道负载是否完全均衡。</small></section>
<section><h2>带宽明细 · GB/s</h2>{data}<p>每档预热一次，正式测七次，每次遍历两遍。A 和 B 各取中位数，汇总取两者中点。读取、写入、复制、Triad 每个双精度元素分别按 8、8、16、24 字节计，写入使用非临时存储。</p>
<h2>随机访问与内存余量</h2>{latency}
<small>随机访问使用单线程依赖指针链，每 64 字节一个节点，五轮取中位数，包含地址转换开销。所有测试为独立工作负载，未测 Strata 实时带宽占用。</small></section></html>"""
