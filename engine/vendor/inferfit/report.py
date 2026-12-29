"""Standalone dashboard with a restricted export. Raw logs stay in SQLite."""
import json
import os
import tempfile
from pathlib import Path

from .results import latest


def project(entry):
    s, r = entry["spec"], entry["result"]
    tg, pp = r.get("tg", {}), r.get("pp", {})
    record = next((x for x in r.get("records", []) if x.get("n_gen")), {})
    peaks = r["peaks"]
    machine = s["machine"]
    dimms = machine.get("dimms") or []
    memory = ", ".join(" ".join(str(v or "?") for v in (d.get("size"), d.get("type"), d.get("speed")))
                       for d in dimms)
    usable = r["status"] == "ok"
    if not usable:
        tg, pp = {}, {}
    return dict(job=entry["job"][:12], date=entry["finished"][:19],
                batch=s["batch"] or "custom", host=s["host"], card=s["card"], series=s["series"],
                board=(machine.get("board") or {}).get("board_name"), ram=machine.get("ram_gib"),
                memory=memory or None, elapsed=r.get("elapsed_s"),
                cpu=s["machine"]["cpu"], gpu=s["gpu"] or record.get("gpu_info") or "—",
                device=s["device"] or record.get("devices") or "auto",
                backend=record.get("backends") or "—", build=s["binary_sha256"][:10],
                model=s["model"], hash=s["sha256"][:12], depth=s["depth"], layers=s["layers"],
                offload=r.get("offloaded"), threads=record.get("n_threads") or s["threads"],
                repeats=s["repeats"], status=r["status"], median=tg.get("median") is not None,
                tg=tg.get("median") or tg.get("average"), cv=tg.get("cv"),
                pp=pp.get("median") or pp.get("average"),
                **{k: peaks.get(k) for k in (
                    "ram_mib", "swap_mib", "temp_c", "power_w", "vram_mib", "pcie_gen",
                    "pcie_gt_s", "pcie_width", "rx_mb_s", "tx_mb_s")})


MARKER = "<!doctype html><!-- InferFit Bench 0.3 -->"


def check_output(out):
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() != ".html" or out.is_symlink():
        raise ValueError("Choose a regular .html report path")
    if out.exists():
        with out.open("rb") as existing:
            if existing.read(len(MARKER)) != MARKER.encode():
                raise ValueError("Refusing to overwrite a non-InferFit file")


