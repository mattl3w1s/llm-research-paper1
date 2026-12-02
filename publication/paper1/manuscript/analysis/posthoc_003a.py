"""Post-hoc, descriptive analyses of the archived 003a sealed run (Track W).

Explicitly NOT part of the frozen decision, which is unchanged. No inference.
Uses the frozen bootstrap implementations (seed 42, 10,000 resamples).

1. Noninferiority counterfactual: rerun the frozen paired rate bootstrap with
   every composed success set to 0, keeping the archived direct indicators.
2. Raw paired margin difference (composed_gain - direct_gain) vs the
   difference of control-adjusted contrasts (composed_primary - direct_primary),
   which subtract different nulls (shuffled chain vs shuffled direct).

Run from repo root:
    mise exec -- uv run python publication/paper1/manuscript/analysis/posthoc_003a.py
"""

from __future__ import annotations

import json
from pathlib import Path

from platonic_swarm.transitivity.stats import (
    NI_MARGIN,
    paired_mean_bootstrap,
    paired_rate_difference_bootstrap,
)

ROOT = Path(__file__).resolve().parents[4]
PAIRS = ROOT / "experiments/003a/runs/test_1796097257131362000/pairs.jsonl"
OUT = Path(__file__).resolve().parent / "posthoc_003a.json"


def main() -> None:
    rows = [json.loads(line) for line in PAIRS.read_text().splitlines() if line.strip()]
    el = [r for r in rows if r.get("eligible")]
    direct = [bool(r["direct_prefers_donor"]) for r in el]
    composed = [bool(r["composed_prefers_donor"]) for r in el]

    keep = ("direct_rate", "composed_rate", "rate_difference", "bootstrap_95", "one_sided_95_lb")
    obs = paired_rate_difference_bootstrap(composed, direct)
    cf = paired_rate_difference_bootstrap([False] * len(el), direct)

    def summ(b: dict) -> dict:
        return {"mean": b["mean"], "bootstrap_95": b["bootstrap_95"]}

    raw_diff = paired_mean_bootstrap([r["composed_gain"] - r["direct_gain"] for r in el])
    adj_diff = paired_mean_bootstrap([r["primary_composed"] - r["primary_direct"] for r in el])
    stored = paired_mean_bootstrap([r["paired_diff"] for r in el])

    out = {
        "label": "post-hoc descriptive; frozen 003a decision unchanged",
        "source": str(PAIRS.relative_to(ROOT)),
        "n_eligible": len(el),
        "ni_margin": NI_MARGIN,
        "rate_ni_observed": {k: obs[k] for k in keep},
        "rate_ni_counterfactual_all_composed_zero": {k: cf[k] for k in keep},
        "counterfactual_passes_ni": cf["one_sided_95_lb"] > -NI_MARGIN,
        "margin_raw_paired_diff_composed_minus_direct_gain": summ(raw_diff),
        "margin_archived_paired_diff_field": summ(stored),
        "margin_diff_of_control_adjusted_primaries": summ(adj_diff),
    }
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
