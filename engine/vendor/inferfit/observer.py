"""Passive telemetry for the current machine or a profile-checked SSH Linux target."""
from collections import deque
from contextlib import suppress
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import argparse

from . import core, platforms, probes, profile, telemetry
from .localize import link_limit


def finite(value):
    return type(value) in (int,float) and math.isfinite(value) and value>=0


def reject_spikes(sample):
    """Filter impossible readings in the display copy, never the original file."""
    result=sample.copy()
    limit=link_limit(result)
    if limit:
        for key in ("rx_mb_s","tx_mb_s"):
            if finite(result.get(key)) and result[key]>limit:
                result.pop(key)
                result[key+"_invalid"]=1
    return result


def linux_ticks():
    return telemetry.cpu_ticks(probes.read(Path("/proc/stat")))


def host():
    machine=core.hardware()
    cards=[g for g in machine["gpus"] if "index" in g]
    return dict(cpu=machine["cpu"],threads=machine["threads"],ram_gib=machine["ram_gib"],
                platform=machine.get("platform"),gpus=[dict(index=g["index"],name=g["name"],
                total_gib=g["total_gib"]) for g in cards])


class Sampler:
    def __init__(self,hardware=None,gpu_index=None):
        self.info=hardware or host()
        self.device=None
        self.ps=None
        self.ticks=platforms.windows_ticks if os.name=="nt" else linux_ticks
        self.old=self.ticks()
        self.card=next((c for c in self.info["gpus"] if gpu_index is None or c["index"]==gpu_index),None)
        if self.card:
            try:
                self.device=telemetry.Nvidia(self.card["index"])
            except (OSError, AttributeError, ValueError):
                pass
        if os.name=="nt":
            try:
                import psutil
                psutil.cpu_percent(percpu=True)
                self.ps=psutil
            except (ImportError,OSError,RuntimeError):
                pass

    def sample(self):
        ticks=self.ticks()
        cpu=telemetry.cpu_load(self.old,ticks)
        self.old=ticks
        if self.ps:
            with suppress(OSError,RuntimeError,ValueError):
                values=self.ps.cpu_percent(percpu=True)
                if values:
                    cpu.update(cores={f"cpu{i}":v for i,v in enumerate(values)},busy_core_pct=max(values))
        row={**cpu,**probes.host_sample()}
        if self.card:
            if self.device:
                row.update(self.device.sample())
            else:
                row.update(telemetry.fallback(self.card))
        for name,maximum in (("ram",self.info["ram_gib"]),("vram",(self.card or {}).get("total_gib"))):
            used=row.get(name+"_mib")
            if finite(used) and finite(maximum) and maximum:
                row[name+"_pct"]=round(100*used/(1024*maximum),2)
        row["at"]=datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        row["gpu_index"]=self.card["index"] if self.card else None
        return reject_spikes(row)

    def close(self):
        if self.device:
            self.device.close()
            self.device=None


def stream(stop,interval,emit,remote=False,limit=None,gpu_index=None):
    inventory=host()
    if remote and not profile.matches(profile.TARGET,inventory["cpu"],[g["name"] for g in inventory["gpus"]]):
        raise ValueError("Target mismatch")
    sampler=Sampler(inventory,gpu_index)
    inventory["source"]="nvml" if sampler.device else "nvidia-smi" if sampler.card else "host"
    inventory["gpu_index"]=sampler.card["index"] if sampler.card else None
    try:
        emit({"hardware":inventory})
        count=0
        while not stop.wait(interval):
            emit({"sample":sampler.sample()})
            count+=1
            if limit and count>=limit:
                break
    finally:
        sampler.close()


class Timeline:
    def __init__(self,capacity=300):
        self.lock=threading.Lock()
        self.samples=deque(maxlen=capacity)
        self.hardware={}
        self.target=""

    def reset(self,target):
        with self.lock:
            self.samples.clear()
            self.hardware={}
            self.target=target

    def add(self,frame):
        with self.lock:
            if "hardware" in frame:
                self.hardware=frame["hardware"]
            elif "sample" in frame:
                self.samples.append(frame["sample"])

    def snapshot(self,n=300):
        with self.lock:
            return dict(target=self.target,hardware=self.hardware,samples=list(self.samples)[-n:])


def watch_remote(path,stop,interval,emit,login=None):
    from .remote import prepare, program_bytes, login_for
    from .password_ssh import execute
    args,wire,node=prepare(path,"watch",interval=interval)
    def deliver(line):
        frame=json.loads(line)
        if not isinstance(frame,dict) or not isinstance(frame.get("sample",frame.get("hardware")),dict):
            raise ValueError("Unexpected telemetry")
        emit(frame)
    session=login_for(node,login)
    if session:
        execute(session,args[-1],wire+program_bytes(),stop=stop,on_line=deliver,maximum=256*1024,timeout=40)
        if not stop.is_set():
            raise ConnectionError("SSH telemetry disconnected")
        return
    payload=program_bytes()
    # Only one SSH connection per session. A closed pipe ends the remote observer.
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                          creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as proc:
        done=threading.Event()
        last=[time.monotonic()]
        def watchdog():
            while not done.wait(.2):
                if stop.is_set() or time.monotonic()-last[0]>40:
                    with suppress(OSError):
                        proc.terminate()
                    return
        threading.Thread(target=watchdog,daemon=True).start()
        try:
            proc.stdin.write(wire+payload)
            proc.stdin.close()
            while not stop.is_set():
                line=proc.stdout.readline(256*1024)
                if not line:
                    if stop.is_set():
                        return
                    raise ConnectionError("SSH telemetry disconnected")
                last[0]=time.monotonic()
                deliver(line)
        finally:
            done.set()
            if proc.poll() is None:
                with suppress(OSError):
                    proc.terminate()


def agent(argv):
    parser=argparse.ArgumentParser()
    parser.add_argument("--interval",type=int,choices=(1,2,5),default=2)
    parser.add_argument("--send",action="store_true",required=True)
    opts=parser.parse_args(argv)
    profile.for_run(profile.TARGET,"watch")
    def emit(frame):
        print(json.dumps(frame,allow_nan=False),flush=True)
    try:
        stream(threading.Event(),opts.interval,emit,remote=True)
    except BrokenPipeError:
        return 0
    return 0


def main(argv=None):
    from .i18n import text,language_help
    parser=argparse.ArgumentParser(description=text("只读传感器采样","Read-only telemetry"))
    language_help(parser)
    target=parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--local",action="store_true",help=text("此电脑","This computer"))
    target.add_argument("--profile",type=Path,help=text("SSH 档案","SSH profile"))
    parser.add_argument("--interval",type=int,default=2,choices=(1,2,5))
    parser.add_argument("--samples",type=int,default=10)
    parser.add_argument("--out",type=Path)
    opts=parser.parse_args(argv)
    if not 1<=opts.samples<=86400:
        parser.error("--samples must be in 1..86400")
    stop=threading.Event()
    count=0
    output=opts.out.open("x",encoding="utf-8") if opts.out else sys.stdout
    def emit(frame):
        nonlocal count
        print(json.dumps(frame,ensure_ascii=False,allow_nan=False),file=output,flush=True)
        if "sample" in frame:
            count+=1
            if count>=opts.samples:
                stop.set()
    try:
        if opts.profile:
            watch_remote(opts.profile,stop,opts.interval,emit)
        else:
            if profile.TARGET["hostname"] and profile.TARGET["hostname"]!=__import__("platform").node():
                raise ValueError("Profile targets another host")
            stream(stop,opts.interval,emit)
        return 0 if count==opts.samples else 1
    finally:
        stop.set()
        if opts.out:
            output.close()
