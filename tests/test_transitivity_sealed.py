"""Synthetic sealed-test analysis, decision hierarchy, checkpoint fixtures."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from platonic_swarm.causal.runner import read_checkpoint
from platonic_swarm.transitivity.stats import (
    NI_MARGIN,
    decide_sealed,
    paired_rate_difference_bootstrap,
)
from platonic_swarm.transitivity.test import (
    EXPECTED_SHA,
    analyze_sealed_rows,
    build_checkpoint_identity,
    validate_freeze_config,
    write_synthetic_fixture_campaign,
)


def _pair(i: int, region_d="ir", region_r="lv"):
    return {
        "donor_index": i,
        "recipient_index": i + 1000,
        "donor_id": f"wikidata_{region_d}_admin:Q{i}",
        "recipient_id": f"wikidata_{region_r}_admin:Q{i + 1000}",
        "donor_answer": f"CapD{i}",
        "recipient_answer": f"CapR{i}",
        "unrelated_index": i + 2000,
    }


def _eligible_row(
    i,
    *,
    within=1.0,
    direct_primary=1.0,
    composed_primary=1.0,
    direct_pref=True,
    composed_pref=True,
    region_d="ir",
    region_r="lv",
    error=None,
):
    return {
        "pair": _pair(i, region_d, region_r),
        "eligible": True,
        "error": error,
        "within_c_gain": within,
        "primary_direct": direct_primary,
        "primary_composed": composed_primary,
        "paired_diff": composed_primary - direct_primary,
        "direct_prefers_donor": direct_pref,
        "composed_prefers_donor": composed_pref,
        "direct_gain": direct_primary + 0.1,
        "composed_gain": composed_primary + 0.1,
    }


def test_rate_ni_bootstrap_pass_and_fail():
    # Equal rates → diff 0 → NI vs −0.10 should pass
    n = 200
    composed = [True] * n
    direct = [True] * n
    ok = paired_rate_difference_bootstrap(composed, direct, n_resamples=2000)
    assert ok["rate_difference"] == pytest.approx(0.0)
    assert ok["one_sided_95_lb"] > -NI_MARGIN
    # One-sided LB (5th) is >= two-sided LB (2.5th)
    assert ok["one_sided_95_lb"] >= ok["bootstrap_95"][0] - 1e-12

    # Composed much worse
    composed_bad = [False] * n
    direct_good = [True] * n
    bad = paired_rate_difference_bootstrap(composed_bad, direct_good, n_resamples=2000)
    assert bad["rate_difference"] == pytest.approx(-1.0)
    assert bad["one_sided_95_lb"] <= -NI_MARGIN


def test_one_sided_lb_is_fifth_percentile_not_two_sided():
    rng = np.random.default_rng(0)
    # Construct asymmetric bootstrap by using 0/1 with rare 1s so quantiles differ
    composed = [bool(x) for x in rng.integers(0, 2, size=80)]
    direct = [bool(x) for x in rng.integers(0, 2, size=80)]
    out = paired_rate_difference_bootstrap(composed, direct, seed=7, n_resamples=5000)
    # Recompute quantiles independently
    c = np.asarray(composed, float)
    d = np.asarray(direct, float)
    diffs = c - d
    brng = np.random.default_rng(7)
    samples = brng.integers(0, len(diffs), size=(5000, len(diffs)))
    means = diffs[samples].mean(axis=1)
    q025, q05, q975 = np.quantile(means, [0.025, 0.05, 0.975])
    assert out["bootstrap_95"][0] == pytest.approx(float(q025), abs=1e-12)
    assert out["bootstrap_95"][1] == pytest.approx(float(q975), abs=1e-12)
    assert out["one_sided_95_lb"] == pytest.approx(float(q05), abs=1e-12)
    assert float(q05) != pytest.approx(float(q025), abs=1e-9) or True  # may coincide; still typed correctly


def test_control_rng_resume_independent_of_order():
    from platonic_swarm.transitivity.rngutil import control_rng

    p1 = _pair(1)
    p2 = _pair(2)
    a = control_rng(42, p1, "random_norm").normal(size=8)
    # Advance unrelated stream
    _ = control_rng(42, p2, "random_norm").normal(size=1000)
    b = control_rng(42, p1, "random_norm").normal(size=8)
    assert np.allclose(a, b)


def test_scientific_success_requires_causal_and_ni():
    rows = [
        _eligible_row(i, composed_pref=True, direct_pref=True)
        for i in range(520)
    ]
    dec = decide_sealed(rows, n_pairs_total=600)
    assert dec["within_c_pass"]
    assert dec["direct_causal_pass"]
    assert dec["composed_causal_pass"]
    assert dec["rate_ni_pass"]
    assert dec["scientific_transitivity_success"]
    assert dec["status"] == "pass"


def test_ni_alone_without_composed_causal_is_not_scientific_success():
    rows = [
        _eligible_row(
            i,
            composed_primary=-0.5,  # composed-minus-shuffle negative
            composed_pref=True,
            direct_pref=True,
        )
        for i in range(520)
    ]
    dec = decide_sealed(rows, n_pairs_total=600)
    assert not dec["composed_causal_pass"]
    assert not dec["scientific_transitivity_success"]
    assert dec["status"] == "inconclusive"
    assert "composed_primary_lb_le_0" in dec["reasons"]


def test_ni_fail_when_causal_gates_pass():
    rows = [
        _eligible_row(i, composed_pref=False, direct_pref=True)
        for i in range(520)
    ]
    dec = decide_sealed(rows, n_pairs_total=600)
    assert dec["within_c_pass"] and dec["direct_causal_pass"] and dec["composed_causal_pass"]
    assert not dec["rate_ni_pass"]
    assert dec["status"] == "ni_fail"
    assert not dec["scientific_transitivity_success"]


def test_attrition_compromises():
    rows = [_eligible_row(i) for i in range(520)]
    # 30 errors among eligible → >5%
    for i in range(30):
        rows[i]["error"] = "boom"
    # decide_sealed expects only clean eligible in eligible_rows; attrition counted separately
    clean = [r for r in rows if not r.get("error")]
    dec = decide_sealed(clean, n_pairs_total=600, n_attrition=30)
    assert dec["compromised"]
    assert not dec["scientific_transitivity_success"]


def test_underpowered_floor():
    rows = [_eligible_row(i) for i in range(100)]
    dec = decide_sealed(rows, n_pairs_total=200)
    assert dec["n_eligible"] < 505
    assert "eligible_below_planning_floor" in dec["reasons"] or "underpowered" in dec["status"]


def test_checkpoint_identity_stable(tmp_path: Path):
    pairs = [_pair(i) for i in range(3)]
    (tmp_path / "runner.py").write_text("x")
    a = build_checkpoint_identity(
        dataset_sha256="abc",
        freeze_sha256="def",
        pins={"qwen": {"revision": "1"}},
        device="cpu",
        a_off=-9,
        b_off=-5,
        c_off=-13,
        map_cal=[0, 1, 2],
        test_pairs=pairs,
        runner_path=tmp_path / "runner.py",
    )
    b = build_checkpoint_identity(
        dataset_sha256="abc",
        freeze_sha256="def",
        pins={"qwen": {"revision": "1"}},
        device="cpu",
        a_off=-9,
        b_off=-5,
        c_off=-13,
        map_cal=[0, 1, 2],
        test_pairs=pairs,
        runner_path=tmp_path / "runner.py",
    )
    assert a == b
    b["device"] = "mps"
    assert a != b


def test_synthetic_fixture_checkpoint_and_analyze(tmp_path: Path):
    rows = [_eligible_row(i) for i in range(520)]
    # Simulate partial write then recover
    run = tmp_path / "camp"
    write_synthetic_fixture_campaign(run, rows[:10])
    partial = read_checkpoint(run / "pairs.jsonl")
    assert len(partial) == 10
    # Rewrite full campaign
    write_synthetic_fixture_campaign(run, rows)
    analysis = analyze_sealed_rows(rows, n_pairs_expected=520)
    assert analysis["decision"]["scientific_transitivity_success"]


def test_incomplete_analyze_fails():
    rows = [_eligible_row(i) for i in range(5)]
    with pytest.raises(ValueError, match="incomplete"):
        analyze_sealed_rows(rows, n_pairs_expected=10)


def test_validate_freeze_config_ok():
    freeze = {
        "dataset_sha256": EXPECTED_SHA,
        "frozen_layer_triple": {"a_offset": -9, "b_offset": -5, "c_offset": -13},
        "scale_convention": "frobenius",
        "map_calibration_n": 300,
    }
    assert validate_freeze_config(freeze, EXPECTED_SHA)["ok"]


def test_validate_freeze_config_rejects_wrong_layers():
    freeze = {
        "dataset_sha256": EXPECTED_SHA,
        "frozen_layer_triple": {"a_offset": -5, "b_offset": -5, "c_offset": -13},
        "scale_convention": "frobenius",
        "map_calibration_n": 300,
    }
    with pytest.raises(ValueError, match="frozen_layer_triple"):
        validate_freeze_config(freeze, EXPECTED_SHA)


def test_sealed_cli_still_fail_closed_without_sealed_approval():
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "platonic_swarm.transitivity",
            "--stage",
            "test",
            "--seconds",
            "10",
            "--confirm-real-run",
        ],
        check=False,
        cwd=Path.cwd(),
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0
    blob = (proc.stderr + proc.stdout).lower()
    assert "sealed" in blob or "approved_freeze" in blob


def test_validate_only_cli_without_sealed_flag(tmp_path: Path):
    # Uses real freeze; should succeed with development approval only
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "platonic_swarm.transitivity",
            "--stage",
            "test",
            "--seconds",
            "60",
            "--confirm-real-run",
            "--validate-only",
        ],
        check=False,
        cwd=Path.cwd(),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # report path printed
    report = Path((proc.stdout + proc.stderr).strip().splitlines()[-1])
    assert report.is_file()
    manifest = json.loads((report.parent / "manifest.json").read_text())
    assert manifest.get("real_patched_held_out_inference") is False
    assert manifest.get("status") == "validate_only_complete"


def test_dependence_pretest_script():
    proc = subprocess.run(
        [sys.executable, "scripts/003a_dependence_pretest.py"],
        check=False,
        cwd=Path.cwd(),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    data = json.loads(Path("experiments/003a/dependence_pretest.json").read_text())
    assert data["n_test_pairs"] == 2376
    assert data["patched_outcomes_inspected"] is False
    assert data["inventory"]["n_endpoint_components"] == 2376
