"""Pre-test dependence sketch for 003c facts (no model inference)."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from platonic_swarm.audit.bootstrap import effective_cluster_count
from platonic_swarm.audit.provenance import geographic_region
from platonic_swarm.causal.dataset import load_entities, load_freeze

ROOT = Path.cwd()
OUT = ROOT / "experiments/003c/dependence_pretest.json"


def main() -> None:
    entities = load_entities(ROOT / "experiments/003c/entities.jsonl")
    freeze = load_freeze(ROOT / "experiments/003c/freeze.json")
    report = {"splits": {}, "global": {}}
    all_regions = []
    all_answers = []
    for split in ("calibration", "development", "test"):
        facts = freeze["facts"][split]
        regions = []
        answers = []
        for f in facts:
            eid = f["entity_id"]
            regions.append(geographic_region(eid))
            answers.append(str(f["answer"]).casefold())
        rc = Counter(regions)
        ac = Counter(answers)
        report["splits"][split] = {
            "n_facts": len(facts),
            "n_regions": len(rc),
            "region_counts": dict(rc),
            "n_unique_answers": len(ac),
            "answer_max_dup": max(ac.values()) if ac else 0,
            "n_eff_regions": effective_cluster_count(list(rc.values())),
        }
        all_regions.extend(regions)
        all_answers.extend(answers)
    grc = Counter(all_regions)
    gac = Counter(all_answers)
    report["global"] = {
        "n_entities": len(entities),
        "n_regions": len(grc),
        "region_counts": dict(grc),
        "n_unique_answers": len(gac),
        "answer_max_dup": max(gac.values()) if gac else 0,
        "n_eff_regions": effective_cluster_count(list(grc.values())),
        "limitation": (
            "Answer-disjoint vs prior experiments; within-pool geography still "
            "induces dependence. Fact-level primary retained; cluster sensitivity required."
        ),
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["global"], indent=2))


if __name__ == "__main__":
    main()
