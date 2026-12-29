"""Phase summaries use one vote per request, independent of duration."""
from html import escape
from .custom import label as size_label
from math import isfinite
from statistics import median, mean

METRICS = {"cpu_pct":"CPU %","busy_core_pct":"最忙逻辑 CPU %","gpu_pct":"GPU %",
           "memory_active_pct":"显存活动 %","sm_mhz":"SM MHz","power_w":"W","temp_c":"°C",
           "rx_mb_s":"RX MB/s","tx_mb_s":"TX MB/s","pcie_pct":"链路参考 %",
           "power_cap":"功耗限制 %","thermal":"温控 %","power_brake":"外部制动 %"}
EVENTS = {"power_cap","thermal","power_brake"}
RULES = {
    "thermal": (1,"驱动报告温控降频，检查散热并在冷机状态复测。"),
    "power_brake": (1,"驱动报告外部功率制动，核对平台供电和管理策略。"),
    "power_cap": (25,"功耗限制反复生效，对照 SM 频率与生成速度复测。"),
    "pcie_pct": (75,"PCIe 单向流量较高，固定输入后对比不同卸载配置。"),
    "cpu_pct": (85,"整机 CPU 负载较高，排除后台任务后分档测试线程数。"),
    "busy_core_pct": (95,"至少一个逻辑 CPU 经常繁忙，检查推理线程分布与后台任务。"),
    "gpu_pct": (90,"GPU 活动时间较长，结合显存活动和卸载配置做对照测试。"),
    "memory_active_pct": (85,"显存读写活动频繁，可对照不同 KV 缓存配置。")
}


def number(x):
    return type(x) in (float,int) and isfinite(x) and x >= 0


def link_limit(s):
    lane = {1:250,2:500,3:8000*128/130/8,4:16000*128/130/8,
            5:32000*128/130/8}.get(s.get("pcie_gen"))
    width = s.get("pcie_width")
    return lane*width if lane and width in (1,2,4,8,16,32) else None


def metrics(s):
    m = {k:s[k] for k in METRICS if k in s and number(s[k])}
    limit = link_limit(s)
    if limit:
        for k in ("rx_mb_s","tx_mb_s"):
            if m.get(k,0) > limit:
                del m[k]
        if "rx_mb_s" in m and "tx_mb_s" in m:
            m["pcie_pct"] = 100*max(m["rx_mb_s"],m["tx_mb_s"])/limit
    return m


def phases(rows, copy):
    parts = {}
    for r in rows:
        split, end = r["first_text_ms"]/1000, r["elapsed_to_last_s"]
        for phase, left, right in (("before",0,split),("after",split,end)):
            samples = [metrics(s) for s in r.get("timeline",[])
                       if number(s.get("start_s")) and number(s.get("end_s"))
                       and left <= s["start_s"] < s["end_s"] <= right]
            if samples:
                parts.setdefault((r["target"],phase),[]).append(samples)
    groups = []
    for (target,phase), runs in sorted(parts.items(),key=lambda p:(p[0][0],p[0][1]=="after")):
        stats, signals = {}, []
        for k in METRICS:
            batches = [[s[k] for s in run if k in s] for run in runs]
            values = [100*mean(v) if k in EVENTS else median(v) for v in batches if len(v)>=3]
            if not values:
                continue
            stats[k] = dict(n=len(values),value=round(median(values),2))
            if k in RULES and len(values)>=3:
                threshold, note = RULES[k]
                hits = sum(v>=threshold for v in values)
                if hits > len(values)/2:
                    signals.append(dict(metric=k,hits=hits,n=len(values),note=note))
        groups.append(dict(target=target,phase=phase,samples=sum(map(len,runs)),
                           stats=stats,signals=signals))
    return dict(groups=groups,copy=copy)


