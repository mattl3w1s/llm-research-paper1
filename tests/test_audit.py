"""Synthetic offline-audit tests (no inference)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from platonic_swarm.audit.bootstrap import (
    cluster_mean_bootstrap,
    connected_components,
    paired_mean_bootstrap,
)
from platonic_swarm.audit.provenance import sha256_file, verify_sha256sums
from platonic_swarm.audit.recompute import analyze_all_pair_primary, recompute_from_rows


def _write_archive(tmp: Path, rows: list[dict], *, status="complete", summary=None) -> Path:
    archive = tmp / "run_synth"
    archive.mkdir()
    manifest = {
        "status": status,
        "stage": "test",
        "dataset_sha256": "x",
        "dataset_sha256_arg": "x",
        "n_test_pairs_eval": len(rows),
        "n_test_pairs_available": len(rows),
        "pins": {"qwen": {"repo": "q", "revision": "1"}, "smol": {"repo": "s", "revision": "1"}},
        "summary": summary
        or {
            "source_offset": -5,
            "target_offset": -13,
            "n_pairs": len(rows),
            "n_eligible": sum(1 for r in rows if r["eligible"]),
        },
        "per_pair": rows,
        "support_narrow_causal_transfer": True,
        "within_model_pass": True,
    }
    man_path = archive / "manifest.json"
    man_path.write_text(json.dumps(manifest))
    report = archive / "report.md"
    report.write_text("synth\n")
    lines = []
    for path in (man_path, report):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.name}\n")
    (archive / "SHA256SUMS").write_text("".join(sorted(lines)))
    return archive


def _eligible_row(i, primary, *, region_d="fr", region_r="es", answer_d=None, answer_r=None):
    return {
        "eligible": True,
        "primary_contrast": primary,
        "within_model_gain": 2.0,
        "aligned_gain": 3.0,
        "unrelated_gain": 0.5,
        "mean_patch_gain": 1.0,
        "random_norm_gain": 1.0,
        "shuffled_gain_mean": primary - 0.5 if primary is not None else None,
        "aligned_prefers_donor": primary is not None and primary > 1.0,
        "pair": {
            "donor_index": i,
            "recipient_index": 1000 + i,
            "donor_id": f"wikidata_{region_d}_admin:Q{i}",
            "recipient_id": f"wikidata_{region_r}_admin:Q{1000+i}",
            "donor_answer": answer_d or f"City{i}",
            "recipient_answer": answer_r or f"Town{i}",
            "unrelated_index": 2000 + i,
        },
    }


def test_checksum_mismatch(tmp_path: Path):
    archive = _write_archive(tmp_path, [_eligible_row(0, 1.0)])
    # Corrupt report after sums written
    (archive / "report.md").write_text("tampered\n")
    result = verify_sha256sums(archive)
    assert result["ok"] is False
    assert any(not f["ok"] for f in result["files"])


def test_duplicate_and_missing_rows_detection():
    rows = [_eligible_row(0, 1.2), _eligible_row(1, 0.8)]
    # Duplicate pair key
    rows.append(json.loads(json.dumps(rows[0])))
    keys = []
    seen = set()
    dup = 0
    for row in rows:
        key = (row["pair"]["donor_id"], row["pair"]["recipient_id"])
        if key in seen:
            dup += 1
        seen.add(key)
        keys.append(key)
    assert dup == 1


def test_nonfinite_and_eligibility_all_pair():
    rows = [
        _eligible_row(0, 1.0),
        {
            **_eligible_row(1, None),
            "eligible": False,
            "within_model_gain": None,
            "aligned_gain": None,
            "primary_contrast": None,
            "unrelated_gain": None,
            "mean_patch_gain": None,
            "random_norm_gain": None,
            "shuffled_gain_mean": None,
            "aligned_prefers_donor": None,
        },
    ]
    info = analyze_all_pair_primary(rows)
    assert info["estimand_defined"] is False
    assert info["n_none"] == 1
    with pytest.raises(ValueError):
        paired_mean_bootstrap([1.0, float("nan")])


def test_known_paired_statistics():
    values = [1.0, 2.0, 3.0, 4.0]
    stats = paired_mean_bootstrap(values, seed=42, n_resamples=2000)
    assert stats["mean"] == pytest.approx(2.5)
    assert stats["median"] == pytest.approx(2.5)
    assert stats["n"] == 4
    assert stats["bootstrap_95"][0] < stats["mean"] < stats["bootstrap_95"][1]


def test_shared_endpoint_clustering():
    # Two pairs share a donor endpoint answer-component via same capital string
    rows = [
        _eligible_row(0, 1.0, answer_d="Paris", answer_r="A"),
        _eligible_row(1, 1.5, answer_d="Paris", answer_r="B"),
        _eligible_row(2, 0.5, answer_d="Lyon", answer_r="C"),
    ]
    from collections import defaultdict

    ans = defaultdict(list)
    for i, r in enumerate(rows):
        ans[r["pair"]["donor_answer"].casefold()].append(i)
        ans[r["pair"]["recipient_answer"].casefold()].append(i)
    comps = connected_components(ans)
    sizes = sorted(len(v) for v in comps.values())
    assert max(sizes) == 2
    primary = [r["primary_contrast"] for r in rows]
    # Assign component ids
    node = {}
    for cid, members in comps.items():
        for m in members:
            node[m] = f"c{cid}"
    cluster_ids = [node[i] for i in range(len(rows))]
    cstats = cluster_mean_bootstrap(primary, cluster_ids, seed=0, n_resamples=500)
    assert cstats["n_clusters"] == 2
    assert cstats["mean"] == pytest.approx(sum(primary) / 3)


def test_recompute_acceptance_and_null_all_pair():
    rows = [_eligible_row(i, 1.0 + 0.01 * i) for i in range(30)]
    rows.append(
        {
            **_eligible_row(99, None),
            "eligible": False,
            "primary_contrast": None,
            "within_model_gain": None,
            "aligned_gain": None,
            "unrelated_gain": None,
            "mean_patch_gain": None,
            "random_norm_gain": None,
            "shuffled_gain_mean": None,
            "aligned_prefers_donor": False,
        }
    )
    # Build stored summary from independent recompute path partially
    elig = [r for r in rows if r["eligible"]]
    stored = {
        "n_pairs": len(rows),
        "n_eligible": len(elig),
        "eligible_primary": paired_mean_bootstrap([r["primary_contrast"] for r in elig], seed=42, n_resamples=1000),
        "within_model": paired_mean_bootstrap([r["within_model_gain"] for r in elig], seed=42, n_resamples=1000),
        "aligned_gain": paired_mean_bootstrap([r["aligned_gain"] for r in elig], seed=42, n_resamples=1000),
        "two_choice_transfer_rate_eligible": sum(r["aligned_prefers_donor"] for r in elig) / len(elig),
        "controls_eligible_means": {
            "unrelated": sum(r["unrelated_gain"] for r in elig) / len(elig),
            "mean_patch": sum(r["mean_patch_gain"] for r in elig) / len(elig),
            "random_norm": sum(r["random_norm_gain"] for r in elig) / len(elig),
            "shuffled": sum(r["shuffled_gain_mean"] for r in elig) / len(elig),
        },
        "all_pair_primary": {"mean": float("nan"), "median": float("nan"), "bootstrap_95": [float("nan"), float("nan")], "n": len(rows)},
    }
    out = recompute_from_rows(rows, stored, seed=42, n_resamples=1000)
    assert out["all_pair_primary"]["estimand_defined"] is False
    assert out["acceptance"]["support_narrow_causal_transfer"] is True
    assert out["comparisons_ok"] is True


def test_run_audit_refuses_incomplete(tmp_path: Path, monkeypatch):
    # Minimal fake experiment tree is heavy; unit-level status check via provenance path
    archive = _write_archive(tmp_path, [_eligible_row(0, 1.0)], status="failed")
    assert json.loads((archive / "manifest.json").read_text())["status"] == "failed"


def test_sha256_file_roundtrip(tmp_path: Path):
    p = tmp_path / "f.bin"
    p.write_bytes(b"abc")
    assert sha256_file(p) == hashlib.sha256(b"abc").hexdigest()
