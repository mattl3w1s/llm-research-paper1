"""Immutable archive + offline audit for 003c dark-memory runs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from platonic_swarm.darkmem.stats import decide_recovery

REQUIRED_FILES = (
    "manifest.json",
    "eligibility.jsonl",
    "facts.jsonl",
    "decision.json",
    "report.md",
    "checkpoint_identity.json",
    "map_provenance.json",
)

ARCHIVE_SIDECARS = frozenset(
    {
        "audit.json",
        "cli_result.json",
        # Incremental mid-run append log; final facts.jsonl is canonical checksummed copy
        "recipient_known_controls.jsonl",
        # Smoke/instrumentation patches excluded from scientific denominators
        "diagnostic_patches.jsonl",
    }
)

ESSENTIAL_FACT_FIELDS = (
    "aligned_recovered",
    "shuffled_recovered",
    "unrelated_recovered",
    "norm_matched_recovered",
    "identity_recovered",
    "within_alt_recovered",
    "margin_gain",
    "aligned_generation_ok",
    "clean_recipient_generation_ok",
    "clean_donor_generation_ok",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def finalize_and_checksum(run_dir: Path, *, required: tuple[str, ...] = REQUIRED_FILES) -> Path:
    run_dir = Path(run_dir)
    missing = [n for n in required if not (run_dir / n).is_file()]
    if missing:
        raise FileNotFoundError(f"Cannot checksum; missing required files: {missing}")
    lines = []
    for path in sorted(run_dir.iterdir(), key=lambda p: p.name):
        if not path.is_file() or path.name == "SHA256SUMS" or path.is_symlink():
            continue
        if path.name in ARCHIVE_SIDECARS:
            continue
        lines.append(f"{sha256_file(path)}  {path.name}")
    out = run_dir / "SHA256SUMS"
    out.write_text("\n".join(lines) + "\n")
    return out


def verify_archive_checksums(
    run_dir: Path, *, allow_unlisted: frozenset[str] = ARCHIVE_SIDECARS
) -> dict:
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
        results.append(
            {"file": fname.strip(), "ok": match, "expected": digest.strip(), "actual": actual}
        )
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


def audit_run(run_dir: Path, *, claim_mode: str | None = None, freeze: dict | None = None) -> dict:
    run_dir = Path(run_dir)
    findings = []
    checksums = verify_archive_checksums(run_dir)
    findings.append({"check": "checksums", **checksums})
    missing = [n for n in REQUIRED_FILES if not (run_dir / n).is_file()]
    findings.append({"check": "required_files", "ok": not missing, "missing": missing})

    facts = _load_jsonl(run_dir / "facts.jsonl") if (run_dir / "facts.jsonl").is_file() else []
    elig = (
        _load_jsonl(run_dir / "eligibility.jsonl")
        if (run_dir / "eligibility.jsonl").is_file()
        else []
    )
    decision = (
        json.loads((run_dir / "decision.json").read_text())
        if (run_dir / "decision.json").is_file()
        else {}
    )

    field_ok = True
    for row in facts:
        for f in ESSENTIAL_FACT_FIELDS:
            if f not in row:
                field_ok = False
                break
    findings.append({"check": "essential_fact_fields", "ok": field_ok, "n_facts": len(facts)})

    recompute = None
    if facts:
        recompute = decide_recovery(
            aligned_recovered=[r["aligned_recovered"] for r in facts],
            shuffled_recovered=[r["shuffled_recovered"] for r in facts],
            unrelated_recovered=[r["unrelated_recovered"] for r in facts],
            norm_matched_recovered=[r["norm_matched_recovered"] for r in facts],
            identity_recovered=[r["identity_recovered"] for r in facts],
            within_alt_recovered=[r["within_alt_recovered"] for r in facts],
            margin_gains=[r["margin_gain"] for r in facts],
            eligible_rows=facts,
            claim_mode=claim_mode or decision.get("claim_mode") or "exploratory",
            min_contrast=float(
                decision.get("min_recovery_contrast")
                or (freeze or {}).get("min_recovery_contrast")
                or 0.05
            ),
        )
        match = (
            recompute.get("scientific_recovery_success")
            == decision.get("scientific_recovery_success")
            and recompute.get("status") == decision.get("status")
        )
        findings.append({"check": "decision_recompute", "ok": match})
    else:
        # Zero eligible patched facts is a valid attrition outcome when decision agrees
        empty_ok = decision.get("status") in {
            "inconclusive",
            "fail_no_recovery",
            "fail_attrition",
            "no_eligible",
        } or decision.get("scientific_recovery_success") is False
        findings.append(
            {
                "check": "decision_recompute",
                "ok": bool(empty_ok),
                "error": None if empty_ok else "no_facts",
                "n_facts": 0,
            }
        )

    ok = all(f.get("ok") for f in findings)
    return {
        "ok": ok,
        "findings": findings,
        "n_eligibility": len(elig),
        "n_facts": len(facts),
        "recompute": recompute,
        "claim_mode": claim_mode or decision.get("claim_mode"),
    }


audit_development_run = audit_run
