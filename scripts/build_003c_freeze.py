"""Deterministic 60/20/20 freeze + single-subject facts for 003c (seed 42)."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path.cwd()
ENTITIES = ROOT / "experiments/003c/entities.jsonl"
OUT = ROOT / "experiments/003c/freeze.json"
SEED = 42

PROMPT_PARAPHRASES = [
    "The capital of {subject} is",
    "{subject}'s capital is",
    "What is the capital of {subject}?",
    "The capital city of {subject} is",
]


def load_entities(path: Path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def make_facts(indices, entities, rng):
    """One fact per entity; unrelated from same split with different answer."""
    facts = []
    pool = list(indices)
    for i in pool:
        candidates = [
            j
            for j in pool
            if j != i
            and entities[j]["answer"].casefold() != entities[i]["answer"].casefold()
        ]
        if not candidates:
            candidates = [j for j in pool if j != i]
        unrelated = int(rng.choice(candidates)) if candidates else int(i)
        facts.append(
            {
                "entity_index": int(i),
                "entity_id": entities[i]["id"],
                "subject": entities[i]["subject"],
                "answer": entities[i]["answer"],
                "class": entities[i].get("class"),
                "unrelated_index": unrelated,
            }
        )
    return facts


def main():
    if not ENTITIES.is_file():
        raise SystemExit(f"Missing {ENTITIES}; run scripts/curate_003c_entities.py first")
    entities = load_entities(ENTITIES)
    n = len(entities)
    if n < 50:
        raise SystemExit(f"Need >=50 entities for viable splits; got {n}")
    rng = np.random.default_rng(SEED)
    # Class-balanced round-robin order for geographic diversity
    by_class: dict[str, list[int]] = {}
    for i, e in enumerate(entities):
        by_class.setdefault(str(e.get("class") or "unknown"), []).append(i)
    for idxs in by_class.values():
        rng.shuffle(idxs)
    classes = sorted(by_class, key=lambda c: -len(by_class[c]))
    order: list[int] = []
    ptrs = {c: 0 for c in classes}
    while len(order) < n:
        progress = False
        for c in classes:
            i = ptrs[c]
            if i < len(by_class[c]):
                order.append(by_class[c][i])
                ptrs[c] = i + 1
                progress = True
            if len(order) >= n:
                break
        if not progress:
            break

    n_cal = round(0.60 * n)
    n_dev = round(0.20 * n)
    cal = sorted(order[:n_cal])
    dev = sorted(order[n_cal : n_cal + n_dev])
    test = sorted(order[n_cal + n_dev :])
    assert len(cal) + len(dev) + len(test) == n

    facts = {
        "calibration": make_facts(cal, entities, np.random.default_rng(SEED + 1)),
        "development": make_facts(dev, entities, np.random.default_rng(SEED + 2)),
        "test": make_facts(test, entities, np.random.default_rng(SEED + 3)),
    }
    ds_sha = hashlib.sha256(ENTITIES.read_bytes()).hexdigest()
    map_cal_n = min(300, len(cal))
    region_counts = Counter(
        (e.get("class") or "unknown").replace("wikidata_", "").split("_")[0]
        for e in entities
    )
    exclusion = {}
    excl_path = ROOT / "experiments/003c/exclusion_digest.json"
    if excl_path.is_file():
        exclusion = json.loads(excl_path.read_text())

    # Claim-mode recommendation from capacity (not a silent threshold change)
    answer_n = int(exclusion.get("n_answer_disjoint") or 0)
    claim_rec = "exploratory"
    if answer_n >= 800 and n >= 800:
        claim_rec = "confirmatory_if_powered"

    freeze = {
        "seed": SEED,
        "kind": "003c_v1_darkmem",
        "dataset_sha256": ds_sha,
        "n_entities": n,
        "prompt_template": "The capital of {subject} is",
        "prompt_paraphrases": PROMPT_PARAPHRASES,
        "split_policy": (
            "deterministic seed-42 class-balanced round-robin 60/20/20; "
            "entity-disjoint; exclude all 001/001b/002/003a/003b"
        ),
        "curation_policy": exclusion.get("curation_policy"),
        "calibration_indices": cal,
        "development_indices": dev,
        "test_indices": test,
        "fact_counts": {k: len(v) for k, v in facts.items()},
        "facts": facts,
        "models": {"source": "qwen", "target": "smol"},
        "direction": "qwen->smol",
        "donor_model": "qwen",
        "recipient_model": "smol",
        "source_offset": -5,
        "target_offset": -13,
        "scale_convention": "frobenius",
        "map_calibration_n": map_cal_n,
        "relation": "capital_of",
        "min_recovery_contrast": 0.05,
        "eligibility": {
            "donor_known": "majority_paraphrase_two_candidate",
            "recipient_failed": "all_baseline_paraphrases_fail",
            "recipient_known_stratum": True,
            "lock_before_patch": True,
        },
        "controls": [
            "aligned_donor",
            "shuffled_map",
            "unrelated_donor",
            "norm_matched_random",
            "identity",
            "within_recipient_alt_prompt",
        ],
        "claim_mode": claim_rec if claim_rec == "exploratory" else "exploratory",
        "claim_mode_recommendation": claim_rec,
        "region_class_counts": dict(region_counts),
        "notes": (
            "Reuse validated 002 direction (−5→−13, Frobenius). "
            "Maps fit on calibration-only both-known facts. "
            "Dark-memory eligibility is donor-known/recipient-failed; "
            "lock clean eligibility before any patch. "
            "Elicitation ≠ injection ≠ proven prior storage."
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
    freeze_sha = hashlib.sha256(OUT.read_bytes()).hexdigest()
    print(
        json.dumps(
            {
                "n": n,
                "dataset_sha256": ds_sha,
                "freeze_sha256": freeze_sha,
                "fact_counts": freeze["fact_counts"],
                "map_calibration_n": map_cal_n,
                "claim_mode_recommendation": claim_rec,
                "curation_policy": freeze["curation_policy"],
                "n_regions": len(region_counts),
                "out": str(OUT),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
