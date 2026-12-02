"""Bounded 003b dimensionality-reduction CLI with resume and approval binding."""
from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np

from platonic_swarm.causal.dataset import verify_freeze
from platonic_swarm.dimreduce.archive import (
    audit_development_run,
    audit_run,
    finalize_and_checksum,
    verify_archive_checksums,
)
from platonic_swarm.dimreduce.dev import (
    common_null_surplus,
    run_real_development,
    run_synthetic_development,
    validate_approval_binding,
)
from platonic_swarm.dimreduce.rank_maps import (
    RANK_GRID,
    fit_full_and_truncate,
    interface_storage_report,
    matched_random_orthonormal_map,
    matched_random_projection_of_alignment,
    operator_rank,
    shuffled_full_maps,
    shuffled_rank_maps,
    verify_factorized_matches_dense,
)
from platonic_swarm.dimreduce.stats import decide_rank_retention, select_rank_on_development
from platonic_swarm.dimreduce.synthetic import (
    known_rank_calibration,
    synthetic_pair_gains,
    verify_known_rank_recovery,
)
from platonic_swarm.dimreduce.test import run_sealed_test, run_synthetic_sealed
from platonic_swarm.transitivity.rngutil import control_seed_u32

MAX_SECONDS = {"smoke": 120, "validate": 120, "dev": 7200, "test": 259200}
APPROVAL_MARKER = Path("experiments/003b/APPROVED_FREEZE.json")
DATASET_DEFAULT = Path("experiments/003b/entities.jsonl")
FREEZE_DEFAULT = Path("experiments/003b/freeze.json")


def load_approval() -> dict:
    if not APPROVAL_MARKER.is_file():
        raise SystemExit(f"Missing {APPROVAL_MARKER}")
    return json.loads(APPROVAL_MARKER.read_text())


def require_approved_freeze(stage: str) -> dict:
    data = load_approval()
    if stage == "dev" and not data.get("development_approved"):
        raise SystemExit(
            "003b development not approved "
            "(APPROVED_FREEZE.development_approved must be true)."
        )
    if stage == "test" and not data.get("sealed_test_approved"):
        raise SystemExit(
            "003b sealed test not approved "
            "(APPROVED_FREEZE.sealed_test_approved must be true)."
        )
    return data


def _deadline_factory(started: float, limit: float, cumulative_before: float = 0.0):
    def deadline():
        used = cumulative_before + (time.time() - started)
        if used > limit:
            raise TimeoutError(
                f"Exceeded cumulative time cap of {limit}s (used {used:.1f}s)"
            )

    return deadline


