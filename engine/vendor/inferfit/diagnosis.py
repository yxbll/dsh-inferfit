"""Offline and live analysis for the Strata single-stream benchmark."""
from html import escape
from .custom import label as size_label
from .localize import phases, link_limit, number
from math import isfinite
from statistics import mean, median


def positive(x):
    return type(x) in (int, float) and isfinite(x) and x > 0


def analyze(data):
    groups = []
    accepted = []
    for target, limit, _ in data["plan"]:
        rows = []
        seen = set()
        for r in data["rows"]:
            if r.get("target") != target or r.get("status") != "ok":
                continue
            actual=r.get("completion_tokens")
            early=(data.get("custom",{}).get("kind")=="prompt" and r.get("finish")=="stop"
                   and positive(actual) and actual<limit and positive(r.get("prompt_tokens")))
            if (actual!=limit and not early) or r.get("repeat") in seen:
                continue
            n = r.get("prompt_tokens")
            if target and (not positive(n) or abs(n-target) > target*.05):
                continue
            t, f = r.get("elapsed_to_last_s"), r.get("first_text_ms")
            if not positive(t) or not positive(f) or f/1000 > t:
                continue
            rows.append(r)
            seen.add(r.get("repeat"))
        if not rows:
            continue
        accepted.extend(rows)
        first = mean(r["first_text_ms"] for r in rows)/1000
        total = mean(r["elapsed_to_last_s"] for r in rows)
        first = min(first,total)  # avoid a negative tail from floating point averaging
        speeds = [r["server_decode_tps"] for r in rows if positive(r.get("server_decode_tps"))]
        cached = [r["cached_tokens"] for r in rows if type(r.get("cached_tokens")) is int]
        groups.append(dict(target=target, output=limit, n=len(rows), first_s=first,
                           after_s=total-first, total_s=total, first_pct=100*first/total,
                           decode_median=median(speeds) if speeds else None, decode_n=len(speeds),
                           cache_known=len(cached), cache_hits=sum(c>0 for c in cached)))
    comparable = sorted((g for g in groups if g["target"] and g["n"] >= 3),
                        key=lambda g:g["target"])
    result = dict(groups=groups, comparison=None, peaks={}, warnings=[])
    if len(comparable) >= 2:
        lo, hi = comparable[0], comparable[-1]
        dt = hi["total_s"]-lo["total_s"]
        df = hi["first_s"]-lo["first_s"]
        stage = "unclear"
        if dt > .05*lo["total_s"]:
            stage = "first" if df >= .6*dt else "after" if df <= .4*dt else "mixed"
        result["comparison"] = dict(low=lo["target"], high=hi["target"], stage=stage,
                                    extra_s=dt, extra_first_s=df, extra_after_s=dt-df,
                                    first_share_pct=100*df/dt if stage!="unclear" else None)
        if any(g["cache_hits"] or g["cache_known"] < g["n"] for g in (lo,hi)):
            result["warnings"].append("对比档存在缓存命中或缺少缓存记录，复测时请统一缓存条件。")
    for key in ("vram_mib","ram_mib","swap_mib","power_w","temp_c","rx_mb_s","tx_mb_s"):
        values = [r.get("peaks",{}).get(key) for r in accepted]
        result["peaks"][key] = max((x for x in values if positive(x) or x==0), default=None)
    # Preserve the original sensor trace. Filter impossible link values only in analysis.
    for key in ("rx_mb_s","tx_mb_s"):
        rates, rejected = [], []
        for row in accepted:
            if not row.get("timeline"):
                peak = row.get("peaks",{}).get(key)
                if number(peak):
                    rates.append(peak)
                continue
            for point in row["timeline"]:
                limit = link_limit(point)
                value = point.get(key)
                if number(value):
                    (rejected if limit and value > limit else rates).append(value)
        result["peaks"][key] = max(rates,default=None)
        if rejected:
            label = key[:2].upper()
            result["warnings"].append(f"PCIe {label} 有 {len(rejected)} 个读数超过链路理论上限，最高 {max(rejected):,.1f} MB/s。原始数据保留，峰值和分阶段统计已排除异常值。")
    cards = [g for g in data.get("hardware",{}).get("gpus",[])
             if "index" in g]
    peak = result["peaks"]["vram_mib"]
    if len(cards)==1 and positive(cards[0].get("total_gib")) and positive(peak):
        capacity = cards[0]["total_gib"]*1024
        result["vram_pct"] = 100*peak/capacity
        if peak >= .95*capacity:
            result["warnings"].append(f"显存峰值 {peak:,.0f} / {capacity:,.0f} MiB，余量较小。请核对后端预分配、KV 缓存和卸载配置。")
    if data.get("custom",{}).get("kind")=="prompt":
        result["literal"]=True
    result['hardware'] = phases(accepted, data.get('copy_benchmark'))
    return result


