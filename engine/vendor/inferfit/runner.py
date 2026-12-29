"""Run one configuration at a time, resuming from verified local inputs."""
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

from . import __version__, results, schedule
from .core import hardware
from .probes import Monitor
from .report import check_output, export


def summary(row, repeats):
    avg = row.get("avg_ts")
    if type(avg) not in (float, int) or not math.isfinite(avg) or avg <= 0:
        raise ValueError("Invalid average token rate")
    samples = row.get("samples_ts")
    if samples is None:
        return dict(average=avg, median=None, cv=None)
    if (not isinstance(samples, list) or len(samples) != repeats or
            any(type(x) not in (float, int) or not math.isfinite(x) or x <= 0 for x in samples)):
        raise ValueError("Invalid sample count or speed")
    cv = statistics.stdev(samples) / statistics.mean(samples) if len(samples) > 1 else None
    return dict(average=avg, median=statistics.median(samples), cv=cv)


def reject_constant(token):
    raise ValueError(f"Non-finite benchmark value: {token}")


def parse(raw, spec):
    rows = json.loads(raw, parse_constant=reject_constant)
    if not isinstance(rows, list):
        raise ValueError("Expected JSON array from llama-bench")
    expected = {(0, 128): "tg"}
    if not spec["depth"]:
        expected[512, 0] = "pp"
    metrics = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("n_gpu_layers") != spec["layers"]:
            raise ValueError("Unexpected GPU layer request in result")
        if row.get("n_depth", 0) != spec["depth"]:
            raise ValueError("Unexpected prefill depth")
        if spec["threads"] and row.get("n_threads") != spec["threads"]:
            raise ValueError("Unexpected CPU thread count")
        kind = expected.pop((row.get("n_prompt"), row.get("n_gen")), None)
        if kind is None:
            raise ValueError("Extra or duplicate record")
        metrics[kind] = summary(row, spec["repeats"])
    if expected:
        raise ValueError("Incomplete measurement")
    json.dumps(rows, allow_nan=False)
    return dict(metrics, records=rows)


def command(binary, model, spec):
    cmd = [str(binary), "-m", str(model), "-ngl", str(spec["layers"]),
           "-p", "0" if spec["depth"] else "512", "-n", "128",
           "-r", str(spec["repeats"]), "-v", "-o", "json"]
    for opt, field in (("-t", "threads"), ("-d", "depth"), ("-dev", "device")):
        if spec[field]:
            cmd.extend([opt, str(spec[field])])
    return cmd


def execute(cmd, spec, gpu, timeout):
    start = time.monotonic()
    result = {"status": "error", "command": cmd}
    with Monitor(gpu) as monitor:
        try:
            proc = subprocess.run(cmd, text=True, capture_output=True, errors="replace",
                                  timeout=timeout)
            result["stderr"] = proc.stderr[-65536:]
            result["exit_code"] = proc.returncode
            if proc.returncode:
                if re.search(r"out of memory|failed to allocate|cudaErrorMemoryAllocation",
                             proc.stderr, re.I):
                    result["status"] = "allocation"
                result["error"] = proc.stderr.strip()[-500:] or f"exit {proc.returncode}"
            else:
                values = parse(proc.stdout, spec)
                match = re.findall(r"offloaded\s+(\d+/\d+)\s+layers", proc.stderr, re.I)
                count = match[-1] if match else None
                backend = str(values["records"][0].get("backends", "")).upper().strip()
                result.update(values, status="ok", offloaded=count)
                if spec["layers"] and ((count and count.startswith("0/")) or backend == "CPU"):
                    result.update(status="fallback", error="GPU requested but CPU-only result")
        except subprocess.TimeoutExpired:
            result.update(status="timeout", error=f"Exceeded {timeout}s")
        except (ValueError, TypeError, OverflowError, OSError) as exc:
            result.update(status="invalid", error=str(exc))
    result.update(elapsed_s=round(time.monotonic() - start, 3),
                  peaks=monitor.peaks, samples=monitor.samples)
    return result


def identity(machine):
    """Omit free RAM, temperature and negotiated idle link state from resume keys."""
    base = {k: machine.get(k) for k in ("cpu", "threads", "board", "dimms", "ram_gib", "kernel")}
    base["gpus"] = [{k: gpu.get(k) for k in ("name", "driver", "pci", "total_gib")}
                    for gpu in machine["gpus"]]
    return base


def run(args, validate):
    files = schedule.resolve(args)
    for path in files:
        validate(str(path))
    matrix = [(m, n, d) for m in files for n in args.layers for d in args.depths]
    print(f"{args.host} / {args.card}   {len(matrix)} jobs   {args.repeats} repetitions")
    if args.dry_run:
        for m, n, d in matrix:
            print(f"{m.name}  -ngl {n}  depth {d}")
        return 0
    binary = shutil.which(args.binary)
    if not binary:
        raise ValueError("llama-bench missing. Set --binary or use --dry-run")
    check_output(args.out)
    machine = hardware()
    gpu = schedule.sensor(machine, args.sensor)
    if len(machine["gpus"]) > 1 and any(args.layers) and (not args.device or args.device == "auto"):
        raise ValueError("Multiple GPUs detected. Use --device and optionally --sensor PCI_ADDRESS")
    schedule.check_card(args.batch, gpu)
    if gpu is None:
        print("No single sensor selected. GPU telemetry unavailable.", file=sys.stderr)
    common = dict(version=__version__, batch=args.batch, host=args.host, card=args.card,
                  series=args.series, threads=args.threads, repeats=args.repeats,
                  device=args.device, gpu=gpu and gpu["name"], sensor=args.sensor,
                  machine=identity(machine), binary_sha256=results.digest(Path(binary)),
                  visibility={k: os.getenv(k) for k in ("CUDA_VISIBLE_DEVICES", "ONEAPI_DEVICE_SELECTOR",
                                                       "GGML_VK_VISIBLE_DEVICES")})
    print("Checking model SHA-256 …", file=sys.stderr, flush=True)
    hashes = {path: results.digest(path) for path in files}
    failures = 0
    with closing(results.database(args.db)) as db:
        for i, (path, ngl, depth) in enumerate(matrix, 1):
            spec = dict(common, model=path.name, sha256=hashes[path], layers=ngl, depth=depth)
            job = results.key_for(spec)
            old = results.prior(db, job)
            print(f"[{i}/{len(matrix)}] {path.name}  ngl={ngl} d={depth}", end=" ", flush=True)
            if old and (old == "ok" or not args.retry_failed):
                print(f"skip ({old})")
                failures += int(old != "ok")
                continue
            result = execute(command(binary, path, spec), spec, gpu, args.timeout)
            result["inventory"] = machine
            results.save(db, job, spec, result)
            if result["status"] == "ok":
                metric = result["tg"]
                label = "median" if metric["median"] else "mean"
                print(f"{metric['median'] or metric['average']:.2f} tok/s ({label})")
            else:
                failures += 1
                print(f"{result['status']}: {result['error'][-160:]}")
    export([args.db], args.out, args.target)
    print(f"Saved {args.out} | {failures} failed")
    return int(failures > 0)