def export(paths, out, target):
    check_output(out)
    rows = [project(entry) for entry in latest(paths)]
    if not rows:
        raise ValueError("No results in database")
    payload = json.dumps(dict(target=target, rows=rows), allow_nan=False).replace("<", r"\u003c")
    from .i18n import LANG
    template = EN_TEMPLATE if LANG.get()=="en" else TEMPLATE
    html = MARKER + template.replace("__PAYLOAD__", payload)
    with tempfile.NamedTemporaryFile(dir=out.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_text(html, encoding="utf-8")
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


TEMPLATE = r"""
<html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'none'">
<title>InferFit Bench · 本地测试报告</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f5f7;color:#132b39;font:14px/1.55 system-ui,sans-serif}
main,header>div{max-width:1340px;margin:auto;padding:0 4%}
header{background:#112e3a;color:white;padding:22px 0}header b{font-size:20px;letter-spacing:.3px}
header em{color:#6de1c6;font-style:normal}header span{float:right;font:12px monospace;padding-top:10px}
h1{font-size:26px;margin:27px 0 5px}h2{font-size:17px;margin:0 0 15px}
p{color:#506778;margin:4px 0 16px}section{background:white;border:1px solid #dce3e7;border-radius:14px;padding:20px;margin:16px 0}
.filters{display:flex;gap:12px;flex-wrap:wrap;align-items:end}label{flex:1;min-width:118px;font-size:12px;color:#536979}
select,input,button{width:100%;padding:10px;border-radius:7px;border:1px solid #ccdade;background:white;color:#153343;margin-top:5px}
button{cursor:pointer;width:auto;background:#173c4c;color:white;padding:10px 18px}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.stats div{padding:16px 18px;background:white;border:1px solid #dde5e8;border-radius:12px;color:#526a78}
.stats b{display:block;color:#143544;font-size:26px;font-variant-numeric:tabular-nums}
.bar{display:grid;grid-template-columns:minmax(190px,31%) 1fr 70px;align-items:center;gap:12px;margin:14px 0}
.bar strong{text-align:right;font:600 15px monospace}.bar small{display:block;color:#627782;overflow-wrap:anywhere}
.track{position:relative;height:15px;background:#f0f3f5;border-radius:4px}
.track div{height:100%;background:#52769a;border-radius:4px}.track i{position:absolute;border-left:2px dashed #aa5a1d;top:-4px;height:23px}
.scroll{overflow:auto;max-height:550px}table{border-collapse:collapse;width:100%;white-space:nowrap;font-variant-numeric:tabular-nums}
td,th{padding:10px 12px;border-bottom:1px solid #e5ebee;text-align:right;font-size:13px}
th{background:#edf3f5;position:sticky;top:0}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:#f5f9fa}th:first-child{z-index:1}
.stats b.bad{color:#b34326}tr:hover td{background:#eff9f7}.bad{color:#b34326}.good{color:#00745e}
footer{color:#577081;font-size:12px;padding:8px 0 36px}
@media(max-width:680px){.stats{grid-template-columns:1fr 1fr}.bar{grid-template-columns:1fr 64px;gap:4px}.track{grid-row:2;grid-column:1/3}section{padding:14px}header span{display:none}}
</style>
<header><div><b>InferFit <em>Bench</em></b><span>0.9 &nbsp; / &nbsp; OFFLINE REPORT</span></div></header>
<main><h1>本地推理性能对比</h1><p>按模型和预填充深度比较生成速度。橙色虚线为速度目标，绿色条表示达到目标。</p>
<section class="filters">
<label style="flex:2;min-width:205px">模型与摘要<select id="model"></select></label>
<label>深度 · token<select id="depth"></select></label><label>主机<select id="host"></select></label>
<label>显卡<select id="card"></select></label><label>目标 · tok/s<input type="number" id="target" min="0.01" step="any"></label>
<button id="reset">重置</button></section>
<div class="stats"><div>可用结果 / 筛选总数<b id="count"></b></div><div>达到速度目标<b id="met"></b></div>
<div>最高生成 · tok/s<b id="max"></b></div><div>失败记录<b class="bad" id="failed"></b></div></div>
<section><h2>生成速度 · TG128</h2><p id="scope"></p><div id="plot"></div></section>
<section><h2>运行明细</h2><p>速率优先取中位数，缺少单次样本时标为均值。CV 为生成速度的变异系数。横向滚动查看硬件与构建信息。</p>
<div class="scroll"><table><thead><tr id="head"></tr></thead><tbody id="body"></tbody></table></div></section>
<footer>PP512 与 TG128 独立测量。功耗、温度、内存、显存和 PCIe 流量均为运行期间的采样峰值，RAM、交换空间和显存为整机或整卡占用。缺测显示 —。请求层数不保证实际放置。实际层数为 — 时，设备放置尚未核实。速度达标不代表回答质量或长期稳定性通过验证。报告含设备标签和文件名，分享前请复核。</footer></main>
<script>
const data=__PAYLOAD__, rows=data.rows, el=id=>document.getElementById(id);
const add=(parent,tag,text,cls)=>{let n=document.createElement(tag);if(text!=null)n.textContent=String(text);if(cls)n.className=cls;parent.append(n);return n};
const fmt=(n,d=2)=>n==null?'—':Number(n).toFixed(d);
const fields=['model','depth','host','card'];
const val=(r,k)=>String(k==='model'?r.model+' · '+r.hash:r[k]);
for(const key of fields){
 const values=[...new Set(rows.map(r=>val(r,key)))].sort((a,b)=>a.localeCompare(b,undefined,{numeric:true}));
 add(el(key),'option','全部').value='';
 for(const v of values)add(el(key),'option',v).value=v;
 el(key).onchange=draw;
}
el('target').value=data.target;el('target').oninput=draw;
el('reset').onclick=()=>{for(const k of fields)el(k).value='';el('target').value=data.target;draw()};
for(const h of ['主机 / 卡号','批次','运行标记','状态','TG128','统计','CV','PP512','预填充','请求层','实际层','线程','重复','显存 MiB','整机 RAM MiB','交换 MiB','温度 °C','功耗 W','PCIe 代际','GT/s','通道数','RX MB/s','TX MB/s','模型','文件摘要','GPU','CPU','主板','内存 GiB','内存条与配置速率','耗时 s','设备','后端','程序摘要','UTC','任务'])add(el('head'),'th',h);
function draw(){
 const target=Number(el('target').value)>0?Number(el('target').value):data.target;
 const filtered=rows.filter(r=>fields.every(k=>!el(k).value||val(r,k)===el(k).value)).sort((a,b)=>(b.tg||0)-(a.tg||0));
 const ok=filtered.filter(r=>r.status==='ok'),best=ok[0]?.tg,scale=Math.max(target,best||0)*1.08;
 el('count').textContent=ok.length+' / '+filtered.length;el('max').textContent=fmt(best);
 el('met').textContent=ok.filter(r=>r.tg>=target).length;el('failed').textContent=filtered.length-ok.length;
 const mixed=new Set(ok.map(r=>[r.hash,r.depth,r.build,r.threads,r.backend].join('/'))).size>1;
 const unseen=ok.filter(r=>r.layers>0&&!r.offload).length;
 el('scope').textContent=(unseen?unseen+' 组缺少实际卸载层数，请核对日志。':'')+(mixed?'包含不同模型、深度或运行环境，不能直接归因于显卡。':'')+'显示当前筛选下最快的 12 组，全部结果见下表。';
 const plot=el('plot');plot.replaceChildren();if(!ok.length)add(plot,'p','没有符合筛选条件的成功记录。');
 for(const r of ok.slice(0,12)){
  const row=add(plot,'div',null,'bar'),label=add(row,'div',r.host+' / '+r.card+' · '+r.batch+' · '+r.series);
  add(label,'small',r.model+' · '+r.layers+' 层 · d'+r.depth);
  const track=add(row,'div',null,'track'),bar=add(track,'div');
  bar.style.width=100*r.tg/scale+'%';if(r.tg>=target)bar.style.background='#128474';
  add(track,'i').style.left=100*target/scale+'%';add(row,'strong',fmt(r.tg));
 }
 const body=el('body');body.replaceChildren();
 for(const r of filtered){
  const tr=add(body,'tr');
  const cells=[r.host+' / '+r.card,r.batch,r.series,r.status,fmt(r.tg),r.tg?(r.median?'中位':'均值'):'—',r.cv==null?'—':fmt(r.cv*100,1)+'%',fmt(r.pp),r.depth,r.layers,r.offload,r.threads,r.repeats,...['vram_mib','ram_mib','swap_mib','temp_c','power_w'].map(k=>fmt(r[k],1)),r.pcie_gen,r.pcie_gt_s,r.pcie_width,r.rx_mb_s,r.tx_mb_s,r.model,r.hash,r.gpu,r.cpu,r.board,fmt(r.ram,1),r.memory,fmt(r.elapsed,1),r.device,r.backend,r.build,r.date,r.job];
  cells.forEach((v,i)=>add(tr,'td',v??'—',i===3&&r.status!=='ok'?'bad':i===4&&r.tg>=target?'good':''));
 }
}
draw()
</script></html>"""


# Translate only fixed template text, never the JSON payload or user labels.
EN_TEMPLATE = TEMPLATE
for source, translation in {
    "PP512 与 TG128 独立测量。功耗、温度、内存、显存和 PCIe 流量均为运行期间的采样峰值，RAM、交换空间和显存为整机或整卡占用。缺测显示 —。请求层数不保证实际放置。实际层数为 — 时，设备放置尚未核实。速度达标不代表回答质量或长期稳定性通过验证。报告含设备标签和文件名，分享前请复核。": "PP512 and TG128 are separate measurements. Power, temperature, memory, VRAM and PCIe are sampled peaks and can include other processes. A dash indicates missing data or unverified placement. Check quality and repeatability separately. Review device labels and filenames before sharing.",
    "速率优先取中位数，缺少单次样本时标为均值。CV 为生成速度的变异系数。横向滚动查看硬件与构建信息。": "Rates use medians where available. CV is the coefficient of variation for decode. Scroll horizontally for hardware and build details.",
    "按模型和预填充深度比较生成速度。橙色虚线为速度目标，绿色条表示达到目标。": "Compare decode speed by model and prompt depth. The orange marker is the target. Green bars meet it.",
    "包含不同模型、深度或运行环境，不能直接归因于显卡。": "Models, depths or runtime settings differ. ",
    "显示当前筛选下最快的 12 组，全部结果见下表。": "Showing the fastest 12 matches. See the table for all runs.",
    " 组缺少实际卸载层数，请核对日志。": " runs lack verified offload counts. Check logs. ",
    "没有符合筛选条件的成功记录。": "No successful runs match the filters.",
    "lang=\"zh-CN\"": "lang=\"en\"",
    "最高生成 · tok/s": "Top decode · tok/s",
    "生成速度 · TG128": "Decode · TG128",
    "可用结果 / 筛选总数": "Valid / Selected",
    "深度 · token": "Depth · tokens",
    "目标 · tok/s": "Target · tok/s",
    "整机 RAM MiB": "RAM MiB",
    "本地推理性能对比": "Local inference comparison",
    "内存条与配置速率": "DIMMs and speed",
    "主机 / 卡号": "Host / Card",
    "PCIe 代际": "PCIe Gen",
    "本地测试报告": "Local benchmark report",
    "达到速度目标": "At target",
    " 层 · d": " layers · d",
    "显存 MiB": "VRAM MiB",
    "交换 MiB": "Swap MiB",
    "内存 GiB": "Memory GiB",
    "模型与摘要": "Model and hash",
    "温度 °C": "Temperature °C",
    "失败记录": "Failures",
    "运行明细": "Runs",
    "运行标记": "Series",
    "功耗 W": "Power W",
    "文件摘要": "Model hash",
    "耗时 s": "Time s",
    "程序摘要": "Build hash",
    "预填充": "Depth",
    "请求层": "Requested layers",
    "实际层": "Actual layers",
    "通道数": "Lanes",
    "重置": "Reset",
    "全部": "All",
    "中位": "Median",
    "均值": "Mean",
    "显卡": "GPU",
    "主机": "Host",
    "批次": "Batch",
    "状态": "Status",
    "统计": "Statistic",
    "线程": "Threads",
    "重复": "Repeats",
    "模型": "Model",
    "主板": "Board",
    "设备": "Device",
    "后端": "Backend",
    "任务": "Job"
}.items():
    EN_TEMPLATE = EN_TEMPLATE.replace(source, translation)
