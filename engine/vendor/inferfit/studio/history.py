"""Offline historical sensor data, completely separate from the live API snapshot."""
import csv
from datetime import datetime,timedelta
import json
from pathlib import Path
from zipfile import ZipFile, BadZipFile
from ..observer import finite, reject_spikes

LIMIT=32*1024*1024
FIELDS=("cpu_pct","gpu_pct","busy_core_pct","ram_pct","vram_pct","memory_active_pct",
        "ram_mib","vram_mib","temp_c","power_w","sm_mhz","rx_mb_s","tx_mb_s","swap_mib",
        "power_cap","power_brake","thermal","pcie_gen","pcie_width")


def read_points(path):
    path=Path(path)
    if path.stat().st_size>LIMIT:
        raise ValueError("File too large / 文件过大")
    points=[]
    hardware={}
    def push(sample,dt):
        row={k:sample[k] for k in FIELDS if finite(sample.get(k))}
        if not row:
            return
        gpu=next((g for g in hardware.get("gpus",[]) if g.get("index")==hardware.get("gpu_index",0)),{})
        for field,total in (("ram",hardware.get("ram_gib")),("vram",gpu.get("total_gib"))):
            k=field+"_mib"
            if k in row and finite(total) and total:
                row[field+"_pct"]=round(row[k]*100/(1024*total),2)
        row["time"]=dt.astimezone().strftime("%H:%M:%S")
        row["at"]=dt.isoformat()
        points.append(reject_spikes(row))
        if len(points)>30000:
            raise ValueError("Too many points / 采样点过多")
    try:
        if path.suffix.lower()==".csv":
            with path.open(encoding="utf-8-sig",newline="") as f:
                for r in csv.DictReader(f):
                    push({k:float(r[k]) for k in FIELDS if r.get(k)},datetime.fromisoformat(r["timestamp_utc"]))
        elif path.suffix.lower()==".jsonl":
            with path.open(encoding="utf-8-sig") as f:
                for raw in f:
                    frame=json.loads(raw)
                    if "hardware" in frame:
                        hardware=frame["hardware"]
                    if "sample" in frame:
                        row=frame["sample"]
                        push(row,datetime.fromisoformat(row["at"]))
        else:
            if path.suffix.lower()==".zip":
                with ZipFile(path) as z:
                    if z.getinfo("results.json").file_size>LIMIT:
                        raise ValueError()
                    doc=json.loads(z.read("results.json"))
            else:
                doc=json.loads(path.read_text(encoding="utf-8-sig"))
            hardware=doc.get("hardware",{})
            for trial in doc["rows"]:
                start=datetime.fromisoformat(trial["at"])
                for item in trial.get("timeline",[]):
                    push(item,start+timedelta(seconds=float(item["end_s"])))
    except (BadZipFile,AttributeError,KeyError,TypeError,ValueError,OverflowError,RecursionError,csv.Error) as exc:
        raise ValueError("Unsupported or invalid sensor archive / 无法读取采样文件") from exc
    if not points:
        raise ValueError("No sensor samples / 无可用采样")
    return points
