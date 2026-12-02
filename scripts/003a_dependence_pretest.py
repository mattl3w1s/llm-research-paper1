"""Pre-test dependence inventory for 003a sealed pairs (no patched outcomes)."""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from platonic_swarm.audit.bootstrap import effective_cluster_count
from platonic_swarm.audit.clustering import dependence_inventory
from platonic_swarm.audit.provenance import geographic_region
from platonic_swarm.causal.dataset import verify_freeze

ROOT = Path(__file__).resolve().parents[1]
ENTITIES = ROOT / "experiments/003a/entities.jsonl"
FREEZE = ROOT / "experiments/003a/freeze.json"
OUT = ROOT / "experiments/003a/dependence_pretest.json"


def subject_label_dup_groups(entities: list[dict], n_original: int) -> dict:
    by_sub: dict[str, list[int]] = defaultdict(list)
    for i, e in enumerate(entities):
        by_sub[e["subject"].casefold()].append(i)
    groups = []
    for label, idxs in sorted(by_sub.items()):
        if len(idxs) < 2:
            continue
        groups.append(
            {
                "subject_casefold": label,
                "indices": idxs,
                "ids": [entities[i]["id"] for i in idxs],
                "answers": [entities[i]["answer"] for i in idxs],
                "all_original": all(i < n_original for i in idxs),
                "any_expansion": any(i >= n_original for i in idxs),
            }
        )
    return {
        "n_groups": len(groups),
        "n_original_only_groups": sum(1 for g in groups if g["all_original"]),
        "n_expansion_involved_groups": sum(1 for g in groups if g["any_expansion"]),
        "groups": groups,
    }


