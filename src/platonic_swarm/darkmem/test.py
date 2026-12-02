"""003c sealed-test scaffolding (fail-closed; synthetic path for prep)."""
from __future__ import annotations

import json
from pathlib import Path

from platonic_swarm.darkmem.archive import audit_run, finalize_and_checksum
from platonic_swarm.darkmem.dev import run_real_development, run_synthetic_development


def run_synthetic_sealed(run: Path, *, claim_mode: str = "exploratory") -> dict:
    out = run_synthetic_development(
        run, claim_mode=claim_mode, stage_name="test", split="test", n_facts=100, seed=9
    )
    decision = json.loads((run / "decision.json").read_text())
    decision["stage"] = "test"
    decision["pair_split"] = "test"
    decision["claim_mode"] = claim_mode
    decision["confirmatory_success"] = False
    (run / "decision.json").write_text(json.dumps(decision, indent=2) + "\n")
    if (run / "SHA256SUMS").is_file():
        (run / "SHA256SUMS").unlink()
    finalize_and_checksum(run)
    return {
        "decision": decision,
        "manifest": {"status": "complete", "stage": "test", "mode": "synthetic_sealed"},
        "n_eligible": out.get("n_eligible"),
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
    claim_mode: str | None = None,
    **_kwargs,
) -> dict:
    """Fail-closed real sealed path — not executed during prep."""
    claim = claim_mode or approval.get("claim_mode") or "exploratory"
    if not approval.get("sealed_test_approved"):
        raise SystemExit("003c sealed test not approved")
    # Reuse real-dev gate (raises until implemented)
    return run_real_development(
        run,
        dataset=dataset,
        freeze_path=freeze_path,
        dataset_sha256=dataset_sha256,
        device=device,
        deadline=deadline,
        approval=approval,
        claim_mode=claim,
    )


def audit_sealed_run(run: Path, *, claim_mode: str = "exploratory", freeze: dict | None = None) -> dict:
    return audit_run(run, claim_mode=claim_mode, freeze=freeze)
