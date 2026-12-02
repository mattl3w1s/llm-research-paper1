"""Focused offline tests for Publication I Track E rebuild helpers."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_002_offline_recompute_matches_archive():
    from platonic_swarm.audit.recompute import recompute_from_rows

    man = json.loads(
        (ROOT / "experiments/002/runs/test_1796069899836687000/manifest.json").read_text()
    )
    out = recompute_from_rows(man["per_pair"], man["summary"])
    assert out["n_pairs"] == 4000
    assert out["n_eligible"] == 3769
    assert out["comparisons_ok"] is True
    assert out["acceptance"]["support_narrow_causal_transfer"] is True


def test_003a_offline_recompute_matches_archive():
    from platonic_swarm.audit.recompute import recompute_003a_from_rows

    run = ROOT / "experiments/003a/runs/test_1796097257131362000"
    rows = [
        json.loads(l) for l in (run / "pairs.jsonl").read_text().splitlines() if l.strip()
    ]
    stored = json.loads((run / "decision.json").read_text())
    out = recompute_003a_from_rows(rows, stored)
    assert out["n_pairs"] == 2376
    assert out["n_eligible"] == 1835
    assert out["comparisons_ok"] is True
    assert out["acceptance"]["scientific_transitivity_success"] is True
    assert out["decision"]["fragile_cluster_robustness"] is True


def test_001b_claim_mode_and_splits_from_campaign():
    man = json.loads((ROOT / "experiments/001b/campaign/manifest.json").read_text())
    primary = next(r for r in man["results"] if r["split"] == "confirmatory_test")
    assert primary["nmse"] < 1
    assert primary["nmse"] < primary["shuffled_nmse"]
    assert len(man["confirmatory_test_indices"]) == 45
    # Freeze wording in memo/protocol is confirmatory geometry.
    memo = (ROOT / "experiments/001b/result-memo.md").read_text()
    assert "confirmatory geometry" in memo.lower() or "sealed confirmatory" in memo.lower()


def test_results_schema_denominators_after_rebuild_meta_if_present():
    """If rebuild outputs exist, they must carry corrected modes/denominators."""
    path = ROOT / "publication/paper1/tables/results.json"
    if not path.is_file():
        pytest.skip("rebuild outputs not present")
    rows = {r["experiment"]: r for r in json.loads(path.read_text())}
    assert rows["001b"]["claim_mode"] == "confirmatory_geometry"
    assert rows["001b"]["n_test"] == 45
    assert rows["001b"]["n_total_entities"] == 294
    assert rows["002"]["n_screened"] == 4000
    assert rows["002"]["n_eligible"] == 3769
    assert rows["003a"]["claim_mode"] == "confirmatory_sealed_qualified"
    assert rows["003a"]["n_screened"] == 2376
    assert rows["003a"]["n_eligible"] == 1835
    assert rows["003b"]["n_screened"] == 173
    assert rows["003b"]["n_eligible"] == 131
    assert rows["003c"]["n_screened"] == 123
    assert rows["003c"]["n_eligible"] == 1


def test_discrepancy_ledger_retains_inventory_entries_when_present():
    path = ROOT / "publication/paper1/docs/DISCREPANCIES.md"
    if not path.is_file():
        pytest.skip("discrepancies not present")
    text = path.read_text()
    assert "early-lane-artifact-twins-no-sha256sums" in text
    assert "claim-mode-001b-003a-correction" in text or "001b" in text
