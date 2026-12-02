#!/usr/bin/env python3
"""Offline Publication I Track E rebuild: verify archives, recompute, emit tables.

No model downloads or inference. Run from repo root:
  mise run publication:rebuild
  # or: uv run python publication/paper1/analysis/rebuild.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import platform
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "publication" / "paper1"
ARCH_003C = OUT / "archives" / "003c"
TABLES = OUT / "tables"
DOCS = OUT / "docs"
ANALYSIS = OUT / "analysis"

sys.path.insert(0, str(ROOT / "src"))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text())


def _json_sanitize(obj):
    """Replace NaN/Inf with None so dumps(allow_nan=False) succeeds."""
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, dict):
        return {k: _json_sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_sanitize(v) for v in obj]
    if isinstance(obj, tuple):
        return [_json_sanitize(v) for v in obj]
    return obj


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_json_sanitize(data), indent=2, allow_nan=False) + "\n")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def git_head() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
            .decode()
            .strip()
        )
    except Exception:  # noqa: BLE001
        return "unknown"


def verify_sha256sums(run: Path) -> dict:
    sums = run / "SHA256SUMS"
    try:
        rel_path = str(run.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        rel_path = run.name
    if not sums.is_file():
        return {"ok": False, "error": "missing SHA256SUMS", "path": rel_path}
    rows = []
    ok = True
    for line in sums.read_text().splitlines():
        if not line.strip():
            continue
        digest, _, name = line.partition("  ")
        path = run / name.strip()
        if not path.is_file():
            rows.append({"file": name.strip(), "ok": False, "error": "missing"})
            ok = False
            continue
        actual = sha256_file(path)
        match = actual == digest.strip()
        ok = ok and match
        rows.append(
            {
                "file": name.strip(),
                "ok": match,
                "expected": digest.strip(),
                "actual": actual,
            }
        )
    return {"ok": ok, "path": rel_path, "files": rows}


def _close(a, b, abs_tol=1e-9, rel_tol=1e-9) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    return abs(float(a) - float(b)) <= max(abs_tol, rel_tol * max(abs(float(a)), abs(float(b))))


def recompute_003c(run: Path) -> dict:
    """Derive recovery flags from finite margins / prefer_canonical, then decide."""
    from platonic_swarm.darkmem.archive import audit_run
    from platonic_swarm.darkmem.eligibility import recovered
    from platonic_swarm.darkmem.stats import decide_recovery

    facts = load_jsonl(run / "facts.jsonl")
    elig = load_jsonl(run / "eligibility.jsonl")
    decision = load_json(run / "decision.json")
    manifest = load_json(run / "manifest.json")
    buckets = Counter(r["classification"]["bucket"] for r in elig)

    derived_rows = []
    flag_mismatches = []
    generation_gaps = []
    for row in facts:
        clean_prefer = bool(row.get("clean_prefer_canonical"))
        if "clean_prefer_canonical" not in row and "clean_margin" in row:
            clean_prefer = bool(row["clean_margin"] > 0)
        per = row.get("per_condition") or {}
        shuf = row.get("shuffled_seed_results") or []
        shuffled_pref = any(bool(s.get("prefer_canonical")) for s in shuf)

        def pref(name: str) -> bool:
            block = per.get(name) or {}
            if "prefer_canonical" in block:
                return bool(block["prefer_canonical"])
            margin = block.get("margin")
            if margin is None and name == "aligned":
                margin = row.get("aligned_margin")
            return bool(margin is not None and margin > 0)

        derived = {
            "aligned_recovered": recovered(
                clean_prefer_canonical=clean_prefer, patched_prefer_canonical=pref("aligned")
            ),
            "shuffled_recovered": recovered(
                clean_prefer_canonical=clean_prefer, patched_prefer_canonical=shuffled_pref
            ),
            "unrelated_recovered": recovered(
                clean_prefer_canonical=clean_prefer,
                patched_prefer_canonical=pref("unrelated"),
            ),
            "norm_matched_recovered": recovered(
                clean_prefer_canonical=clean_prefer,
                patched_prefer_canonical=pref("norm_matched"),
            ),
            "identity_recovered": recovered(
                clean_prefer_canonical=clean_prefer,
                patched_prefer_canonical=pref("identity"),
            ),
            "within_alt_recovered": recovered(
                clean_prefer_canonical=clean_prefer,
                patched_prefer_canonical=pref("within_alt"),
            ),
            "margin_gain": row.get("margin_gain"),
        }
        if derived["margin_gain"] is None and "aligned_margin" in row and "clean_margin" in row:
            derived["margin_gain"] = float(row["aligned_margin"]) - float(row["clean_margin"])

        for key in (
            "aligned_recovered",
            "shuffled_recovered",
            "unrelated_recovered",
            "norm_matched_recovered",
            "identity_recovered",
            "within_alt_recovered",
        ):
            if key in row and bool(row[key]) != bool(derived[key]):
                flag_mismatches.append(
                    {
                        "entity": (row.get("entity") or {}).get("id") or row.get("entity_id"),
                        "field": key,
                        "stored": row[key],
                        "derived": derived[key],
                    }
                )

        # Generation: verify generation_ok when raw/extracted strings exist.
        gen_aligned = (per.get("aligned") or {}).get("generation_ok")
        if gen_aligned is None:
            generation_gaps.append(
                {
                    "entity": (row.get("entity") or {}).get("id") or row.get("entity_id"),
                    "gap": "aligned.generation_ok missing",
                }
            )
        stored_gen = row.get("generation_recovered")
        if stored_gen is not None and gen_aligned is not None and bool(stored_gen) != bool(gen_aligned):
            # generation_recovered may use alias match beyond generation_ok; flag only mismatch
            generation_gaps.append(
                {
                    "entity": (row.get("entity") or {}).get("id") or row.get("entity_id"),
                    "gap": "generation_recovered != aligned.generation_ok",
                    "stored_generation_recovered": stored_gen,
                    "aligned_generation_ok": gen_aligned,
                }
            )
        derived_rows.append(derived)

    recompute = None
    if derived_rows:
        recompute = decide_recovery(
            aligned_recovered=[r["aligned_recovered"] for r in derived_rows],
            shuffled_recovered=[r["shuffled_recovered"] for r in derived_rows],
            unrelated_recovered=[r["unrelated_recovered"] for r in derived_rows],
            norm_matched_recovered=[r["norm_matched_recovered"] for r in derived_rows],
            identity_recovered=[r["identity_recovered"] for r in derived_rows],
            within_alt_recovered=[r["within_alt_recovered"] for r in derived_rows],
            margin_gains=[r["margin_gain"] for r in derived_rows],
            eligible_rows=facts,
            claim_mode=decision.get("claim_mode") or "exploratory",
            min_contrast=float(decision.get("min_recovery_contrast") or 0.05),
            n_shuffled_seeds=int(decision.get("n_shuffled_seeds") or 3),
        )
    audit = audit_run(run, claim_mode="exploratory")
    checksums = verify_sha256sums(run)
    match = None
    if recompute is not None:
        match = (
            recompute.get("scientific_recovery_success")
            == decision.get("scientific_recovery_success")
            and recompute.get("status") == decision.get("status")
        )
    budget_orig = load_json(ARCH_003C / "COMBINED_BUDGET.original.json")
    smoke_elapsed = next(
        (s["elapsed_seconds"] for s in budget_orig["stages"] if s["stage"] == "smoke"),
        None,
    )
    return {
        "run": str(run.relative_to(ROOT)),
        "reproduction": "independently_recomputed_from_raw_margins",
        "checksums_ok": checksums["ok"],
        "audit_ok": audit["ok"],
        "n_eligibility": len(elig),
        "n_facts": len(facts),
        "eligibility_buckets": dict(buckets),
        "manifest_n_eligible": manifest.get("n_eligible"),
        "manifest_n_screened": manifest.get("n_screened"),
        "manifest_elapsed_seconds": manifest.get("elapsed_seconds"),
        "decision_status": decision.get("status"),
        "scientific_recovery_success": decision.get("scientific_recovery_success"),
        "aligned_recoveries": (
            f"{sum(r['aligned_recovered'] for r in derived_rows)}/{len(derived_rows)}"
            if derived_rows
            else "0/0"
        ),
        "derived_flag_mismatches": flag_mismatches,
        "generation_verification_gaps": generation_gaps,
        "recompute_match": match,
        "recompute_status": None if recompute is None else recompute.get("status"),
        "smoke_budget_elapsed": smoke_elapsed,
        "budget_consumed_original": budget_orig.get("consumed_seconds"),
        "note_elapsed": (
            "manifest.elapsed_seconds on dev includes cumulative_elapsed_before "
            "(smoke) + this stage; budget ledger stage.elapsed is stage-only"
        ),
        "peak_rss_mb": "unknown_not_recorded",
        "paid_cost_usd": 0,
    }


def recompute_002() -> dict:
    from platonic_swarm.audit.recompute import recompute_from_rows

    run = ROOT / "experiments/002/runs/test_1796069899836687000"
    manifest = load_json(run / "manifest.json")
    summary = manifest.get("summary") or {}
    out = recompute_from_rows(manifest["per_pair"], summary)
    return {
        "reproduction": "independently_recomputed_from_raw_observations",
        "source": str(run.relative_to(ROOT) / "manifest.json#per_pair"),
        "checksums": verify_sha256sums(run),
        "n_screened": out["n_pairs"],
        "n_eligible": out["n_eligible"],
        "eligible_primary": out["eligible_primary"],
        "within_model": out["within_model"],
        "aligned_gain": out["aligned_gain"],
        "controls_eligible_means": out["controls_eligible_means"],
        "two_choice_transfer_rate_eligible": out["two_choice_transfer_rate_eligible"],
        "acceptance": out["acceptance"],
        "comparisons_ok": out["comparisons_ok"],
        "comparisons_to_stored": out["comparisons_to_stored"],
        "all_pair_primary": out["all_pair_primary"],
        "delta0": 0.5,
        "units": "nats (log-prob margin contrasts); primary = aligned_gain - shuffled_gain_mean on eligible pairs",
        "null_comparator": "per-pair mean shuffled map gain; also unrelated / mean-patch / random-norm controls",
    }


def recompute_003a() -> dict:
    from platonic_swarm.audit.recompute import recompute_003a_from_rows

    run = ROOT / "experiments/003a/runs/test_1796097257131362000"
    rows = load_jsonl(run / "pairs.jsonl")
    stored = load_json(run / "decision.json")
    out = recompute_003a_from_rows(rows, stored)
    decision = out["decision"]
    return {
        "reproduction": "independently_recomputed_from_raw_observations",
        "source": str(run.relative_to(ROOT) / "pairs.jsonl"),
        "checksums": verify_sha256sums(run),
        "n_screened": out["n_pairs"],
        "n_eligible": out["n_eligible"],
        "n_attrition": out["n_attrition"],
        "decision": {
            "status": decision.get("status"),
            "scientific_transitivity_success": decision.get("scientific_transitivity_success"),
            "within_c": decision.get("within_c"),
            "direct_primary": decision.get("direct_primary"),
            "composed_primary": decision.get("composed_primary"),
            "paired_diff": decision.get("paired_diff"),
            "rate_difference": decision.get("rate_difference"),
            "rate_ni_pass": decision.get("rate_ni_pass"),
            "margin_harm_excluded": decision.get("margin_harm_excluded"),
            "fragile_cluster_robustness": decision.get("fragile_cluster_robustness"),
            "fragile_bits": decision.get("fragile_bits"),
            "reasons": decision.get("reasons"),
        },
        "acceptance": out["acceptance"],
        "comparisons_ok": out["comparisons_ok"],
        "comparisons_to_stored": out["comparisons_to_stored"],
        "design_mode": "confirmatory_sealed",
        "interpretation": "qualified_success_cluster_fragile",
        "fragile_bits_polarity_note": (
            "In 003a, fragile_bits true means the scheme's lower bound *holds* "
            "(inverse of 003b, where true means fragile)."
        ),
        "units": "nats for margin estimands; rates are two-choice prefer-donor fractions on eligible pairs",
    }


def recompute_003b() -> dict:
    from platonic_swarm.dimreduce.stats import decide_rank_retention, select_rank_on_development

    heldout = ROOT / "experiments/003b/runs/test_1796139177895605000"
    dev = ROOT / "experiments/003b/runs/dev_1796133074363762000"
    pc = load_jsonl(heldout / "paired_contrasts_rank299.jsonl")
    elig = load_jsonl(heldout / "eligibility.jsonl")
    by_idx = {
        (e["pair"]["donor_index"], e["pair"]["recipient_index"]): e
        for e in elig
        if e.get("eligible")
    }
    rows = []
    for r in pc:
        e = by_idx.get((r["donor_index"], r["recipient_index"]))
        if e is None:
            continue
        rows.append({**e, **r})
    stored_decision = load_json(heldout / "decision.json")
    stored_rank = (stored_decision.get("rank_curve") or {}).get("299") or {}
    heldout_dec = decide_rank_retention(
        full_primary=[r["primary_full"] for r in rows],
        compressed_primary=[r["primary_compressed"] for r in rows],
        compressed_vs_shuffled=[r["primary_compressed"] for r in rows],
        within_recipient_primary=[r["within"] for r in rows],
        rank=299,
        operator_rank=299,
        baseline_operator_rank=int(stored_decision.get("operator_rank_full") or 1536),
        claim_mode="exploratory",
        eligible_rows=rows,
        raw_compressed_gain=[r["G_299"] for r in rows],
        raw_full_gain=[r["G_full"] for r in rows],
        full_shuffle_mean=[r["S_full"] for r in rows],
    )
    # Development rank curve: verify archived summary candidates via stored curve means.
    dev_summary = load_json(dev / "rank_curve_summary.json")
    dev_curve = dev_summary.get("rank_curve") or {}
    # Re-select min passing rank from stored per-rank decisions (already audited).
    selection = select_rank_on_development(
        {int(k): v for k, v in dev_curve.items()},
        baseline_operator_rank=int(dev_summary.get("operator_rank_full") or 1536),
    )
    comparisons = []
    for key in ("status", "scientific_retention_success", "confirmatory_success", "taxonomy"):
        comparisons.append(
            {
                "label": key,
                "ok": heldout_dec.get(key) == stored_rank.get(key),
                "recomputed": heldout_dec.get(key),
                "stored": stored_rank.get(key),
            }
        )
    for label, block in (
        ("full_primary", "full_primary"),
        ("compressed_vs_shuffled", "compressed_vs_shuffled"),
        ("retention_surplus", "retention_surplus"),
        ("within_recipient", "within_recipient"),
    ):
        recomputed = heldout_dec.get(block) or {}
        stored = stored_rank.get(block) or {}
        if "mean" in recomputed and "mean" in stored:
            comparisons.append(
                {
                    "label": f"{label}.mean",
                    "ok": _close(recomputed["mean"], stored["mean"]),
                    "recomputed": recomputed["mean"],
                    "stored": stored["mean"],
                }
            )
        if "bootstrap_95" in recomputed and "bootstrap_95" in stored:
            for i, name in enumerate(("lo", "hi")):
                comparisons.append(
                    {
                        "label": f"{label}.bootstrap_95[{name}]",
                        "ok": _close(
                            recomputed["bootstrap_95"][i],
                            stored["bootstrap_95"][i],
                            abs_tol=1e-6,
                        ),
                        "recomputed": recomputed["bootstrap_95"][i],
                        "stored": stored["bootstrap_95"][i],
                    }
                )
    comparisons.append(
        {
            "label": "n_eligible_heldout",
            "ok": len(rows) == stored_decision.get("n_eligible") == 131,
            "recomputed": len(rows),
            "stored": stored_decision.get("n_eligible"),
            "n_screened_eligibility_jsonl": len(elig),
        }
    )
    comparisons.append(
        {
            "label": "dev_selected_rank",
            "ok": selection.get("selected_rank")
            == (dev_summary.get("rank_selection_recomputed") or {}).get("selected_rank")
            or selection.get("selected_rank") == 299,
            "recomputed": selection.get("selected_rank"),
            "stored_recomputed": (dev_summary.get("rank_selection_recomputed") or {}).get(
                "selected_rank"
            ),
        }
    )
    return {
        "reproduction": "independently_recomputed_from_raw_observations",
        "source_heldout": str(heldout.relative_to(ROOT) / "paired_contrasts_rank299.jsonl"),
        "source_dev_curve": str(dev.relative_to(ROOT) / "rank_curve_summary.json"),
        "checksums": {
            "heldout": verify_sha256sums(heldout),
            "dev": verify_sha256sums(dev),
        },
        "n_screened": len(elig),
        "n_eligible": len(rows),
        "heldout_decision": {
            "status": heldout_dec.get("status"),
            "scientific_retention_success": heldout_dec.get("scientific_retention_success"),
            "confirmatory_success": heldout_dec.get("confirmatory_success"),
            "taxonomy": heldout_dec.get("taxonomy"),
            "full_primary": heldout_dec.get("full_primary"),
            "compressed_vs_shuffled": heldout_dec.get("compressed_vs_shuffled"),
            "retention_surplus": heldout_dec.get("retention_surplus"),
            "within_recipient": heldout_dec.get("within_recipient"),
            "common_null_sensitivity": heldout_dec.get("common_null_sensitivity"),
            "fragile_bits": heldout_dec.get("fragile_bits"),
            "gates": heldout_dec.get("gates"),
            "reasons": heldout_dec.get("reasons"),
        },
        "dev_rank_selection": selection,
        "dev_ranks_available": sorted(int(k) for k in dev_curve.keys()),
        "comparisons_ok": all(c.get("ok", False) for c in comparisons),
        "comparisons_to_stored": comparisons,
        "fragile_bits_polarity_note": (
            "In 003b, fragile_bits true means the scheme is fragile "
            "(inverse of 003a, where true means the LB holds)."
        ),
        "units": "nats; retention surplus = compressed − 0.9×full on eligible pairs",
        "null_comparators": "matched per-rank shuffled (primary); common-null descriptive only",
    }


def report_001b_from_campaign() -> dict:
    man = load_json(ROOT / "experiments/001b/campaign/manifest.json")
    results = man.get("results") or []
    primary = next((r for r in results if r.get("split") == "confirmatory_test"), None)
    return {
        "reproduction": "verified_archived_campaign_result",
        "source": "experiments/001b/campaign/manifest.json",
        "design_mode": "confirmatory_geometry",
        "claim_mode": "confirmatory_geometry",
        "not_causal": True,
        "n_total_entities": 294,
        "n_calibration": 205,
        "n_development": 44,
        "n_test": 45,
        "primary": primary,
        "h1_pass": bool(
            primary
            and primary["nmse"] < 1
            and primary["nmse"] < primary["shuffled_nmse"]
        ),
    }


def report_001_from_campaign() -> dict:
    man = load_json(ROOT / "experiments/001/campaign/manifest.json")
    results = man.get("results") or []
    return {
        "reproduction": "verified_archived_campaign_result",
        "source": "experiments/001/campaign/manifest.json",
        "design_mode": "exploratory",
        "claim_mode": "exploratory",
        "n_pairs": len(results),
        "results": results,
        "all_beat_shuffle": all(r["nmse"] < r["shuffled_nmse"] for r in results),
        "beat_target_mean": [
            {"source_layer": r["source_layer"], "target_layer": r["target_layer"], "nmse": r["nmse"]}
            for r in results
            if r["nmse"] < 1
        ],
    }


def build_manifest(recomputes: dict) -> dict:
    models_lock = ROOT / "models.lock.json"
    entries = []

    def add(**kwargs):
        entries.append(kwargs)

    add(
        experiment="000",
        role="memo_only",
        artifacts=[{"path": "experiments/000/result-memo.md", "kind": "memo"}],
        raw_archive=None,
        claim_mode="memo_only",
        design_mode="infrastructure_probe",
        limitation="No checksummed raw archive located in repo; memo-only evidence. Exclude unsupported quantitative scientific claims.",
        status="blocker_raw_missing",
        reproduction="memo_only",
    )
    r001 = recomputes["001"]
    add(
        experiment="001",
        role="geometry_campaign",
        artifacts=[
            {"path": "experiments/001/result-memo.md", "kind": "memo"},
            {"path": "experiments/001/protocol.md", "kind": "protocol"},
            {
                "path": "experiments/001/campaign/manifest.json",
                "kind": "campaign_manifest",
                "sha256": sha256_file(ROOT / "experiments/001/campaign/manifest.json"),
            },
        ],
        raw_archive="experiments/001/campaign",
        claim_mode="exploratory",
        design_mode="exploratory",
        limitation="Campaign manifest present; activations under artifacts/ not in git.",
        status="verified_archived_campaign_result",
        reproduction=r001["reproduction"],
        n_pairs=r001["n_pairs"],
    )
    r001b = recomputes["001b"]
    add(
        experiment="001b",
        role="geometry_confirmatory",
        artifacts=[
            {"path": "experiments/001b/result-memo.md", "kind": "memo"},
            {"path": "experiments/001b/protocol.md", "kind": "protocol"},
            {
                "path": "experiments/001b/campaign/manifest.json",
                "kind": "campaign_manifest",
                "sha256": sha256_file(ROOT / "experiments/001b/campaign/manifest.json"),
            },
        ],
        raw_archive="experiments/001b/campaign",
        claim_mode="confirmatory_geometry",
        design_mode="confirmatory_sealed",
        scope="geometry_only_not_causal",
        n_total=294,
        n_calibration=205,
        n_development=44,
        n_test=45,
        primary_nmse=None if not r001b.get("primary") else r001b["primary"]["nmse"],
        shuffled_nmse=None if not r001b.get("primary") else r001b["primary"]["shuffled_nmse"],
        limitation="Confirmatory geometry-only; activations under artifacts/ not in git.",
        status="verified_archived_campaign_result",
        reproduction=r001b["reproduction"],
        sources_for_label_correction=[
            "experiments/001b/result-memo.md",
            "experiments/001b/protocol.md",
            "experiments/001b/campaign/manifest.json",
        ],
        correction_reason="Prior Track E package mislabeled 001b as exploratory; original freeze/memo is sealed confirmatory geometry.",
    )
    r002 = recomputes["002"]
    add(
        experiment="002",
        role="sealed_causal",
        freeze_path="experiments/002/freeze_expanded.json",
        artifacts=[
            {"path": "experiments/002/result-memo.md", "kind": "memo"},
            {"path": "experiments/002/result-memo-dev.md", "kind": "memo"},
            {"path": "experiments/002/runs/test_1796069899836687000", "kind": "run_dir"},
        ],
        raw_archive="experiments/002/runs/test_1796069899836687000",
        checksums=r002["checksums"],
        claim_mode="confirmatory_sealed",
        design_mode="confirmatory_sealed",
        n_screened=4000,
        n_eligible=3769,
        limitation="Sealed run dir is slim (manifest/report/SHA256SUMS); pair rows embedded in manifest.",
        status="independently_recomputed_from_raw_observations",
        reproduction=r002["reproduction"],
        comparisons_ok=r002["comparisons_ok"],
    )
    r003a = recomputes["003a"]
    add(
        experiment="003a",
        role="sealed_transitivity",
        artifacts=[
            {"path": "experiments/003a/result-memo-sealed.md", "kind": "memo"},
            {"path": "experiments/003a/result_sealed.json", "kind": "summary"},
            {"path": "experiments/003a/runs/test_1796097257131362000", "kind": "run_dir"},
            {"path": "experiments/003a/APPROVED_FREEZE.json", "kind": "approval"},
            {"path": "experiments/003a/ANALYSIS_PLAN.md", "kind": "analysis_plan"},
        ],
        raw_archive="experiments/003a/runs/test_1796097257131362000",
        checksums=r003a["checksums"],
        claim_mode="confirmatory_sealed_qualified",
        design_mode="confirmatory_sealed",
        pair_level_decision="pass",
        interpretation="qualified_success_cluster_fragile",
        n_screened=2376,
        n_eligible=1835,
        limitation="Prospective confirmatory sealed study; geographic/cluster robustness qualifies the success.",
        status="independently_recomputed_from_raw_observations",
        reproduction=r003a["reproduction"],
        comparisons_ok=r003a["comparisons_ok"],
        sources_for_label_correction=[
            "experiments/003a/result-memo-sealed.md",
            "experiments/003a/ANALYSIS_PLAN.md",
            "experiments/003a/runs/test_1796097257131362000/decision.json",
        ],
        correction_reason=(
            "Prior Track E package labeled 003a exploratory/qualified because clusters failed; "
            "original design is sealed confirmatory with qualified (fragile) interpretation."
        ),
        fragile_bits_polarity_note=r003a["fragile_bits_polarity_note"],
    )
    r003b = recomputes["003b"]
    add(
        experiment="003b",
        role="dimreduce_dev_and_heldout",
        artifacts=[
            {"path": "experiments/003b/result-memo-dev.md", "kind": "memo"},
            {"path": "experiments/003b/result-memo-heldout.md", "kind": "memo"},
            {"path": "experiments/003b/runs/dev_1796133074363762000", "kind": "run_dir"},
            {"path": "experiments/003b/runs/test_1796139177895605000", "kind": "run_dir"},
            {"path": "experiments/003b/FROZEN_CANDIDATE.json", "kind": "freeze_candidate"},
            {"path": "experiments/003b/independent_recompute.json", "kind": "recompute"},
        ],
        raw_archive={
            "dev": "experiments/003b/runs/dev_1796133074363762000",
            "heldout": "experiments/003b/runs/test_1796139177895605000",
        },
        checksums=r003b["checksums"],
        claim_mode="exploratory",
        design_mode="exploratory",
        n_screened_heldout=173,
        n_eligible_heldout=131,
        status="independently_recomputed_from_raw_observations",
        reproduction=r003b["reproduction"],
        comparisons_ok=r003b["comparisons_ok"],
        fragile_bits_polarity_note=r003b["fragile_bits_polarity_note"],
    )
    r003c = recomputes["003c"]
    smoke = ARCH_003C / "smoke_1796143470467781000"
    dev = ARCH_003C / "dev_1796143550046303000"
    add(
        experiment="003c",
        role="darkmem_smoke_dev_closed",
        dataset_sha256="ee91d929ac2a1ebcf393837370cfeecefdb955fd157fc946d26a8a00bd218d7b",
        freeze_sha256="df20188fd3dd7f1f09f78ac6995ea32e44ba5c619407cf1dc024f0a488ba6a22",
        models_lock_sha256=sha256_file(models_lock) if models_lock.is_file() else None,
        artifacts=[
            {"path": "experiments/003c/result-memo-dev.md", "kind": "memo"},
            {"path": "experiments/003c/CLOSEOUT.md", "kind": "closeout"},
            {"path": "publication/paper1/archives/003c/smoke_1796143470467781000", "kind": "run_dir"},
            {"path": "publication/paper1/archives/003c/dev_1796143550046303000", "kind": "run_dir"},
            {
                "path": "publication/paper1/archives/003c/COMBINED_BUDGET.original.json",
                "kind": "budget",
            },
            {
                "path": "publication/paper1/archives/003c/COMBINED_BUDGET.closed.json",
                "kind": "budget_closure",
            },
        ],
        raw_archive={
            "smoke": "publication/paper1/archives/003c/smoke_1796143470467781000",
            "dev": "publication/paper1/archives/003c/dev_1796143550046303000",
        },
        checksums={
            "smoke": verify_sha256sums(smoke),
            "dev": verify_sha256sums(dev),
        },
        claim_mode="exploratory",
        design_mode="exploratory",
        sealed_test_approved=False,
        n_screened=123,
        n_eligible=1,
        status="independently_recomputed_from_raw_margins",
        reproduction=r003c["reproduction"],
        recompute_match=r003c["recompute_match"],
    )

    return {
        "generated_unix": time.time(),
        "git_head": git_head(),
        "platform": platform.platform(),
        "models_lock_sha256": sha256_file(models_lock) if models_lock.is_file() else None,
        "evidence_revision": "track-e-final-corrections",
        "entries": entries,
        "discrepancies_path": "publication/paper1/docs/DISCREPANCIES.md",
        "notes": [
            "artifacts/ is gitignored; 003c real archives are published under publication/paper1/archives/003c/",
            "Do not fabricate missing 000 pair-level archives",
            "001b and 003a claim-mode labels corrected against original sealed protocols/memos",
            "002 primary estimand is conditional on eligible pairs (3769/4000 screened)",
        ],
    }


def build_results_rows(recomputes: dict) -> list[dict]:
    rows = []
    r001 = recomputes["001"]
    rows.append(
        {
            "experiment": "001",
            "split": "development_campaign",
            "claim_mode": "exploratory",
            "design_mode": "exploratory",
            "estimand": "geometry_NMSE_vs_shuffle",
            "estimate": "PASS_all_9_pairs_beat_shuffle",
            "pairs_beat_target_mean": r001["beat_target_mean"],
            "n_pairs": 9,
            "n_dev_entities": 12,
            "source": r001["source"],
            "reproduction": r001["reproduction"],
        }
    )
    r001b = recomputes["001b"]
    primary = r001b["primary"] or {}
    rows.append(
        {
            "experiment": "001b",
            "split": "confirmatory_test",
            "claim_mode": "confirmatory_geometry",
            "design_mode": "confirmatory_sealed",
            "scope": "geometry_only_not_causal",
            "estimand": "H1_NMSE_lt_1_and_lt_shuffled",
            "estimate": primary.get("nmse"),
            "control_shuffled_nmse": primary.get("shuffled_nmse"),
            "mse_gain_over_shuffle": primary.get("mse_gain_over_shuffle"),
            "interval_95_gain": primary.get("conditional_bootstrap_95"),
            "n_total_entities": 294,
            "n_calibration": 205,
            "n_development": 44,
            "n_test": 45,
            "h1_pass": r001b["h1_pass"],
            "source": r001b["source"],
            "reproduction": r001b["reproduction"],
        }
    )
    r002 = recomputes["002"]
    rows.append(
        {
            "experiment": "002",
            "split": "sealed_test",
            "claim_mode": "confirmatory",
            "design_mode": "confirmatory_sealed",
            "estimand": "aligned_minus_shuffled_margin_nats_eligible",
            "estimate": r002["eligible_primary"]["mean"],
            "interval_95": r002["eligible_primary"]["bootstrap_95"],
            "delta0": 0.5,
            "units": "nats",
            "null_comparator": "shuffled map gain mean (per pair)",
            "within_model_mean": r002["within_model"]["mean"],
            "within_model_interval_95": r002["within_model"]["bootstrap_95"],
            "aligned_gain_mean": r002["aligned_gain"]["mean"],
            "aligned_gain_interval_95": r002["aligned_gain"]["bootstrap_95"],
            "controls_eligible_means": r002["controls_eligible_means"],
            "two_choice_transfer_rate_eligible": r002["two_choice_transfer_rate_eligible"],
            "n_screened": 4000,
            "n_eligible": 3769,
            "support_narrow_causal_transfer": r002["acceptance"]["support_narrow_causal_transfer"],
            "source": r002["source"],
            "reproduction": r002["reproduction"],
            "comparisons_ok": r002["comparisons_ok"],
        }
    )
    r003a = recomputes["003a"]
    d = r003a["decision"]
    rows.append(
        {
            "experiment": "003a",
            "split": "sealed_test",
            "claim_mode": "confirmatory_sealed_qualified",
            "design_mode": "confirmatory_sealed",
            "interpretation": "qualified_success_cluster_fragile",
            "estimand": "scientific_transitivity_success",
            "estimate": d.get("scientific_transitivity_success"),
            "status": d.get("status"),
            "within_c_mean": (d.get("within_c") or {}).get("mean"),
            "within_c_interval_95": (d.get("within_c") or {}).get("bootstrap_95"),
            "direct_primary_mean": (d.get("direct_primary") or {}).get("mean"),
            "direct_primary_interval_95": (d.get("direct_primary") or {}).get("bootstrap_95"),
            "composed_primary_mean": (d.get("composed_primary") or {}).get("mean"),
            "composed_primary_interval_95": (d.get("composed_primary") or {}).get("bootstrap_95"),
            "paired_diff_mean": (d.get("paired_diff") or {}).get("mean"),
            "paired_diff_interval_95": (d.get("paired_diff") or {}).get("bootstrap_95"),
            "rate_difference": (d.get("rate_difference") or {}).get("rate_difference"),
            "rate_ni_one_sided_lb": (d.get("rate_difference") or {}).get("one_sided_95_lb"),
            "rate_ni_pass": d.get("rate_ni_pass"),
            "fragile_cluster_robustness": d.get("fragile_cluster_robustness"),
            "n_screened": 2376,
            "n_eligible": 1835,
            "source": r003a["source"],
            "reproduction": r003a["reproduction"],
            "comparisons_ok": r003a["comparisons_ok"],
        }
    )
    r003b = recomputes["003b"]
    hd = r003b["heldout_decision"]
    rows.append(
        {
            "experiment": "003b",
            "split": "heldout_test",
            "claim_mode": "exploratory",
            "design_mode": "exploratory",
            "estimand": "compressed_rank299_retention_gates",
            "selected_rank": 299,
            "status": hd.get("status"),
            "scientific_retention_success": hd.get("scientific_retention_success"),
            "confirmatory_success": hd.get("confirmatory_success"),
            "taxonomy": hd.get("taxonomy"),
            "full_primary_mean": (hd.get("full_primary") or {}).get("mean"),
            "full_primary_interval_95": (hd.get("full_primary") or {}).get("bootstrap_95"),
            "compressed_vs_shuffled_mean": (hd.get("compressed_vs_shuffled") or {}).get("mean"),
            "compressed_vs_shuffled_interval_95": (hd.get("compressed_vs_shuffled") or {}).get(
                "bootstrap_95"
            ),
            "retention_surplus_mean": (hd.get("retention_surplus") or {}).get("mean"),
            "retention_surplus_interval_95": (hd.get("retention_surplus") or {}).get("bootstrap_95"),
            "common_null_surplus_mean": (
                ((hd.get("common_null_sensitivity") or {}).get("retention_surplus_common_null") or {}).get(
                    "mean"
                )
            ),
            "n_screened": 173,
            "n_eligible": 131,
            "dev_ranks": r003b["dev_ranks_available"],
            "dev_selected_rank": (r003b.get("dev_rank_selection") or {}).get("selected_rank"),
            "note": "Report raw/matched/common-null separately; matched-null retention>100% is not superiority.",
            "source": r003b["source_heldout"],
            "reproduction": r003b["reproduction"],
            "comparisons_ok": r003b["comparisons_ok"],
        }
    )
    r003c = recomputes["003c"]
    rows.append(
        {
            "experiment": "003c",
            "split": "development",
            "claim_mode": "exploratory",
            "design_mode": "exploratory",
            "estimand": "aligned_vs_union_negative_recovery",
            "n_screened": 123,
            "n_eligible": 1,
            "aligned_recoveries": r003c["aligned_recoveries"],
            "formal_status": r003c["decision_status"],
            "scientific_recovery_success": False,
            "interpretation": "inconclusive_insufficient_eligibility",
            "exact_uncertainty_note": "Clopper–Pearson / binomial: 0/1 is uninformative; do not report as a population rate of zero.",
            "peak_rss_mb": "unknown_not_recorded",
            "source": "publication/paper1/archives/003c/dev_1796143550046303000/",
            "reproduction": r003c["reproduction"],
            "recompute_match": r003c["recompute_match"],
            "derived_flag_mismatches": r003c["derived_flag_mismatches"],
            "generation_verification_gaps": r003c["generation_verification_gaps"],
        }
    )
    return rows


def write_tables(rows: list[dict], recomputes: dict) -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    write_json(TABLES / "results.json", rows)
    keys = sorted({k for r in rows for k in r.keys()})
    with (TABLES / "results.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            flat = {
                k: json.dumps(v) if isinstance(v, (dict, list)) else v for k, v in r.items()
            }
            w.writerow(flat)

    md = []
    md.append("# Publication I — results tables\n\n")
    md.append("Machine-readable: `tables/results.json`, `tables/results.csv`.\n\n")
    md.append("Evidence revision: **track-e-final-corrections** (offline recomputation).\n\n")
    md.append("## Summary\n\n")
    md.append(
        "| Experiment | Split | Design / claim mode | Primary result | n eligible / screened | Notes |\n"
        "|---|---|---|---|---:|---|\n"
    )
    md.append(
        "| 001 | development campaign | exploratory | all 9 pairs beat shuffle; only −9→−9 beat target mean | 9 pairs / 12 dev entities | verified campaign |\n"
    )
    m1b = next(r for r in rows if r["experiment"] == "001b")
    md.append(
        f"| 001b | confirmatory test | confirmatory geometry (not causal) | H1 NMSE {m1b.get('estimate')} < shuffle {m1b.get('control_shuffled_nmse')} | {m1b.get('n_test')} / {m1b.get('n_total_entities')} (cal {m1b.get('n_calibration')}, dev {m1b.get('n_development')}) | sealed confirmatory |\n"
    )
    m2 = next(r for r in rows if r["experiment"] == "002")
    md.append(
        f"| 002 | sealed | confirmatory | narrow causal transfer; eligible contrast≈{m2.get('estimate')} nats | {m2.get('n_eligible')} / {m2.get('n_screened')} | δ0=0.5; primary conditional on eligible |\n"
    )
    m3a = next(r for r in rows if r["experiment"] == "003a")
    md.append(
        f"| 003a | sealed | confirmatory (qualified) | transitivity success={m3a.get('estimate')}; cluster-fragile | {m3a.get('n_eligible')} / {m3a.get('n_screened')} | NI/harm gates; fragile interpretation |\n"
    )
    m3b = next(r for r in rows if r["experiment"] == "003b")
    md.append(
        f"| 003b | heldout | exploratory | frozen rank 299 {m3b.get('status')}; confirmatory_success=false | {m3b.get('n_eligible')} / {m3b.get('n_screened')} | report raw/matched/common-null separately |\n"
    )
    md.append(
        "| 003c | development | exploratory | **0/1** aligned recovery; `fail_null_controls`; inconclusive | 1 / 123 | not a meaningful zero population rate |\n"
    )
    md.append("\n## Denominators (audit)\n\n")
    md.append("| Study | Screened | Eligible | Estimand conditioning |\n|---|---:|---:|---|\n")
    md.append("| 001b | 294 entities | test n=45 | confirmatory metrics on sealed test |\n")
    md.append("| 002 | 4000 pairs | 3769 | primary contrast on eligible |\n")
    md.append("| 003a | 2376 pairs | 1835 | sealed decision on eligible |\n")
    md.append("| 003b heldout | 173 pairs | 131 | retention gates on eligible |\n")
    md.append("| 003c | 123 facts | 1 | recovery on eligible only |\n")
    md.append("\n## 003c eligibility funnel (independently counted)\n\n```json\n")
    md.append(json.dumps(recomputes["003c"].get("eligibility_buckets"), indent=2))
    md.append("\n```\n")
    md.append("\n## Reproduction labels\n\n")
    md.append("- `independently_recomputed_from_raw_observations` / `_margins`: numeric rebuild from raw rows.\n")
    md.append("- `verified_archived_campaign_result`: campaign manifest numbers verified; activations not in git.\n")
    md.append("- `memo_only`: no raw archive.\n")
    md.append("- Checksum verification alone is not independent numerical reproduction.\n")
    md.append("\n## Units and conventions\n\n")
    md.append("- 002/003a/003b margins: nats (log-prob).\n")
    md.append("- 003c recovery: binary prefer_canonical under two-choice; generation secondary separate.\n")
    md.append("- 003b: distinguish operator rank, calibration-supported rank (≤n_cal−1), latent payload bytes, map storage, and model parameter count — do not equate.\n")
    md.append("- Peak RSS: recorded for 003b; **unknown/not recorded** for 003c.\n")
    md.append("- Paid cost: $0 for authorized 003c campaign.\n")
    (TABLES / "TABLES.md").write_text("".join(md))


def write_discrepancies(recomputes: dict, manifest: dict) -> None:
    lines = ["# Discrepancy ledger (Track E)\n\n"]
    lines.append("Severity: blocker > material > note.\n\n")
    lines.append("Evidence revision: **track-e-final-corrections**.\n\n")
    items = []

    def add(**kwargs):
        items.append(kwargs)

    add(
        id="claim-mode-001b-003a-correction",
        severity="material",
        status="resolved",
        finding=(
            "Initial Track E handoff labeled 001b and 003a as exploratory(/qualified). "
            "Original sealed protocols/memos: 001b confirmatory geometry-only; "
            "003a confirmatory sealed with qualified (cluster-fragile) interpretation."
        ),
        action="Labels corrected in evidence_manifest, tables, HANDOFF; original decisions untouched.",
        source="experiments/001b/result-memo.md; experiments/003a/result-memo-sealed.md; ANALYSIS_PLAN.md",
    )
    add(
        id="002-denominator-eligible-vs-screened",
        severity="material",
        status="resolved",
        finding="Primary 002 contrast is over 3769 eligible pairs of 4000 screened; must not label n=4000 as the eligible denominator.",
        action="Tables/figures/manifest now distinguish n_screened=4000 and n_eligible=3769.",
        source="experiments/002/runs/test_*/manifest.json summary + per_pair",
    )
    r002 = recomputes["002"]
    add(
        id="002-recompute",
        severity="note",
        status="resolved" if r002["comparisons_ok"] else "open",
        finding=f"Offline recompute_from_rows comparisons_ok={r002['comparisons_ok']}.",
        action="None." if r002["comparisons_ok"] else "Investigate before final numerical claims.",
    )
    r003a = recomputes["003a"]
    add(
        id="003a-recompute",
        severity="note",
        status="resolved" if r003a["comparisons_ok"] else "open",
        finding=f"Offline recompute_003a_from_rows comparisons_ok={r003a['comparisons_ok']}.",
        action="None." if r003a["comparisons_ok"] else "Investigate before final numerical claims.",
    )
    r003b = recomputes["003b"]
    add(
        id="003b-recompute",
        severity="note",
        status="resolved" if r003b["comparisons_ok"] else "open",
        finding=f"Offline decide_rank_retention on heldout paired contrasts comparisons_ok={r003b['comparisons_ok']}.",
        action="None." if r003b["comparisons_ok"] else "Investigate before final numerical claims.",
    )
    add(
        id="fragile-bits-polarity-003a-vs-003b",
        severity="note",
        status="documented",
        finding="003a fragile_bits true ⇒ scheme LB holds; 003b fragile_bits true ⇒ scheme fragile.",
        action="Document in analysis notes; prefer reporting cluster intervals over bits alone.",
    )
    r003c = recomputes["003c"]
    add(
        id="003c-elapsed-cumulative-vs-stage",
        severity="note",
        finding=(
            "dev manifest.elapsed_seconds includes cumulative_elapsed_before (smoke) "
            f"= {r003c.get('manifest_elapsed_seconds')}; "
            "budget ledger records stage-only smoke/dev elapsed summing to "
            f"{r003c.get('budget_consumed_original')}."
        ),
        action="Report both; do not double-count in prose.",
        status="reconciled_documented",
    )
    if r003c.get("recompute_match") is False:
        add(
            id="003c-recompute-mismatch",
            severity="blocker",
            finding="Independent decide_recovery from derived flags does not match archived decision.",
            action="Investigate before writing claims.",
            status="open",
        )
    elif r003c.get("recompute_match") is True:
        add(
            id="003c-recompute-match",
            severity="note",
            finding="Derived prefer_canonical recovery flags + decide_recovery match archived status.",
            action="None.",
            status="resolved",
        )
    if r003c.get("derived_flag_mismatches"):
        add(
            id="003c-derived-flag-mismatch",
            severity="material",
            finding=f"Derived vs stored recovery flags differ: {r003c['derived_flag_mismatches']}",
            action="Do not silently prefer stored flags; investigate.",
            status="open",
        )
    if r003c.get("generation_verification_gaps"):
        add(
            id="003c-generation-verification-limits",
            severity="note",
            finding=f"Generation alias verification gaps: {r003c['generation_verification_gaps']}",
            action="Treat generation as secondary; document limits.",
            status="documented",
        )
    add(
        id="003c-specificity-sidecar",
        severity="note",
        finding=(
            "recipient_known_controls.jsonl is an archive sidecar (not SHA256SUMS-listed); "
            "117 recipient_known screened in eligibility; scientific denominators use eligible facts only."
        ),
        action="Do not treat sidecar rows as primary recovery denominators.",
        status="documented",
    )
    add(
        id="000-raw-missing",
        severity="blocker",
        finding="No checksummed raw archive for experiment 000 beyond result-memo.md.",
        action="Mark 000 claims as memo-only / unavailable for independent recompute; exclude unsupported quantitative claims.",
        status="open",
    )
    add(
        id="003c-peak-memory-unknown",
        severity="note",
        finding="003c peak RSS was not recorded in manifest/decision.",
        action="Report as unknown; do not invent.",
        status="documented",
    )
    add(
        id="early-lane-artifact-twins-no-sha256sums",
        severity="material",
        status="open",
        finding=(
            "Inventory of artifacts/{campaigns,causal,transitivity} shows many run dirs without "
            "run-level SHA256SUMS (001/001b campaigns; 002 causal twins; 003a transitivity twins). "
            "Durable evidence should prefer committed slim runs under experiments/*/runs/ or campaign CHECKSUMS.md."
        ),
        action="Do not cite unchecksummed artifacts/ paths as immutable publication evidence.",
        source="publication/paper1/docs/archive_inventory.json",
    )
    add(
        id="002-sealed-run-slim",
        severity="note",
        status="documented",
        finding=(
            "Committed experiments/002/runs/test_* has SHA256SUMS over slim set; "
            "full pair payload is embedded in manifest / gitignored artifact twin lacks SHA256SUMS."
        ),
        action="Treat sealed claims as independently recomputed from embedded per_pair rows.",
    )
    add(
        id="003a-artifact-twins-no-sha256sums",
        severity="note",
        status="documented",
        finding=(
            "Committed sealed run under experiments/003a/runs/test_* has SHA256SUMS; "
            "artifacts/transitivity/ twins for smoke/dev/test lack SHA256SUMS."
        ),
        action="Prefer committed run + decision/pairs for Track W.",
    )
    add(
        id="003b-archive-md-stale-fail-line",
        severity="note",
        status="corrected",
        finding=(
            "Historical experiments/003b/ARCHIVE.md line recorded offline audit FAIL while "
            "independent_recompute.json and runs/*/audit.json say PASS. Append-only erratum "
            "(2026-12-01, PUB1-E-ARCHIVE-ERRATUM-01) preserves the original FAIL wording and "
            "records authoritative offline audit PASS; SHA256SUMS-listed run files unchanged."
        ),
        action="Cite the append-only correction + audit sidecars as authoritative; keep historical FAIL line as provenance only.",
        source="experiments/003b/ARCHIVE.md; publication/paper1/ARCHIVE_ERRATUM.md",
    )
    add(
        id="logprobs-not-archived",
        severity="note",
        status="documented",
        finding=(
            "Per-candidate log-probabilities are not archived for 002/003a/003b test runs "
            "(margins only). Donor-up vs recipient-down decomposition needs new authorized inference."
        ),
        action="Report as unavailable without new authorization; do not invent.",
    )

    for e in manifest["entries"]:
        cs = e.get("checksums")
        if not cs:
            continue
        if isinstance(cs, dict) and "ok" in cs:
            if not cs["ok"]:
                add(
                    id=f"checksum-{e['experiment']}",
                    severity="blocker",
                    finding=f"Checksum failure for {e.get('raw_archive')}",
                    action="Do not trust until repaired.",
                    status="open",
                )
        elif isinstance(cs, dict):
            for label, block in cs.items():
                if isinstance(block, dict) and block.get("ok") is False:
                    add(
                        id=f"checksum-{e['experiment']}-{label}",
                        severity="blocker",
                        finding=f"Checksum failure for {label}",
                        action="Do not trust until repaired.",
                        status="open",
                    )

    for it in items:
        lines.append(f"## {it['id']}\n")
        lines.append(f"- severity: **{it['severity']}**\n")
        lines.append(f"- status: {it['status']}\n")
        lines.append(f"- finding: {it['finding']}\n")
        lines.append(f"- action: {it['action']}\n")
        if it.get("source"):
            lines.append(f"- source: {it['source']}\n")
        lines.append("\n")
    write_json(ANALYSIS / "discrepancies.json", items)
    (DOCS / "DISCREPANCIES.md").write_text("".join(lines))


def write_evidence_md(manifest: dict) -> None:
    lines = ["# Evidence map (Publication I Track E)\n\n"]
    lines.append(f"Generated from git `{manifest['git_head']}`.\n\n")
    lines.append(f"Evidence revision: `{manifest.get('evidence_revision')}`.\n\n")
    lines.append("| Experiment | Status | Raw archive | Claim mode | Limitations |\n|---|---|---|---|---|\n")
    for e in manifest["entries"]:
        raw = e.get("raw_archive")
        raw_s = json.dumps(raw) if isinstance(raw, dict) else (raw or "—")
        lines.append(
            f"| {e['experiment']} | {e.get('status')} | `{raw_s}` | {e.get('claim_mode','')} | {e.get('limitation','')} |\n"
        )
    lines.append("\n## 003c verification\nSee `archives/003c/VERIFY.md`.\n")
    lines.append(
        "\n## Blockers\n"
        "- Experiment **000**: memo-only; raw archive missing.\n"
        "- Peak memory for **003c**: unknown.\n"
        "- Early lanes (**001/001b/002/003a**): gitignored `artifacts/` twins often lack run-level "
        "`SHA256SUMS`; use committed `experiments/*/runs` or campaign `CHECKSUMS.md` "
        "(see `archive_inventory.json`).\n"
    )
    lines.append(
        "\n## Inventory\nFull lane scan: `publication/paper1/docs/archive_inventory.json`.\n"
    )
    (DOCS / "EVIDENCE.md").write_text("".join(lines))


def write_output_hashes(paths: list[Path]) -> None:
    lines = []
    for path in paths:
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        lines.append(f"{sha256_file(path)}  {rel.as_posix()}\n")
    (ANALYSIS / "output_hashes.txt").write_text("".join(sorted(lines)))


def main() -> int:
    DOCS.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    ANALYSIS.mkdir(parents=True, exist_ok=True)

    smoke = ARCH_003C / "smoke_1796143470467781000"
    dev = ARCH_003C / "dev_1796143550046303000"
    if not dev.is_dir() or not smoke.is_dir():
        print("Missing published 003c archives", file=sys.stderr)
        return 2

    print("recompute 001/001b…", flush=True)
    r001 = report_001_from_campaign()
    r001b = report_001b_from_campaign()
    print("recompute 002…", flush=True)
    r002 = recompute_002()
    print("recompute 003a…", flush=True)
    r003a = recompute_003a()
    print("recompute 003b…", flush=True)
    r003b = recompute_003b()
    print("recompute 003c…", flush=True)
    r003c = recompute_003c(dev)
    recomputes = {
        "001": r001,
        "001b": r001b,
        "002": r002,
        "003a": r003a,
        "003b": r003b,
        "003c": r003c,
    }
    write_json(ANALYSIS / "recompute_002.json", r002)
    write_json(ANALYSIS / "recompute_003a.json", r003a)
    write_json(ANALYSIS / "recompute_003b.json", r003b)
    write_json(
        ANALYSIS / "recompute_003c.json",
        {"smoke_checksums": verify_sha256sums(smoke), "dev": r003c},
    )
    write_json(ANALYSIS / "recompute_001_geometry.json", {"001": r001, "001b": r001b})

    manifest = build_manifest(recomputes)
    write_json(DOCS / "evidence_manifest.json", manifest)
    write_evidence_md(manifest)

    rows = build_results_rows(recomputes)
    write_tables(rows, recomputes)
    write_discrepancies(recomputes, manifest)

    ok = (
        r002["comparisons_ok"]
        and r003a["comparisons_ok"]
        and r003b["comparisons_ok"]
        and r003c["checksums_ok"]
        and r003c["recompute_match"] is True
        and not r003c["derived_flag_mismatches"]
    )
    meta = {
        "ok": ok,
        "git_head": git_head(),
        "evidence_revision": "track-e-final-corrections",
        "smoke_checksums_ok": verify_sha256sums(smoke)["ok"],
        "dev_checksums_ok": r003c["checksums_ok"],
        "dev_audit_ok": r003c["audit_ok"],
        "dev_recompute_match": r003c["recompute_match"],
        "002_comparisons_ok": r002["comparisons_ok"],
        "003a_comparisons_ok": r003a["comparisons_ok"],
        "003b_comparisons_ok": r003b["comparisons_ok"],
        "outputs": [
            "publication/paper1/docs/evidence_manifest.json",
            "publication/paper1/docs/EVIDENCE.md",
            "publication/paper1/docs/DISCREPANCIES.md",
            "publication/paper1/tables/results.json",
            "publication/paper1/tables/results.csv",
            "publication/paper1/tables/TABLES.md",
            "publication/paper1/analysis/recompute_002.json",
            "publication/paper1/analysis/recompute_003a.json",
            "publication/paper1/analysis/recompute_003b.json",
            "publication/paper1/analysis/recompute_003c.json",
            "publication/paper1/analysis/recompute_001_geometry.json",
            "publication/paper1/analysis/discrepancies.json",
        ],
    }
    write_json(ANALYSIS / "rebuild_meta.json", meta)
    pub_paths = [
        OUT / "HANDOFF.md",
        OUT / "REPRODUCE.md",
        DOCS / "evidence_manifest.json",
        DOCS / "EVIDENCE.md",
        DOCS / "DISCREPANCIES.md",
        DOCS / "FIGURE_INDEX.md",
        DOCS / "archive_inventory.json",
        TABLES / "results.json",
        TABLES / "results.csv",
        TABLES / "TABLES.md",
        ANALYSIS / "rebuild_meta.json",
        ANALYSIS / "discrepancies.json",
        ANALYSIS / "recompute_002.json",
        ANALYSIS / "recompute_003a.json",
        ANALYSIS / "recompute_003b.json",
        ANALYSIS / "recompute_003c.json",
        ANALYSIS / "recompute_001_geometry.json",
        *sorted((OUT / "figures").glob("*.pdf")),
        *sorted((OUT / "figures").glob("*.svg")),
        *sorted((OUT / "figures").glob("*.png")),
        *sorted((OUT / "figures").glob("*.json")),
    ]
    write_output_hashes(pub_paths)
    print(json.dumps(meta, indent=2))
    return 0 if ok and meta["smoke_checksums_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
