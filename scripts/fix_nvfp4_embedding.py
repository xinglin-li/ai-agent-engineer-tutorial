"""Make Meta's NVFP4 release of Muse Glimmer 1.5 loadable in vLLM 0.35 by storing its embedding table as BF16.

    python scripts/fix_nvfp4_embedding.py SRC_DIR DST_DIR [--module model.language_model.embed_tokens]

The release is a ModelOpt MIXED_PRECISION checkpoint that also quantizes the embedding table (W4A16_NVFP4). vLLM 0.35
does not quantize embeddings: it allocates the table as BF16 [vocab, hidden] and fails on the packed tensor
[vocab, hidden / 2] ("size of tensor a (6656) must match the size of tensor b (3328)"). This script dequantizes that
one table and leaves every other layer as Meta shipped it.

NVFP4 stores two 4-bit E2M1 values per byte, the lower nibble first, with one FP8 (E4M3) scale per 16 values and one
FP32 scale for the whole tensor:

    weight = e2m1(nibble) * weight_scale[block] * weight_scale_2

On 5,000 rows spread over the 202,048-token vocabulary the dequantized table matches the BF16 release with cosine
similarity 0.995 per row (relative error about 9.5%, the usual size of 4-bit rounding); with the nibbles swapped it is 0.

DST_DIR gets a rewritten copy of the shard that holds the table, links to the other shards, and edited
`config.json`, `hf_quant_config.json` and `model.safetensors.index.json` (the module moves from `quantized_layers`
to `exclude_modules`). `FIXED.json` records what changed. Only numpy is needed; safetensors files are read and
written directly (an 8-byte header length, a JSON header, then the raw tensors).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
from pathlib import Path
from typing import Any

import numpy as np

E2M1 = np.array([0, 0.5, 1, 1.5, 2, 3, 4, 6, -0.0, -0.5, -1, -1.5, -2, -3, -4, -6], dtype=np.float32)
BLOCK = 16
DEFAULT_MODULE = "model.language_model.embed_tokens"
QUANT_SUFFIXES = ("weight_scale", "weight_scale_2", "input_scale")


def decode_e4m3(raw: np.ndarray) -> np.ndarray:
    """FP8 E4M3 (finite-only variant, bias 7) bytes to float32; 0x7F and 0xFF are NaN."""
    b = raw.astype(np.uint8)
    sign = np.where(b >> 7 == 1, -1.0, 1.0).astype(np.float32)
    exp = ((b >> 3) & 0x0F).astype(np.int32)
    mant = (b & 0x07).astype(np.float32)
    normal = (1 + mant / 8) * np.exp2(exp - 7).astype(np.float32)
    subnormal = (mant / 8) * np.float32(2.0**-6)
    out = sign * np.where(exp == 0, subnormal, normal)
    return np.where((b & 0x7F) == 0x7F, np.float32(np.nan), out).astype(np.float32)


def dequantize_nvfp4(packed: np.ndarray, scale: np.ndarray, global_scale: float) -> np.ndarray:
    """uint8 [rows, cols / 2] plus FP8 bytes [rows, cols / 16] and a scalar to float32 [rows, cols]."""
    rows = packed.shape[0]
    nibbles = np.stack([packed & 0x0F, packed >> 4], axis=-1).reshape(rows, -1)  # lower nibble first
    values = E2M1[nibbles]
    block_scale = np.repeat(decode_e4m3(scale), BLOCK, axis=1)
    out: np.ndarray = values * block_scale * np.float32(global_scale)
    return out


def to_bf16_bits(x: np.ndarray) -> np.ndarray:
    """float32 to bfloat16 bit patterns (uint16), rounding to nearest even."""
    bits = np.ascontiguousarray(x, dtype=np.float32).view(np.uint32)
    rounding = ((bits >> 16) & 1) + np.uint32(0x7FFF)
    return ((bits + rounding) >> 16).astype(np.uint16)


def read_header(path: Path) -> tuple[int, dict[str, Any]]:
    """(byte offset where tensor data starts, header) of a safetensors file."""
    with path.open("rb") as f:
        (n,) = struct.unpack("<Q", f.read(8))
        return 8 + n, json.loads(f.read(n))


def _write_safetensors(
    path: Path, tensors: list[tuple[str, str, list[int], memoryview | bytes]], meta: dict[str, str]
) -> None:
    header: dict[str, Any] = {"__metadata__": meta} if meta else {}
    offset = 0
    for name, dtype, shape, data in tensors:
        header[name] = {"dtype": dtype, "shape": shape, "data_offsets": [offset, offset + len(data)]}
        offset += len(data)
    blob = json.dumps(header, separators=(",", ":")).encode()
    blob += b" " * (-len(blob) % 8)  # keep the data 8-byte aligned, as the safetensors writer does
    with path.open("wb") as f:
        f.write(struct.pack("<Q", len(blob)))
        f.write(blob)
        for *_, data in tensors:
            f.write(data)


def rewrite_shard(src: Path, dst: Path, module: str) -> dict[str, Any]:
    """Copy `src` to `dst` with `module.weight` dequantized to BF16 and its scale tensors dropped."""
    start, header = read_header(src)
    meta = header.pop("__metadata__", {})
    weight, scale, scale_2 = (f"{module}.{s}" for s in ("weight", "weight_scale", "weight_scale_2"))
    dropped = [f"{module}.{s}" for s in QUANT_SUFFIXES if f"{module}.{s}" in header]
    view = memoryview(src.read_bytes())  # one shard (about 3.5 GB for Muse) fits in a Colab VM's memory

    def raw(name: str) -> memoryview:
        a, b = header[name]["data_offsets"]
        return view[start + a : start + b]

    rows, half = header[weight]["shape"]
    packed = np.frombuffer(raw(weight), dtype=np.uint8).reshape(rows, half)
    block = np.frombuffer(raw(scale), dtype=np.uint8).reshape(rows, half * 2 // BLOCK)
    global_scale = float(np.frombuffer(raw(scale_2), dtype=np.float32)[0])
    table = np.empty((rows, half * 2), dtype=np.uint16)
    for lo in range(0, rows, 8192):  # in slices, so a 200k-row table needs about 1 GB of working memory
        table[lo : lo + 8192] = to_bf16_bits(
            dequantize_nvfp4(packed[lo : lo + 8192], block[lo : lo + 8192], global_scale)
        )
    out: list[tuple[str, str, list[int], memoryview | bytes]] = []
    for name, info in sorted(header.items(), key=lambda kv: kv[1]["data_offsets"][0]):
        if name in dropped:
            continue
        if name == weight:
            out.append((name, "BF16", [rows, half * 2], table.tobytes()))
        else:
            out.append((name, info["dtype"], info["shape"], raw(name)))
    _write_safetensors(dst, out, meta)
    return {"module": module, "shape": [rows, half * 2], "global_scale": global_scale, "dropped": dropped}


def _drop_from_quant_config(quant: dict[str, Any], module: str) -> None:
    quant.get("quantized_layers", {}).pop(module, None)
    excluded = quant.setdefault("exclude_modules", [])
    if module not in excluded:
        excluded.append(module)


def _link(src: Path, dst: Path) -> None:
    """A symlink to an unchanged shard; a hard link or a copy where symlinks are not allowed (Windows)."""
    try:
        os.symlink(src.resolve(), dst)
    except OSError:
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)


def fix_checkpoint(src: Path, dst: Path, module: str = DEFAULT_MODULE) -> dict[str, Any]:
    index = json.loads((src / "model.safetensors.index.json").read_text())
    shard = index["weight_map"][f"{module}.weight"]
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        target = dst / item.name
        if item.name == shard or target.exists() or item.is_dir():
            continue
        if item.suffix == ".safetensors":
            _link(item, target)
        else:
            shutil.copy2(item, target)
    report = rewrite_shard(src / shard, dst / shard, module)
    for name in report["dropped"]:
        index["weight_map"].pop(name, None)
    (dst / "model.safetensors.index.json").write_text(json.dumps(index, indent=2))
    config = json.loads((src / "config.json").read_text())
    if "quantization_config" in config:
        _drop_from_quant_config(config["quantization_config"], module)
    (dst / "config.json").write_text(json.dumps(config, indent=2))
    if (src / "hf_quant_config.json").exists():
        hf_quant = json.loads((src / "hf_quant_config.json").read_text())
        _drop_from_quant_config(hf_quant.get("quantization", hf_quant), module)
        (dst / "hf_quant_config.json").write_text(json.dumps(hf_quant, indent=2))
    report["shard"] = shard
    (dst / "FIXED.json").write_text(json.dumps({"source": str(src), **report}, indent=2))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("src", type=Path)
    parser.add_argument("dst", type=Path)
    parser.add_argument("--module", default=DEFAULT_MODULE)
    args = parser.parse_args()
    print(json.dumps(fix_checkpoint(args.src, args.dst, args.module)))


if __name__ == "__main__":
    main()
