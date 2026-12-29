"""Explicit machine profiles. Loading the library never discovers a local profile."""
import json
import os
import platform
import re
from pathlib import Path

DEFAULTS = dict(hostname="", cpu="", gpu="", work_dir="InferFit", port=8080,
                model="", terminal="", unit="", config_name="", allow_restart=False,
                reference_mts=None, physical_cores=None, logical_cpus=None, thread_order=[])
NAME = r"[A-Za-z0-9][A-Za-z0-9_.-]*"


def require(ok, name):
    if not ok:
        raise ValueError(f"Invalid or missing profile setting: {name}")


def load(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    return validate(doc)


def validate(doc):
    require(isinstance(doc, dict) and set(doc)<= {"ssh","target"} and
            isinstance(doc.get("target"),dict), "target")
    require(not (set(doc["target"])-DEFAULTS.keys()), "unknown target field")
    t = DEFAULTS | doc["target"]
    for key in ("hostname","cpu","gpu","work_dir","model","terminal","unit","config_name"):
        require(isinstance(t[key],str) and (not t[key] or t[key].isprintable()),key)
    require(re.fullmatch(NAME,t["hostname"]) and t["hostname"]!="replace-me","hostname")
    require(re.fullmatch(NAME,t["work_dir"]), "work_dir")
    require(type(t["port"]) is int and 1<=t["port"]<=65535, "port")
    require(type(t["allow_restart"]) is bool, "allow_restart")
    for k in ("physical_cores","logical_cpus","reference_mts"):
        require(t[k] is None or type(t[k]) is int and 0<t[k]<=100000,k)
    order=t["thread_order"]
    require(isinstance(order,list) and all(type(i) is int and 1<=i<=1024 for i in order)
            and len(set(order))==len(order),"thread_order")
    if t["allow_restart"]:
        require(re.fullmatch(NAME,t["unit"]) and t["unit"].endswith(".service"), "unit")
        require(re.fullmatch(r"/[a-zA-Z0-9_./-]+",t["terminal"]) and
                not set(t["terminal"].split("/")[1:]) & {"",".",".."}, "terminal")
        require(re.fullmatch(NAME,t["config_name"]) and t["config_name"].endswith(".json"),"config_name")
        require(t["model"] and t["cpu"] and t["gpu"],"model, cpu, gpu")
        require(len(order)>=2 and order[0]==t["physical_cores"] and
                max(order)<=(t["logical_cpus"] or 0),"physical_cores, logical_cpus, thread_order")
    return t


def for_run(t,mode):
    require(t["hostname"],"hostname")
    if mode=="cpu":
        require(t["cpu"] and t["physical_cores"] and t["logical_cpus"] and
                t["physical_cores"]<=t["logical_cpus"], "cpu, physical_cores, logical_cpus")
    if mode in ("tune","experts"):
        require(t["allow_restart"],"allow_restart")
    if mode=="experts":
        require(t["physical_cores"]==18 and t["logical_cpus"]>=24,"expert protocol topology")


def matches(t,cpu,names):
    return (bool(t["hostname"]) and platform.node()==t["hostname"] and t["cpu"] in cpu and
            (not t["gpu"] or names==[t["gpu"]]))


def verify_cpus(t):
    groups=set()
    ids=os.sched_getaffinity(0)
    for i in ids:
        p=Path(f"/sys/devices/system/cpu/cpu{i}/topology")
        groups.add(tuple(int((p/k).read_text()) for k in ("physical_package_id","core_id")))
    require(len(ids)==t["logical_cpus"] and len(groups)==t["physical_cores"],"CPU topology")


FILE = os.environ.get("INFERFIT_PROFILE")
TARGET = load(FILE) if FILE else DEFAULTS.copy()
ROOT = Path.home()/TARGET["work_dir"]
