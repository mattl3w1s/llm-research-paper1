"""Deterministic 60/20/20 freeze + pairs for 003b (seed 42); 002 direction pinned."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path.cwd()
ENTITIES = ROOT / "experiments/003b/entities.jsonl"
OUT = ROOT / "experiments/003b/freeze.json"
SEED = 42
RANK_GRID = [8, 16, 32, 64, 128]


def load_entities(path: Path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def make_pairs(indices, entities, rng, max_pairs=None):
    remaining = list(indices)
    rng.shuffle(remaining)
    pairs = []
    used = set()
    pool = list(remaining)
    rng.shuffle(pool)
    i = 0
    while i < len(pool):
        if max_pairs is not None and len(pairs) >= max_pairs:
            break
        d = pool[i]
        i += 1
        if d in used:
            continue
        recip = None
        for j in range(i, len(pool)):
            r = pool[j]
            if r in used or r == d:
                continue
            if entities[r]["answer"].casefold() == entities[d]["answer"].casefold():
                continue
            recip = r
            break
        if recip is None:
            continue
        used.add(d)
        used.add(recip)
        unrelated = None
        for r in pool:
            if r in used:
                continue
            if entities[r]["answer"].casefold() in {
                entities[d]["answer"].casefold(),
                entities[recip]["answer"].casefold(),
            }:
                continue
            unrelated = r
            break
        pairs.append(
            {
                "donor_index": int(d),
                "recipient_index": int(recip),
                "donor_id": entities[d]["id"],
                "recipient_id": entities[recip]["id"],
                "donor_answer": entities[d]["answer"],
                "recipient_answer": entities[recip]["answer"],
                "unrelated_index": int(unrelated) if unrelated is not None else None,
            }
        )
    return pairs


def main():
    entities = load_entities(ENTITIES)
    n = len(entities)
    if n < 200:
        raise SystemExit(f"Need >=200 entities for viable 60/20/20; got {n}")
    rng = np.random.default_rng(SEED)
    order = np.arange(n)
    rng.shuffle(order)
    n_cal = round(0.60 * n)
    n_dev = round(0.20 * n)
    cal = sorted(int(i) for i in order[:n_cal])
    dev = sorted(int(i) for i in order[n_cal : n_cal + n_dev])
    test = sorted(int(i) for i in order[n_cal + n_dev :])
    assert len(cal) + len(dev) + len(test) == n

    pairs = {
        "calibration": make_pairs(cal, entities, np.random.default_rng(SEED + 1)),
        "development": make_pairs(dev, entities, np.random.default_rng(SEED + 2)),
        "test": make_pairs(test, entities, np.random.default_rng(SEED + 3)),
    }
    ds_sha = hashlib.sha256(ENTITIES.read_bytes()).hexdigest()
    # Map calibration: up to 300 entities from calibration split (002 convention)
    map_cal_n = min(300, len(cal))
    freeze = {
        "seed": SEED,
        "kind": "003b_v1",
        "dataset_sha256": ds_sha,
        "n_entities": n,
        "prompt_template": "The capital of {subject} is",
        "split_policy": (
            "deterministic seed-42 60/20/20; entity-disjoint; "
            "exclude all 001/001b/002/003a"
        ),
        "calibration_indices": cal,
        "development_indices": dev,
        "test_indices": test,
        "pair_counts": {k: len(v) for k, v in pairs.items()},
        "pairs": pairs,
        "models": {"source": "qwen", "target": "smol"},
        "direction": "qwen->smol",
        "source_offset": -5,
        "target_offset": -13,
        "scale_convention": "frobenius",
        "map_calibration_n": map_cal_n,
        "rank_grid": RANK_GRID,
        "rank_convention": "map_svd",
        "secondary_rank_convention": "source_pca",
        "retention_fraction": 0.90,
        "notes": (
            "Reuse validated 002 direction (−5→−13, Frobenius). "
            "Maps fit on calibration only. Rank selected on development. "
            "Test outcomes must not be inspected during development. "
            "Interface compression ≠ model parameter compression."
        ),
        "budget": {
            "wall_clock_seconds_dev": 7200,
            "wall_clock_seconds_test": 259200,
            "paid": 0,
        },
        "development_approved": False,
        "sealed_test_approved": False,
    }
    OUT.write_text(json.dumps(freeze, indent=2) + "\n")
    print(
        json.dumps(
            {
                "n": n,
                "sha256": ds_sha,
                "pair_counts": freeze["pair_counts"],
                "map_calibration_n": map_cal_n,
                "out": str(OUT),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