def _write_audit_sidecar(run: Path, audit: dict) -> None:
    """Write audit.json outside the checksummed archive; never rewrite inputs."""
    (run / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")


def _outer_audit_dev(run: Path, out: dict) -> dict:
    audit = audit_development_run(
        run,
        claim_mode="exploratory",
        freeze=out.get("freeze"),
        expected_ranks=out.get("expected_ranks"),
        baseline_operator_rank=out.get("baseline_operator_rank"),
    )
    _write_audit_sidecar(run, audit)
    verify = verify_archive_checksums(run)
    if not verify["ok"]:
        raise SystemExit(f"Post-exit checksum verification failed: {verify}")
    return audit


def run_smoke(run: Path, args, manifest: dict) -> dict:
    checks = []

    def record(name, ok, detail=None):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            raise AssertionError(f"Smoke failed: {name}: {detail}")

    recovery = verify_known_rank_recovery(true_rank=8, seed=1)
    record("known_rank_recovery", recovery["ok"], recovery)

    x, y, _ = known_rank_calibration(true_rank=16, seed=2, d_in=64, d_out=48, n=40)
    bundle = fit_full_and_truncate(x, y, ranks=RANK_GRID)
    from platonic_swarm.causal.maps import fit_frobenius_alignment

    full2, _ = fit_frobenius_alignment(x, y)
    record(
        "full_matches_002_baseline",
        np.allclose(bundle.full.rotation, full2.rotation, atol=1e-9),
    )
    for fac in bundle.factors_by_rank.values():
        record(f"factorized_{fac.rank}", verify_factorized_matches_dense(fac, x)["ok"])

    # Common-null hand calculation
    g_k = np.array([1.0, 1.2, 0.8])
    g_full = np.array([1.1, 1.3, 0.9])
    s_full = np.array([0.2, 0.2, 0.2])
    expected = (g_k - s_full) - 0.9 * (g_full - s_full)
    got = common_null_surplus(g_k, g_full, s_full, fraction=0.9)
    record("common_null_hand_calc", np.allclose(expected, got), got.tolist())

    rows, full_g, comp_g, within = synthetic_pair_gains(n_pairs=50, retention=0.97, seed=3)
    dec_pass = decide_rank_retention(
        full_primary=full_g,
        compressed_primary=comp_g,
        compressed_vs_shuffled=[r["compressed_vs_shuffled"] for r in rows],
        within_recipient_primary=within,
        rank=32,
        operator_rank=32,
        baseline_operator_rank=64,
        eligible_rows=rows,
        claim_mode="exploratory",
        raw_compressed_gain=[r["compressed_primary"] + r["common_null"] for r in rows],
        raw_full_gain=[r["full_primary"] + r["common_null"] for r in rows],
        full_shuffle_mean=[r["common_null"] for r in rows],
    )
    record("retention_pass", dec_pass["scientific_retention_success"])
    record("exploratory_not_confirmatory", not dec_pass["confirmatory_success"])

    dec_missing = decide_rank_retention(
        full_primary=full_g,
        compressed_primary=comp_g,
        within_recipient_primary=None,
        rank=8,
        claim_mode="exploratory",
    )
    record(
        "missing_within_inconclusive",
        dec_missing["status"] == "inconclusive",
        dec_missing["reasons"],
    )

    # Controls
    rnd = matched_random_orthonormal_map(bundle.full, rank=16, seed=99)
    record("random_orth_rank", operator_rank(rnd.rotation) <= 16)
    proj = matched_random_projection_of_alignment(
        bundle.full, bundle.factors_by_rank[16], rank=16, seed=100
    )
    record("random_proj_scale", abs(proj.scale - bundle.full.scale) < 1e-12)
    record("shuffle_full", len(shuffled_full_maps(x, y)) == 3)
    record("shuffle_rank", len(shuffled_rank_maps(x, y, 16)) == 3)
    stor = interface_storage_report(bundle.factors_by_rank[16])
    record(
        "payload_separated",
        stor["per_message_latent_payload_bytes"] < stor["static_factors_total_bytes"],
    )

    sel = select_rank_on_development(
        {32: dec_pass, 16: dec_pass}, baseline_operator_rank=64
    )
    record("min_rank_selection", sel["selected_rank"] == 16, sel)

    pair = rows[0]["pair"]
    record(
        "rng_stable",
        control_seed_u32(42, pair, "a") == control_seed_u32(42, pair, "a"),
    )

    syn_dir = run / "synthetic_dev"
    syn_dir.mkdir(exist_ok=True)
    syn = run_synthetic_development(syn_dir, claim_mode="exploratory")
    audit = audit_development_run(syn_dir, claim_mode="exploratory")
    _write_audit_sidecar(syn_dir, audit)
    verify = verify_archive_checksums(syn_dir)
    record("synthetic_dev_audit", audit["verdict"] == "PASS", audit)
    record("synthetic_checksums_stable", verify["ok"], verify)
    record("synthetic_status", syn["decision"]["status"] == "complete")

    if APPROVAL_MARKER.is_file():
        data = json.loads(APPROVAL_MARKER.read_text())
        # Pre-authorization synthetic smoke expects flags false; after human approval
        # for real campaigns this check is skipped when development_approved is true.
        if not data.get("development_approved"):
            record(
                "approval_not_self_granted",
                not data.get("sealed_test_approved"),
            )

    # Degenerate
    deg_ok = False
    try:
        fit_full_and_truncate(np.zeros((5, 8)), np.zeros((5, 6)))
    except ValueError:
        deg_ok = True
    record("degenerate_raises", deg_ok)

    manifest["checks"] = checks
    manifest["status"] = "pass"
    # Smoke does not finalize the outer run dir as an immutable archive.
    return manifest


def run_validate(run: Path, args, manifest: dict) -> dict:
    checks = []

    def record(name, ok, detail=None):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    if DATASET_DEFAULT.is_file() and FREEZE_DEFAULT.is_file():
        try:
            entities, freeze, _ds_sha = verify_freeze(DATASET_DEFAULT, FREEZE_DEFAULT)
            record("verify_freeze", True, {"n": len(entities)})
            record("rank_grid_exact", freeze.get("rank_grid") == list(RANK_GRID))
            record(
                "frozen_direction_002",
                freeze.get("source_offset") == -5 and freeze.get("target_offset") == -13,
            )
            # Unrelated availability on development
            missing_u = sum(
                1
                for p in freeze["pairs"]["development"]
                if p.get("unrelated_index") is None
            )
            record("dev_unrelated_complete", missing_u == 0, missing_u)
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            record("verify_freeze", False, repr(exc))
    else:
        record("dataset_or_freeze_missing", False)

    if APPROVAL_MARKER.is_file():
        data = json.loads(APPROVAL_MARKER.read_text())
        # Fail-closed expectation only while still unauthorized.
        if not data.get("development_approved"):
            record(
                "approval_flags_false",
                not data.get("sealed_test_approved"),
            )
        else:
            record(
                "sealed_still_false",
                not data.get("sealed_test_approved"),
            )
            record("development_authorized", True)
    else:
        record("approval_marker_missing", False)

    if not load_approval().get("development_approved"):
        blocked_dev = False
        try:
            require_approved_freeze("dev")
        except SystemExit:
            blocked_dev = True
        record("fail_closed_dev", blocked_dev)
    else:
        record("fail_closed_dev_skipped_authorized", True)

    blocked_test = False
    try:
        require_approved_freeze("test")
    except SystemExit:
        blocked_test = True
    record("fail_closed_test", blocked_test)

    record("protocol_exists", Path("experiments/003b/protocol.md").is_file())
    record("analysis_plan_exists", Path("experiments/003b/ANALYSIS_PLAN.md").is_file())

    bad = run / "bad_archive"
    bad.mkdir()
    (bad / "manifest.json").write_text("{}")
    adv = audit_run(bad, recompute=False)
    record("incomplete_archive_fails", adv["verdict"] == "FAIL")

    manifest["checks"] = checks
    manifest["status"] = "pass" if all(c["ok"] for c in checks) else "fail"
    if manifest["status"] != "pass":
        (run / "validate_failures.json").write_text(json.dumps(checks, indent=2) + "\n")
        raise SystemExit("validate-only failed")
    (run / "eligibility.jsonl").write_text("{}\n")
    (run / "pairs.jsonl").write_text("{}\n")
    (run / "decision.json").write_text(json.dumps({"status": "validate"}) + "\n")
    (run / "report.md").write_text("# validate\n")
    (run / "checkpoint_identity.json").write_text("{}\n")
    (run / "manifest.json").write_text(
        json.dumps({**manifest, "status": manifest["status"]}, indent=2) + "\n"
    )
    finalize_and_checksum(run)
    return manifest


def run_dev(run: Path, args, manifest: dict, deadline, *, cumulative_before: float) -> dict:
    approval = require_approved_freeze("dev")
    if getattr(args, "synthetic_dev", False):
        out = run_synthetic_development(run, claim_mode="exploratory")
        audit = _outer_audit_dev(run, out)
        out["audit"] = audit
    else:
        # Bind approval to live config
        _entities, freeze, ds_sha = verify_freeze(
            Path(args.dataset), Path(args.freeze), args.dataset_sha256
        )
        validate_approval_binding(approval, freeze, ds_sha)
        out = run_real_development(
            run,
            dataset=Path(args.dataset),
            freeze_path=Path(args.freeze),
            dataset_sha256=args.dataset_sha256,
            device=args.device,
            deadline=deadline,
            approval=approval,
            started_unix=manifest.get("started_unix"),
            cumulative_elapsed=cumulative_before,
            limit_seconds=manifest.get("limit_seconds"),
            max_dev_pairs=getattr(args, "max_dev_pairs", None),
        )
        audit = _outer_audit_dev(run, out)
        out["audit"] = audit
    # Do not rewrite checksummed manifest — report via return/stdout only.
    return {
        "decision_status": out["decision"].get("status"),
        "audit_verdict": out["audit"]["verdict"],
        "selection": out["selection"],
        "status": "complete" if out["audit"]["verdict"] == "PASS" else "audit_failed",
        "manifest": out.get("manifest"),
        "audit": out["audit"],
    }


def run_test(run: Path, args, manifest: dict, deadline, *, cumulative_before: float) -> dict:
    approval = require_approved_freeze("test")
    if getattr(args, "synthetic_dev", False):
        out = run_synthetic_sealed(run, claim_mode=approval.get("claim_mode") or "exploratory")
        audit = _outer_audit_dev(run, out)
        out["audit"] = audit
    else:
        _entities, freeze, ds_sha = verify_freeze(
            Path(args.dataset), Path(args.freeze), args.dataset_sha256
        )
        # Full sealed binding (rank/hashes/claim mode)
        from platonic_swarm.dimreduce.dev import validate_sealed_approval_binding

        validate_sealed_approval_binding(approval, freeze, ds_sha, frozen_rank=299)
        out = run_sealed_test(
            run,
            dataset=Path(args.dataset),
            freeze_path=Path(args.freeze),
            dataset_sha256=args.dataset_sha256,
            device=args.device,
            deadline=deadline,
            approval=approval,
            started_unix=manifest.get("started_unix"),
            cumulative_elapsed=cumulative_before,
            limit_seconds=manifest.get("limit_seconds"),
            claim_mode=approval.get("claim_mode") or "exploratory",
        )
        audit = _outer_audit_dev(run, out)
        out["audit"] = audit
    return {
        "decision_status": out["decision"].get("status"),
        "audit_verdict": out["audit"]["verdict"],
        "selection": out.get("selection") or out["decision"].get("rank_selection"),
        "status": "complete" if out["audit"]["verdict"] == "PASS" else "audit_failed",
        "manifest": out.get("manifest"),
        "audit": out["audit"],
    }


def _resume_elapsed(prior: dict) -> float:
    """Single cumulative elapsed; never sum elapsed_seconds with cumulative_before."""
    if prior.get("elapsed_seconds") is not None:
        return float(prior["elapsed_seconds"])
    return float(prior.get("cumulative_elapsed_before") or 0.0)


def main(argv=None):
    parser = argparse.ArgumentParser(description="003b dimensionality reduction runner")
    parser.add_argument("--stage", required=True, choices=["smoke", "validate", "dev", "test"])
    parser.add_argument("--seconds", type=int, default=None)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--dataset", type=Path, default=DATASET_DEFAULT)
    parser.add_argument("--freeze", type=Path, default=FREEZE_DEFAULT)
    parser.add_argument("--dataset-sha256", default=None)
    parser.add_argument("--confirm-real-run", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--synthetic-dev", action="store_true")
    parser.add_argument(
        "--max-dev-pairs",
        type=int,
        default=None,
        help="Optional development pair cap for pinned-model instrumentation smoke",
    )
    parser.add_argument(
        "--run-dir",
        type=Path,
        default=None,
        help="Resume an existing artifacts/dimreduce/<run> directory",
    )
    args = parser.parse_args(argv)

    stage = "validate" if args.validate_only else args.stage
    default_cap = MAX_SECONDS[stage]
    if args.seconds is None:
        limit = default_cap
    else:
        if args.seconds > default_cap:
            raise SystemExit(
                f"--seconds {args.seconds} exceeds stage cap {default_cap}; refusing"
            )
        if args.seconds < 1:
            raise SystemExit("--seconds must be positive")
        limit = args.seconds

    cumulative_before = 0.0
    finalized = False
    if args.run_dir is not None:
        run = Path(args.run_dir)
        if not run.is_dir():
            raise SystemExit(f"--run-dir does not exist: {run}")
        if "artifacts" not in run.resolve().parts:
            raise SystemExit("--run-dir must be under artifacts/")
        man_path = run / "manifest.json"
        if man_path.is_file():
            prior = json.loads(man_path.read_text())
            if prior.get("status") == "complete":
                raise SystemExit("Refusing to resume a completed run")
            if (run / "SHA256SUMS").is_file():
                raise SystemExit("Refusing to resume a checksummed archive")
            cumulative_before = _resume_elapsed(prior)
            if prior.get("stage") and prior.get("stage") != stage:
                raise SystemExit("Resume stage mismatch")
            # Frozen original combined budget — never extend via later CLI
            if prior.get("limit_seconds") is not None:
                frozen_limit = float(prior["limit_seconds"])
                if args.seconds is not None and args.seconds > frozen_limit:
                    raise SystemExit(
                        f"Resume --seconds {args.seconds} exceeds frozen limit {frozen_limit}"
                    )
                limit = frozen_limit
        started = time.time()
    else:
        run = Path("artifacts/dimreduce") / f"{stage}_{time.time_ns()}"
        run.mkdir(parents=True, exist_ok=False)
        started = time.time()

    if stage in {"dev", "test"}:
        if not args.confirm_real_run:
            raise SystemExit("Real stages require --confirm-real-run")
        if not args.synthetic_dev:
            if not Path(args.dataset).is_file() or not Path(args.freeze).is_file():
                raise SystemExit("Missing dataset/freeze")
            freeze = json.loads(Path(args.freeze).read_text())
            if freeze.get("rank_grid") != list(RANK_GRID):
                raise SystemExit(f"Freeze rank_grid must be exactly {list(RANK_GRID)}")

    deadline = _deadline_factory(started, limit, cumulative_before)
    manifest = {
        "stage": stage,
        "experiment": "003b",
        "started_unix": started,
        "limit_seconds": limit,
        "cumulative_elapsed_before": cumulative_before,
        "platform": platform.platform(),
        "run_dir": str(run),
        "status": "running",
    }
    # Durable startup manifest for new runs only
    if not (run / "manifest.json").is_file():
        (run / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    else:
        # Preserve frozen started_unix / limit from disk when resuming
        prior = json.loads((run / "manifest.json").read_text())
        manifest["started_unix"] = prior.get("started_unix", started)
        if prior.get("limit_seconds") is not None:
            manifest["limit_seconds"] = prior["limit_seconds"]
            limit = float(prior["limit_seconds"])
            deadline = _deadline_factory(started, limit, cumulative_before)

    result_status = None
    try:
        if stage == "smoke":
            run_smoke(run, args, manifest)
            result_status = manifest.get("status")
        elif stage == "validate":
            run_validate(run, args, manifest)
            finalized = True
            result_status = manifest.get("status")
        elif stage == "dev":
            out = run_dev(run, args, manifest, deadline, cumulative_before=cumulative_before)
            finalized = True
            result_status = out.get("status")
            # Surface selection without mutating checksummed files
            (run / "cli_result.json").write_text(
                json.dumps(
                    {
                        "status": result_status,
                        "decision_status": out.get("decision_status"),
                        "audit_verdict": out.get("audit_verdict"),
                        "selection": out.get("selection"),
                    },
                    indent=2,
                )
                + "\n"
            )
            if result_status != "complete":
                raise SystemExit(f"Development audit failed: {out.get('audit_verdict')}")
        elif stage == "test":
            out = run_test(
                run, args, manifest, deadline, cumulative_before=cumulative_before
            )
            finalized = True
            result_status = out.get("status")
            (run / "cli_result.json").write_text(
                json.dumps(
                    {
                        "status": result_status,
                        "decision_status": out.get("decision_status"),
                        "audit_verdict": out.get("audit_verdict"),
                        "selection": out.get("selection"),
                    },
                    indent=2,
                )
                + "\n"
            )
            if result_status != "complete":
                raise SystemExit(f"Sealed audit failed: {out.get('audit_verdict')}")
    except TimeoutError as exc:
        if not finalized and not (run / "SHA256SUMS").is_file():
            manifest["status"] = "timeout"
            manifest["error"] = repr(exc)
            manifest["elapsed_seconds"] = cumulative_before + (time.time() - started)
            (run / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        raise SystemExit(str(exc)) from exc
    except Exception as exc:
        if not finalized and not (run / "SHA256SUMS").is_file():
            manifest["status"] = "error"
            manifest["error"] = repr(exc)
            manifest["elapsed_seconds"] = cumulative_before + (time.time() - started)
            (run / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        raise
    finally:
        # Never rewrite a checksummed/finalized archive. Smoke may update its own
        # non-checksummed outer manifest; validate/dev finalize inside their paths.
        if not finalized and not (run / "SHA256SUMS").is_file():
            if "elapsed_seconds" not in manifest:
                manifest["elapsed_seconds"] = cumulative_before + (time.time() - started)
            if result_status is not None:
                manifest["status"] = result_status
            (run / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    print(
        json.dumps(
            {"run": str(run), "status": result_status or manifest.get("status")},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
