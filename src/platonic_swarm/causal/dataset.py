"""Load 002 entities and sealed freeze manifests."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_entities(path: Path):
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate entity ids")
    for row in rows:
        for key in ("id", "subject", "prompt", "answer"):
            if key not in row:
                raise ValueError(f"Missing {key}")
    return rows


def load_freeze(path: Path):
    return json.loads(path.read_text())


def verify_freeze(dataset_path: Path, freeze_path: Path, expected_dataset_sha: str | None = None):
    entities = load_entities(dataset_path)
    freeze = load_freeze(freeze_path)
    ds_sha = digest(dataset_path)
    if freeze.get("dataset_sha256") != ds_sha:
        raise ValueError("Freeze dataset_sha256 does not match entities file")
    if expected_dataset_sha is not None and ds_sha != expected_dataset_sha:
        raise ValueError("Dataset hash does not match required --dataset-sha256")
    n = len(entities)
    for key in ("calibration_indices", "development_indices", "test_indices"):
        idxs = freeze[key]
        if sorted(set(idxs)) != sorted(idxs):
            raise ValueError(f"Duplicate indices in {key}")
        if any(i < 0 or i >= n for i in idxs):
            raise ValueError(f"Out-of-range index in {key}")
    cal, dev, test = map(set, (
        freeze["calibration_indices"],
        freeze["development_indices"],
        freeze["test_indices"],
    ))
    legacy = set(freeze.get("legacy_test_indices_unused") or [])
    if cal & dev or cal & test or dev & test:
        raise ValueError("Splits are not entity-disjoint")
    if legacy & (cal | dev | test):
        raise ValueError("Legacy unused test indices overlap active splits")
    covered = len(cal) + len(dev) + len(test) + len(legacy)
    if covered != n:
        raise ValueError("Splits do not cover all entities")
    return entities, freeze, ds_sha