def main() -> int:
    entities, freeze, ds_sha = verify_freeze(ENTITIES, FREEZE)
    n_original = int(freeze.get("n_original_entities", 1312))
    pairs = list(freeze["pairs"]["test"])
    rows = []
    for p in pairs:
        d, r = entities[p["donor_index"]], entities[p["recipient_index"]]
        rows.append(
            {
                "pair": {
                    "donor_id": d["id"],
                    "recipient_id": r["id"],
                    "donor_answer": d["answer"],
                    "recipient_answer": r["answer"],
                    "donor_index": p["donor_index"],
                    "recipient_index": p["recipient_index"],
                },
                "primary_contrast": 0.0,  # structural only; no patched outcomes
            }
        )
    inv = dependence_inventory(rows)
    donor_class = Counter(entities[p["donor_index"]]["class"] for p in pairs)
    recip_class = Counter(entities[p["recipient_index"]]["class"] for p in pairs)
    donor_region = [geographic_region(r["pair"]["donor_id"]) for r in rows]
    recip_region = [geographic_region(r["pair"]["recipient_id"]) for r in rows]
    interaction = [f"{a}->{b}" for a, b in zip(donor_region, recip_region)]
    answer_both = []
    for r in rows:
        answer_both.append(r["pair"]["donor_answer"].casefold())
        answer_both.append(r["pair"]["recipient_answer"].casefold())
    # Shared canonical answer across either role
    answer_counts = Counter(answer_both)
    shared_answers = {a: c for a, c in answer_counts.items() if c > 1}

    # Structural leave-one-region-out remaining pair counts (not outcome means)
    def loo_counts(cluster_ids):
        c = Counter(cluster_ids)
        out = []
        for cid, n in sorted(c.items(), key=lambda kv: (-kv[1], kv[0])):
            out.append(
                {
                    "omitted_cluster": cid,
                    "omitted_n": n,
                    "remaining_n": len(cluster_ids) - n,
                    "remaining_fraction": (len(cluster_ids) - n) / len(cluster_ids),
                }
            )
        return out

    dups = subject_label_dup_groups(entities, n_original)
    dup_idxs = {i for g in dups["groups"] if g["all_original"] for i in g["indices"]}
    pairs_touching_dups = [
        i
        for i, p in enumerate(pairs)
        if p["donor_index"] in dup_idxs or p["recipient_index"] in dup_idxs
    ]

    # Alias inventory
    n_with_answer_aliases = sum(1 for e in entities if e.get("answer_aliases"))
    n_with_subject_aliases = sum(1 for e in entities if e.get("subject_aliases"))

    n = len(pairs)
    n_eff_donor = effective_cluster_count(donor_class.values())
    n_eff_recip = effective_cluster_count(recip_class.values())
    # Kish-style design-effect proxy if class were the independent unit
    deff_donor = (n / n_eff_donor) if n_eff_donor else None
    deff_recip = (n / n_eff_recip) if n_eff_recip else None

    report = {
        "dataset_sha256": ds_sha,
        "n_test_pairs": n,
        "n_test_entities": len(freeze["test_indices"]),
        "patched_outcomes_inspected": False,
        "inventory": inv,
        "donor_class_counts": dict(donor_class.most_common()),
        "recipient_class_counts": dict(recip_class.most_common()),
        "n_donor_classes": len(donor_class),
        "n_recipient_classes": len(recip_class),
        "effective_cluster_counts": {
            "donor_class": n_eff_donor,
            "recipient_class": n_eff_recip,
            "donor_region": effective_cluster_count(Counter(donor_region).values()),
            "recipient_region": effective_cluster_count(Counter(recip_region).values()),
            "donor_recipient_region_interaction": effective_cluster_count(
                Counter(interaction).values()
            ),
        },
        "design_effect_proxies_if_class_independent_unit": {
            "donor_class": deff_donor,
            "recipient_class": deff_recip,
            "note": (
                "These DE proxies assume between-class independence and high ICC; "
                "they are upper-bound structural warnings, not revised primary power inputs. "
                "Primary analysis remains pair-level; cluster schemes are robustness."
            ),
        },
        "shared_answer_identities_either_role": {
            "n_unique_answers_casefold": len(answer_counts),
            "n_answers_appearing_more_than_once": len(shared_answers),
            "top_repeated_answers": Counter(answer_counts).most_common(20),
        },
        "leave_one_donor_region_out_structural": loo_counts(donor_region)[:25],
        "leave_one_recipient_region_out_structural": loo_counts(recip_region)[:25],
        "subject_label_duplicates": {
            **{k: v for k, v in dups.items() if k != "groups"},
            "n_test_pairs_touching_original_dup_entities": len(pairs_touching_dups),
            "test_pair_ordinals_touching_dups": pairs_touching_dups,
            "exclusion_rule": (
                "Keep pairs in primary analysis: entities have distinct Wikidata ids and "
                "pair construction uses indices/ids. Report as ambiguity limitation. "
                "Optional sensitivity: drop the listed pair ordinals (n=4); do not silently "
                "shrink the frozen test list."
            ),
            "groups": dups["groups"],
        },
        "aliases": {
            "n_entities_with_answer_aliases": n_with_answer_aliases,
            "n_entities_with_subject_aliases": n_with_subject_aliases,
            "rule": (
                "No alias lists present in curated jsonl; two-choice scoring uses primary "
                "answer strings only. If aliases are added later, predeclare expansion of "
                "preference matching before sealed execution."
            ),
        },
        "limitations": [
            ("Region either-endpoint connectivity forms a giant component because pairs are cross-region; "
            "do not treat donor×recipient interaction cells as independent sampling units."),
            "Endpoints are unique across the 2376 test pairs (no shared-endpoint edges).",
            ("Structural DE proxies from class n_eff (~14–16) are severe upper bounds if ICC were near 1; "
            "planning continues to use DE∈{2,3} sensitivity with pair-level primary CI."),
            "Leave-one-region-out here is structural remaining-n only; outcome LOO runs at sealed analyze time.",
        ],
        "power_implication": (
            "Recommended planning (DE=2, 505 eligible) unchanged. Conservative DE=3 cell remains the "
            "stress case. Dataset not enlarged further: dependence is cross-pair geographic linkage, "
            "not raw pair scarcity; enlarging without changing pairing policy would not dissolve the giant component."
        ),
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"wrote": str(OUT), "n_test_pairs": n, "n_eff_donor_class": n_eff_donor}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
