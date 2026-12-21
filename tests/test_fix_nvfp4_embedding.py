"""The NVFP4 embedding fix: exact number formats, and a small fake checkpoint rewritten end to end."""

import importlib.util
import json
import struct
import sys
from pathlib import Path
from types import ModuleType

import numpy as np


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("fix_nvfp4_embedding", Path("scripts/fix_nvfp4_embedding.py"))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["fix_nvfp4_embedding"] = module
    spec.loader.exec_module(module)
    return module


fix = _script()


def test_fp8_e4m3_codes_decode_to_their_values() -> None:
    codes = np.array([0x00, 0x01, 0x08, 0x38, 0x40, 0x7E, 0xB8, 0x7F, 0xFF], dtype=np.uint8)
    out = fix.decode_e4m3(codes)
    assert out[:7].tolist() == [0.0, 2.0**-9, 2.0**-6, 1.0, 2.0, 448.0, -1.0]  # smallest subnormal, 1, the largest
    assert np.isnan(out[7:]).all()  # E4M3 has no infinities; S.1111.111 is NaN


def test_nvfp4_unpacks_the_lower_nibble_first_and_applies_both_scales() -> None:
    # 16 values in one block: byte 0x21 holds 0.5 (code 1, low nibble) then 1.0 (code 2, high nibble)
    packed = np.array([[0x21, 0x43, 0x65, 0x87, 0xA9, 0xCB, 0xED, 0x0F]], dtype=np.uint8)
    scale = np.array([[0x40]], dtype=np.uint8)  # 2.0
    out = fix.dequantize_nvfp4(packed, scale, global_scale=0.25)
    codes = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 0]
    assert out.tolist() == [[float(fix.E2M1[c]) * 2.0 * 0.25 for c in codes]]


def test_bf16_bits_round_to_nearest_even() -> None:
    x = np.array([1.0, -2.5, 1 + 2**-8, 1 + 3 * 2**-8], dtype=np.float32)  # the last two are exact ties
    assert fix.to_bf16_bits(x).tolist() == [0x3F80, 0xC020, 0x3F80, 0x3F82]


def _write(path: Path, tensors: dict[str, tuple[str, list[int], bytes]]) -> None:
    fix._write_safetensors(path, [(k, d, s, b) for k, (d, s, b) in tensors.items()], {"format": "pt"})


def _read(path: Path) -> dict[str, tuple[str, list[int], bytes]]:
    start, header = fix.read_header(path)
    data = path.read_bytes()
    header.pop("__metadata__", None)
    return {
        k: (v["dtype"], v["shape"], data[start + v["data_offsets"][0] : start + v["data_offsets"][1]])
        for k, v in header.items()
    }


def test_a_checkpoint_gets_a_bf16_embedding_and_keeps_everything_else(tmp_path: Path) -> None:
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    rng = np.random.default_rng(0)
    packed = rng.integers(0, 256, size=(4, 16), dtype=np.uint8)  # 4 rows of 32 values
    scale = np.full((4, 2), 0x38, dtype=np.uint8)  # 1.0 per block
    emb = "model.language_model.embed_tokens"
    _write(
        src / "model-00001-of-00002.safetensors",
        {
            f"{emb}.weight": ("U8", [4, 16], packed.tobytes()),
            f"{emb}.weight_scale": ("F8_E4M3", [4, 2], scale.tobytes()),
            f"{emb}.weight_scale_2": ("F32", [1], np.array([0.5], dtype=np.float32).tobytes()),
            "lm_head.weight": ("U8", [4, 16], packed.tobytes()),
        },
    )
    _write(src / "model-00002-of-00002.safetensors", {"model.norm.weight": ("BF16", [32], b"\x80\x3f" * 32)})
    weight_map = {
        f"{emb}.weight": "model-00001-of-00002.safetensors",
        f"{emb}.weight_scale": "model-00001-of-00002.safetensors",
        f"{emb}.weight_scale_2": "model-00001-of-00002.safetensors",
        "lm_head.weight": "model-00001-of-00002.safetensors",
        "model.norm.weight": "model-00002-of-00002.safetensors",
    }
    (src / "model.safetensors.index.json").write_text(json.dumps({"metadata": {}, "weight_map": weight_map}))
    layers = {emb: {"quant_algo": "W4A16_NVFP4"}, "lm_head": {"quant_algo": "W4A16_NVFP4"}}
    (src / "config.json").write_text(
        json.dumps({"quantization_config": {"quantized_layers": dict(layers), "exclude_modules": []}})
    )
    (src / "hf_quant_config.json").write_text(
        json.dumps({"quantization": {"quantized_layers": dict(layers), "exclude_modules": []}})
    )

    report = fix.fix_checkpoint(src, dst)

    out = _read(dst / "model-00001-of-00002.safetensors")
    assert set(out) == {f"{emb}.weight", "lm_head.weight"}  # scales of the table are gone, lm_head untouched
    dtype, shape, raw = out[f"{emb}.weight"]
    assert (dtype, shape) == ("BF16", [4, 32])
    values = (np.frombuffer(raw, dtype=np.uint16).astype(np.uint32) << 16).view(np.float32).reshape(4, 32)
    assert np.array_equal(values, fix.dequantize_nvfp4(packed, scale, 0.5))  # E2M1 times 0.5 is exact in BF16
    assert out["lm_head.weight"] == ("U8", [4, 16], packed.tobytes())
    assert (dst / "model-00002-of-00002.safetensors").read_bytes() == (
        src / "model-00002-of-00002.safetensors"
    ).read_bytes()
    index = json.loads((dst / "model.safetensors.index.json").read_text())["weight_map"]
    assert f"{emb}.weight_scale" not in index and "lm_head.weight" in index
    for quant in (
        json.loads((dst / "config.json").read_text())["quantization_config"],
        json.loads((dst / "hf_quant_config.json").read_text())["quantization"],
    ):
        assert emb not in quant["quantized_layers"] and "lm_head" in quant["quantized_layers"]
        assert quant["exclude_modules"] == [emb]
    assert report["dropped"] == [f"{emb}.weight_scale", f"{emb}.weight_scale_2"]
    assert json.loads((dst / "FIXED.json").read_text())["shape"] == [4, 32]
    (start,) = struct.unpack("<Q", (dst / "model-00001-of-00002.safetensors").read_bytes()[:8])
    assert (8 + start) % 8 == 0  # tensor data stays 8-byte aligned
