"""Pre-test dependence summary for 003b freeze pairs (no patched outcomes)."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from platonic_swarm.audit.bootstrap import connected_components, effective_cluster_count
from platonic_swarm.audit.provenance import geographic_region

ROOT = Path.cwd()
FREEZE = ROOT / "experiments/003b/freeze.json"
ENTITIES = ROOT / "experiments/003b/entities.jsonl"
OUT = ROOT / "experiments/003b/dependence_pretest.json"


def main():
    freeze = json.loads(FREEZE.read_text())
    entities = [json.loads(l) for l in ENTITIES.read_text().splitlines() if l.strip()]
    report = {"splits": {}, "notes": []}
    for split in ("development", "test"):
        pairs = freeze["pairs"][split]
        donor_r = [geographic_region(p["donor_id"]) for p in pairs]
        recip_r = [geographic_region(p["recipient_id"]) for p in pairs]
        answers = defaultdict(list)
        for i, p in enumerate(pairs):
            answers[p["donor_answer"].casefold()].append(i)
            answers[p["recipient_answer"].casefold()].append(i)
        comps = connected_components(answers)
        interaction = [f"{a}->{b}" for a, b in zip(donor_r, recip_r)]
        report["splits"][split] = {
            "n_pairs": len(pairs),
            "donor_region_counts": dict(Counter(donor_r)),
            "recipient_region_counts": dict(Counter(recip_r)),
            "n_donor_regions": len(set(donor_r)),
            "n_recipient_regions": len(set(recip_r)),
            "n_interaction_cells": len(set(interaction)),
            "donor_n_eff": effective_cluster_count(list(Counter(donor_r).values())),
            "recipient_n_eff": effective_cluster_count(list(Counter(recip_r).values())),
            "n_shared_answer_components": len(comps),
            "answer_component_n_eff": effective_cluster_count(
                [len(v) for v in comps.values()]
            ),
            "largest_answer_component": max((len(v) for v in comps.values()), default=0),
        }
        # Class balance on entity pool for this split
        idxs = freeze[f"{split}_indices"]
        classes = Counter(entities[i].get("class", "?") for i in idxs)
        report["splits"][split]["entity_class_counts"] = dict(classes)
    report["notes"].append(
        "Crossed donor×recipient interaction cells are not independent units; "
        "primary analysis remains pair-level bootstrap with cluster robustness."
    )
    report["notes"].append(
        "Eligibility not yet computed (requires unpatched model scores at development)."
    )
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
