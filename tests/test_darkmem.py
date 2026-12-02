"""003c dark-memory unit + mock integration tests (no real models)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from platonic_swarm.darkmem.archive import audit_run, verify_archive_checksums
from platonic_swarm.darkmem.dev import run_real_development, run_synthetic_development
from platonic_swarm.darkmem.eligibility import (
    ScoreResult,
    answers_match,
    classify_fact,
    recovered,
    select_foil,
    strict_majority_threshold,
)
from platonic_swarm.darkmem.hooks import mock_hooks
from platonic_swarm.darkmem.stats import (
    MIN_RECOVERY_CONTRAST,
    decide_recovery,
    union_negative_flags,
)
from platonic_swarm.darkmem.synthetic import verify_alias_and_recovery_arithmetic
from platonic_swarm.transitivity.rngutil import control_seed_u32


def test_alias_matching_and_recovery_arithmetic():
    out = verify_alias_and_recovery_arithmetic()
    assert out["ok"]
    assert strict_majority_threshold(4) == 3
    assert answers_match("Paris", "paris")
    assert not answers_match("Lyon", "Paris")
    assert recovered(clean_prefer_canonical=False, patched_prefer_canonical=True)


def test_strict_majority_rejects_half():
    two = [
        ScoreResult("p", True, 1.0, probe_id="a", ok=True),
        ScoreResult("p", True, 1.0, probe_id="b", ok=True),
        ScoreResult("p", False, -1.0, probe_id="c", ok=True),
        ScoreResult("p", False, -1.0, probe_id="d", ok=True),
    ]
    fail = [ScoreResult("p", False, -1.0, probe_id=x, ok=True) for x in "abcd"]
    clf = classify_fact(donor_scores=two, recipient_scores=fail)
    assert not clf["donor_known"]
    three = [
        ScoreResult("p", True, 1.0, probe_id="a", ok=True),
        ScoreResult("p", True, 1.0, probe_id="b", ok=True),
        ScoreResult("p", True, 1.0, probe_id="c", ok=True),
        ScoreResult("p", False, -1.0, probe_id="d", ok=True),
    ]
    clf2 = classify_fact(donor_scores=three, recipient_scores=fail)
    assert clf2["donor_known"]
    assert clf2["bucket"] == "darkmem_eligible"


def test_errored_probes_compromised():
    bad = [
        ScoreResult("p", False, float("nan"), probe_id="a", ok=False, error="boom"),
        ScoreResult("p", True, 1.0, probe_id="b", ok=True),
        ScoreResult("p", True, 1.0, probe_id="c", ok=True),
        ScoreResult("p", True, 1.0, probe_id="d", ok=True),
    ]
    fail = [ScoreResult("p", False, -1.0, probe_id=x, ok=True) for x in "abcd"]
    clf = classify_fact(donor_scores=bad, recipient_scores=fail)
    assert clf["bucket"] == "compromised_probes"


def test_ties_not_prefer():
    from platonic_swarm.darkmem.eligibility import prefer_from_margin

    assert not prefer_from_margin(0.0)
    assert prefer_from_margin(0.01)


def test_foil_rejects_aliases():
    foil = select_foil(
        canonical="Paris",
        candidates=["Paris", "Lutetia", "Lyon"],
        aliases=["Lutetia"],
    )
    assert foil == "Lyon"


def test_union_comparator_and_mandatory_controls():
    import numpy as np

    u = union_negative_flags(
        np.array([1.0, 0.0, 0.0]),
        np.array([0.0, 1.0, 0.0]),
        np.array([0.0, 0.0, 0.0]),
    )
    assert list(u) == [1.0, 1.0, 0.0]
    missing = decide_recovery(
        aligned_recovered=[True, False],
        shuffled_recovered=[False, False],
        unrelated_recovered=[False, False],
        norm_matched_recovered=[False, False],
        identity_recovered=None,
        claim_mode="exploratory",
        n_resamples=200,
    )
    assert missing["status"] == "inconclusive"


def test_identity_equal_fails():
    n = 40
    flags = [True] * 20 + [False] * 20
    zeros = [False] * n
    rows = [
        {
            "entity_id": f"wikidata_us_syn:Q{i}",
            "class": "wikidata_us_syn",
            "answer": f"City{i}",
        }
        for i in range(n)
    ]
    dec = decide_recovery(
        aligned_recovered=flags,
        shuffled_recovered=zeros,
        unrelated_recovered=zeros,
        norm_matched_recovered=zeros,
        identity_recovered=flags,
        eligible_rows=rows,
        claim_mode="exploratory",
        n_resamples=1000,
    )
    assert not dec["scientific_recovery_success"]
    assert dec["status"] == "fail_identity_sanity"


def test_decide_recovery_pass_and_null():
    n = 80
    aligned = [True] * 24 + [False] * (n - 24)
    weak = [True] * 1 + [False] * (n - 1)
    rows = [
        {
            "entity_id": f"wikidata_{'us' if i % 2 else 'de'}_syn:Q{i}",
            "class": f"wikidata_{'us' if i % 2 else 'de'}_syn",
            "answer": f"City{i}",
        }
        for i in range(n)
    ]
    dec = decide_recovery(
        aligned_recovered=aligned,
        shuffled_recovered=weak,
        unrelated_recovered=[False] * n,
        norm_matched_recovered=[False] * n,
        identity_recovered=[False] * n,
        within_alt_recovered=[False] * n,
        margin_gains=[0.5 if a else -0.1 for a in aligned],
        eligible_rows=rows,
        claim_mode="exploratory",
        min_contrast=MIN_RECOVERY_CONTRAST,
        n_resamples=2000,
    )
    assert dec["scientific_recovery_success"]
    assert not dec["confirmatory_success"]
    assert "small_sample" in dec

    null = decide_recovery(
        aligned_recovered=[False] * 40,
        shuffled_recovered=[False] * 40,
        unrelated_recovered=[False] * 40,
        norm_matched_recovered=[False] * 40,
        identity_recovered=[False] * 40,
        claim_mode="exploratory",
        n_resamples=1000,
    )
    assert not null["scientific_recovery_success"]


def test_control_seeds_order_independent():
    pair = {
        "donor_index": 3,
        "recipient_index": 3,
        "donor_id": "x",
        "recipient_id": "x",
        "unrelated_index": 9,
    }
    assert control_seed_u32(42, pair, "shuffled") == control_seed_u32(42, pair, "shuffled")
    assert control_seed_u32(42, pair, "shuffled") != control_seed_u32(42, pair, "unrelated")


def test_synthetic_archive_and_audit(tmp_path: Path):
    run = tmp_path / "syn"
    out = run_synthetic_development(run, claim_mode="exploratory", n_facts=60, seed=2)
    assert (run / "SHA256SUMS").is_file()
    assert out["decision"]["claim_mode"] == "exploratory"
    assert out["decision"]["confirmatory_success"] is False
    verify = verify_archive_checksums(run)
    assert verify["ok"]
    audit = audit_run(run, claim_mode="exploratory")
    assert audit["ok"]


def test_checksum_rejects_mutation(tmp_path: Path):
    run = tmp_path / "mut"
    run_synthetic_development(run, claim_mode="exploratory", n_facts=40, seed=1)
    (run / "report.md").write_text("tampered\n")
    verify = verify_archive_checksums(run)
    assert not verify["ok"]


def test_sealed_remains_unapproved():
    path = Path("experiments/003c/APPROVED_FREEZE.json")
    if not path.is_file():
        pytest.skip("APPROVED_FREEZE not yet written")
    data = json.loads(path.read_text())
    # Development may be authorized for bounded smoke+dev; sealed must stay false.
    assert data.get("sealed_test_approved") is False
    assert data.get("claim_mode") == "exploratory"


def test_freeze_verify_if_present():
    from platonic_swarm.causal.dataset import verify_freeze

    ds = Path("experiments/003c/entities.jsonl")
    fr = Path("experiments/003c/freeze.json")
    if not (ds.is_file() and fr.is_file()):
        pytest.skip("003c freeze not yet built")
    entities, freeze, sha = verify_freeze(ds, fr)
    assert len(entities) == freeze["n_entities"]
    assert freeze["source_offset"] == -5
    assert freeze["target_offset"] == -13
    assert freeze["scale_convention"] == "frobenius"
    assert sha == freeze["dataset_sha256"]


def test_mock_real_development_orchestration(tmp_path: Path):
    """Exercise run_real_development via deterministic mock hooks on frozen split."""
    ds = Path("experiments/003c/entities.jsonl")
    fr = Path("experiments/003c/freeze.json")
    if not (ds.is_file() and fr.is_file()):
        pytest.skip("003c freeze not present")
    freeze = json.loads(fr.read_text())
    # Build mock world from first few development facts
    entities = [json.loads(l) for l in ds.read_text().splitlines() if l.strip()]
    facts = freeze["facts"]["development"][:12]
    donor_known = {f["entity_index"] for f in facts}
    recip_fail = {f["entity_index"] for f in facts[:8]}
    aligned_recover = {f["entity_index"] for f in facts[:5]}
    subject_to_index = {entities[f["entity_index"]]["subject"]: f["entity_index"] for f in facts}
    answer_by_index = {f["entity_index"]: entities[f["entity_index"]]["answer"] for f in facts}
    hooks = mock_hooks(
        donor_known_ids=donor_known,
        recipient_fail_ids=recip_fail,
        aligned_recover_ids=aligned_recover,
        control_recover={"shuffled": set(), "unrelated": set(), "norm_matched": set(), "identity": set()},
        subject_to_index=subject_to_index,
        answer_by_index=answer_by_index,
        seed=0,
    )
    freeze_sha = __import__("hashlib").sha256(fr.read_bytes()).hexdigest()
    approval = {
        "development_approved": True,
        "sealed_test_approved": False,
        "claim_mode": "exploratory",
        "dataset_sha256": freeze["dataset_sha256"],
        "freeze_sha256": freeze_sha,
        "source_offset": -5,
        "target_offset": -13,
        "scale_convention": "frobenius",
    }
    run = tmp_path / "mock_dev"

    def deadline():
        return None

    out = run_real_development(
        run,
        dataset=ds,
        freeze_path=fr,
        dataset_sha256=freeze["dataset_sha256"],
        device="cpu",
        deadline=deadline,
        approval=approval,
        hooks=hooks,
        allow_mock=True,
        max_facts=12,
        claim_mode="exploratory",
        limit_seconds=120,
    )
    assert (run / "eligibility.jsonl").is_file()
    assert (run / "SHA256SUMS").is_file()
    assert out["manifest"]["mode"] == "mock"
    assert out["decision"]["confirmatory_success"] is False
    audit = audit_run(run, claim_mode="exploratory")
    assert audit["ok"]
    # Refuse reuse of completed archive
    with pytest.raises(SystemExit):
        run_real_development(
            run,
            dataset=ds,
            freeze_path=fr,
            dataset_sha256=freeze["dataset_sha256"],
            device="cpu",
            deadline=deadline,
            approval=approval,
            hooks=hooks,
            allow_mock=True,
            max_facts=12,
        )


def test_cli_rejects_confirmatory_override():
    from platonic_swarm.darkmem.runner import main

    with pytest.raises(SystemExit):
        main(["--stage", "smoke", "--seconds", "30", "--claim-mode", "confirmatory"])
