"""Validated plans for custom inference. Keep user text out of the results."""
import json
from pathlib import Path
import re
import sys

from .i18n import text

SCHEMA="strata-custom-v1"
FIELDS={"inputs","output","repeats","temperature","warmup","prompt","port","model"}


def lengths(value):
    if isinstance(value,str):
        values=[]
        for s in re.split(r"[,，、;\s]+",value.strip()):
            if not re.fullmatch(r"[0-9]{1,6}[kK]?",s):
                raise ValueError(text("输入长度示例：512, 2K, 8K","Input example: 512, 2K, 8K"))
            values.append(int(s[:-1])*1024 if s[-1].lower()=="k" else int(s))
        value=values
    if (not isinstance(value,list) or not 1<=len(value)<=8 or
            any(type(x)!=int or not 128<=x<=262144 for x in value) or len(set(value))!=len(value)):
        raise ValueError(text("请填 1 到 8 个不同的长度，每个 128–262144 token。","Choose 1–8 distinct sizes, 128–262144 tokens each."))
    return sorted(value)


def normalize(data):
    if not isinstance(data,dict) or set(data)-FIELDS:
        raise ValueError(text("自定义参数格式不正确","Invalid custom settings"))
    prompt=data.get("prompt","")
    if not isinstance(prompt,str) or len(prompt)>65536 or (prompt and not prompt.strip()):
        raise ValueError(text("提示词不能为空，最多 65536 个字符。","Use 1–65536 characters of prompt text."))
    if prompt and data.get("inputs") not in (None,[]):
        raise ValueError(text("请选择自动长度或自填提示词其中一种","Choose input sizes or a literal prompt, not both."))
    inputs=[] if prompt else lengths(data.get("inputs",[2048]))
    opts=dict(inputs=inputs,prompt=prompt)
    for key,default,low,high in (("output",512,1,32768),("repeats",3,1,20),("port",None,1,65535)):
        val=data.get(key,default)
        if val is None and key=="port":
            continue
        if type(val)!=int or not low<=val<=high:
            raise ValueError(f"{key}: {low}–{high}")
        opts[key]=val
    temp=data.get("temperature",0)
    if type(temp) not in (float,int) or not 0<=temp<=2:
        raise ValueError(text("温度范围 0–2","Temperature must be 0–2"))
    opts["temperature"]=temp
    opts["warmup"]=data.get("warmup",True)
    if type(opts["warmup"]) is not bool:
        raise ValueError("warmup: true / false")
    model=data.get("model","")
    if not isinstance(model,str) or len(model)>512 or (model and not model.isprintable()):
        raise ValueError(text("请检查模型 ID","Invalid model ID"))
    if model.strip():
        opts["model"]=model.strip()
    return opts


def read(source):
    raw=sys.stdin.read(1048577) if str(source)=="-" else Path(source).read_text(encoding="utf-8-sig")
    if len(raw)>1048576:
        raise ValueError("Custom plan too large")
    return normalize(json.loads(raw))


def plan(settings):
    return [(n,settings["output"],settings["repeats"]) for n in settings["inputs"] or [0]]


def label(n,short="短提示"):
    return short if not n else (f"{int(n)//1024}K" if n%1024==0 else str(int(n)))


def describe(settings):
    sizes=", ".join(label(n) for n in settings["inputs"]) or text("原文","Verbatim")
    count=settings["repeats"]*max(1,len(settings["inputs"]))
    warm=text("预热","Warmup") if settings["warmup"] else text("不预热","No warmup")
    return text(f"{sizes} 输入 · 输出上限 {settings['output']} · 每档 {settings['repeats']} 次 · 共 {count} 次 · 温度 {settings['temperature']} · {warm}",
                f"{sizes} input · Output cap {settings['output']} · {settings['repeats']} per size · {count} runs · T {settings['temperature']} · {warm}")


def metadata(settings):
    return dict(kind="prompt" if settings["prompt"] else "generated",
                temperature=settings["temperature"],warmup=settings["warmup"])


def validate_saved(data):
    meta=data.get("custom")
    rows=data.get("plan")
    if not isinstance(meta,dict) or not isinstance(rows,list) or not rows:
        return False
    try:
        c=normalize(dict(inputs=[] if meta["kind"]=="prompt" else [r[0] for r in rows],
                         prompt="placeholder" if meta["kind"]=="prompt" else "",
                         output=rows[0][1],repeats=rows[0][2],temperature=meta["temperature"],warmup=meta["warmup"]))
        return (metadata(c)==meta and all(isinstance(r,list) and len(r)==3 and all(type(v) is int for v in r) for r in rows)
                and rows==[list(r) for r in plan(c)])
    except (TypeError,ValueError,IndexError,KeyError):
        return False
