"""Map text messages and SSE / NDJSON events without retaining conversations."""
from urllib.parse import quote, urlsplit
import json
import time
from .providers import MAX_BODY, ProviderError, model_id, normalize, request, response


def prepare(protocol,address,model,messages,limit,stream=False):
    model=model_id(model)
    address=normalize(protocol,address)
    if type(limit)!=int or not 1<=limit<=1024:
        raise ProviderError("limit")
    if not isinstance(messages,list) or not 1<=len(messages)<=64:
        raise ProviderError("prompt")
    total=0
    clean=[]
    for i,m in enumerate(messages):
        if not isinstance(m,dict) or set(m)!={"role","content"}:
            raise ProviderError("prompt")
        role,content=m["role"],m["content"]
        if (role not in ("system","assistant","user") or (role=="system" and i) or
                not isinstance(content,str) or not content.strip()):
            raise ProviderError("prompt")
        total+=len(content)
        clean.append({"role":role,"content":content})
    if clean[-1]["role"]!="user" or total>8192:
        raise ProviderError("prompt")
    if protocol=="openai":
        field="max_completion_tokens" if urlsplit(address).hostname=="api.openai.com" else "max_tokens"
        return "/chat/completions",dict(model=model,messages=clean,stream=stream,**{field:limit})
    if protocol=="ollama":
        return "/api/chat",dict(model=model,messages=clean,stream=stream,options={"num_predict":limit})
    system=clean.pop(0)["content"] if clean[0]["role"]=="system" else ""
    if protocol=="anthropic":
        body=dict(model=model,messages=clean,max_tokens=limit,stream=stream)
        if system:
            body["system"]=system
        return "/messages",body
    name=model.removeprefix("models/")
    if "/" in name or name in (".","..",""):
        raise ProviderError("model")
    route="/models/"+quote(name,safe="")+(":streamGenerateContent?alt=sse" if stream else ":generateContent")
    body={"contents":[{"role":"model" if m["role"]=="assistant" else "user",
                       "parts":[{"text":m["content"]}]} for m in clean],
          "generationConfig":{"maxOutputTokens":limit}}
    if system:
        body["systemInstruction"]={"parts":[{"text":system}]}
    return route,body


def extract(proto,data,stream):
    """Return content, explicit token count, finish reason and final-event flag."""
    if not isinstance(data,dict) or "error" in data:
        raise ProviderError("response")
    try:
        if proto=="openai":
            choice=(data.get("choices") or [{}])[0]
            text=(choice.get("delta" if stream else "message") or {}).get("content")
            count=(data.get("usage") or {}).get("completion_tokens")
            reason=choice.get("finish_reason")
        elif proto=="gemini":
            choice=(data.get("candidates") or [{}])[0]
            text="".join(p.get("text","") for p in choice.get("content",{}).get("parts",[]) if not p.get("thought"))
            count=(data.get("usageMetadata") or {}).get("candidatesTokenCount")
            reason=choice.get("finishReason")
        elif proto=="anthropic":
            if stream:
                delta=data.get("delta",{})
                text=delta.get("text","") if delta.get("type")=="text_delta" else ""
                reason=delta.get("stop_reason")
            else:
                text="".join(p.get("text","") for p in data["content"] if p.get("type")=="text")
                reason=data.get("stop_reason")
            count=(data.get("usage") or {}).get("output_tokens")
        else:
            text=(data.get("message") or {}).get("content")
            count=data.get("eval_count")
            reason=data.get("done_reason")
        if text is not None and not isinstance(text,str):
            raise ProviderError("response")
        finished=(proto=="ollama" and data.get("done") is True or
                  proto=="anthropic" and data.get("type")=="message_stop" or
                  proto=="gemini" and bool(reason))
        reason={"MAX_TOKENS":"length","max_tokens":"length","length":"length","STOP":"stop",
                "end_turn":"stop","stop":"stop","stop_sequence":"stop","content_filter":"content_filter",
                "SAFETY":"content_filter"}.get(reason)
        return text or "",count if type(count)==int and count>=0 else None,reason,finished
    except (KeyError,TypeError,AttributeError,IndexError):
        raise ProviderError("response") from None


def stream_packets(res,proto,deadline):
    total=0
    while True:
        line=res.readline(MAX_BODY+1)
        if not line:
            return
        total+=len(line)
        if total>MAX_BODY:
            raise ProviderError("too_large")
        if time.monotonic()>deadline:
            raise ProviderError("timeout")
        if proto!="ollama":
            if not line.startswith(b"data:"):
                continue
            line=line[5:]
        item=line.strip()
        if item==b"[DONE]":
            yield "",None,None,True
            return
        if not item:
            continue
        yield extract(proto,json.loads(item),True)


def generate(protocol,address,key,model,messages,limit=128,timeout=60,delta=None):
    route,body=prepare(protocol,address,model,messages,limit,delta is not None)
    start=time.monotonic()
    count=reason=first=None
    if delta is None:
        data=request(protocol,address,key,route,body,timeout)
        answer,count,reason,_=extract(protocol,data,False)
    else:
        chunks=[]
        done=False
        with response(protocol,address,key,route,body,timeout,stream=True) as res:
            for text,reported,stop,done in stream_packets(res,protocol,start+timeout):
                if text:
                    if first is None:
                        first=round(time.monotonic()-start,3)
                    delta(text)
                    chunks.append(text)
                if reported is not None:
                    count=reported
                reason=stop or reason
                if done:
                    break
        if not done:
            raise ProviderError("incomplete")
        answer="".join(chunks)
    if not answer.strip():
        raise ProviderError("empty_reply")
    return dict(text=answer,elapsed_s=round(time.monotonic()-start,3),
                first_s=first,output_tokens=count,finish=reason)
