"""Bounded reader for GGUF v2/v3 metadata. Never loads tensor payloads."""
import os
import struct

from .core import GIB

SCALARS = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i",
           6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
SUPPORTED = {"llama", "qwen2", "qwen2moe", "qwen3", "qwen3moe"}
FIELDS = ("block_count", "context_length", "embedding_length", "attention.head_count",
          "attention.head_count_kv", "attention.key_length", "attention.value_length",
          "attention.sliding_window", "expert_count", "expert_used_count")
WANTED = {f"{arch}.{field}" for arch in SUPPORTED for field in FIELDS}
WANTED.update(("general.architecture", "split.count"))


class Reader:
    def __init__(self, stream):
        self.stream = stream
        self.limit = min(os.fstat(stream.fileno()).st_size, 512 * 1024**2)
        self.string_items = 2_000_000

    def take(self, size, skip=False):
        if size > self.limit - self.stream.tell():
            raise ValueError("Truncated GGUF or metadata exceeds 512 MiB")
        if skip:
            self.stream.seek(size, 1)
            return
        data = self.stream.read(size)
        if len(data) != size:
            raise ValueError("Truncated GGUF")
        return data

    def number(self, fmt):
        return struct.unpack("<" + fmt, self.take(struct.calcsize("<" + fmt)))[0]

    def string(self):
        length = self.number("Q")
        if length > 1024:
            raise ValueError("Oversized GGUF key or architecture")
        return self.take(length).decode("utf-8")

    def skip_array(self):
        kind, count = self.number("I"), self.number("Q")
        if kind in SCALARS:
            self.take(count * struct.calcsize("<" + SCALARS[kind]), skip=True)
        elif kind == 8:
            if count > self.string_items:
                raise ValueError("Too many GGUF string entries")
            self.string_items -= count
            for _ in range(count):
                self.take(self.number("Q"), skip=True)
        else:
            raise ValueError("Unsupported GGUF array element type")

    def metadata(self):
        if self.take(4) != b"GGUF" or self.number("I") not in (2, 3):
            raise ValueError("Expected little-endian GGUF v2 or v3")
        if not self.number("Q"):
            raise ValueError("GGUF has no tensors")
        count = self.number("Q")
        if count > 65536:
            raise ValueError("Too many GGUF metadata keys")
        values = {}
        for _ in range(count):
            key = self.string()
            kind = self.number("I")
            if key in values:
                raise ValueError("Duplicate GGUF architecture field")
            if kind in SCALARS:
                value = self.number(SCALARS[kind])
            elif kind == 8 and key == "general.architecture":
                value = self.string()
            elif key in WANTED:
                raise ValueError("Expected scalar GGUF architecture fields; use --kv")
            elif kind == 8:
                self.take(self.number("Q"), skip=True)
                continue
            elif kind == 9:
                self.skip_array()
                continue
            else:
                raise ValueError("Unknown GGUF metadata type")
            if key in WANTED:
                values[key] = value
        if values.get("split.count", 1) != 1:
            raise ValueError("Split GGUF detected. Supply total --weights and manual --kv")
        return values


def estimate(path, context):
    with path.open("rb") as stream:
        data = Reader(stream).metadata()
    arch = data.get("general.architecture")
    if arch not in SUPPORTED:
        raise ValueError("Unsupported GGUF architecture for automatic KV. Supply --kv in GiB")

    def read(field, default=None):
        value = data.get(f"{arch}.{field}", default)
        if type(value) is not int or not 0 < value <= 2**32:
            raise ValueError(f"Missing or invalid {arch}.{field}. Supply --kv in GiB")
        return value

    if data.get(f"{arch}.attention.sliding_window", 0):
        raise ValueError("Sliding-window KV sizing is unsupported. Supply --kv in GiB")
    if type(context) is not int or not 0 < context <= 2**32:
        raise ValueError("Invalid context length")
    blocks, heads = read("block_count"), read("attention.head_count")
    kv_heads = read("attention.head_count_kv", heads)
    if heads % kv_heads:
        raise ValueError("Invalid attention head grouping")
    dim, remainder = divmod(read("embedding_length"), heads)
    key = read("attention.key_length", None if remainder else dim)
    value = read("attention.value_length", None if remainder else dim)
    train = read("context_length") if f"{arch}.context_length" in data else None
    per_token = blocks * kv_heads * (key + value) * 2
    notes = ["Single sequence, full attention, FP16 K and V on GPU; excludes padding and scratch space."]
    if train and context > train:
        notes.append("Requested context exceeds the declared training context.")
    result = dict(architecture=arch, blocks=blocks, attention_heads=heads, kv_heads=kv_heads,
                  key_length=key, value_length=value, trained_context=train, context=context,
                  kv_bytes_per_token=per_token, kv_gib=per_token * context / GIB, notes=notes)
    for field in ("expert_count", "expert_used_count"):
        if f"{arch}.{field}" in data:
            result[field] = read(field)
    return result
