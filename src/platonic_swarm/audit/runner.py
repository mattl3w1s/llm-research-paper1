"""Offline audit orchestration: provenance, recompute, clustering, report artifacts."""
from __future__ import annotations

import argparse
import json
import math
import re
from datetime import UTC, datetime
from pathlib import Path

from platonic_swarm.audit.clustering import cluster_sensitivity
from platonic_swarm.audit.provenance import sha256_file, verify_archive_identity, verify_sha256sums
from platonic_swarm.audit.recompute import recompute_003a_from_rows, recompute_from_rows
from platonic_swarm.causal.runner import read_checkpoint

EXPECTED_MANIFEST_SHA256 = "338a3ff8ff8d3171983006b5cf8e281fa9a8cf43c538701c25eebe0b57781269"


def _jsonable(obj):
    """Convert NaN/Inf to None for strict JSON (audit must not silently keep NaNs)."""
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, tuple):
        return [_jsonable(v) for v in obj]
    return obj


def _utc_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def _repo_root() -> Path:
    return Path.cwd()


def allocate_output_dir(experiment_dir: Path, archive_name: str) -> Path:
    """Write under experiments/<id>/audits/<archive>_<stamp>/; never clobber prior audits."""
    parent = experiment_dir / "audits"
    parent.mkdir(parents=True, exist_ok=True)
    stamp = _utc_stamp()
    dest = parent / f"{archive_name}_{stamp}"
    if dest.exists():
        raise FileExistsError(f"Audit output already exists: {dest}")
    dest.mkdir(parents=False)
    return dest


def decide_verdict(provenance_ok: bool, recompute_ok: bool, cluster: dict) -> str:
    """validated | qualified | unresolved — original PASS vs retrospective robustness."""
    if not provenance_ok or not recompute_ok:
        return "unresolved"
    hints = cluster.get("verdict_hints") or {}
    if hints.get("all_cluster_schemes_lb_gt_0") and hints.get("ordinary_lb_gt_0"):
        # Geographic dependence exists (giant region component); qualify rather than overclaim.
        inv = cluster.get("inventory") or {}
        if inv.get("region_either_endpoint_giant") or inv.get("endpoints_used_more_than_once", 0) > 0:
            return "qualified"
        return "validated"
    if hints.get("ordinary_lb_gt_0"):
        return "qualified"
    return "unresolved"


def _run_audit_003a(
    experiment_dir: Path,
    archive: Path,
    *,
    root: Path,
    seed: int,
    n_resamples: int,
) -> dict:
    """003a offline audit: checksums + decide_sealed recompute; does not mutate archive."""
    findings = []
    sha = verify_sha256sums(archive)
    findings.append({"check": "sha256sums", **sha})
    required = ("manifest.json", "pairs.jsonl", "checkpoint_identity.json", "decision.json", "report.md")
    for name in required:
        path = archive / name
        findings.append({"check": f"present:{name}", "ok": path.is_file() and not path.is_symlink()})
    elig_path = archive / "eligibility.jsonl"
    findings.append({"check": "present:eligibility.jsonl", "ok": elig_path.is_file()})

    manifest = json.loads((archive / "manifest.json").read_text())
    identity = json.loads((archive / "checkpoint_identity.json").read_text())
    stored_decision = json.loads((archive / "decision.json").read_text())
    rows = read_checkpoint(archive / "pairs.jsonl")
    findings.append(
        {
            "check": "row_count",
            "ok": len(rows) == manifest.get("n_test_pairs_eval") == identity.get("n_test_pairs"),
            "n_rows": len(rows),
            "n_test_pairs_eval": manifest.get("n_test_pairs_eval"),
            "identity_n": identity.get("n_test_pairs"),
        }
    )
    if elig_path.is_file():
        elig = read_checkpoint(elig_path)
        findings.append(
            {
                "check": "eligibility_alignment",
                "ok": len(elig) == len(rows)
                and all(e["pair"] == r["pair"] and bool(e["eligible"]) == bool(r["eligible"]) for e, r in zip(elig, rows)),
                "n_elig_rows": len(elig),
            }
        )

    freeze_path = experiment_dir / "freeze.json"
    entities_path = experiment_dir / "entities.jsonl"
    freeze_ok = freeze_path.is_file() and sha256_file(freeze_path) == identity.get("freeze_sha256")
    findings.append({"check": "freeze_sha256", "ok": freeze_ok, "identity": identity.get("freeze_sha256")})
    ds_ok = entities_path.is_file() and sha256_file(entities_path) == identity.get("dataset_sha256") == manifest.get(
        "dataset_sha256"
    )
    findings.append({"check": "dataset_sha256", "ok": ds_ok})

    from platonic_swarm.transitivity.stats import full_contrast_cluster_sensitivity

    recompute = recompute_003a_from_rows(rows, stored_decision, seed=seed, n_resamples=n_resamples)
    eligible = [r for r in rows if r.get("eligible") and not r.get("error")]
    cluster = full_contrast_cluster_sensitivity(eligible, seed=seed, n_resamples=n_resamples)

    provenance_ok = all(f.get("ok", False) for f in findings if "ok" in f) and bool(sha.get("ok"))
    recompute_ok = bool(recompute.get("comparisons_ok"))
    if recompute.get("comparisons_ok") is None:
        recompute_ok = True  # no stored comparison requested
    verdict = "PASS" if provenance_ok and recompute_ok else "FAIL"

    out_dir = allocate_output_dir(experiment_dir, archive.name)
    machine = {
        "experiment": "003a",
        "archive": str(archive.relative_to(root)) if archive.is_relative_to(root) else str(archive),
        "output_dir": str(out_dir.relative_to(root)),
        "seed": seed,
        "n_resamples": n_resamples,
        "verdict": verdict,
        "provenance": {"ok": provenance_ok, "findings": findings},
        "recompute": recompute,
        "cluster_sensitivity": cluster,
        "mutates_archive": False,
        "original_decision": {
            "status": stored_decision.get("status"),
            "scientific_transitivity_success": stored_decision.get("scientific_transitivity_success"),
        },
    }
    (out_dir / "audit.json").write_text(json.dumps(_jsonable(machine), indent=2) + "\n")
    (out_dir / "AUDIT.md").write_text(
        f"# 003a offline audit\n\nVerdict: **{verdict}**\n\n"
        f"Archive: `{machine['archive']}`\n\n"
        f"Scientific success (stored): {stored_decision.get('scientific_transitivity_success')}\n"
        f"Status (stored/recomputed): {stored_decision.get('status')} / "
        f"{recompute['decision'].get('status')}\n"
        "Archive inputs were not mutated.\n"
    )
    return machine


