"""Two static, keyboard-switchable report views. Never translate measured values."""
from html import escape
from statistics import median

from .i18n import LANG
from . import __version__


def fmt(x, digits=2):
    return f"{x:,.{digits}f}" if type(x) in (int,float) else "—"


def table(columns, rows):
    heads="".join(f"<th>{escape(h)}</th>" for h in columns.split("|"))
    body="".join("<tr>"+"".join(f"<td>{escape(str(v))}</td>" for v in row)+"</tr>" for row in rows)
    return f'<div class="pan"><table><thead><tr>{heads}</tr></thead><tbody>{body}</tbody></table></div>'


def block(title,body):
    return f"<section><h2>{escape(title)}</h2>{body}</section>"


def language_page(zh, en):
    """Keep the existing Chinese report and its styles; add an offline English view."""
    head,sep,body=zh.partition("</style>")
    if not sep:
        raise ValueError("Missing report stylesheet")
    body=body.rsplit("</html>",1)[0]
    lang=LANG.get()
    if lang=="en":
        head=head.replace('lang=zh-CN','lang=en').replace('lang="zh-CN"','lang="en"')
        start=head.index("<title>")
        head=head[:start]+"<title>InferFit | Benchmark report</title>"+head[head.index("</title>")+8:]
    css="""<style>
    .languages{display:inline-flex;gap:6px;align-items:center;margin-bottom:14px}
    .languages label{cursor:pointer;border-radius:7px;padding:6px 13px;background:#dbe8ec;color:#173747}
    .pick{position:absolute;width:1px;height:1px;opacity:0}
    #cn:checked~.languages [for=cn],#en:checked~.languages [for=en]{background:#06675c;color:white}
    #cn:focus-visible~.languages [for=cn],#en:focus-visible~.languages [for=en]{outline:3px solid #d98220}
    #cn:checked~.english,#en:checked~.chinese{display:none}
    .english,.native{font:16px/1.6 system-ui,sans-serif;color:#163747}
    .english section,.native section{padding:clamp(15px,2.6vw,29px);background:white;border-radius:14px;margin:18px 0}
    .english h2,.native h2{font-size:20px;margin:0 0 12px}
    .english header,.native header{padding:24px;background:#103948;color:white;border-radius:14px;letter-spacing:0}
    .pan{overflow:auto}.pan table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
    .pan td,.pan th{padding:10px;text-align:right;white-space:nowrap;border-bottom:1px solid #dce8e9}
    .pan th{background:#dff3ef;color:#124742}.pan th:first-child,.pan td:first-child{text-align:left}
    .pan td:first-child{color:#00685e;font-weight:bold}
    @media print{.languages{display:none}}
    </style>"""
    select=(f'<input class="pick" type="radio" name="language" id="cn" {"checked" if lang=="zh-CN" else ""}>'
            f'<input class="pick" type="radio" name="language" id="en" {"checked" if lang=="en" else ""}>'
            '<nav class="languages"><label for="cn" lang="zh-CN">简体中文</label><label for="en" lang="en">English</label></nav>')
    return (head+sep+css+"<body>"+select+'<div class="chinese" lang="zh-CN">'+body+
            '</div><div class="english" lang="en">'+en+'</div></body></html>')


def system_table(data,english):
    hw=data.get("hardware",{})
    if not hw:
        return ""
    gpu=", ".join(str(x.get("name","—")) for x in hw.get("gpus",[])) or "—"
    fields=[hw.get("platform",data.get("platform","—")),hw.get("cpu","—"),hw.get("threads","—"),
            fmt(hw.get("ram_gib")),fmt(hw.get("available_gib")),gpu]
    return block("System" if english else "系统信息",
        table("Platform|CPU|Logical CPUs|RAM GiB|Available GiB|GPU" if english else
              "平台|CPU|逻辑处理器|内存 GiB|可用 GiB|显卡",[fields]))


