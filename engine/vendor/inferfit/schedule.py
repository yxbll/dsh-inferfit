"""Single-card sessions for the lab plan. The card IDs never select a physical device."""
from dataclasses import dataclass
import re

import json
import os
from pathlib import Path

file = os.environ.get("INFERFIT_LAB")
lab = json.loads(Path(file).read_text(encoding="utf-8-sig")) if file else {}
MODELS = lab.get("models", [])
CARDS = lab.get("cards", {})


@dataclass(frozen=True)
class Batch:
    host: str
    card: str
    label: str
    gpu: bool = False

    @property
    def count(self):
        return 6 if self.gpu else 3


def batches():
    return {name:Batch(**spec) for name,spec in lab.get("batches",{}).items()}


def show():
    total = 0
    print("Batch       Host   Card  Expected    Profile       Jobs")
    for code, batch in batches().items():
        total += batch.count
        print(f"{code:11} {batch.host:6} {batch.card:5} {CARDS[batch.card]:11} "
              f"{batch.label:13} {batch.count:4}")
    print(f"{total} configurations")


def resolve(args):
    batch = batches().get(args.batch)
    if batch:
        if any(x is not None for x in (args.host, args.card, args.layers, args.threads,
                                       args.depths, args.repeats)):
            raise ValueError("Use a custom run without --batch to override the protocol")
        args.host, args.card = batch.host, batch.card
        args.layers = [12, 99] if batch.gpu else [0, 12, 99]
        args.repeats, args.threads = (3, None) if batch.gpu else (5, 4)
        if len(args.models) != 1 or not args.models[0].is_dir():
            raise ValueError("Pass one model directory with --batch")
        names = MODELS if batch.gpu else MODELS[1:2]
        files = [args.models[0] / name for name in names]
    else:
        if not args.host or not args.card:
            raise ValueError("Specify --host and --card, or --batch")
        args.layers = args.layers or [12, 99]
        args.repeats = args.repeats or 3
        files = []
        for path in args.models:
            if path.is_dir():
                files.extend(sorted(path.glob("*.gguf")))
            else:
                files.append(path)
    args.depths = args.depths or [0]
    if not files:
        raise ValueError("No .gguf files found")
    if args.device and not re.fullmatch(r"[a-zA-Z0-9_.:-]+", args.device):
        raise ValueError("Specify one llama-bench device, e.g. CUDA0")
    return list(dict.fromkeys(f.resolve() for f in files))


def sensor(machine, pci):
    cards = machine["gpus"]
    if pci:
        for gpu in cards:
            if gpu.get("pci") == pci.lower():
                return gpu
        raise ValueError("Sensor PCI address not found. Check 'inferfit scan'")
    if len(cards) == 1:
        return cards[0]
    return None


def check_card(batch, gpu):
    if not batch or not gpu:
        return
    expected = CARDS[batches()[batch].card].lower().replace(" ", "")
    name = gpu["name"].lower().replace(" ", "")
    known = re.search(r"(?:rtx|gtx)([0-9]+(?:ti|super)*)", name)
    if expected not in name or (known and expected.isdigit() and known[1]!=expected):
        raise ValueError(f"Batch {batch} expects {expected}, detected {gpu['name']}")