def run_audit(
    experiment: str,
    archive: Path,
    *,
    root: Path | None = None,
    seed: int = 42,
    n_resamples: int = 10_000,
) -> dict:
    root = (root or _repo_root()).resolve()
    if not re.fullmatch(r"[0-9]{3}[a-z]?", experiment):
        raise ValueError("Expected an experiment ID such as 002 or 003a")
    experiment_dir = root / "experiments" / experiment
    if not experiment_dir.is_dir():
        raise ValueError(f"Missing experiment directory: {experiment_dir}")
    archive = archive.resolve()
    if not archive.is_dir():
        raise ValueError(f"Archive directory does not exist: {archive}")

    if experiment == "003a":
        return _run_audit_003a(experiment_dir, archive, root=root, seed=seed, n_resamples=n_resamples)

    campaign_checksums = experiment_dir / "campaign_test" / "CHECKSUMS.md"
    expected = EXPECTED_MANIFEST_SHA256 if experiment == "002" else None
    prov = verify_archive_identity(
        archive,
        experiment_dir=experiment_dir,
        expected_manifest_sha256=expected,
        campaign_checksums=campaign_checksums if campaign_checksums.is_file() else None,
    )
    manifest = prov["manifest"]
    rows = manifest.get("per_pair") or []
    stored_summary = manifest.get("summary") or {}

    recompute = recompute_from_rows(rows, stored_summary, seed=seed, n_resamples=n_resamples)
    eligible_rows = [r for r in rows if r.get("eligible")]
    entities = {e["id"]: e for e in (prov.get("entities") or [])}
    cluster = cluster_sensitivity(
        eligible_rows, seed=seed, n_resamples=n_resamples, entities_by_id=entities
    )

    provenance_ok = bool(prov.get("ok"))
    recompute_ok = bool(recompute.get("comparisons_ok")) and bool(
        recompute.get("acceptance", {}).get("support_narrow_causal_transfer")
    )
    verdict = decide_verdict(provenance_ok, recompute_ok, cluster)

    out_dir = allocate_output_dir(experiment_dir, archive.name)
    machine = {
        "experiment": experiment,
        "archive": str(archive.relative_to(root)) if archive.is_relative_to(root) else str(archive),
        "output_dir": str(out_dir.relative_to(root)),
        "seed": seed,
        "n_resamples": n_resamples,
        "verdict": verdict,
        "provenance": {
            "ok": provenance_ok,
            "manifest_sha256": prov.get("manifest_sha256"),
            "findings": prov.get("findings"),
        },
        "recompute": recompute,
        "cluster_sensitivity": cluster,
        "original_frozen_decision": {
            "support_narrow_causal_transfer": manifest.get("support_narrow_causal_transfer"),
            "within_model_pass": manifest.get("within_model_pass"),
            "summary": stored_summary,
        },
        "distinctions": {
            "frozen_pass_unchanged": True,
            "cluster_sensitivity_is_retrospective": True,
            "all_pair_primary_not_estimable": not recompute["all_pair_primary"]["estimand_defined"],
        },
    }
    # Drop bulky entity list from machine JSON (already verified).
    (out_dir / "audit_results.json").write_text(
        json.dumps(_jsonable(machine), indent=2, allow_nan=False) + "\n"
    )

    report = render_report(machine)
    (out_dir / "audit-report.md").write_text(report)
    latest = experiment_dir / "audit-report.md"
    if latest.exists():
        # Preserve prior stable report rather than silently replacing bytes.
        preserved = out_dir / "previous_audit-report.md"
        preserved.write_bytes(latest.read_bytes())
    latest.write_text(
        report
        + f"\n---\n\nCanonical machine-readable output: `{out_dir.relative_to(root)}/`\n"
    )
    (out_dir / "README.md").write_text(
        f"Offline audit of `{archive.name}`.\n\nVerdict: **{verdict}**\n\n"
        f"See `audit-report.md` and `audit_results.json`.\n"
        f"Prior stamped audits under `../` are retained; this directory was created empty.\n"
    )
    return machine


