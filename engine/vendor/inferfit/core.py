"""Offline capacity envelope and isolated llama-bench runs."""
import csv
import json
import math
import os
import platform
import subprocess
from pathlib import Path

from .probes import inventory, smi
from . import platforms

GIB = 1024**3


def hardware():
    info = dict(cpu=platform.processor() or platform.machine(), threads=os.cpu_count(),
                ram_gib=None, available_gib=None, gpus=[], notes=[])
    if os.name!="nt":
        try:
            cpu = Path("/proc/cpuinfo").read_text()
            info["cpu"] = next((s.split(":", 1)[1].strip() for s in cpu.splitlines()
                                if s.startswith("model name") and ":" in s), info["cpu"])
            mem = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
            for field, key in [("ram_gib", "MemTotal"), ("available_gib", "MemAvailable")]:
                info[field] = round(int(mem[key].split()[0]) / 1024**2, 3)
        except (OSError, KeyError, ValueError, IndexError):
            info["notes"].append("Linux RAM counters unavailable")
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,name,memory.total,memory.free",
             "--format=csv,noheader,nounits"], creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0), capture_output=True, text=True,
            check=True, timeout=8)
        for idx, name, total, free in csv.reader(result.stdout.splitlines(), skipinitialspace=True):
            info["gpus"].append(dict(index=int(idx), name=name, total_gib=int(total)/1024,
                                     free_gib=int(free)/1024))
    except (OSError, ValueError, subprocess.SubprocessError):
        info["notes"].append("NVIDIA memory unavailable; check nvidia-smi or specify --vram")
    info["platform"]=platform.system()
    return platforms.windows_inventory(info,smi) if os.name=="nt" else inventory(info)


def capacity(weights, ram, vram, kv, reserve):
    """Optimistic weight placement with the full KV budget reserved on GPU."""
    if not all(math.isfinite(x) and x >= 0 for x in (weights, ram, vram, kv, reserve)) or weights == 0:
        raise ValueError("Invalid GiB budget")
    room = vram - reserve - kv
    host_min = max(0, weights - max(0, room))
    if room < 0:
        status = "gpu_reserve_exceeds_budget"
    elif host_min == 0:
        status = "gpu_candidate"
    elif host_min <= ram:
        status = "hybrid_candidate"
    else:
        status = "over_budget"
    return dict(status=status, weights_gib=weights, ram_budget_gib=ram, vram_budget_gib=vram,
                kv_gib=kv, reserve_gib=reserve, gpu_weight_budget_gib=max(0, room),
                min_host_weights_gib=host_min)


def rates(raw, ngl):
    rows = json.loads(raw)
    if not isinstance(rows, list) or len(rows) != 2:
        raise ValueError("Expected separate pp512 and tg128 benchmark records")
    scores = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("n_gpu_layers") != ngl:
            raise ValueError("Unexpected GPU layer setting")
        rate = row.get("avg_ts")
        if type(rate) not in (int, float) or not math.isfinite(rate) or rate <= 0:
            raise ValueError("Invalid throughput")
        scores[row.get("n_prompt"), row.get("n_gen")] = rate
    if set(scores) != {(512, 0), (0, 128)}:
        raise ValueError("Expected pp512 and tg128")
    return dict(pp512=scores[512, 0], tg128=scores[0, 128], records=rows)


def measure(binary, model, ngl, repeats, timeout):
    cmd = [binary, "-m", str(model.resolve()), "-ngl", str(ngl), "-p", "512",
           "-n", "128", "-r", str(repeats), "-o", "json"]
    run = subprocess.run(cmd, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0), capture_output=True, text=True, errors="replace", timeout=timeout)
    if run.returncode:
        raise ValueError(f"llama-bench exit {run.returncode} " + run.stderr.strip()[-400:])
    return rates(run.stdout, ngl)


def sweep(models, layers, target, binary, repeats, timeout, progress):
    results = []
    for model in models:
        for ngl in layers:
            item = dict(model=str(model), ngl=ngl)
            progress(model, ngl)
            try:
                item.update(measure(binary, model, ngl, repeats, timeout))
                item["meets_target"] = item["tg128"] >= target
            except (ValueError, TypeError, OverflowError, subprocess.TimeoutExpired) as exc:
                item["error"] = str(exc)
            results.append(item)
    return sorted(results, key=lambda r: r.get("tg128", -1), reverse=True)
