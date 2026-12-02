"""Power / capacity scenarios for 003c — target LB(Δ)>0.05 (planning only)."""
from __future__ import annotations

import json
from pathlib import Path

from platonic_swarm.darkmem.stats import MIN_RECOVERY_CONTRAST, power_scenarios

ROOT = Path.cwd()
OUT_JSON = ROOT / "experiments/003c/power_recovery_scenarios.json"


def main() -> None:
    freeze_path = ROOT / "experiments/003c/freeze.json"
    excl_path = ROOT / "experiments/003c/exclusion_digest.json"
    freeze = json.loads(freeze_path.read_text()) if freeze_path.is_file() else {}
    excl = json.loads(excl_path.read_text()) if excl_path.is_file() else {}

    n_dev = int((freeze.get("fact_counts") or {}).get("development") or 0)
    n_test = int((freeze.get("fact_counts") or {}).get("test") or 0)
    eligibility_rates = [0.05, 0.10, 0.20, 0.35]
    scenarios = []
    for split, n_facts in (
        ("development", n_dev),
        ("test", n_test),
        ("dev+test", n_dev + n_test),
    ):
        for er in eligibility_rates:
            n_elig = max(1, round(n_facts * er))
            for control, aligned in (
                (0.011, 0.18),
                (0.02, 0.10),
                (0.05, 0.12),
                (0.02, 0.06),
            ):
                sc = power_scenarios(
                    n_eligible=n_elig,
                    baseline_control_rate=control,
                    target_aligned_rate=aligned,
                    min_contrast=MIN_RECOVERY_CONTRAST,
                    n_sim=2000,
                    seed=42,
                )
                sc.update(
                    {
                        "split": split,
                        "n_facts": n_facts,
                        "eligibility_rate": er,
                        "source_like": control == 0.011 and aligned == 0.18,
                    }
                )
                scenarios.append(sc)

    # Near-boundary / zero effect cells
    for n_elig in (10, 25, 43, 123):
        for aligned, control in ((0.05, 0.05), (0.06, 0.05), (0.0, 0.0)):
            sc = power_scenarios(
                n_eligible=n_elig,
                baseline_control_rate=control,
                target_aligned_rate=aligned,
                min_contrast=MIN_RECOVERY_CONTRAST,
                n_sim=2000,
                seed=7,
            )
            sc.update({"split": "boundary_probe", "n_facts": n_elig, "eligibility_rate": 1.0})
            scenarios.append(sc)

    conservative = [
        s
        for s in scenarios
        if s.get("split") == "test"
        and s.get("eligibility_rate", 1) <= 0.10
        and s.get("target_aligned_rate", 1) <= 0.10
    ]
    any_powered = any(s.get("meets_90_power_sim") for s in conservative)
    recommendation = {
        "claim_mode": "exploratory" if not any_powered else "confirmatory_if_powered",
        "min_recovery_contrast": MIN_RECOVERY_CONTRAST,
        "gate": "LB(Delta) > 0.05 (two-sided 95% / 2.5th percentile)",
        "rationale": (
            "Power targets the actual min-contrast LB gate, not mere positivity. "
            "Conservative held-out cells remain underpowered; keep exploratory. "
            "No sample expansion under this assignment."
        ),
        "n_entities": freeze.get("n_entities"),
        "curation_policy": excl.get("curation_policy") or freeze.get("curation_policy"),
        "answer_disjoint_capacity": excl.get("n_answer_disjoint"),
        "entity_disjoint_capacity": excl.get("n_entity_subject_disjoint"),
        "n_conservative_cells": len(conservative),
        "any_conservative_90_power": any_powered,
    }
    payload = {
        "scenarios": scenarios,
        "recommendation": recommendation,
        "freeze_fact_counts": freeze.get("fact_counts"),
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps(recommendation, indent=2))


if __name__ == "__main__":
    main()
