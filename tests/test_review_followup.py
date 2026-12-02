"""Offline tests for PUB1-E-REVIEW-01 review-followup analyses."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load_rf():
    import sys

    sys.path.insert(0, str(ROOT / "publication" / "paper1" / "analysis"))
    import review_followup as rf

    return rf


def test_subject_overlap_helper():
    rf = _load_rf()
    assert rf.subject_answer_overlap({"subject": "Horn District", "answer": "Horn"}) is True
    assert rf.subject_answer_overlap({"subject": "Paris", "answer": "Berlin"}) is False


def test_review_followup_report_schema_and_denominators():
    rf = _load_rf()
    r002 = rf.analyze_002()
    assert r002["n_screened"] == 4000
    assert r002["n_eligible"] == 3769
    assert r002["n_calibration"] == 184
    assert r002["map_numerical_rank"] == 183
    # Headline delta matches archive mean to 1e-9
    assert abs(r002["primary_delta"]["mean"] - 1.3861658169355127) < 1e-9
    # Same-class effect much smaller than cross-class (reviewer finding)
    assert r002["strata"]["same_class"]["mean"] < r002["strata"]["cross_class"]["mean"]
    # France exclusion moves same-class mean near/below zero
    assert r002["strata"]["same_class_excl_fr_donors"]["mean"] < 0.5
    assert r002["flip_rates_eligible"]["aligned"] == pytest.approx(0.139, abs=1e-3)
    assert r002["flip_rates_eligible"]["mean_patch"] > 0.05


def test_003a_flip_and_same_class_count():
    rf = _load_rf()
    r = rf.analyze_003a()
    assert r["n_screened"] == 2376
    assert r["n_eligible"] == 1835
    assert r["archived_rates"]["direct_prefers_donor"] == pytest.approx(0.061, abs=1e-3)
    assert r["n_same_class"] < 200  # small / uninformative for entity-level claims


def test_003b_audit_discrepancy_documented():
    rf = _load_rf()
    r = rf.analyze_003b()
    assert r["audit_discrepancy"]["independent_recompute_ok"] is True
    assert r["audit_discrepancy"]["independent_recompute_audit_verdict"] == "PASS"
    assert "stale" in r["audit_discrepancy"]["assessment"].lower()
    assert r["audit_discrepancy"].get("append_only_erratum_present") is True
    assert "erratum" in r["audit_discrepancy"]["assessment"].lower()
    # Raw-gain loss at low ranks excludes 0 on development
    raw8 = r["dev_rank_curve_sensitivity"]["8"]["raw_gain_minus_full"]
    assert raw8["bootstrap_95"][1] < 0


def test_outputs_exist_after_optional_run():
    report = ROOT / "publication/paper1/analysis/review_followup/report.json"
    if not report.is_file():
        pytest.skip("review_followup not generated yet")
    data = json.loads(report.read_text())
    assert data["task_id"] == "PUB1-E-REVIEW-01"
    assert data["evidence_revision"] == "track-e-review-followup-01"
    assert (ROOT / "publication/paper1/tables/review_followup_TABLES.md").is_file()
