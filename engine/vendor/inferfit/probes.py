"""Best-effort Linux inventory and sampled counters. No privilege escalation."""
import os
import csv
import math
import platform
import re
import subprocess
import threading
import time
import tempfile
from pathlib import Path


def read(path):
    try:
        return path.read_text(errors="replace").strip()
    except OSError:
        return ""


def query(cmd):
    try:
        return subprocess.run(cmd, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0), capture_output=True, timeout=3, check=True,
                              text=True, errors="replace").stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def number(text, scale=1):
    try:
        value = float(text) / scale
        if math.isfinite(value) and value >= 0:
            return value
    except (TypeError, ValueError):
        pass
    return None


def dimms(raw):
    """Keep selected fields only. Never include part or serial numbers."""
    result = []
    for block in re.split(r"(?m)^Memory Device\s*$", raw)[1:]:
        entries = dict(re.findall(r"(?m)^\s*([^:\n]+):[ \t]*(.+)$", block))
        if re.match(r"\d+ (MB|GB|TB)", entries.get("Size", "")):
            result.append(dict(size=entries["Size"], type=entries.get("Type"),
                               speed=entries.get("Configured Memory Speed") or
                               entries.get("Configured Clock Speed")))
    return result


def smi(fields, idx=None):
    cmd = ["nvidia-smi", "--query-gpu=" + fields, "--format=csv,noheader,nounits"]
    if idx is not None:
        cmd += ["-i", str(idx)]
    return list(csv.reader(query(cmd).splitlines(), skipinitialspace=True))


def pci_link(root):
    return {key: read(root / key) or None for key in
            ("current_link_speed", "current_link_width", "max_link_speed", "max_link_width")}


def inventory(machine):
    dmi = Path("/sys/class/dmi/id")
    machine["board"] = {key: read(dmi / key) or None for key in
                        ("board_vendor", "board_name", "board_version", "bios_version")}
    machine["kernel"] = platform.release()
    machine["dimms"] = dimms(query(["dmidecode", "--type", "17"]))
    if not machine["dimms"]:
        machine["notes"].append("DIMM layout unavailable. Record memory settings manually.")
    if machine["gpus"]:
        for row in smi("index,pci.bus_id,driver_version"):
            if len(row) != 3:
                continue
            for gpu in machine["gpus"]:
                if str(gpu["index"]) == row[0]:
                    addr = row[1].lower()[-12:]
                    gpu.update(pci=addr, driver=row[2],
                               link=pci_link(Path("/sys/bus/pci/devices") / addr))
    for root in sorted(Path("/sys/bus/pci/devices").glob("*")):
        if not read(root / "class").startswith("0x03"):
            continue
        vendor = {"0x8086": "Intel", "0x1002": "AMD"}.get(read(root / "vendor"))
        if not vendor:
            continue
        desc = query(["lspci", "-s", root.name]).partition(": ")[2].strip()
        machine["gpus"].append(dict(
            name=desc or f"{vendor} {read(root / 'device')}", pci=root.name,
            vendor=vendor, link=pci_link(root),
            total_gib=number(read(root / "mem_info_vram_total"), 1024**3), free_gib=None))
    return machine


def host_sample():
    if os.name=="nt":
        from .platforms import windows_memory
        ram=windows_memory()
        return {"ram_mib":(ram["total"]-ram["available"])/2**20} if ram else {}
    mem = dict(re.findall(r"(?m)^(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+(\d+)",
                          read(Path("/proc/meminfo"))))
    data = {}
    for total, free, label in (("MemTotal", "MemAvailable", "ram_mib"),
                               ("SwapTotal", "SwapFree", "swap_mib")):
        if total in mem and free in mem:
            data[label] = (int(mem[total]) - int(mem[free])) / 1024
    return data


def gpu_sample(gpu):
    result = {}
    if gpu is None:
        return result
    if "index" in gpu:
        rows = smi("memory.used,temperature.gpu,power.draw,pcie.link.gen.current,"
                   "pcie.link.width.current", gpu["index"])
        if len(rows) == 1 and len(rows[0]) == 5:
            keys = ("vram_mib", "temp_c", "power_w", "pcie_gen", "pcie_width")
            result.update(zip(keys, map(number, rows[0])))
    else:
        root = Path("/sys/bus/pci/devices") / gpu["pci"]
        result["vram_mib"] = number(read(root / "mem_info_vram_used"), 1024**2)
        result["pcie_width"] = number(read(root / "current_link_width"))
        speed = read(root / "current_link_speed").split()
        if speed:
            result["pcie_gt_s"] = number(speed[0])
        for node in sorted((root / "hwmon").glob("hwmon*")):
            result["temp_c"] = number(read(node / "temp1_input"), 1000)
            result["power_w"] = number(read(node / "power1_average") or
                                       read(node / "power1_input"), 1_000_000)
            if result["temp_c"] is not None or result["power_w"] is not None:
                break
    return {k: v for k, v in result.items() if v is not None}


def traffic(raw, index):
    """nvidia-smi dmon -s t. Ignore headers, missing values and other GPUs."""
    cols = []
    for line in raw.splitlines():
        parts = line.lower().lstrip("# ").split()
        if "rxpci" in parts and "txpci" in parts:
            cols = parts
        elif cols and len(parts) == len(cols) and parts[0] == str(index):
            for field, key in (("rxpci", "rx_mb_s"), ("txpci", "tx_mb_s")):
                value = number(parts[cols.index(field)])
                if value is not None:
                    yield key, value


class Monitor:
    """Sample during a single process. Missing sensors remain absent."""
    def __init__(self, gpu):
        self.gpu = gpu
        self.stop = threading.Event()
        self.samples = []
        self.dmon = None
        self.peaks = {}

    def collect(self):
        while not self.stop.is_set():
            row = host_sample()
            row.update(gpu_sample(self.gpu))
            if not self.stop.is_set():
                self.samples.append(dict(seconds=round(time.monotonic() - self.start, 3), **row))
            self.stop.wait(1)

    def __enter__(self):
        self.start = time.monotonic()
        if self.gpu and "index" in self.gpu:
            self.stream = tempfile.TemporaryFile()
            try:
                self.dmon = subprocess.Popen(
                    ["nvidia-smi", "dmon", "-i", str(self.gpu["index"]), "-s", "t", "-d", "1"],
                    stdout=self.stream, stderr=subprocess.DEVNULL)
            except OSError:
                self.stream.close()
        self.thread = threading.Thread(target=self.collect, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        if self.dmon:
            self.dmon.terminate()
            try:
                self.dmon.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.dmon.kill()
                self.dmon.wait()
            with self.stream as stream:
                stream.seek(0)
                out = stream.read().decode(errors="replace")
            for k, v in traffic(out, self.gpu["index"]):
                self.peaks[k] = max(self.peaks.get(k, v), v)
        self.thread.join()
        for row in self.samples:
            for k, v in row.items():
                if k != "seconds":
                    self.peaks[k] = max(self.peaks.get(k, v), v)
