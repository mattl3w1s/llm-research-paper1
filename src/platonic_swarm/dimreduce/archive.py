"""Immutable archive + offline audit for 003b runs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from platonic_swarm.dimreduce.stats import decide_rank_retention, select_rank_on_development

REQUIRED_FILES = (
    "manifest.json",
    "eligibility.jsonl",
    "pairs.jsonl",
    "decision.json",
    "report.md",
    "checkpoint_identity.json",
)

ESSENTIAL_PAIR_FIELDS = (
    "within_recipient_primary",
    "full_gain",
    "full_shuffle_gains",
    "compressed_gain",
    "rank_shuffle_gains",
    "unrelated_gain",
    "mean_gain",
    "norm_matched_gain",
    "identity_gain",
    "full_primary",
    "compressed_vs_shuffled",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def finalize_and_checksum(run_dir: Path, *, required: tuple[str, ...] = REQUIRED_FILES) -> Path:
    """Checksum only after required files exist; exact coverage of all regular files.

    Call only after status/elapsed/raw outputs are finalized. Do not rewrite
    checksummed files afterward (audit.json is a sidecar written after).
    """
    run_dir = Path(run_dir)
    missing = [n for n in required if not (run_dir / n).is_file()]
    if missing:
        raise FileNotFoundError(f"Cannot checksum; missing required files: {missing}")
    lines = []
    for path in sorted(run_dir.iterdir(), key=lambda p: p.name):
        if not path.is_file() or path.name == "SHA256SUMS" or path.is_symlink():
            continue
        if path.name in ARCHIVE_SIDECARS:
            # Sidecars — excluded from immutable archive checksum set
            continue
        lines.append(f"{sha256_file(path)}  {path.name}")
    out = run_dir / "SHA256SUMS"
    out.write_text("\n".join(lines) + "\n")
    return out


def write_checksums(run_dir: Path) -> Path:
    return finalize_and_checksum(run_dir)


ARCHIVE_SIDECARS = frozenset(
    {
        "audit.json",
        "cli_result.json",
        "rank_curve_summary.json",
        "paired_contrasts_rank299.jsonl",
    }
)


def verify_archive_checksums(
    run_dir: Path, *, allow_unlisted: frozenset[str] = ARCHIVE_SIDECARS
) -> dict:
    """Re-verify SHA256SUMS without mutating archive inputs. Sidecars may be unlisted."""
    run_dir = Path(run_dir)
    sums = run_dir / "SHA256SUMS"
    if not sums.is_file():
        return {"ok": False, "error": "Missing SHA256SUMS", "files": []}
    results = []
    ok = True
    listed = {}
    for line in sums.read_text().splitlines():
        if not line.strip():
            continue
        digest, _, fname = line.partition("  ")
        listed[fname.strip()] = digest.strip()
        path = run_dir / fname.strip()
        if not path.is_file() or path.is_symlink():
            results.append({"file": fname.strip(), "ok": False, "error": "missing or symlink"})
            ok = False
            continue
        actual = sha256_file(path)
        match = actual == digest.strip()
        ok = ok and match
        results.append({"file": fname.strip(), "ok": match, "expected": digest.strip(), "actual": actual})
    on_disk = {
        p.name
        for p in run_dir.iterdir()
        if p.is_file() and p.name != "SHA256SUMS" and not p.is_symlink()
    }
    extras = sorted(on_disk - set(listed) - set(allow_unlisted))
    if extras:
        ok = False
    return {"ok": ok, "files": results, "extras": extras, "allow_unlisted": sorted(allow_unlisted)}


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def audit_run(
    run_dir: Path,
    *,
    expected_rank: int | None = None,
    expected_pair_ids: set[tuple] | None = None,
    claim_mode: str | None = None,
    recompute: bool = True,
) -> dict:
    """Legacy thin wrapper."""
    return audit_development_run(
        run_dir,
        expected_rank=expected_rank,
        claim_mode=claim_mode,
        recompute=recompute,
    )


def audit_development_run(
    run_dir: Path,
    *,
    claim_mode: str | None = "exploratory",
    freeze: dict | None = None,
    expected_ranks: list[int] | None = None,
    baseline_operator_rank: int | None = None,
    expected_rank: int | None = None,
    recompute: bool = True,
    numeric_tol: float = 1e-9,
) -> dict:
    """Offline audit of finalized inputs — never mutates archive files."""
    run_dir = Path(run_dir)
    checks = []
    ok = True

    def record(name, passed, detail=None):
        nonlocal ok
        checks.append({"check": name, "ok": bool(passed), "detail": detail})
        if not passed:
            ok = False

    for name in REQUIRED_FILES:
        record(f"file:{name}", (run_dir / name).is_file())

    sums = run_dir / "SHA256SUMS"
    if not sums.is_file():
        record("sha256sums", False)
    else:
        listed = {}
        for line in sums.read_text().splitlines():
            if not line.strip():
                continue
            digest, _, fname = line.partition("  ")
            listed[fname.strip()] = digest.strip()
        on_disk = {
            p.name: sha256_file(p)
            for p in run_dir.iterdir()
            if p.is_file()
            and p.name not in {"SHA256SUMS", *ARCHIVE_SIDECARS}
            and not p.is_symlink()
        }
        record(
            "checksum_exact_coverage",
            set(listed) == set(on_disk),
            {
                "listed_only": sorted(set(listed) - set(on_disk)),
                "disk_only": sorted(set(on_disk) - set(listed)),
            },
        )
        for name, digest in listed.items():
            path = run_dir / name
            if path.is_file():
                record(f"checksum:{name}", sha256_file(path) == digest, name)
            else:
                record(f"checksum_missing:{name}", False)

    manifest = {}
    if (run_dir / "manifest.json").is_file():
        manifest = json.loads((run_dir / "manifest.json").read_text())
        record(
            "manifest_final_status",
            manifest.get("status") in {"complete", "failed", "timeout", "error", "pass"},
            manifest.get("status"),
        )
        if manifest.get("status") == "complete":
            record("complete_has_elapsed", "elapsed_seconds" in manifest)

    decision = None
    if (run_dir / "decision.json").is_file():
        decision = json.loads((run_dir / "decision.json").read_text())
        record("decision_has_status", "status" in decision, decision.get("status"))
        has_gates = isinstance(decision.get("gates"), dict)
        if not has_gates and isinstance(decision.get("rank_curve"), dict):
            has_gates = any(
                isinstance(v, dict) and isinstance(v.get("gates"), dict)
                for v in decision["rank_curve"].values()
            )
        record("decision_has_retention_gates", has_gates)
        if claim_mode is not None:
            record(
                "claim_mode_ok",
                decision.get("claim_mode", claim_mode) == claim_mode,
                decision.get("claim_mode"),
            )
            if claim_mode == "exploratory":
                curve = decision.get("rank_curve") or {}
                bad = [
                    k
                    for k, v in curve.items()
                    if isinstance(v, dict) and v.get("confirmatory_success")
                ]
                record("exploratory_cannot_claim_confirmatory", not bad, bad)
                record(
                    "top_level_confirmatory_false",
                    not decision.get("confirmatory_success", False),
                )

    elig_rows = (
        _load_jsonl(run_dir / "eligibility.jsonl")
        if (run_dir / "eligibility.jsonl").is_file()
        else []
    )
    pair_rows = (
        _load_jsonl(run_dir / "pairs.jsonl") if (run_dir / "pairs.jsonl").is_file() else []
    )
    record("eligibility_present", len(elig_rows) > 0, len(elig_rows))
    record("pairs_present", len(pair_rows) > 0, len(pair_rows))

    def row_key(row):
        p = row.get("pair") or row
        return (
            p.get("donor_index"),
            p.get("recipient_index"),
            p.get("donor_id"),
            p.get("recipient_id"),
            row.get("rank"),
        )

    pair_keys = [row_key(r) for r in pair_rows]
    record("pairs_no_duplicate_keys", len(pair_keys) == len(set(pair_keys)))

    # Control completeness on real campaign rows (factorized_used marker)
    realish = [r for r in pair_rows if r.get("factorized_used")]
    if realish:
        for r in realish:
            missing = [f for f in ESSENTIAL_PAIR_FIELDS if f not in r]
            if missing:
                record("essential_controls", False, {"missing": missing, "pair": r.get("pair")})
                break
        else:
            record("essential_controls", True, len(realish))
    else:
        record("essential_controls_skipped_synthetic", True, len(pair_rows))

    # Derive expected coverage from freeze + eligibility when provided
    if freeze is not None and expected_ranks is not None:
        expected = set()
        for p in freeze.get("pairs", {}).get("development", []):
            for er in elig_rows:
                ep = er.get("pair") or {}
                if (
                    er.get("eligible")
                    and ep.get("donor_index") == p["donor_index"]
                    and ep.get("recipient_index") == p["recipient_index"]
                ):
                    for rk in expected_ranks:
                        expected.add((p["donor_index"], p["recipient_index"], int(rk)))
        observed = {
            (r["pair"]["donor_index"], r["pair"]["recipient_index"], int(r["rank"]))
            for r in pair_rows
            if "rank" in r and "pair" in r
        }
        record(
            "eligible_pair_rank_coverage",
            expected <= observed if expected else True,
            {
                "missing": sorted(expected - observed)[:20],
                "n_expected": len(expected),
                "n_observed": len(observed),
            },
        )

    if recompute and pair_rows and all("full_primary" in r for r in pair_rows):
        ranks = sorted({int(r["rank"]) for r in pair_rows if "rank" in r})
        recomputed = {}
        for rk in ranks:
            subset = [r for r in pair_rows if int(r.get("rank", -1)) == rk]
            kwargs = {
                "full_primary": [r["full_primary"] for r in subset],
                "compressed_primary": [r["compressed_primary"] for r in subset],
                "compressed_vs_shuffled": [
                    r.get("compressed_vs_shuffled", r["compressed_primary"]) for r in subset
                ],
                "within_recipient_primary": [r["within_recipient_primary"] for r in subset]
                if all("within_recipient_primary" in r for r in subset)
                else None,
                "rank": rk,
                "operator_rank": rk,
                "baseline_operator_rank": baseline_operator_rank
                or (decision or {}).get("operator_rank_full"),
                "eligible_rows": subset,
                "claim_mode": (decision or {}).get("claim_mode", "exploratory"),
            }
            if all("compressed_gain" in r and "full_gain" in r for r in subset):
                kwargs["raw_compressed_gain"] = [r["compressed_gain"] for r in subset]
                kwargs["raw_full_gain"] = [r["full_gain"] for r in subset]
                kwargs["full_shuffle_mean"] = [
                    r.get("full_shuffle_mean", 0.0) for r in subset
                ]
            dec = decide_rank_retention(**kwargs)
            recomputed[rk] = dec
            stored = None
            if decision and isinstance(decision.get("rank_curve"), dict):
                stored = decision["rank_curve"].get(str(rk)) or decision["rank_curve"].get(rk)
            if stored is not None:
                close = stored.get("status") == dec.get("status") and stored.get(
                    "scientific_retention_success"
                ) == dec.get("scientific_retention_success")
                if close and "retention_surplus" in stored and "retention_surplus" in dec:
                    close = close and abs(
                        float(stored["retention_surplus"]["mean"])
                        - float(dec["retention_surplus"]["mean"])
                    ) <= max(numeric_tol, 1e-6)
                record(
                    f"recompute_status_rank_{rk}",
                    close,
                    {"stored": stored.get("status"), "recomputed": dec.get("status")},
                )
        if len(recomputed) > 1:
            sel = select_rank_on_development(
                recomputed,
                baseline_operator_rank=baseline_operator_rank
                or (decision or {}).get("operator_rank_full"),
            )
            stored_sel = (decision or {}).get("rank_selection") or {}
            record(
                "recompute_rank_selection",
                stored_sel.get("selected_rank") == sel.get("selected_rank"),
                {
                    "stored": stored_sel.get("selected_rank"),
                    "recomputed": sel.get("selected_rank"),
                },
            )

    if expected_rank is not None and decision is not None:
        sel = (decision.get("rank_selection") or {}).get("selected_rank")
        record(
            "selected_rank_matches",
            sel == expected_rank or decision.get("rank") == expected_rank,
            {"selected": sel, "rank": decision.get("rank")},
        )

    return {
        "verdict": "PASS" if ok else "FAIL",
        "checks": checks,
        "run_dir": str(run_dir),
        "mutated_inputs": False,
        "archive_kind": "complete"
        if manifest.get("status") == "complete"
        else manifest.get("status", "unknown"),
    }
