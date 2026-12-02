"""003b single-rank sealed test scaffolding (fail-closed; no held-out without approval)."""
from __future__ import annotations

import json
from pathlib import Path

from platonic_swarm.dimreduce.archive import audit_development_run, finalize_and_checksum
from platonic_swarm.dimreduce.dev import (
    run_real_development,
    run_synthetic_development,
)
from platonic_swarm.dimreduce.rank_maps import RANK_GRID

FROZEN_RANK = 299
SEALED_SECONDS_CAP = 259200


def run_synthetic_sealed(run: Path, *, claim_mode: str = "exploratory") -> dict:
    """Synthetic sealed-shaped fixture: single compressed rank path + exploratory claim."""
    # Reuse synthetic development archive shape, then stamp sealed metadata.
    out = run_synthetic_development(run, claim_mode=claim_mode)
    decision = json.loads((run / "decision.json").read_text())
    decision["stage"] = "test"
    decision["pair_split"] = "test"
    decision["frozen_rank"] = FROZEN_RANK
    decision["claim_mode"] = claim_mode
    decision["confirmatory_success"] = False
    (run / "decision.json").write_text(json.dumps(decision, indent=2) + "\n")
    # Re-finalize after decision stamp (synthetic only; not a real sealed archive).
    if (run / "SHA256SUMS").is_file():
        (run / "SHA256SUMS").unlink()
    finalize_and_checksum(run)
    return {
        "decision": decision,
        "selection": out.get("selection"),
        "manifest": {"status": "complete", "stage": "test", "mode": "synthetic_sealed"},
        "freeze": None,
        "expected_ranks": list(RANK_GRID) + [FROZEN_RANK],
        "baseline_operator_rank": decision.get("operator_rank_full"),
    }


def run_sealed_test(
    run: Path,
    *,
    dataset: Path,
    freeze_path: Path,
    dataset_sha256: str | None,
    device: str,
    deadline,
    approval: dict,
    hooks=None,
    started_unix: float | None = None,
    cumulative_elapsed: float = 0.0,
    limit_seconds: float | None = None,
    claim_mode: str | None = None,
    max_pairs: int | None = None,
) -> dict:
    """Execute sealed single-rank (299) evaluation on the frozen test split.

    Requires sealed_test_approved with full binding. Does not self-approve.
    """
    claim = claim_mode or approval.get("claim_mode") or "exploratory"
    # Binding checked inside run_real_development when pair_split='test'
    return run_real_development(
        run,
        dataset=dataset,
        freeze_path=freeze_path,
        dataset_sha256=dataset_sha256,
        device=device,
        deadline=deadline,
        approval=approval,
        hooks=hooks,
        started_unix=started_unix,
        cumulative_elapsed=cumulative_elapsed,
        limit_seconds=limit_seconds,
        max_dev_pairs=max_pairs,
        pair_split="test",
        ranks_override=[FROZEN_RANK],
        claim_mode=claim,
        stage_name="test",
        skip_development_approval=True,
    )


def audit_sealed_run(run: Path, *, claim_mode: str = "exploratory", freeze: dict | None = None) -> dict:
    return audit_development_run(
        run,
        claim_mode=claim_mode,
        freeze=freeze,
        expected_ranks=[FROZEN_RANK],
        baseline_operator_rank=(freeze or {}).get("operator_rank_full"),
    )
