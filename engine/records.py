"""Read only named outputs in this workspace. Uploaded files never become executable."""
import base64
import json
import re
import tempfile
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

from inferfit import auto, custom, remote
import reports as compare_report
from inferfit.studio import history

MAX = 32 * 1024 * 1024
ENTRY = re.compile(r"[a-z0-9][a-zA-Z0-9_-]{0,84}")
NAMES = {"comparison.json", "results.json", "local.json", "report.html",
         "summary.csv", "trials.csv", "telemetry.jsonl", "sensors.csv", "record.zip"}
RESULTS = ["comparison.json", "results.json", "local.json", *[item[1] for item in remote.MODES.values()]]
EXTS = {".json", ".zip", ".jsonl", ".csv"}


def get_folder(root, key):
    if not isinstance(key, str) or not ENTRY.fullmatch(key):
        raise ValueError("record")
    base = (root / "results").resolve()
    folder = base / key
    if not folder.is_dir() or folder.resolve() != folder:
        raise ValueError("record")
    return folder


def files(folder):
    return sorted(f for f in folder.iterdir() if f.is_file() and f.resolve() == f
                  and (f.name in NAMES or re.fullmatch(r"InferFit-[a-zA-Z0-9_-]+\.zip", f.name)))


def listing(root):
    rows = []
    directory = root / "results"
    if not directory.is_dir():
        return rows
    for folder in sorted(directory.iterdir(), reverse=True):
        if not ENTRY.fullmatch(folder.name) or not folder.is_dir() or folder.resolve() != folder:
            continue
        items = files(folder)
        if not items:
            continue
        meta = {}
        tag = folder / "studio.json"
        if tag.is_file() and tag.resolve() == tag and tag.stat().st_size <= 10240:
            try:
                meta = json.loads(tag.read_bytes())
                if not isinstance(meta,dict) or not isinstance(meta.get("title"), str):
                    meta = {}
                if not isinstance(meta.get("aliases"),list) or not all(isinstance(label,str) for label in meta["aliases"]):
                    meta["aliases"]=[]
            except (ValueError,RecursionError,OSError):
                pass
        rows.append(dict(id=folder.name, name=meta.get("title", folder.name),
                         target=meta.get("target"),aliases=meta.get("aliases",[]),
                         time=datetime.fromtimestamp(max(f.stat().st_mtime for f in items)).isoformat(timespec="seconds"),
                         files=[f.name for f in items], size=sum(f.stat().st_size for f in items)))
    return rows[:300]


def attachment(file):
    if file.stat().st_size > MAX:
        raise ValueError("32 MiB")
    return dict(file=file.name, content=base64.b64encode(file.read_bytes()).decode("ascii"))


def download(root, key, name):
    folder = get_folder(root, key)
    file = next((f for f in files(folder) if f.name == name), None)
    if not file:
        raise ValueError("record")
    return attachment(file)


def read(path):
    if not path or not path.is_file() or path.stat().st_size > MAX:
        raise ValueError("文件不存在或超过 32 MiB / Missing or oversized file")
    if path.suffix in (".jsonl", ".csv"):
        return dict(kind="sensors", points=history.read_points(path))
    if path.suffix == ".zip":
        with ZipFile(path) as archive:
            member = next((n for n in RESULTS if n in archive.namelist()), None)
            if not member or archive.getinfo(member).file_size > MAX:
                raise ValueError("Unsupported ZIP / 不支持的结果包")
            data = json.loads(archive.read(member))
    else:
        data = json.loads(path.read_bytes())
    if not isinstance(data, dict):
        raise ValueError("report")
    if data.get("schema") == "inferfit-compare-v1":
        stats = compare_report.analyze(data)
        return dict(kind="comparison", plan=data["plan"], created=data["created"],
                    hardware=[dict(label=t["label"], **t["hardware"]) for t in data["targets"]],
                    stats=stats)
    if data.get("protocol") in (auto.SCHEMA, custom.SCHEMA):
        if any(data.get(k) is not None and not isinstance(data.get(k),str) for k in ("status","model")):
            raise ValueError("Invalid metadata")
        if not isinstance(data.get("rows"), list) or len(data["rows"])>2048:
            raise ValueError("Invalid trials")
        if data["protocol"] == custom.SCHEMA:
            if not custom.validate_saved(data):
                raise ValueError("plan")
        elif data.get("plan") not in [list(map(list, p)) for p in (auto.PLAN, auto.QUICK)]:
            raise ValueError("plan")
        result = dict(kind="inference", model=data.get("model"), status=data.get("status"),
                      summary=auto.summary(data["rows"], data["plan"]))
        if any(r.get("timeline") for r in data["rows"]):
            result["points"] = history.read_points(path)
        return result
    if "mode" in data and data["mode"] in ("scan", "memory") and "hardware" in data:
        return dict(kind="details", details={k: data[k] for k in ("mode", "hardware", "copy") if k in data})
    if str(data.get("protocol", "")).startswith("inferfit-") or path.suffix == ".zip":
        return dict(kind="details", details=data)
    raise ValueError("不是可识别的 InferFit 结果 / Unsupported InferFit report")


def open_record(root, key):
    items = files(get_folder(root, key))
    order = [*RESULTS, "telemetry.jsonl", "sensors.csv"]
    candidates = [f for f in items if f.name in order or f.suffix == ".zip"]
    if not candidates:
        raise ValueError("No records")
    return read(min(candidates, key=lambda f: order.index(f.name) if f.name in order else len(order)))


def parse_upload(args):
    suffix = Path(args["name"]).suffix.lower()
    if suffix not in EXTS:
        raise ValueError("JSON / CSV / JSONL / ZIP")
    raw = base64.b64decode(args["content"], validate=True)
    if len(raw) > MAX:
        raise ValueError("32 MiB")
    with tempfile.TemporaryDirectory(prefix="inferfit-read-") as folder:
        file = Path(folder) / ("input" + suffix)
        file.write_bytes(raw)
        return read(file)
