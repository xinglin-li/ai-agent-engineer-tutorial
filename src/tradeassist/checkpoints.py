"""Copies of a training checkpoint that can leave the machine while training goes on.

A rented GPU can be taken back at any moment. `pack` turns a checkpoint folder into parts small enough to download one
by one, and writes an index last, so whoever reads the index only ever sees a complete copy. `unpack` checks the copy
and puts the folder back, on this machine or on the next one, for `Trainer.train(resume_from_checkpoint=...)`.
"""

import hashlib
import json
import os
import tarfile
from pathlib import Path
from typing import Any

PART_BYTES = 40 * 2**20


def index_path(folder: Path, name: str) -> Path:
    return folder / f"{name}.json"


def pack(checkpoint: Path, name: str, folder: Path, *, part_bytes: int = PART_BYTES) -> dict[str, Any]:
    """Write `checkpoint` as `<name>-<step>.part.NNN` files in `folder`, then point `<name>.json` at them.

    The copy before this one stays, because someone may still be downloading it; older ones are deleted.
    """
    step = int(checkpoint.name.rsplit("-", 1)[1])
    index = index_path(folder, name)
    previous = json.loads(index.read_text(encoding="utf-8")) if index.exists() else None
    archive = folder / f"{name}-{step}.tar"
    with tarfile.open(archive, "w") as tar:
        tar.add(checkpoint, arcname=checkpoint.name)
    digest = hashlib.sha256()
    parts: list[str] = []
    with open(archive, "rb") as f:
        while block := f.read(part_bytes):
            digest.update(block)
            part = folder / f"{name}-{step}.part.{len(parts):03d}"
            part.write_bytes(block)
            parts.append(part.name)
    archive.unlink()
    entry = {"step": step, "checkpoint": checkpoint.name, "sha256": digest.hexdigest(), "parts": parts}
    fresh = index.with_suffix(".tmp")
    fresh.write_text(json.dumps(entry), encoding="utf-8")
    os.replace(fresh, index)
    keep = set(parts) | set(previous["parts"] if previous else [])
    for old in folder.glob(f"{name}-*.part.*"):
        if old.name not in keep:
            old.unlink()
    return entry


def unpack(name: str, folder: Path, out: Path) -> Path | None:
    """Rebuild the packed checkpoint inside `out` and return its folder; None when there is no copy.

    Raises ValueError when a part is damaged. A checkpoint of the same or a later step already in `out` wins.
    """
    index = index_path(folder, name)
    if not index.exists():
        return None
    entry = json.loads(index.read_text(encoding="utf-8"))
    present = {int(p.name.rsplit("-", 1)[1]): p for p in out.glob("checkpoint-*") if p.is_dir()}
    if present and max(present) >= entry["step"]:
        return present[max(present)]
    out.mkdir(parents=True, exist_ok=True)
    archive, digest = out / f"{name}.tar", hashlib.sha256()
    with open(archive, "wb") as f:
        for part in entry["parts"]:
            block = (folder / part).read_bytes()
            digest.update(block)
            f.write(block)
    if digest.hexdigest() != entry["sha256"]:
        archive.unlink()
        raise ValueError(f"{name}: the copy of {entry['checkpoint']} is damaged")
    with tarfile.open(archive) as tar:
        tar.extractall(out, filter="data")
    archive.unlink()
    return out / str(entry["checkpoint"])
