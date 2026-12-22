"""Checkpoint copies: complete, checked, and never pointing at a half-written set of parts."""

import json
from pathlib import Path

import pytest

from tradeassist.checkpoints import pack, unpack


def _checkpoint(root: Path, step: int, size: int = 1000) -> Path:
    folder = root / f"checkpoint-{step}"
    folder.mkdir(parents=True)
    (folder / "adapter_model.safetensors").write_bytes(bytes([step % 256]) * size)
    (folder / "trainer_state.json").write_text(json.dumps({"global_step": step}))
    return folder


def test_a_packed_checkpoint_comes_back_identical(tmp_path: Path) -> None:
    source = _checkpoint(tmp_path / "train", 25, size=50_000)
    entry = pack(source, "sft", tmp_path, part_bytes=16_000)
    assert entry["step"] == 25 and len(entry["parts"]) > 1
    back = unpack("sft", tmp_path, tmp_path / "next machine")
    assert back is not None and back.name == "checkpoint-25"
    assert {p.name: p.read_bytes() for p in back.iterdir()} == {p.name: p.read_bytes() for p in source.iterdir()}
    assert [p.name for p in (tmp_path / "next machine").iterdir()] == ["checkpoint-25"]


def test_no_copy_means_a_fresh_start(tmp_path: Path) -> None:
    assert unpack("sft", tmp_path, tmp_path / "out") is None


def test_the_copy_before_the_newest_stays_for_a_download_in_progress(tmp_path: Path) -> None:
    for step in (25, 50, 75):
        pack(_checkpoint(tmp_path / "train", step), "sft", tmp_path)
    left = sorted(p.name for p in tmp_path.glob("sft-*.part.*"))
    assert left == ["sft-50.part.000", "sft-75.part.000"]
    assert json.loads((tmp_path / "sft.json").read_text())["step"] == 75
    assert not list(tmp_path.glob("*.tar")) and not list(tmp_path.glob("*.tmp"))


def test_two_runs_in_one_folder_do_not_delete_each_other(tmp_path: Path) -> None:
    pack(_checkpoint(tmp_path / "a", 5), "sft", tmp_path)
    for step in (5, 10, 15):
        pack(_checkpoint(tmp_path / "b", step), "grpo", tmp_path)
    assert unpack("sft", tmp_path, tmp_path / "out") is not None


def test_a_damaged_part_is_refused(tmp_path: Path) -> None:
    entry = pack(_checkpoint(tmp_path / "train", 25), "sft", tmp_path)
    part = tmp_path / entry["parts"][0]
    part.write_bytes(part.read_bytes()[:-1])
    with pytest.raises(ValueError, match="damaged"):
        unpack("sft", tmp_path, tmp_path / "out")
    assert not list((tmp_path / "out").iterdir())


def test_a_newer_local_checkpoint_wins_over_the_copy(tmp_path: Path) -> None:
    pack(_checkpoint(tmp_path / "train", 25), "sft", tmp_path)
    newer = _checkpoint(tmp_path / "out", 50)
    assert unpack("sft", tmp_path, tmp_path / "out") == newer