def compare(current, baseline):
    if current.get("custom")!=baseline.get("custom") or current.get("custom",{}).get("kind")=="prompt":
        raise ValueError("Custom settings differ or prompt identity cannot be verified")
    if current.get("plan") != baseline.get("plan"):
        raise ValueError("两份报告的测试计划不同，请使用相同输入档位和输出长度")
    if current.get("model") != baseline.get("model") or not current.get("model"):
        raise ValueError("基线和当前报告的模型 ID 不一致或缺失")
    old = {g["target"]:g for g in baseline["analysis"]["groups"]}
    changes = []
    for g in current["analysis"]["groups"]:
        b = old.get(g["target"])
        if not b or min(b["n"],g["n"]) < 3 or not g["target"]:
            continue
        row = {"target":g["target"]}
        for k in ("first_s","total_s","decode_median"):
            if k=="decode_median" and min(b["decode_n"],g["decode_n"])<3:
                continue
            if b[k]:
                row[k] = 100*(g[k]/b[k]-1)
        row["cache_warning"] = any(v["cache_hits"] or v["cache_known"]<v["n"] for v in (b,g))
        changes.append(row)
    return dict(started=baseline["started"],changes=changes)


def render(a):
    hw = a["hardware"]
    lines = []
    notes = []
    for g in hw["groups"]:
        name = (size_label(g["target"],"原文" if a.get("literal") else "短提示")) + (" · 首段前" if g["phase"]=="before" else " · 首段后")
        cells = []
        for k in METRICS:
            stat = g["stats"].get(k)
            css = "hit" if any(s["metric"]==k for s in g["signals"]) else ""
            cells.append(f'<td class="{css}" title="{stat["n"]} 轮">{stat["value"]:,.1f}</td>' if stat else "<td>—</td>")
        lines.append(f'<tr><td>{name}</td><td>{g["samples"]}</td>{"".join(cells)}</tr>')
        for signal in g["signals"]:
            notes.append(f'<li><b>{name}</b>　{signal["hits"]}/{signal["n"]} 轮　{signal["note"]}</li>')
    title = """<style>
    .hardware td:first-child,.hardware th:first-child{position:sticky;left:0;z-index:1}
    .hardware td:first-child{background:#f4faf9}
    .hardware td{font-variant-numeric:tabular-nums}
    .hardware li{margin:.4em 0}.hardware b{color:#005949}
    .hardware .hit{background:#fff1d9;color:#8a4304;font-weight:700}
    </style><section class="diag hardware"><header>硬件定位 · v0.5</header>"""
    if not lines:
        title += "<p>没有可用的分阶段采样。旧版峰值无法还原负载变化，请用 v0.5 重新测量。</p>"
    else:
        headings = "".join(f"<th>{v}</th>" for v in METRICS.values())
        title += ('<h2>重复出现的负载信号</h2>' +
                  ('<ul>'+"".join(notes)+'</ul>' if notes else '<p>暂无满足重复性要求的信号。请检查样本量和缺失指标。</p>') +
                  '<p>橙色单元格表示多轮达到提示阈值。可横向滚动查看完整指标。</p><div style="overflow:auto"><table><tr><th>阶段</th><th>采样数</th>'+headings+
                  '</tr>'+"".join(lines)+'</table></div><p>按首次收到文本划分，跨界样本舍弃。每轮至少 3 个读数，先取轮内中位数，限制事件取生效样本占比，再取各轮中位数。— 表示数据不足。'
                  '至少 3 轮且过半触发才提示。GPU 和显存活动率表示忙碌时间占比，链路参考值按单向短时吞吐估算。整机采样包含其他进程，不能单独证明性能根因。</p>')
    if hw.get("copy"):
        c = hw["copy"]
        title += (f'<p>单线程内存复制 · 64 MiB × 5　<b>{c["gb_s"]:.2f} GB/s</b>　仅供同机对照，受缓存影响。</p>'
                  if number(c.get("gb_s")) else '<p>内存复制基准未完成。</p>')
    if "baseline" in a:
        b = a["baseline"]
        title += f'<h2>与基线对比</h2><p>{escape(str(b["started"]))}　负值表示耗时缩短或速度下降。请确认同名模型权重和其他条件一致。</p>'
        for row in b["changes"]:
            speed = f'{row["decode_median"]:+.1f}%' if "decode_median" in row else "—"
            note = "　缓存条件待核对" if row["cache_warning"] else ""
            title += f'<p><b>{size_label(row["target"])}</b>　首段 {row["first_s"]:+.1f}%　总耗时 {row["total_s"]:+.1f}%　解码速度 {speed}{note}</p>'
        if not b["changes"]:
            title += "<p>没有共同满足至少 3 轮有效计时的长提示档。</p>"
    return title+"</section>"