def local_page(data):
    def render(en):
        title=("Device inventory" if en else "设备清单") if data["mode"]=="scan" else (
            "Single-thread memory copy" if en else "单线程内存复制")
        page=f'<header>INFERFIT　/　{__version__}<h1>{title}</h1>{escape(data["started"])}</header>'
        page+=system_table(data,en)
        if data.get("copy"):
            c=data["copy"]
            page+=block("Copy throughput" if en else "复制速度",table(
                "Status|Buffer MiB|Median GB/s|Trials GB/s" if en else "状态|缓冲区 MiB|中位数 GB/s|各轮 GB/s",
                [(c["status"],c.get("mib","—"),fmt(c.get("gb_s"),3),
                  " / ".join(fmt(x,3) for x in c.get("trials",[])) or "—")])+
                ("<p>Payload rate after warmup. This includes cache effects and does not measure peak DRAM bandwidth.</p>"
                 if en else "<p>预热后按有效载荷计算，受缓存影响，不能代表整机内存带宽上限。</p>"))
        return '<main class="native">'+page+'</main>'
    head="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
    <title>InferFit · 本机报告</title><style>body{margin:auto;max-width:1100px;background:#eef4f5;padding:4vw;font-family:system-ui}</style>"""
    return language_page(head+render(False)+"</html>",render(True))


def inference_page(data):
    from .auto import html
    from .custom import label as size_label
    from .localize import METRICS
    a=data["analysis"]
    zh=html(data)
    pos=zh.index("</h1>")+5
    zh=zh[:pos]+system_table(data,False)+zh[pos:]
    status=escape(str(data.get("error",data["status"])))
    page=(f'<header>INFERFIT　/　{__version__}　·　{escape(str(data.get("execution","offline")))}'
          f'<h1>{escape(str(data.get("model","Unknown model")))}</h1>{escape(data["started"])}'
          f'　·　Port {escape(str(data.get("port","—")))}　·　{status}</header>')
    page+=system_table(data,True)
    recipe=data.get("custom")
    if recipe:
        warm=recipe["warmup"]
        temp=float(recipe["temperature"])
        literal=recipe["kind"]=="prompt"
        zh=zh.replace("</h1>",f'</h1><p>自定义 · {"自填原文" if literal else "合成输入"} · 温度 {temp:g} · {"预热" if warm else "无预热"} · 单并发</p>',1)
        page+=block("Custom benchmark",f'<p>{"Verbatim prompt (normal early stop allowed)" if literal else "Generated inputs"} · Temperature {temp:g} · {"Warmup" if warm else "No warmup"} · Single stream</p>')
    comp=a.get("comparison")
    if comp:
        title={"first":"Most added time precedes first text","after":"Most added time follows first text",
               "mixed":"Both phases took longer","unclear":"No total increase above 5%"}[comp["stage"]]
        page+=block(title,f'<p>{size_label(comp["low"])} → {size_label(comp["high"])} · Total change '
                    f'{comp["extra_s"]:+.2f} s · Before {comp["extra_first_s"]:+.2f} s · After {comp["extra_after_s"]:+.2f} s</p>')
    def label(n):
        return size_label(n,"Prompt" if recipe else "Short")
    def result(g):
        def metric(k,agg="median"):
            return fmt(g.get(k,{}).get(agg))
        return [label(g["target"]),f'{g["valid"]}/{g["planned"]}',metric("prompt_tokens"),g["output_limit"],metric("completion_tokens"),
                metric("first_text_ms"),metric("end_to_end_tps"),metric("server_decode_tps"),
                metric("server_decode_tps","cv_pct"),fmt(g["peaks"].get("power_w")),fmt(g["peaks"].get("temp_c")),
                ", ".join(sorted(set(g["issues"]))) or data["skipped"].get(str(g["target"]),"")]
    page+=block("Single-stream inference",table("Input|Valid|Tokens in|Output limit|Tokens out|First ms|End-to-end t/s|Decode t/s|Decode CV %|Peak W|Peak °C|Notes",
                [result(g) for g in data["summary"]])+
                "<p>Medians exclude invalid requests. First text can include reasoning. End-to-end includes input processing. A dash means unavailable.</p>")
    page+=block("Time by phase · means",table("Input|Runs|Before first text (s)|After first text (s)|Total (s)",
                [(label(g["target"]),g["n"],fmt(g["first_s"]),fmt(g["after_s"]),fmt(g["total_s"])) for g in a["groups"]]))
    hw=a["hardware"]
    metrics="CPU %|Busiest CPU %|GPU %|VRAM active %|SM MHz|W|°C|RX MB/s|TX MB/s|Link %|Power cap %|Thermal %|Brake %"
    rows=[]
    alerts=[]
    for g in hw["groups"]:
        phase=label(g["target"])+" / "+g["phase"]
        rows.append([phase,g["samples"],*[fmt(g["stats"].get(k,{}).get("value"),1) for k in METRICS]])
        for signal in g["signals"]:
            name=metrics.split("|")[list(METRICS).index(signal["metric"])]
            alerts.append(f'<li>{phase} · {name} reached its threshold in {signal["hits"]}/{signal["n"]} runs.</li>')
    if any(g["target"] and (g["cache_hits"] or g["cache_known"]!=g["n"]) for g in a["groups"]):
        alerts.append("<li>Cache hits or missing counts. Check cache conditions before comparing.</li>")
    if a.get("vram_pct",0)>=95:
        alerts.append(f'<li>Peak VRAM use was {a["vram_pct"]:.1f}%. Review KV cache and offload settings.</li>')
    if any("PCIe" in str(w) for w in a["warnings"]):
        alerts.append("<li>PCIe readings above the link ceiling were excluded from analysis.</li>")
    if hw.get("copy"):
        alerts.append(f'<li>Single-thread copy · {fmt(hw["copy"].get("gb_s"),3)} GB/s</li>')
    page+=block("Hardware signals",("<ul>"+"".join(alerts)+"</ul>")+
        (table("Phase|Samples|"+metrics,rows) if rows else "<p>No phase samples available.</p>")+
        table("Peak RAM MiB|Swap MiB|VRAM MiB|W|°C|RX MB/s|TX MB/s",
              [[fmt(a["peaks"].get(k)) for k in ("ram_mib","swap_mib","vram_mib","power_w","temp_c","rx_mb_s","tx_mb_s")]])+
        "<p>Sampled system-wide counters include other workloads. Thresholds indicate activity, not causation.</p>")
    if "baseline" in a:
        page+=block("Change from baseline",table("Input|First %|Total %|Decode %|Cache",
             [(label(b["target"]),fmt(b.get("first_s")),fmt(b.get("total_s")),fmt(b.get("decode_median")),
               "Check" if b["cache_warning"] else "OK") for b in a["baseline"]["changes"]]))
    return language_page(zh,page)


def memory_page(d, zh):
    s=d["summary"]
    page=f'<header>INFERFIT　/　Memory<h1>{fmt(s["read"])} GB/s peak read · {int(s["best_threads"])} threads</h1>{escape(str(d["cpu"]))}</header>'
    page+=block("Channel topology",table("EDAC channels|Configured MT/s|Theoretical GB/s|Measured %|Threads for 95%",
        [(s["channels"] or "—",s["speed"] or "—",fmt(s["theoretical"]),fmt(s["achieved"]),s["near_threads"])])+
        table("Slot|Type|GiB|Rank|Rated MT/s|Configured MT/s",[(x.get("locator"),x.get("type"),fmt(x["size"]/2**30),x.get("rank"),x.get("speed_mts"),x.get("configured_speed_mts")) for x in d["firmware"]])+
        table("Controller|Location|GiB|Type|Corrected|Uncorrected",[(x["controller"],x["location"],x["mib"]/1024,x["kind"],x["ce"],x["ue"]) for x in d["edac_after"]])+
        "<p>Firmware settings are not real-time clock measurements. Channel balance requires separate traffic counters.</p>")
    page+=block("Bandwidth · GB/s",table("Threads|Read A|Read B|Read|Write|Copy|Triad",
       [(x["threads"],*[fmt(v) for v in x["read_runs"]],*[fmt(x[k]) for k in ("read","write","copy","triad")]) for x in s["table"]]))
    page+=block("Random access",table("Array MiB|Order|Median ns|Available MiB before / after",
       [(r["array_mib"],"Descending" if r["descending"] else "Ascending",fmt(median(r["latency_ns"])),
         f'{r["before"].get("MemAvailable")} / {r["after"].get("MemAvailable")}') for r in d["runs"]]))
    return language_page(zh,page)


def tuning_page(data,zh,expert=False):
    s=data["summary"]
    rows=s["rows"]
    note="Retain default settings" if (s["recommend"]=="restored" if expert else s["recommend_auto"]) else f'Review {escape(str(s["recommend"]))}'
    model=data["records"]["online" if expert else str(rows[0]["threads"])]["model"]
    page=f'<header>INFERFIT　/　{"Expert placement" if expert else "CPU thread sweep"}<h1>{note}</h1>{escape(str(model))}</header>'
    page+=block("Paired trials · medians",table("Group|Threads|Decode trials t/s|Median|First s|End-to-end t/s|Total s|Above target",
       [(r["key"],r["n"] if expert else r["threads"]," / ".join(fmt(x,1) for x in (r["decode"] if expert else r["samples"])),
         fmt(r["median"]),fmt(r["first_s"],3),fmt(r["end"] if expert else r["end_tps"]),
         fmt(r["duration"] if expert else r["elapsed_s"]),str(r["above"] if expert else r["above14"])+"/3") for r in rows]))
    if expert:
        page+=block("VRAM and expert placement",table("Group|Resident experts|Peak MiB|Chunk|Answer checks",
            [(r["key"],r["slots"],fmt(r["peak"],0),r["chunk"],"Passed" if r["checks"] else "Review") for r in rows])+
            f'<p>All three runs above 16 t/s and checks passed: {escape(", ".join(s["stable"]) or "none")}. '
            f'Also lower median first text time than both controls: {escape(", ".join(s["both"]) or "none")}.</p>'
            f'<p>Calibration share for the top 20 experts per layer: {fmt(data["profile"]["top20_per_layer_pct"])}%. '
            'This is not a cache hit rate. Answer checks are limited to two tasks.</p>')
        f=s["fresh"]
        page+=block("Warm follow-up",f'<p>Excluded from ranking · {fmt(f["median"])} t/s · First text {fmt(f["first_s"])} s.</p>')
    else:
        page+=block("After reload",f'<p>Fastest decode: {s["fastest"]} threads · {fmt(s["fastest_tps"])} t/s. '
                   f'Fastest end-to-end: {s["fastest_end"]} threads. Baseline drift: {fmt(s["drift_pct"])}%. '
                   'Target is strictly above 14 t/s. The initial warm server is excluded from ranking.</p>')
    return language_page(zh,page+'<p>No recommendation is applied automatically. Verify the original service after a sweep.</p>')
