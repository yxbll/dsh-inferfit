"""Per-user desktop state. Imported SSH profiles stay in place."""
import base64
import ctypes as c
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import uuid

from .. import profile, remote, providers, password_ssh


def data_dir():
    if os.name=="nt":
        return Path(os.environ.get("LOCALAPPDATA",Path.home()/"AppData"/"Local"))/"InferFit"
    return Path(os.environ.get("XDG_DATA_HOME",Path.home()/".local"/"share"))/"inferfit"


def atomic(path,doc):
    path.parent.mkdir(exist_ok=True,parents=True,mode=0o700)
    with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=path.parent,delete=False) as f:
        json.dump(doc,f,ensure_ascii=False,indent=2,allow_nan=False)
    try:
        os.replace(f.name,path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def protect(raw,scope,unlock=False):
    """Windows DPAPI current user, UI forbidden. Bind to exact provider and origin."""
    if os.name!="nt":
        raise ValueError("Windows DPAPI only")
    class Blob(c.Structure):
        _fields_=[("length",c.c_uint32),("data",c.c_void_p)]
    def blob(b):
        buf=c.create_string_buffer(b)
        return Blob(len(b),c.cast(buf,c.c_void_p))
    inp,salt,out=blob(raw),blob(scope.encode()),Blob()
    lib=c.WinDLL("crypt32.dll",use_last_error=True)
    fn=lib.CryptUnprotectData if unlock else lib.CryptProtectData
    if not fn(c.byref(inp),None,c.byref(salt),None,None,1,c.byref(out)):
        raise ValueError("DPAPI")
    try:
        return c.string_at(out.data,out.length)
    finally:
        c.windll.kernel32.LocalFree(c.c_void_p(out.data))


def ssh_scope(uid,node):
    return "ssh|"+uid+"|"+node.display+"|"+node.fingerprint


def scope(p):
    return p["id"]+"|"+p["protocol"]+"|"+p["url"]


class Store:
    def __init__(self,folder=None):
        self.root=Path(folder or data_dir()).resolve()
        self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.path=self.root/"desktop.json"
        self.lock=threading.RLock()
        self.keys={}
        self.sessions={}
        self.doc=dict(lang="zh-CN",servers=[],providers=[],folders=[],interval=2,port=8080,active="local")
        if self.path.exists():
            raw=json.loads(self.path.read_text(encoding="utf-8-sig"))
            if not isinstance(raw,dict) or not all(isinstance(raw.get(k,[]),list) for k in ("servers","providers","folders")):
                raise ValueError("Invalid desktop settings")
            self.doc.update({k:raw[k] for k in self.doc if k in raw})
            if self.doc["lang"] not in ("en","zh-CN"):
                self.doc["lang"]="zh-CN"

    def update(self,**changes):
        with self.lock:
            if set(changes)-self.doc.keys():
                raise ValueError("Unknown field")
            new={**self.doc,**changes}
            atomic(self.path,new)
            self.doc=new

    def server(self,uid):
        return next(s for s in self.doc["servers"] if s["id"]==uid)

    def session(self,entry):
        _,_,node=remote.prepare(entry["path"],"auto")
        if not node:
            return None
        saved=self.sessions.get(entry["id"])
        if saved and saved.endpoint==node:
            return saved
        if entry.get("password_box"):
            key=ssh_scope(entry["id"],node)
            raw=protect(base64.b64decode(entry["password_box"]),key,True)
            return password_ssh.Login(node,raw.decode("utf-8"))
        return None

    def link(self,path,name=None,uid=None,box=None):
        path=Path(path).expanduser().resolve()
        args,_=remote.command(path,"auto")
        t=profile.load(path)
        found=next((s for s in self.doc["servers"] if Path(s["path"])==path),None)
        if found and uid and uid!=found["id"]:
            raise ValueError("Duplicate profile")
        uid=uid or (found and found["id"]) or uuid.uuid4().hex
        name=(name or (found and found["name"]) or t["hostname"]).strip()
        if not name or any(s["name"]==name and s["id"]!=uid for s in self.doc["servers"]):
            raise ValueError("Duplicate name")
        entry=dict(id=uid,name=name,path=str(path),destination=args[-2],hostname=t["hostname"])
        if box:
            entry["password_box"]=box
        elif found and uid==found["id"] and box is None and found.get("password_box"):
            entry["password_box"]=found["password_box"]
        self.update(servers=[s for s in self.doc["servers"] if s["id"]!=uid]+[entry])
        return uid

    def save_server(self,name,doc,uid=None,login=None,remember=False):
        # Editing an external profile creates a managed copy. Never rewrite its source.
        name=name.strip()
        if not name or any(s["name"]==name and s["id"]!=uid for s in self.doc["servers"]):
            raise ValueError("Duplicate name")
        uid=uid or uuid.uuid4().hex
        if not re.fullmatch("[a-f0-9]{32}",uid):
            raise ValueError("Invalid id")
        box=""
        if login and remember:
            key=ssh_scope(uid,login.endpoint)
            box=base64.b64encode(protect(login.password.encode("utf-8"),key)).decode("ascii")
        folder=self.root/"profiles"
        folder.mkdir(mode=0o700,exist_ok=True)
        path=folder/(uid+".local.json")
        temp=folder/(uuid.uuid4().hex+".tmp")
        try:
            atomic(temp,doc)
            _,_,node=remote.prepare(temp,"auto")
            if login and node!=login.endpoint:
                raise ValueError("SSH profile changed")
            os.replace(temp,path)
            self.link(path,name,uid,box)
            self.sessions.pop(uid,None)
            if login and not remember:
                self.sessions[uid]=login
            return uid
        finally:
            temp.unlink(missing_ok=True)

    def unlink(self,uid):
        self.sessions.pop(uid,None)
        self.update(servers=[s for s in self.doc["servers"] if s["id"]!=uid],
                    active="local" if self.doc["active"]==uid else self.doc["active"])

    def provider(self,pid):
        return next(p for p in self.doc["providers"] if p["id"]==pid)

    def secret(self,p):
        with self.lock:
            if p.get("protected"):
                return protect(base64.b64decode(p["protected"]),scope(p),True).decode()
            return self.keys.get(scope(p),"")

    def save_provider(self,record,key="",remember=False,existing=None):
        clean=providers.validate(record)
        pid=clean["id"]
        if existing is not None and pid!=existing:
            raise ValueError("Provider ID cannot change")
        if existing is None and any(p["id"]==pid for p in self.doc["providers"]):
            raise ValueError("Duplicate provider ID")
        old=self.provider(existing) if existing else None
        providers.api_headers(clean["protocol"],key)
        clean["models"]=list(dict.fromkeys(providers.model_id(m) for m in record.get("models",[])))
        if remember and key:
            clean["protected"]=base64.b64encode(protect(key.encode(),scope(clean))).decode("ascii")
        with self.lock:
            self.update(providers=[p for p in self.doc["providers"] if p["id"]!=pid]+[clean])
            if old:
                self.keys.pop(scope(old),None)
            if key and not remember:
                self.keys[scope(clean)]=key
        return clean

    def delete_provider(self,pid):
        with self.lock:
            p=self.provider(pid)
            self.update(providers=[x for x in self.doc["providers"] if x["id"]!=pid])
            self.keys.pop(scope(p),None)
