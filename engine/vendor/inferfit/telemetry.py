"""Read-only host and NVIDIA sampling. No Python packages or elevated access."""
import ctypes as C
import os
from pathlib import Path
from statistics import median
import threading
import time

from . import probes, platforms


def cpu_ticks(raw):
    ticks = {}
    for line in raw.splitlines():
        cols = line.split()
        if len(cols) < 6 or not cols[0].startswith("cpu"):
            continue
        try:
            fields = list(map(int, cols[1:9]))  # guest already included in user/nice
        except ValueError:
            continue
        ticks[cols[0]] = (sum(fields), fields[3]+fields[4])
    return ticks


def cpu_load(old, new):
    values = {}
    for key in old.keys() & new.keys():
        total, idle = (b-a for a, b in zip(old[key], new[key]))
        if total > 0 and 0 <= idle <= total:
            values[key] = round(100*(total-idle)/total, 1)
    result = {}
    if "cpu" in values:
        result["cpu_pct"] = values.pop("cpu")
    if values:
        result["cores"] = values
        result["busy_core_pct"] = max(values.values())
    return result


class Nvidia:
    def __init__(self, index):
        self.lib = C.CDLL("nvml.dll" if os.name == "nt" else "libnvidia-ml.so.1")
        self.handle = C.c_void_p()
        if self.lib.nvmlInit_v2():
            raise OSError("NVML init")
        try:
            if self.lib.nvmlDeviceGetHandleByIndex_v2(int(index), C.byref(self.handle)):
                raise OSError("NVML device")
        except Exception:
            self.close()
            raise

    def close(self):
        self.lib.nvmlShutdown()

    def get(self, name, *args, kind=C.c_uint):
        # NVML scalar and fixed-size struct outputs only.
        fn = getattr(self.lib, "nvmlDeviceGet"+name, None)
        out = kind()
        if fn and fn(self.handle, *args, C.byref(out)) == 0:
            return list(out) if isinstance(out, C.Array) else out.value

    def sample(self):
        row = {}
        for key, name, args, scale in (
            ("rx_mb_s","PcieThroughput",(1,),1000),
            ("tx_mb_s","PcieThroughput",(0,),1000),
            ("pcie_gen","CurrPcieLinkGeneration",(),1),
            ("pcie_width","CurrPcieLinkWidth",(),1),
            ("power_w","PowerUsage",(),1000),
            ("temp_c","Temperature",(0,),1),
            ("sm_mhz","ClockInfo",(1,),1)):
            value = self.get(name,*args)
            if value is not None:
                row[key] = value/scale
        util = self.get("UtilizationRates",kind=C.c_uint*2)
        if util:
            row.update(gpu_pct=util[0], memory_active_pct=util[1])
        mem = self.get("MemoryInfo",kind=C.c_ulonglong*3)
        if mem:
            row["vram_mib"] = mem[2]/1048576
        for suffix in ("ClocksEventReasons","ClocksThrottleReasons"):
            mask = self.get("Current"+suffix,kind=C.c_ulonglong)
            supported = self.get("Supported"+suffix,kind=C.c_ulonglong)
            if mask is not None and supported is not None:
                for key, bit in (("power_cap",4),("thermal",32|64),("power_brake",128)):
                    if supported & bit:
                        row[key] = int(bool(mask & bit))
                break
        return row


def fallback(gpu):
    row = probes.gpu_sample(gpu)
    if gpu:
        fields = probes.smi("utilization.gpu,utilization.memory,clocks.sm",gpu["index"])
        if fields and len(fields[0]) == 3:
            for k, v in zip(("gpu_pct","memory_active_pct","sm_mhz"),fields[0]):
                if probes.number(v) is not None:
                    row[k] = probes.number(v)
    return row


class Monitor:
    def __init__(self, gpu):
        self.gpu = gpu
        self.device = None
        self.stop = threading.Event()
        self.samples = []
        self.peaks = {}
        self.source = "host"

    def __enter__(self):
        if self.gpu:
            try:
                self.device = Nvidia(self.gpu["index"])
                self.source = "nvml"
            except (OSError, AttributeError, ValueError):
                self.source = "nvidia-smi"
        return self

    def begin(self):
        self.start = time.monotonic()
        self.thread = threading.Thread(target=self.collect, daemon=True)
        self.thread.start()
        return self.start

    def collect(self):
        def ticks():
            if os.name=="nt":
                return platforms.windows_ticks()
            return cpu_ticks(probes.read(Path("/proc/stat")))
        old = ticks()
        previous = time.monotonic()
        interval = .25 if self.source != "nvidia-smi" else .8
        while not self.stop.wait(interval):
            now = time.monotonic()
            current = ticks()
            row = cpu_load(old, current)
            row.update(probes.host_sample())
            row.update(self.device.sample() if self.device else fallback(self.gpu))
            end = time.monotonic()
            if self.stop.is_set():
                break
            for key, value in row.items():
                if key != "cores":
                    self.peaks[key] = max(self.peaks.get(key,value),value)
            self.samples.append(dict(start_s=round(previous-self.start,6),
                                     end_s=round(end-self.start,6), **row))
            previous, old = now, current

    def __exit__(self, *exc):
        self.stop.set()
        if hasattr(self,"thread"):
            self.thread.join()
        if self.device:
            self.device.close()


def copy_benchmark():
    """Single-thread payload rate, not the DRAM bus rate."""
    size = 64*1024**2
    if os.name=="nt" and platforms.windows_memory().get("available",0)<512*1024**2:
        return {"status":"low_memory"}
    available = "" if os.name=="nt" else probes.read(Path("/proc/meminfo"))
    for line in available.splitlines():
        if line.startswith("MemAvailable:") and int(line.split()[1]) < 512*1024:
            return {"status":"low_memory"}
    try:
        src = C.create_string_buffer(size)
        dst = C.create_string_buffer(size)
    except MemoryError:
        return {"status":"low_memory"}
    rates = []
    for i in range(6):
        start = time.perf_counter()
        C.memmove(dst,src,size)
        elapsed = time.perf_counter()-start
        if i and elapsed > 0:
            rates.append(round(size/elapsed/1e9,3))
    return dict(status="ok",mib=64,gb_s=median(rates),trials= rates)
