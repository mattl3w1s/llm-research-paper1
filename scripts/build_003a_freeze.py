"""Deterministic 60/20/20 freeze + pairs for 003a (seed 42)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path.cwd()
ENTITIES = ROOT / "experiments/003a/entities.jsonl"
OUT = ROOT / "experiments/003a/freeze.json"
SEED = 42


def load_entities(path: Path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def make_pairs(indices, entities, rng, max_pairs=None):
    """Disjoint donor/recipient pairs with distinct answers; no replacement of entities."""
    remaining = list(indices)
    rng.shuffle(remaining)
    pairs = []
    used = set()
    by_answer = {}
    for idx in remaining:
        by_answer.setdefault(entities[idx]["answer"].casefold(), []).append(idx)
    # greedy: pick donor, then recipient with different answer and unused
    pool = [i for i in remaining if i not in used]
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
        # unrelated: another unused entity with different answer from both if possible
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
    if n < 400:
        raise SystemExit(f"Need >=400 entities for 60/20/20 with room; got {n}")
    rng = np.random.default_rng(SEED)
    order = np.arange(n)
    rng.shuffle(order)
    n_cal = int(round(0.60 * n))
    n_dev = int(round(0.20 * n))
    # remainder test
    cal = sorted(int(i) for i in order[:n_cal])
    dev = sorted(int(i) for i in order[n_cal : n_cal + n_dev])
    test = sorted(int(i) for i in order[n_cal + n_dev :])
    assert len(cal) + len(dev) + len(test) == n
    assert not (set(cal) & set(dev) or set(cal) & set(test) or set(dev) & set(test))

    pairs = {
        "calibration": make_pairs(cal, entities, np.random.default_rng(SEED + 1)),
        "development": make_pairs(dev, entities, np.random.default_rng(SEED + 2)),
        "test": make_pairs(test, entities, np.random.default_rng(SEED + 3)),
    }
    ds_sha = hashlib.sha256(ENTITIES.read_bytes()).hexdigest()
    freeze = {
        "seed": SEED,
        "kind": "003a_v1",
        "dataset_sha256": ds_sha,
        "n_entities": n,
        "prompt_template": "The capital of {subject} is",
        "split_policy": "deterministic seed-42 60/20/20; entity-disjoint; exclude all 001/001b/002",
        "calibration_indices": cal,
        "development_indices": dev,
        "test_indices": test,
        "pair_counts": {k: len(v) for k, v in pairs.items()},
        "pairs": pairs,
        "models": {
            "A": "qwen",
            "B": "smol",
            "C": "olmo",
        },
        "candidate_offsets": [-5, -9, -13],
        "notes": (
            "Maps fit on calibration entities only. Layer/scale freeze after development. "
            "Composition is mathematical A→B→C, not forward through B. "
            "Test outcomes must not be inspected during development."
        ),
        "budget": {
            "max_dev_pairs_eval": 30,
            "wall_clock_seconds_dev": 7200,
            "paid": 0,
        },
    }
    OUT.write_text(json.dumps(freeze, indent=2) + "\n")
    print(json.dumps({"n": n, "sha256": ds_sha, "pair_counts": freeze["pair_counts"], "out": str(OUT)}))


if __name__ == "__main__":
    main()
