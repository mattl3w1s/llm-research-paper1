"""Unit and adversarial tests for 003b readiness / execution-path corrections."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from platonic_swarm.dimreduce.archive import audit_run
from platonic_swarm.dimreduce.dev import common_null_surplus, run_synthetic_development
from platonic_swarm.dimreduce.rank_maps import (
    RANK_GRID,
    clip_compression_grid,
    fit_full_and_truncate,
    interface_storage_report,
    matched_random_orthonormal_map,
    matched_random_projection_of_alignment,
    operator_rank,
    shuffled_full_maps,
    shuffled_rank_maps,
    source_pca_then_map,
    verify_factorized_matches_dense,
)
from platonic_swarm.dimreduce.stats import (
    decide_rank_retention,
    retention_surplus,
    select_rank_on_development,
)
from platonic_swarm.dimreduce.synthetic import (
    known_rank_calibration,
    synthetic_pair_gains,
    verify_known_rank_recovery,
)
from platonic_swarm.transitivity.rngutil import control_rng, control_seed_u32


def test_clip_compression_grid_no_forced_full():
    assert clip_compression_grid([8, 16, 8, 128, 999], 40) == [8, 16]


def test_known_rank_recovery():
    assert verify_known_rank_recovery(true_rank=8, seed=11)["ok"]


def test_full_vs_supported_and_002_baseline():
    from platonic_swarm.causal.maps import fit_frobenius_alignment

    x, y, _ = known_rank_calibration(true_rank=6, seed=2, d_in=32, d_out=24, n=20)
    bundle = fit_full_and_truncate(x, y, ranks=RANK_GRID)
    full2, _ = fit_frobenius_alignment(x, y)
    assert np.allclose(bundle.full.rotation, full2.rotation, atol=1e-9)
    assert bundle.numerical_rank <= bundle.n_cal - 1


def test_factorized_matches_dense():
    x, y, _ = known_rank_calibration(true_rank=4, seed=3, d_in=40, d_out=10, n=15)
    bundle = fit_full_and_truncate(x, y)
    for fac in list(bundle.factors_by_rank.values()) + [bundle.factors_supported]:
        assert verify_factorized_matches_dense(fac, x)["ok"]


def test_degenerate_covariance_raises():
    with pytest.raises(ValueError):
        fit_full_and_truncate(np.zeros((4, 8)), np.zeros((4, 5)))


def test_controls_and_storage():
    x, y, _ = known_rank_calibration(seed=4)
    bundle = fit_full_and_truncate(x, y)
    rnd = matched_random_orthonormal_map(bundle.full, rank=8, seed=1)
    assert operator_rank(rnd.rotation) <= 8
    proj = matched_random_projection_of_alignment(
        bundle.full, bundle.factors_by_rank[8], rank=8, seed=2
    )
    assert abs(proj.scale - bundle.full.scale) < 1e-12
    assert len(shuffled_full_maps(x, y)) == 3
    assert len(shuffled_rank_maps(x, y, 8)) == 3
    stor = interface_storage_report(bundle.factors_by_rank[8])
    assert stor["per_message_latent_payload_bytes"] < stor["static_factors_total_bytes"]


def test_source_pca_secondary_runs():
    x, y, _ = known_rank_calibration(seed=6, d_in=40, d_out=30)
    _fit, meta = source_pca_then_map(x, y, rank=10)
    assert meta["convention"] == "source_pca"


def test_decision_taxonomy_common_null_and_mandatory_within():
    rows, full, comp, within = synthetic_pair_gains(n_pairs=60, retention=0.98, seed=5)
    assert retention_surplus(comp, full).mean() > 0
    dec = decide_rank_retention(
        full_primary=full,
        compressed_primary=comp,
        compressed_vs_shuffled=[r["compressed_vs_shuffled"] for r in rows],
        within_recipient_primary=within,
        rank=32,
        operator_rank=32,
        baseline_operator_rank=128,
        eligible_rows=rows,
        claim_mode="exploratory",
        raw_compressed_gain=[r["compressed_primary"] + r["common_null"] for r in rows],
        raw_full_gain=[r["full_primary"] + r["common_null"] for r in rows],
        full_shuffle_mean=[r["common_null"] for r in rows],
    )
    assert dec["scientific_retention_success"]
    assert not dec["confirmatory_success"]
    assert dec["common_null_sensitivity"] is not None
    # Hand check formula on means
    g_k = np.array([r["compressed_primary"] + r["common_null"] for r in rows])
    g_f = np.array([r["full_primary"] + r["common_null"] for r in rows])
    s = np.array([r["common_null"] for r in rows])
    assert np.allclose(
        common_null_surplus(g_k, g_f, s).mean(),
        dec["common_null_sensitivity"]["retention_surplus_common_null"]["mean"],
        atol=1e-9,
    )

    missing = decide_rank_retention(
        full_primary=full,
        compressed_primary=comp,
        within_recipient_primary=None,
        rank=8,
        claim_mode="exploratory",
    )
    assert missing["status"] == "inconclusive"
    assert "missing_within_recipient_positive_control" in missing["reasons"]


def test_inconclusive_unreliable_and_positive_control():
    dec = decide_rank_retention(
        full_primary=np.zeros(25),
        compressed_primary=np.zeros(25),
        within_recipient_primary=np.ones(25),
        rank=8,
        claim_mode="exploratory",
    )
    assert dec["status"] == "inconclusive"

    rows, full, comp, _ = synthetic_pair_gains(n_pairs=40, retention=0.99, seed=7)
    dec_pc = decide_rank_retention(
        full_primary=full,
        compressed_primary=comp,
        compressed_vs_shuffled=[r["compressed_vs_shuffled"] for r in rows],
        within_recipient_primary=-np.ones(len(rows)),
        rank=16,
        operator_rank=16,
        baseline_operator_rank=64,
        eligible_rows=rows,
        claim_mode="exploratory",
    )
    assert dec_pc["status"] == "inconclusive"


def test_min_rank_selection_and_no_candidate():
    rows, full, comp, within = synthetic_pair_gains(n_pairs=40, retention=0.99, seed=8)
    base = decide_rank_retention(
        full_primary=full,
        compressed_primary=comp,
        compressed_vs_shuffled=[r["compressed_vs_shuffled"] for r in rows],
        within_recipient_primary=within,
        rank=16,
        operator_rank=16,
        baseline_operator_rank=128,
        eligible_rows=rows,
        claim_mode="exploratory",
    )
    a = json.loads(json.dumps(base))
    b = json.loads(json.dumps(base))
    a["rank"] = 64
    a["operator_rank"] = 64
    b["rank"] = 16
    b["operator_rank"] = 16
    sel = select_rank_on_development({64: a, 16: b}, baseline_operator_rank=128)
    assert sel["selected_rank"] == 16

    fail = decide_rank_retention(
        full_primary=full,
        compressed_primary=full * 0.2,
        compressed_vs_shuffled=full * 0.2,
        within_recipient_primary=within,
        rank=8,
        operator_rank=8,
        baseline_operator_rank=128,
        eligible_rows=rows,
        claim_mode="exploratory",
    )
    sel2 = select_rank_on_development({8: fail}, baseline_operator_rank=128)
    assert sel2["selected_rank"] is None


def test_not_genuinely_compressed_fails():
    rows, full, comp, within = synthetic_pair_gains(n_pairs=40, retention=0.99, seed=9)
    dec = decide_rank_retention(
        full_primary=full,
        compressed_primary=comp,
        compressed_vs_shuffled=[r["compressed_vs_shuffled"] for r in rows],
        within_recipient_primary=within,
        rank=64,
        operator_rank=64,
        baseline_operator_rank=64,
        eligible_rows=rows,
        claim_mode="exploratory",
    )
    assert not dec["scientific_retention_success"]


def test_rng_and_archive(tmp_path: Path):
    pair = {
        "donor_index": 1,
        "recipient_index": 2,
        "donor_id": "a",
        "recipient_id": "b",
        "unrelated_index": None,
    }
    assert control_seed_u32(42, pair, "x") == control_seed_u32(42, pair, "x")
    assert np.allclose(
        control_rng(42, pair, "y").normal(size=3),
        control_rng(42, pair, "y").normal(size=3),
    )
    out = run_synthetic_development(tmp_path, claim_mode="exploratory")
    from platonic_swarm.dimreduce.archive import audit_development_run, verify_archive_checksums
    audit = audit_development_run(tmp_path, claim_mode="exploratory")
    (tmp_path / "audit.json").write_text(__import__("json").dumps(audit, indent=2) + "\n")
    assert audit["verdict"] == "PASS"
    assert verify_archive_checksums(tmp_path)["ok"]
    assert out["decision"]["status"] == "complete"
    pairs = tmp_path / "pairs.jsonl"
    pairs.write_text(pairs.read_text() + '{"tamper": true}\n')
    assert audit_run(tmp_path, claim_mode="exploratory")["verdict"] == "FAIL"


def test_incomplete_archive_fails(tmp_path: Path):
    (tmp_path / "manifest.json").write_text("{}")
    assert audit_run(tmp_path, recompute=False)["verdict"] == "FAIL"


def test_smoke_cli_runs():
    from platonic_swarm.dimreduce.runner import main

    main(["--stage", "smoke", "--seconds", "60"])
