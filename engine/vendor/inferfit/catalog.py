"""Bounded, metadata-only local model inventory. No model loading or disk-wide search."""
from pathlib import Path
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from .providers import local_services


def standard_roots():
    home=Path.home()
    return [
        home/".lmstudio"/"models", home/".cache"/"lm-studio"/"models",
        Path(os.getenv("OLLAMA_MODELS",home/".ollama"/"models")),
        Path(os.getenv("HF_HUB_CACHE",Path(os.getenv("HF_HOME",home/".cache"/"huggingface"))/"hub")),
        home/"models",
    ]


def inventory(roots,limit=20000,max_depth=10):
    results={}
    seen=set()
    skipped=0
    visited=0
    truncated=False
    def add(path,name,kind,count,size,complete):
        results[str(path)]=dict(name=name,kind=kind,files=count,bytes=size,
                                complete=complete,path=str(path))
    def inspect(path):
        size=path.stat().st_size
        lower=path.name.lower()
        if lower.endswith(".gguf"):
            split=re.match(r"^(.*)-(\d{5})-of-(\d{5})\.gguf$",path.name,re.I)
            if split:
                base,index,total=split.groups()
                total=int(total)
                if not 1<=total<=1024:
                    return
                key=path.with_name(f"{base}-00001-of-{total:05}.gguf")
                entry=results.setdefault(str(key),dict(name=base,kind="GGUF",files=0,
                                                       bytes=0,complete=False,path=str(path),parts=set()))
                if 1<=int(index)<=total and int(index) not in entry["parts"]:
                    entry["parts"].add(int(index))
                    entry["files"]+=1
                    entry["bytes"]+=size
                    if int(index)==1:
                        entry["path"]=str(path)
                entry["complete"]=entry["files"]==total
            else:
                add(path,path.name,"GGUF",1,size,size>0)
        elif lower.endswith(".onnx"):
            add(path,path.name,"ONNX",1,size,size>0)
        elif lower.endswith(".safetensors"):
            parent=path.parent
            if (parent/"config.json").is_file() or (parent/"model.safetensors.index.json").is_file():
                name=parent.name
                if parent.parent.name=="snapshots":
                    name=parent.parent.parent.name.removeprefix("models--").replace("--","/")
                item=results.setdefault(str(parent),dict(name=name,kind="Safetensors",files=0,
                                                         bytes=0,complete=None,path=str(parent)))
                item["files"]+=1
                item["bytes"]+=size
            else:
                add(path,path.name,"Safetensors",1,size,None)
        elif "manifests" in path.parts and size<=1024**2:
            doc=json.loads(path.read_text(encoding="utf-8"))
            layers=doc.get("layers",[]) if isinstance(doc,dict) else []
            if not isinstance(layers,list) or not layers:
                return
            root=next(p for p in path.parents if p.name=="manifests")
            blobs=[]
            for layer in layers:
                digest=layer.get("digest","") if isinstance(layer,dict) else ""
                if isinstance(digest,str) and re.fullmatch(r"sha256:[a-f0-9]{64}",digest):
                    blobs.append(root.parent/"blobs"/digest.replace(":","-"))
            if not blobs:
                return
            sizes=[p.stat().st_size for p in blobs if p.is_file()]
            add(path,path.parent.name+":"+path.name,"Ollama",len(sizes),sum(sizes),len(sizes)==len(layers))

    stack=[(Path(p).expanduser().absolute(),0) for p in roots]
    while stack and not truncated:
        directory,depth=stack.pop()
        if directory in seen:
            continue
        seen.add(directory)
        if not directory.is_dir():
            skipped+=1
            continue
        try:
            with os.scandir(directory) as entries:
                for item in entries:
                    visited+=1
                    if visited>limit:
                        truncated=True
                        break
                    try:
                        if item.is_dir(follow_symlinks=False):
                            if item.name in (".git","blobs","node_modules","__pycache__",".venv"):
                                continue
                            if getattr(item.stat(follow_symlinks=False),"st_file_attributes",0)&0x400:
                                continue
                            if depth<max_depth:
                                stack.append((Path(item.path),depth+1))
                            else:
                                skipped+=1
                        elif item.is_file():
                            inspect(Path(item.path))
                    except (OSError,ValueError,StopIteration,RecursionError):
                        skipped+=1
        except OSError:
            skipped+=1
    for entry in results.values():
        entry.pop("parts",None)
    return dict(files=sorted(results.values(),key=lambda x:x["name"].casefold()),
                truncated=truncated,skipped=skipped,visited=min(visited,limit))


def discover(roots=None,port=8080):
    with ThreadPoolExecutor(max_workers=2) as pool:
        services=pool.submit(local_services,port)
        paths=standard_roots() if roots is None else [*standard_roots(),*roots]
        return dict(inventory([p for p in paths if Path(p).is_dir()]),services=services.result())


def main(argv):
    import argparse
    from .i18n import language_help,text
    parser=argparse.ArgumentParser(description=text("本地模型发现","Local model discovery"))
    language_help(parser)
    parser.add_argument("--folder",action="append",type=Path,default=[],help=text("附加模型目录","Additional model root"))
    parser.add_argument("--port",type=int,default=8080,help=text("附加回环端口","Extra loopback port"))
    parser.add_argument("--files-only",action="store_true",help=text("只读取文件目录","No HTTP requests"))
    parser.add_argument("--out",type=Path,help=text("新的 JSON 文件","New JSON file"))
    args=parser.parse_args(argv)
    if args.files_only:
        roots=args.folder or [p for p in standard_roots() if p.is_dir()]
        result=inventory(roots)
    else:
        result=discover(args.folder,args.port)
    data=json.dumps(result,ensure_ascii=False,indent=2)
    if args.out:
        with args.out.open("x",encoding="utf-8") as f:
            f.write(data)
    else:
        print(data)
    return 0
