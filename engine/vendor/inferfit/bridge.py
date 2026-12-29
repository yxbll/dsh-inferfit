"""Optional, authenticated loopback API. Read-only unless explicitly enabled."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import secrets
import threading
import time
from urllib.parse import urlsplit
import uuid
from . import __version__,chat


class Bridge:
    def __init__(self, store, timeline, catalog):
        self.store=store
        self.timeline=timeline
        self.catalog=catalog
        self.server=None
        self.token=""
        self.inference=False
        self.gate=threading.BoundedSemaphore(1)

    def start(self,port=18765,inference=False):
        if self.server:
            raise RuntimeError("Already listening")
        token=secrets.token_urlsafe(32)
        app=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass

            def setup(self):
                super().setup()
                self.connection.settimeout(10)

            def reply(self,status,payload):
                body=json.dumps(payload,ensure_ascii=False,allow_nan=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type","application/json; charset=utf-8")
                self.send_header("Cache-Control","no-store")
                self.send_header("X-Content-Type-Options","nosniff")
                self.send_header("Content-Length",str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def authorized(self):
                if self.headers.get("Origin") or self.headers.get("Host") not in (
                    f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"):
                    self.reply(403,{"error":"loopback_only"})
                    return False
                value=self.headers.get("Authorization","").encode("utf-8")
                if app.token!=token or not hmac.compare_digest(value,("Bearer "+token).encode()):
                    self.reply(401,{"error":"unauthorized"})
                    return False
                return True

            def do_GET(self):
                if not self.authorized():
                    return
                path=urlsplit(self.path).path
                state=app.store.doc
                if path=="/health":
                    data={"version":__version__,"status":"ok","inference":app.inference}
                elif path=="/api/v1/metrics":
                    data=app.timeline.snapshot(1)
                elif path=="/api/v1/history":
                    data=app.timeline.snapshot()
                elif path=="/api/v1/servers":
                    data={"servers":[{k:s[k] for k in ("id","name")} for s in state["servers"]]}
                elif path=="/api/v1/models":
                    snapshot=app.catalog()
                    data={"services":[{"name":s["name"],"models":s["models"],"status":s["status"]}
                                      for s in snapshot.get("services",[])],
                          "files":[{k:f[k] for k in ("name","kind","bytes","complete")}
                                   for f in snapshot.get("files",[])]}
                elif path=="/v1/models":
                    data={"object":"list","data":[{"object":"model","id":p["id"]+"/"+m,"owned_by":p["id"]}
                          for p in state["providers"] for m in p.get("models",[])]}
                else:
                    self.reply(404,{"error":"unknown_route"})
                    return
                self.reply(200,data)

            def do_POST(self):
                if not self.authorized():
                    return
                if self.path!="/v1/chat/completions" or not app.inference:
                    self.reply(403,{"error":"read_only"})
                    return
                if self.headers.get_content_type()!="application/json" or self.headers.get("Transfer-Encoding"):
                    self.reply(415,{"error":"use_json"})
                    return
                try:
                    size=int(self.headers.get("Content-Length",0))
                    if not 0<size<=65536:
                        raise ValueError()
                    body=json.loads(self.rfile.read(size))
                    if (not isinstance(body,dict) or type(body.get("stream",False)) is not bool
                        or set(body)-{"model","messages","stream","max_tokens"}):
                        raise ValueError()
                    m=body["messages"]
                    streaming=body.get("stream",False)
                    limit=body.get("max_tokens",128)
                    provider_id,model=body["model"].split("/",1)
                    p=app.store.provider(provider_id)
                    chat.prepare(p["protocol"],p["url"],model,m,limit,streaming)
                    if model not in p["models"]:
                        raise ValueError()
                except (ValueError,KeyError,StopIteration,IndexError,TypeError,AttributeError,RecursionError):
                    self.reply(400,{"error":"invalid_text_messages_or_model"})
                    return
                if not app.gate.acquire(False):
                    self.reply(429,{"error":"busy"})
                    return
                sent=False
                info=dict(id="if-"+uuid.uuid4().hex,created=int(time.time()),model=body["model"])
                def event(obj):
                    data=json.dumps(obj,ensure_ascii=False).encode("utf-8")
                    self.wfile.write(b"data: "+data+b"\n\n")
                    self.wfile.flush()
                def send_text(content):
                    nonlocal sent
                    if app.token!=token or not app.inference:
                        raise ConnectionAbortedError()
                    if not sent:
                        self.send_response(200)
                        self.send_header("Content-Type","text/event-stream; charset=utf-8")
                        self.send_header("Cache-Control","no-store")
                        self.send_header("Connection","close")
                        self.end_headers()
                        sent=True
                        event(dict(info,object="chat.completion.chunk",
                            choices=[dict(index=0,delta=dict(role="assistant"),finish_reason=None)]))
                    event(dict(info,object="chat.completion.chunk",
                        choices=[dict(index=0,delta=dict(content=content),finish_reason=None)]))
                try:
                    result=chat.generate(p["protocol"],p["url"],app.store.secret(p),model,m,
                                         limit,delta=send_text if streaming else None)
                except (BrokenPipeError,ConnectionAbortedError,ConnectionResetError):
                    return
                except (ValueError,OSError):
                    if sent:
                        event({"error":{"message":"upstream_stream_failed"}})
                    else:
                        self.reply(502,{"error":"provider_request_failed"})
                    return
                finally:
                    app.gate.release()
                if streaming:
                    event(dict(info,object="chat.completion.chunk",
                        choices=[dict(index=0,delta={},finish_reason=result["finish"] or "stop")]))
                    self.wfile.write(b"data: [DONE]\n\n")
                else:
                    self.reply(200,dict(info,object="chat.completion",choices=[dict(index=0,
                        message=dict(role="assistant",content=result["text"]),finish_reason=result["finish"])],
                        usage={"completion_tokens":result["output_tokens"]}))

        self.server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
        self.token=token
        self.inference=bool(inference)
        self.port=self.server.server_port
        self.thread=threading.Thread(target=self.server.serve_forever,args=(.1,),daemon=True)
        self.thread.start()
        return self.port

    def stop(self):
        self.token=""
        self.inference=False
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(2)
            self.server=None
