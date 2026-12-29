"""OS primitives. No probes or benchmarks are run at import time."""
import ctypes as ct
from contextlib import contextmanager
import os
import platform


class MemoryStatus(ct.Structure):
    _fields_ = [("length", ct.c_uint32), ("load", ct.c_uint32)] + [
        (name, ct.c_uint64) for name in ("total", "available", "commit_limit",
                                        "commit_free", "virtual", "virtual_free", "extended")
    ]


def windows_memory():
    status = MemoryStatus()
    status.length = ct.sizeof(status)
    if not ct.windll.kernel32.GlobalMemoryStatusEx(ct.byref(status)):
        return {}
    return {"total": status.total, "available": status.available}


def windows_ticks():
    # Kernel time includes idle. All three FILETIME values use the same units.
    idle, kernel, user = (ct.c_uint64() for _ in range(3))
    if not ct.windll.kernel32.GetSystemTimes(ct.byref(idle), ct.byref(kernel), ct.byref(user)):
        return {}
    return {"cpu": (kernel.value + user.value, idle.value)}


def windows_inventory(info, smi):
    import winreg
    def read(key, field):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, "HARDWARE\\DESCRIPTION\\System\\" + key) as h:
                return str(winreg.QueryValueEx(h, field)[0]).strip()
        except OSError:
            return None
    ram = windows_memory()
    if ram:
        info.update(ram_gib=round(ram["total"]/2**30, 3),
                    available_gib=round(ram["available"]/2**30, 3))
    else:
        info["notes"].append("GlobalMemoryStatusEx unavailable")
    info.update(cpu=read("CentralProcessor\\0", "ProcessorNameString") or info["cpu"],
                kernel=platform.release(), dimms=[],
                board={k: read("BIOS", field) for k, field in
                       (("board_name","BaseBoardProduct"), ("board_vendor","BaseBoardManufacturer"),
                        ("board_version","BaseBoardVersion"), ("bios_version","BIOSVersion"))})
    if info["gpus"]:
        for row in smi("index,pci.bus_id,driver_version"):
            if len(row)==3:
                for gpu in info["gpus"]:
                    if str(gpu["index"])==row[0]:
                        gpu.update(pci=row[1],driver=row[2])
    return info


@contextmanager
def exclusive(path):
    """Lock the same first byte across processes; closing the descriptor releases it."""
    with path.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            if not stream.tell():
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            try:
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                if exc.errno not in (11, 13, 36):
                    raise
                raise BlockingIOError("Busy") from exc
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