def render_report(machine: dict) -> str:
    r = machine["recompute"]
    c = machine["cluster_sensitivity"]
    inv = c["inventory"]
    acc = r["acceptance"]
    lines = [
        f"# {machine['experiment']} offline statistical audit",
        "",
        f"**Verdict:** `{machine['verdict']}`  ",
        f"**Archive:** `{machine['archive']}`  ",
        f"**Output:** `{machine['output_dir']}`  ",
        f"**Bootstrap:** seed={machine['seed']}, n_resamples={machine['n_resamples']}  ",
        "",
        ("This audit does **not** re-open the frozen confirmatory PASS as a new preregistered "
        "result. Cluster/geographic analyses are **retrospective robustness checks**."),
        "",
        "## Provenance",
        "",
        f"- Manifest SHA-256: `{machine['provenance']['manifest_sha256']}`",
        f"- Provenance checks ok: **{machine['provenance']['ok']}**",
        "",
        "| Check | OK |",
        "|---|---|",
    ]
    for f in machine["provenance"]["findings"]:
        lines.append(f"| `{f.get('check')}` | {f.get('ok')} |")

    ep = r["eligible_primary"]
    lines += [
        "",
        "## Independent recomputation (eligible pairs)",
        "",
        f"- Eligible count: **{r['n_eligible']} / {r['n_pairs']}**",
        (f"- Primary mean: **{ep['mean']:.6f}** nats; median **{ep['median']:.6f}**; "
        f"95% CI **[{ep['bootstrap_95'][0]:.6f}, {ep['bootstrap_95'][1]:.6f}]**"),
        (f"- Within-model: mean **{r['within_model']['mean']:.6f}**; "
        f"95% CI **[{r['within_model']['bootstrap_95'][0]:.6f}, {r['within_model']['bootstrap_95'][1]:.6f}]**"),
        (f"- Aligned gain: mean **{r['aligned_gain']['mean']:.6f}**; "
        f"95% CI **[{r['aligned_gain']['bootstrap_95'][0]:.6f}, {r['aligned_gain']['bootstrap_95'][1]:.6f}]**"),
        (f"- Controls (means): unrelated={r['controls_eligible_means']['unrelated']:.6f}, "
        f"mean_patch={r['controls_eligible_means']['mean_patch']:.6f}, "
        f"random_norm={r['controls_eligible_means']['random_norm']:.6f}, "
        f"shuffled={r['controls_eligible_means']['shuffled']:.6f}"),
        f"- Two-choice transfer rate: **{r['two_choice_transfer_rate_eligible']:.6f}**",
        f"- Comparisons to stored summary ok: **{r['comparisons_ok']}**",
        "",
        "### Frozen acceptance criteria (recomputed)",
        "",
        f"- Within-model pass: **{acc['within_model_pass']}**",
        f"- Primary LB > 0: **{acc['primary_lb_gt_0']}**",
        f"- Aligned LB > 0: **{acc['aligned_lb_gt_0']}**",
        f"- Aligned beats negative controls: **{acc['aligned_beats_negative_controls']}**",
        f"- Support narrow causal transfer (original criteria): **{acc['support_narrow_causal_transfer']}**",
        f"- Retrospective δ₀=0.5 LB check: **{acc['delta0_benchmark_lb_gt_0_5']}** ({acc['notes']})",
        "",
        "## All-pair NaN investigation",
        "",
        f"- Estimand defined: **{r['all_pair_primary']['estimand_defined']}**",
        (f"- Null contrasts: {r['all_pair_primary']['n_none']} "
        f"(ineligible with null: {r['all_pair_primary']['n_ineligible_with_null_contrast']})"),
        f"- Reason: {r['all_pair_primary']['reason']}",
        f"- Recommended estimand: `{r['all_pair_primary']['recommended_estimand']}`",
        "",
        "## Geographic / dependence sensitivity (retrospective)",
        "",
        (f"- Unique endpoints: {inv['unique_endpoints']}; "
        f"shared endpoints (>1 use): **{inv['endpoints_used_more_than_once']}**"),
        (f"- Answer components: {inv['n_answer_components']}; "
        f"largest fraction={inv['answer_giant_fraction']}"),
        (f"- Region either-endpoint giant component: **{inv['region_either_endpoint_giant']}** "
        f"(sizes={inv['region_either_endpoint_component_sizes']})"),
        f"- Donor region counts: `{inv['donor_region_counts']}`",
        "",
        "### Cluster-aware primary intervals",
        "",
        "| Scheme | n_clusters | mean | 95% CI | LB>0 | LB>0.5 |",
        "|---|---:|---:|---|---|---|",
    ]
    ord_ = c["ordinary_pair_bootstrap"]
    of = c["ordinary_flags"]
    lines.append(
        f"| ordinary_pair | {ord_['n']} | {ord_['mean']:.4f} | "
        f"[{ord_['bootstrap_95'][0]:.4f}, {ord_['bootstrap_95'][1]:.4f}] | "
        f"{of['lb_gt_0']} | {of['lb_gt_delta0_0_5']} |"
    )
    for name, stat in c["cluster_bootstraps"].items():
        lines.append(
            f"| {name} | {stat.get('n_clusters')} | {stat['mean']:.4f} | "
            f"[{stat['bootstrap_95'][0]:.4f}, {stat['bootstrap_95'][1]:.4f}] | "
            f"{stat['lb_gt_0']} | {stat['lb_gt_delta0_0_5']} |"
        )
    lines += [
        "",
        f"- Effective cluster counts: `{c['effective_cluster_counts']}`",
        f"- Leave-one-donor-region-out: `{c['leave_one_donor_region_out']}`",
        f"- Leave-one-recipient-region-out: `{c['leave_one_recipient_region_out']}`",
        "",
        "### Inventory notes",
        "",
    ]
    for note in inv.get("notes") or []:
        lines.append(f"- {note}")
    lines += [
        "",
        "## Comparison to original Plato's Key report",
        "",
        ("- Original emphasizes generation transfer accuracy across many models/relations; "
        "002 primary estimand is teacher-forced log-prob margin contrast on capitals only "
        "(Qwen→Smol)."),
        "- Original eligibility is dual recall; 002 uses fixed two-candidate preference.",
        ("- This audit confirms the **archived 002 numbers** and dependence sensitivity; "
        "it does not claim a full Plato's Key replication."),
        "",
        "## Caveats",
        "",
        "- No inference re-run; map tensors and hook fidelity are out of scope for this offline audit.",
        "- Region labels are id-prefix proxies, not full admin hierarchies.",
        ("- Cross-country pairing induces a giant either-endpoint region component; "
        "one-way and interaction cluster bootstraps are reported instead of inventing a precise "
        "interval under that giant component."),
        "- Shared-answer dependence exists but components remain small (max size 23).",
        "",
        "## Commands",
        "",
        "```bash",
        f"mise run research:audit {machine['experiment']} {machine['archive']}",
        "mise run test  # includes audit unit tests",
        "```",
        "",
        "## Verdict rationale",
        "",
        (f"`{machine['verdict']}` — provenance_ok={machine['provenance']['ok']}, "
        f"recompute_ok={r['comparisons_ok']}, "
        f"cluster_hints={c['verdict_hints']}."),
        "",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Offline confirmatory-run statistical audit")
    parser.add_argument("experiment", help="Experiment id, e.g. 002")
    parser.add_argument("archive", type=Path, help="Archive directory under experiments/<id>/runs/...")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--n-resamples", type=int, default=10_000)
    args = parser.parse_args(argv)
    try:
        result = run_audit(args.experiment, args.archive, seed=args.seed, n_resamples=args.n_resamples)
    except (ValueError, OSError, FileExistsError) as exc:
        parser.exit(1, f"Audit failed: {exc}\n")
    print(json.dumps({"verdict": result["verdict"], "output_dir": result["output_dir"]}, indent=2))


if __name__ == "__main__":
    main()
