"""Opt-in model catalog requests and short chat probes. No global API credentials."""
import http.client
from contextlib import contextmanager
import ipaddress
import json
import re
import socket
import ssl
import time
from urllib.parse import quote, urlencode, urlsplit, urlunsplit

PROTOCOLS = {
    "openai": ("OpenAI Chat Completions", "https://api.openai.com/v1"),
    "anthropic": ("Anthropic Messages", "https://api.anthropic.com/v1"),
    "gemini": ("Google Gemini", "https://generativelanguage.googleapis.com/v1beta"),
    "ollama": ("Ollama", "http://127.0.0.1:11434"),
}
LOCAL_SERVICES = (
    ("Ollama", "ollama", "http://127.0.0.1:11434"),
    ("LM Studio", "openai", "http://127.0.0.1:1234/v1"),
    ("OpenAI compatible", "openai", "http://127.0.0.1:8080/v1"),
)
ID = re.compile(r"[a-z][a-z0-9_-]{0,47}")
MAX_BODY = 4 * 1024 * 1024


class ProviderError(ValueError):
    """Expose classified errors, never arbitrary response text or HTTP headers."""


def normalize(protocol, address):
    if protocol not in PROTOCOLS or not isinstance(address, str):
        raise ProviderError("protocol")
    try:
        u = urlsplit(address.strip())
        port = u.port
        host = u.hostname
    except ValueError:
        raise ProviderError("address") from None
    if (not host or port == 0 or u.username is not None or u.password is not None or u.query
            or u.fragment or u.scheme not in ("https", "http") or len(address)>2048
            or re.search(r'[\s\\\x00-\x1f\x7f]', address.strip())):
        raise ProviderError("address")
    try:
        local = ipaddress.ip_address(host).is_loopback
    except ValueError:
        local = host == "localhost"
    if u.scheme == "http" and not local:
        raise ProviderError("https")
    path = u.path.rstrip("/")
    if any(p in (".","..") for p in path.split("/")):
        raise ProviderError("address")
    if not path:
        path = {"gemini":"/v1beta","ollama":""}.get(protocol, "/v1")
    return urlunsplit((u.scheme,u.netloc.lower(),path,"",""))


def validate(record):
    if not isinstance(record, dict):
        raise ProviderError("provider")
    clean={}
    for k in ("id","name","protocol","url"):
        val=record.get(k)
        if not isinstance(val,str) or not val.strip() or not val.isprintable():
            raise ProviderError(k)
        clean[k]=val.strip()
    if not ID.fullmatch(clean["id"]):
        raise ProviderError("id")
    if len(clean["name"])>96:
        raise ProviderError("name")
    clean["url"]=normalize(clean["protocol"],clean["url"])
    return clean


def api_headers(protocol, key):
    headers={"Accept":"application/json", "Content-Type":"application/json"}
    if protocol=="anthropic":
        headers["anthropic-version"]="2023-06-01"
    if key:
        if not key.isascii() or not key.isprintable() or key!=key.strip():
            raise ProviderError("key")
        name={"anthropic":"x-api-key","gemini":"x-goog-api-key"}.get(protocol,"Authorization")
        headers[name]=("Bearer " if name=="Authorization" else "")+key
    return headers


@contextmanager
def response(protocol,address,key,route,body=None,timeout=10,stream=False):
    u=urlsplit(normalize(protocol,address))
    cls=http.client.HTTPSConnection if u.scheme=="https" else http.client.HTTPConnection
    conn=cls(u.hostname,u.port,timeout=timeout)
    try:
        payload=json.dumps(body,ensure_ascii=False).encode() if body is not None else None
        headers=api_headers(protocol,key)
        if stream:
            headers["Accept"]="application/x-ndjson" if protocol=="ollama" else "text/event-stream"
        conn.request("POST" if payload is not None else "GET",u.path+route,body=payload,headers=headers)
        with conn.getresponse() as response:
            if not 200<=response.status<300:
                raise ProviderError(f"HTTP {response.status}")
            yield response
    except ProviderError:
        raise
    except ssl.SSLError:
        raise ProviderError("tls") from None
    except (TimeoutError,socket.timeout):
        raise ProviderError("timeout") from None
    except (OSError,http.client.HTTPException):
        raise ProviderError("connect") from None
    except (ValueError,UnicodeError,RecursionError):
        raise ProviderError("response") from None
    finally:
        conn.close()


def request(protocol,address,key,route,body=None,timeout=10):
    with response(protocol,address,key,route,body,timeout) as res:
        raw=res.read(MAX_BODY+1)
        if len(raw)>MAX_BODY:
            raise ProviderError("too_large")
        result=json.loads(raw)
        if not isinstance(result,dict) or "error" in result:
            raise ProviderError("response")
        return result


def model_id(value):
    if not isinstance(value,str) or not value.strip() or not value.isprintable() or len(value)>512:
        raise ProviderError("model")
    return value.strip()


def fetch_models(protocol,address,key="",timeout=10):
    address=normalize(protocol,address)
    root="/api/tags" if protocol=="ollama" else "/models"
    found={}
    route=root
    deadline=time.monotonic()+max(timeout, 1)*2
    for _ in range(20):
        remaining=deadline-time.monotonic()
        if remaining<=0:
            raise ProviderError("timeout")
        page=request(protocol,address,key,route,timeout=min(timeout,remaining))
        items=page.get("models" if protocol in ("gemini","ollama") else "data")
        if not isinstance(items,list):
            raise ProviderError("response")
        for item in items:
            if not isinstance(item,dict):
                continue
            if protocol=="gemini" and "supportedGenerationMethods" in item and (
                    "generateContent" not in (item["supportedGenerationMethods"] or [])):
                continue
            try:
                name=model_id(item.get("id") or item.get("name") or item.get("model"))
            except ProviderError:
                continue
            if protocol=="gemini":
                name=name.removeprefix("models/")
            if name:
                found[name]=None
        if protocol=="gemini" and page.get("nextPageToken"):
            route=root+"?"+urlencode({"pageToken":page["nextPageToken"]})
        elif protocol=="anthropic" and page.get("has_more") and page.get("last_id"):
            route=root+"?"+urlencode({"after_id":page["last_id"]})
        else:
            break
    else:
        raise ProviderError("page_limit")
    return sorted(found,key=str.casefold)


def complete(protocol,address,key,model,prompt,max_tokens=128,timeout=60,delta=None):
    from .chat import generate
    return generate(protocol,address,key,model,[dict(role="user",content=prompt)],max_tokens,timeout,delta)


def local_services(port=8080):
    """Only documented loopback model-list endpoints. No keys, no generation."""
    from concurrent.futures import ThreadPoolExecutor
    if type(port)!=int or not 1<=port<=65535:
        raise ProviderError("port")
    services=list(LOCAL_SERVICES)
    if port!=8080:
        services.append(("Custom","openai",f"http://127.0.0.1:{port}/v1"))
    def read(entry):
        title,protocol,url=entry
        try:
            models=fetch_models(protocol,url,timeout=1.6)
            return dict(name=title,protocol=protocol,url=url,models=models,status="ok")
        except ProviderError as exc:
            return dict(name=title,protocol=protocol,url=url,models=[],status=str(exc))
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(read,services))
