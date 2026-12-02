"""Bounded 003c dark-memory CLI with combined budget and approval binding."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import time
from pathlib import Path

from platonic_swarm.causal.dataset import verify_freeze
from platonic_swarm.darkmem.archive import (
    audit_run,
    verify_archive_checksums,
)
from platonic_swarm.darkmem.budget import (
    COMBINED_CAP_SECONDS,
    begin_stage,
    commit_stage_elapsed,
    remaining_seconds,
)
from platonic_swarm.darkmem.dev import (
    RESUME_SUPPORTED,
    run_real_development,
    run_synthetic_development,
    validate_approval_binding,
)
from platonic_swarm.darkmem.eligibility import (
    DEFAULT_PARAPHRASES,
    ScoreResult,
    answers_match,
    classify_fact,
    recovered,
    strict_majority_threshold,
)
from platonic_swarm.darkmem.stats import MIN_RECOVERY_CONTRAST, decide_recovery, power_scenarios
from platonic_swarm.darkmem.synthetic import verify_alias_and_recovery_arithmetic
from platonic_swarm.darkmem.test import run_sealed_test, run_synthetic_sealed
from platonic_swarm.transitivity.rngutil import control_seed_u32

MAX_SECONDS = {"smoke": 120, "validate": 120, "dev": 7200, "test": 259200}
APPROVAL_MARKER = Path("experiments/003c/APPROVED_FREEZE.json")
DATASET_DEFAULT = Path("experiments/003c/entities.jsonl")
FREEZE_DEFAULT = Path("experiments/003c/freeze.json")
# Small development-fact sample for pinned-model smoke (full 300-cal map still fit)
SMOKE_MAX_FACTS = 4


def load_approval() -> dict:
    if not APPROVAL_MARKER.is_file():
        raise SystemExit(f"Missing {APPROVAL_MARKER}")
    return json.loads(APPROVAL_MARKER.read_text())


def require_approved_freeze(stage: str) -> dict:
    data = load_approval()
    if stage in {"dev", "smoke"} and not data.get("development_approved"):
        raise SystemExit(
            "003c development not approved "
            "(APPROVED_FREEZE.development_approved must be true)."
        )
    if stage == "test" and not data.get("sealed_test_approved"):
        raise SystemExit(
            "003c sealed test not approved "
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
    (run / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_unit_smoke(run: Path, args, manifest: dict) -> dict:
    """Synthetic/unit smoke (no pretrained models)."""
    checks = []

    def record(name, ok, detail=None):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            raise AssertionError(f"Smoke failed: {name}: {detail}")

    arith = verify_alias_and_recovery_arithmetic()
    record("alias_and_recovery_arithmetic", arith["ok"], arith)

    donor = [ScoreResult("p", True, 1.0) for _ in DEFAULT_PARAPHRASES]
    recip_fail = [ScoreResult("p", False, -1.0) for _ in DEFAULT_PARAPHRASES]
    clf = classify_fact(donor_scores=donor, recipient_scores=recip_fail)
    record("darkmem_bucket", clf["bucket"] == "darkmem_eligible", clf)

    recip_known = [ScoreResult("p", True, 1.0) for _ in DEFAULT_PARAPHRASES]
    clf2 = classify_fact(donor_scores=donor, recipient_scores=recip_known)
    record("recipient_known_bucket", clf2["bucket"] == "recipient_known", clf2)

    record("answers_match", answers_match(" Berlin ", "Berlin", ["Berlín"]))
    record("recovered_gate", recovered(clean_prefer_canonical=False, patched_prefer_canonical=True))
    record("strict_majority_4", strict_majority_threshold(4) == 3)

    two_ok = [
        ScoreResult("p", True, 1.0, probe_id="a", ok=True),
        ScoreResult("p", True, 1.0, probe_id="b", ok=True),
        ScoreResult("p", False, -1.0, probe_id="c", ok=True),
        ScoreResult("p", False, -1.0, probe_id="d", ok=True),
    ]
    four_fail = [ScoreResult("p", False, -1.0, probe_id=x, ok=True) for x in "abcd"]
    clf_strict = classify_fact(donor_scores=two_ok, recipient_scores=four_fail)
    record("strict_majority_rejects_2_of_4", not clf_strict["donor_known"], clf_strict)

    dec_missing = decide_recovery(
        aligned_recovered=[True, False],
        shuffled_recovered=[False, False],
        unrelated_recovered=[False, False],
        norm_matched_recovered=[False, False],
        identity_recovered=None,
        claim_mode="exploratory",
        n_resamples=200,
    )
    record("missing_identity_inconclusive", dec_missing["status"] == "inconclusive")

    n = 60
    aligned = [True] * 18 + [False] * (n - 18)
    weak = [True] * 1 + [False] * (n - 1)
    rows = [
        {
            "entity_id": f"wikidata_{'us' if i % 3 else 'de'}_syn:Q{i}",
            "class": f"wikidata_{'us' if i % 3 else 'de'}_syn",
            "answer": f"City{i}",
            "aligned_recovered": aligned[i],
            "shuffled_recovered": weak[i],
            "unrelated_recovered": False,
            "norm_matched_recovered": False,
            "identity_recovered": False,
            "within_alt_recovered": False,
            "margin_gain": 0.5 if aligned[i] else -0.1,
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
        margin_gains=[r["margin_gain"] for r in rows],
        eligible_rows=rows,
        claim_mode="exploratory",
        min_contrast=MIN_RECOVERY_CONTRAST,
        n_resamples=2000,
        n_shuffled_seeds=3,
    )
    record("decision_pass_exploratory", dec["scientific_recovery_success"], dec["status"])
    record("exploratory_not_confirmatory", not dec["confirmatory_success"])
    record("union_comparator", dec.get("negative_comparator") == "per_fact_union_or")

    dec_id = decide_recovery(
        aligned_recovered=[True] * 20 + [False] * 20,
        shuffled_recovered=[False] * 40,
        unrelated_recovered=[False] * 40,
        norm_matched_recovered=[False] * 40,
        identity_recovered=[True] * 20 + [False] * 20,
        claim_mode="exploratory",
        n_resamples=1000,
    )
    record("identity_equal_not_pass", not dec_id["scientific_recovery_success"], dec_id["status"])

    dec_null = decide_recovery(
        aligned_recovered=[False] * 40,
        shuffled_recovered=[False] * 40,
        unrelated_recovered=[False] * 40,
        norm_matched_recovered=[False] * 40,
        identity_recovered=[False] * 40,
        claim_mode="exploratory",
        n_resamples=1000,
    )
    record("decision_null", not dec_null["scientific_recovery_success"], dec_null["status"])

    pair = {
        "donor_index": 1,
        "recipient_index": 1,
        "donor_id": "a",
        "recipient_id": "a",
        "unrelated_index": 2,
    }
    s1 = control_seed_u32(42, pair, "shuffled")
    s2 = control_seed_u32(42, pair, "shuffled")
    s3 = control_seed_u32(42, pair, "unrelated")
    record("control_seed_stable", s1 == s2 and s1 != s3, {"s1": s1, "s3": s3})

    syn = run_synthetic_development(run, claim_mode="exploratory", n_facts=80, seed=5)
    audit = audit_run(run, claim_mode="exploratory")
    record("synthetic_archive_audit", audit["ok"], audit.get("findings"))
    verify = verify_archive_checksums(run)
    record("checksums", verify["ok"], verify)

    approval = load_approval()
    # Sealed must stay false; development may be authorized after preflight
    record("sealed_unapproved", not approval.get("sealed_test_approved"))
    record("resume_disabled_for_campaign", RESUME_SUPPORTED is False)

    power = power_scenarios(n_eligible=max(syn["n_eligible"], 1), n_sim=500)
    record("power_scenarios_ok", "approx_z_above_margin" in power, power)

    manifest["checks"] = checks
    manifest["status"] = "complete"
    manifest["mode"] = "unit_smoke"
    (run / "cli_result.json").write_text(
        json.dumps({"ok": True, "checks": checks, "decision": syn["decision"]}, indent=2) + "\n"
    )
    return {"ok": True, "checks": checks, "audit": audit}


def run_real_smoke(
    run: Path,
    args,
    *,
    deadline,
    approval: dict,
    cumulative_before: float,
    limit_seconds: float,
    started_unix: float,
) -> dict:
    """Pinned-model numerical smoke: full 300-cal map + small development sample."""
    _entities, freeze, ds_sha = verify_freeze(args.dataset, args.freeze, args.dataset_sha256)
    freeze_sha = _sha256_file(Path(args.freeze))
    models_lock_sha = _sha256_file(Path("models.lock.json"))
    validate_approval_binding(
        approval,
        freeze,
        stage="smoke",
        dataset_sha256=ds_sha,
        freeze_sha256=freeze_sha,
        models_lock_sha256=models_lock_sha,
    )
    out = run_real_development(
        run,
        dataset=args.dataset,
        freeze_path=args.freeze,
        dataset_sha256=args.dataset_sha256,
        device=args.device,
        deadline=deadline,
        approval=approval,
        started_unix=started_unix,
        cumulative_elapsed=cumulative_before,
        limit_seconds=limit_seconds,
        claim_mode=args.claim_mode or "exploratory",
        stage_name="smoke",
        pair_split="development",
        max_facts=SMOKE_MAX_FACTS,
        allow_mock=False,
    )
    audit = audit_run(run, claim_mode=args.claim_mode or "exploratory", freeze=freeze)
    _write_audit_sidecar(run, audit)
    out["audit"] = audit
    # Require at least one production patch path exercised (eligible or diagnostic)
    n_facts = sum(1 for _ in (run / "facts.jsonl").read_text().splitlines() if _.strip()) if (
        run / "facts.jsonl"
    ).is_file() else 0
    n_diag = 0
    if (run / "diagnostic_patches.jsonl").is_file():
        n_diag = sum(
            1 for _ in (run / "diagnostic_patches.jsonl").read_text().splitlines() if _.strip()
        )
    if n_facts + n_diag < 1:
        raise SystemExit("Real smoke did not exercise any production patch")
    if not audit.get("ok"):
        raise SystemExit(f"Real smoke archive audit failed: {audit}")
    out["n_facts"] = n_facts
    out["n_diagnostic"] = n_diag
    out["remaining_budget_seconds"] = remaining_seconds()
    return out


def run_validate(args, manifest: dict) -> dict:
    entities, freeze, ds_sha = verify_freeze(
        Path(args.dataset), Path(args.freeze), args.dataset_sha256
    )
    approval = load_approval()
    if approval.get("development_approved"):
        require_approved_freeze("dev")
    else:
        try:
            require_approved_freeze("dev")
            raise AssertionError("validate should fail-closed when development_approved is false")
        except SystemExit:
            pass
    try:
        require_approved_freeze("test")
        raise AssertionError("validate should fail-closed when sealed_test_approved is false")
    except SystemExit:
        pass

    if approval.get("dataset_sha256") and approval["dataset_sha256"] != ds_sha:
        raise SystemExit("APPROVED_FREEZE dataset_sha256 does not match entities")
    freeze_sha = _sha256_file(Path(args.freeze))
    if approval.get("freeze_sha256") and approval["freeze_sha256"] != freeze_sha:
        raise SystemExit("APPROVED_FREEZE freeze_sha256 does not match freeze.json")
    models_lock_sha = _sha256_file(Path("models.lock.json"))
    if (
        approval.get("models_lock_sha256")
        and approval["models_lock_sha256"] != models_lock_sha
    ):
        raise SystemExit("APPROVED_FREEZE models_lock_sha256 does not match models.lock.json")

    paraphrases = freeze.get("prompt_paraphrases") or list(DEFAULT_PARAPHRASES)
    out = {
        "ok": True,
        "n_entities": len(entities),
        "dataset_sha256": ds_sha,
        "freeze_sha256": freeze_sha,
        "models_lock_sha256": models_lock_sha,
        "source_offset": freeze.get("source_offset"),
        "target_offset": freeze.get("target_offset"),
        "scale_convention": freeze.get("scale_convention"),
        "map_calibration_n": freeze.get("map_calibration_n"),
        "fact_counts": freeze.get("fact_counts"),
        "prompt_paraphrases": paraphrases,
        "development_approved": approval.get("development_approved"),
        "sealed_test_approved": approval.get("sealed_test_approved"),
        "claim_mode": approval.get("claim_mode") or freeze.get("claim_mode"),
        "min_recovery_contrast": freeze.get("min_recovery_contrast", MIN_RECOVERY_CONTRAST),
        "resume_supported": RESUME_SUPPORTED,
        "combined_cap_seconds": COMBINED_CAP_SECONDS,
        "real_model_inference": False,
    }
    manifest.update(out)
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="003c dark-memory CLI")
    parser.add_argument("--stage", choices=["smoke", "validate", "dev", "test"], required=True)
    parser.add_argument("--seconds", type=float, default=None)
    parser.add_argument("--dataset", type=Path, default=DATASET_DEFAULT)
    parser.add_argument("--freeze", type=Path, default=FREEZE_DEFAULT)
    parser.add_argument("--dataset-sha256", default=None)
    parser.add_argument("--run-dir", type=Path, default=None)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--confirm-real-run", action="store_true")
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--claim-mode", choices=["exploratory", "confirmatory"], default=None)
    args = parser.parse_args(argv)

    real_campaign = args.confirm_real_run and args.stage in {"smoke", "dev"} and not args.synthetic

    if real_campaign:
        # Combined monotonic 7200s budget across smoke + development
        budget = begin_stage(args.stage)
        cumulative_before = float(budget["consumed_seconds"])
        remaining = remaining_seconds()
        if remaining <= 0:
            raise SystemExit("No remaining combined budget")
        if args.seconds is not None:
            if float(args.seconds) > remaining + 1e-9:
                raise SystemExit(
                    f"--seconds {args.seconds} exceeds remaining combined budget {remaining:.1f}s"
                )
            limit = float(args.seconds)
        else:
            limit = remaining
        # Absolute combined cap identity (deadline uses cumulative_before + this run)
        absolute_limit = COMBINED_CAP_SECONDS
        if absolute_limit != float(budget["limit_seconds"]):
            raise SystemExit("Budget ledger limit mismatch")
    else:
        cumulative_before = 0.0
        limit = args.seconds if args.seconds is not None else MAX_SECONDS[args.stage]
        absolute_limit = float(limit)

    if not (isinstance(limit, (int, float)) and limit > 0):
        raise SystemExit("Time limit must be a positive finite number")
    if args.stage == "dev" and not real_campaign and float(limit) > 7200:
        raise SystemExit("Development time limit must be <=7200s")
    if args.claim_mode == "confirmatory":
        approval_peek = load_approval() if APPROVAL_MARKER.is_file() else {}
        freeze_peek = (
            json.loads(Path(args.freeze).read_text()) if Path(args.freeze).is_file() else {}
        )
        if (
            approval_peek.get("claim_mode") == "exploratory"
            or freeze_peek.get("claim_mode") == "exploratory"
        ):
            raise SystemExit("Cannot override exploratory claim_mode to confirmatory via CLI")

    if args.run_dir is not None and real_campaign:
        raise SystemExit(
            "Automatic resume disabled for authorized 003c campaign "
            "(RESUME_SUPPORTED=False); refuse --run-dir"
        )

    started = time.time()
    run = args.run_dir or Path(f"artifacts/darkmem/{args.stage}_{time.time_ns()}")
    run.mkdir(parents=True, exist_ok=True)

    manifest = {
        "stage": args.stage,
        "started_unix": started,
        "platform": platform.platform(),
        "limit_seconds": absolute_limit if real_campaign else limit,
        "cumulative_elapsed_before": cumulative_before,
        "real_model_inference": bool(real_campaign),
        "resume_supported": RESUME_SUPPORTED,
        "combined_cap_seconds": COMBINED_CAP_SECONDS if real_campaign else None,
    }

    # Deadline against absolute combined cap when in real campaign
    deadline = _deadline_factory(
        started,
        absolute_limit if real_campaign else limit,
        cumulative_before,
    )
    ok = False
    out: dict = {}
    try:
        if args.stage == "smoke":
            if real_campaign:
                approval = require_approved_freeze("smoke")
                out = run_real_smoke(
                    run,
                    args,
                    deadline=deadline,
                    approval=approval,
                    cumulative_before=cumulative_before,
                    limit_seconds=absolute_limit,
                    started_unix=started,
                )
            else:
                out = run_unit_smoke(run, args, manifest)
        elif args.stage == "validate":
            out = run_validate(args, manifest)
        elif args.stage == "dev":
            if args.synthetic or not args.confirm_real_run:
                out = run_synthetic_development(
                    run,
                    claim_mode=args.claim_mode or "exploratory",
                    stage_name="dev",
                )
                audit = audit_run(run, claim_mode=args.claim_mode or "exploratory")
                _write_audit_sidecar(run, audit)
                out["audit"] = audit
            else:
                approval = require_approved_freeze("dev")
                _entities, freeze, _ = verify_freeze(
                    args.dataset, args.freeze, args.dataset_sha256
                )
                freeze_sha = _sha256_file(Path(args.freeze))
                ds_sha = _sha256_file(Path(args.dataset))
                models_lock_sha = _sha256_file(Path("models.lock.json"))
                validate_approval_binding(
                    approval,
                    freeze,
                    stage="dev",
                    dataset_sha256=ds_sha,
                    freeze_sha256=freeze_sha,
                    models_lock_sha256=models_lock_sha,
                )
                out = run_real_development(
                    run,
                    dataset=args.dataset,
                    freeze_path=args.freeze,
                    dataset_sha256=args.dataset_sha256,
                    device=args.device,
                    deadline=deadline,
                    approval=approval,
                    started_unix=started,
                    cumulative_elapsed=cumulative_before,
                    limit_seconds=absolute_limit,
                    claim_mode=args.claim_mode,
                )
                audit = audit_run(
                    run, claim_mode=args.claim_mode or "exploratory", freeze=freeze
                )
                _write_audit_sidecar(run, audit)
                out["audit"] = audit
                if not audit.get("ok"):
                    raise SystemExit(f"Development archive audit failed: {audit}")
        elif args.stage == "test":
            if args.synthetic or not args.confirm_real_run:
                out = run_synthetic_sealed(
                    run, claim_mode=args.claim_mode or "exploratory"
                )
                audit = audit_run(run, claim_mode=args.claim_mode or "exploratory")
                _write_audit_sidecar(run, audit)
                out["audit"] = audit
            else:
                approval = require_approved_freeze("test")
                out = run_sealed_test(
                    run,
                    dataset=args.dataset,
                    freeze_path=args.freeze,
                    dataset_sha256=args.dataset_sha256,
                    device=args.device,
                    deadline=deadline,
                    approval=approval,
                    claim_mode=args.claim_mode,
                )
        else:
            raise SystemExit(f"Unknown stage {args.stage}")
        deadline()
        ok = True
        manifest["status"] = "complete"
        elapsed_this = time.time() - started
        manifest["elapsed_seconds"] = (
            cumulative_before + elapsed_this if real_campaign else elapsed_this
        )
        (run / "cli_result.json").write_text(
            json.dumps(
                {
                    "ok": True,
                    "manifest": manifest,
                    "result_keys": list(out),
                    "remaining_budget_seconds": remaining_seconds() if real_campaign else None,
                },
                indent=2,
            )
            + "\n"
        )
        if args.stage in {"smoke", "validate"} and not real_campaign:
            (run / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        print(
            json.dumps(
                {
                    "ok": True,
                    "run_dir": str(run),
                    "stage": args.stage,
                    "elapsed_this_stage": elapsed_this,
                    "remaining_budget_seconds": remaining_seconds() if real_campaign else None,
                },
                indent=2,
            )
        )
    except Exception as exc:
        manifest["status"] = "error"
        manifest["error"] = repr(exc)
        elapsed_this = time.time() - started
        manifest["elapsed_seconds"] = (
            cumulative_before + elapsed_this if real_campaign else elapsed_this
        )
        (run / "cli_result.json").write_text(
            json.dumps({"ok": False, "manifest": manifest}, indent=2) + "\n"
        )
        raise
    finally:
        if real_campaign:
            elapsed_this = time.time() - started
            commit_stage_elapsed(
                args.stage,
                elapsed_this,
                ok=ok,
                run_dir=str(run),
            )


if __name__ == "__main__":
    main()