def panel(a):
    c = a["comparison"]
    title = "可比数据不足"
    detail = "至少需要两个长提示档，每档三轮有效计时。"
    advice = "补齐有效轮次后再比较。"
    if c:
        title, advice = {
            "first": ("新增耗时主要在首段返回前", "先缩短输入或精简检索内容，再固定输出长度复测首段延迟。"),
            "after": ("新增耗时主要在首段返回后", "固定输入，分档调整输出长度，核对服务端解码速度。"),
            "mixed": ("两个阶段的耗时均有增加", "分别固定输入和输出长度复测，观察两个阶段的变化。"),
            "unclear": ("未观察到超过 5% 的总耗时增长", "可用独立轮次确认结果是否稳定。")
        }[c["stage"]]
        detail = (f'{size_label(c["low"])} → {size_label(c["high"])}，平均总耗时变化 {c["extra_s"]:+.2f} 秒。'
                  f'首段前 {c["extra_first_s"]:+.2f} 秒，首段后 {c["extra_after_s"]:+.2f} 秒。')
    if not c and len(a["groups"])==1:
        item=a["groups"][0]
        title="自填提示词" if a.get("literal") else "单档耗时"
        detail=f'有效计时 {item["n"]} 轮，平均总耗时 {item["total_s"]:.2f} 秒。'
        advice="同一提示重复提交时，服务可能复用缓存。" if a.get("literal") else "增加输入档位可比较长度对延迟的影响。"
    scale = max((g["total_s"] for g in a["groups"]), default=1)
    bars = []
    for g in a["groups"]:
        if not g["target"] and not a.get("literal"):
            continue
        bars.append(f"""<div class="line"><b>{size_label(g['target'],"原文")}</b><div class="track">
        <i style="width:{100*g['first_s']/scale:.4f}%"></i><i style="width:{100*g['after_s']/scale:.4f}%"></i></div>
        <span>{g['first_s']:.2f} + {g['after_s']:.2f} s</span></div>""")
    labels = dict(power_w="功耗 W",temp_c="温度 °C",rx_mb_s="PCIe RX MB/s",tx_mb_s="TX MB/s",
                  ram_mib="内存 MiB",swap_mib="交换 MiB",vram_mib="显存 MiB")
    sensors = "　·　".join(f"{labels[k]} {v:,.1f}" for k,v in a["peaks"].items() if v is not None)
    notes = "".join(f"<p>{escape(w)}</p>" for w in a["warnings"])
    return f"""<style>.diag{{padding:1.5em}}.diag h2{{margin:0}}.line{{display:grid;grid-template-columns:5em 1fr 9em;align-items:center;gap:8px;margin:10px 0;font-variant-numeric:tabular-nums}}
    .line span{{text-align:right;font-size:14px}}.track{{display:flex;background:#edf3f5;border-radius:4px;overflow:hidden}}
    .track i{{height:16px;background:#00796d}}.track i+i{{background:#ba650d}}</style>
    <section class="diag"><header>瓶颈分析 · v0.5</header><h2>{title}</h2><p>{detail}</p>
    <b style="color:#00796d">■ 首段前</b>　<b style="color:#a05206">■ 首段后</b>　每档平均秒数
    {''.join(bars)}<p>{advice}</p>{notes}<p>有效轮次采样峰值　{sensors or '暂无采样'}</p>
    <small>首段前包含排队、输入处理及首段生成。首段后计至最后一段文本。各阶段按同一批请求取均值，表格另列中位数。
    总耗时增长超过 5% 时，按新增秒数占比 ≥60% 标记主要阶段。整机和整卡峰值无法证明限频、PCIe 饱和或 CPU 瓶颈。</small></section>"""
