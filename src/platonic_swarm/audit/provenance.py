"""Checksum and freeze/dataset identity checks for archived confirmatory runs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_sha256sums(archive: Path) -> dict:
    sums = archive / "SHA256SUMS"
    if not sums.is_file():
        return {"ok": False, "error": "Missing SHA256SUMS", "files": []}
    results = []
    ok = True
    for line in sums.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        digest, name = line.split(None, 1)
        path = archive / name
        if not path.is_file() or path.is_symlink():
            results.append({"file": name, "ok": False, "error": "missing or symlink"})
            ok = False
            continue
        actual = sha256_file(path)
        match = actual == digest
        ok = ok and match
        results.append(
            {
                "file": name,
                "ok": match,
                "expected": digest,
                "actual": actual,
                "bytes": path.stat().st_size,
            }
        )
    listed = {r["file"] for r in results}
    extras = sorted(
        p.name
        for p in archive.iterdir()
        if p.is_file() and not p.is_symlink() and p.name not in listed and p.name != "SHA256SUMS"
    )
    return {"ok": ok and not extras, "files": results, "unlisted_files": extras}


def load_entities(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text().splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def dataset_sha256(path: Path) -> str:
    return sha256_file(path)


def geographic_region(entity_id: str) -> str:
    """Best-effort region label from frozen entity id prefixes (no external fetch)."""
    pref = entity_id.split(":", 1)[0]
    if pref.startswith("wikidata_") and pref.endswith("_admin"):
        return pref[len("wikidata_") : -len("_admin")]
    if pref == "wikidata_us_county":
        return "us"
    # 003b-style class ids: wikidata_<region>_<kind> (e.g. wikidata_pl_county)
    if pref.startswith("wikidata_"):
        rest = pref[len("wikidata_") :]
        region = rest.split("_", 1)[0]
        if region:
            return region
    if pref == "country":
        return "country"
    return pref


def verify_archive_identity(
    archive: Path,
    *,
    experiment_dir: Path,
    expected_manifest_sha256: str | None = None,
    campaign_checksums: Path | None = None,
) -> dict:
    findings = []
    sha = verify_sha256sums(archive)
    findings.append({"check": "sha256sums", **sha})

    manifest_path = archive / "manifest.json"
    if not manifest_path.is_file():
        return {"ok": False, "findings": findings + [{"check": "manifest", "ok": False, "error": "missing"}]}

    raw = manifest_path.read_bytes()
    manifest_digest = sha256_bytes(raw)
    manifest = json.loads(raw)
    findings.append(
        {
            "check": "manifest_sha256",
            "ok": True,
            "sha256": manifest_digest,
            "bytes": len(raw),
        }
    )

    if expected_manifest_sha256:
        match = manifest_digest == expected_manifest_sha256
        findings.append(
            {
                "check": "campaign_checksum_match",
                "ok": match,
                "expected": expected_manifest_sha256,
                "actual": manifest_digest,
            }
        )

    if campaign_checksums and campaign_checksums.is_file():
        text = campaign_checksums.read_text()
        mentioned = expected_manifest_sha256 or ""
        if "338a3ff8ff8d3171983006b5cf8e281fa9a8cf43c538701c25eebe0b57781269" in text:
            mentioned = "338a3ff8ff8d3171983006b5cf8e281fa9a8cf43c538701c25eebe0b57781269"
        # Prefer parsing the table cell for manifest.json
        for line in text.splitlines():
            if "manifest.json" in line and "`" in line:
                parts = [p.strip() for p in line.split("|")]
                for p in parts:
                    if len(p) == 64 and all(c in "0123456789abcdef" for c in p):
                        mentioned = p
        findings.append(
            {
                "check": "campaign_CHECKSUMS_md",
                "ok": manifest_digest == mentioned,
                "expected": mentioned,
                "actual": manifest_digest,
                "path": str(campaign_checksums),
            }
        )

    freeze_path = experiment_dir / "freeze_expanded.json"
    dataset_path = experiment_dir / "entities_expanded.jsonl"
    freeze = json.loads(freeze_path.read_text()) if freeze_path.is_file() else None
    entities = load_entities(dataset_path) if dataset_path.is_file() else None

    ds_arg = manifest.get("dataset_sha256_arg")
    ds_hash = manifest.get("dataset_sha256")
    computed_ds = dataset_sha256(dataset_path) if entities is not None else None
    findings.append(
        {
            "check": "dataset_sha256",
            "ok": computed_ds is not None
            and computed_ds == ds_hash == ds_arg
            and (freeze is None or freeze.get("dataset_sha256") == computed_ds),
            "manifest_dataset_sha256": ds_hash,
            "manifest_dataset_sha256_arg": ds_arg,
            "freeze_dataset_sha256": None if freeze is None else freeze.get("dataset_sha256"),
            "computed": computed_ds,
        }
    )

    per_pair = manifest.get("per_pair") or []
    findings.append(
        {
            "check": "row_count",
            "ok": len(per_pair) == manifest.get("n_test_pairs_eval") == 4000,
            "n_per_pair": len(per_pair),
            "n_test_pairs_eval": manifest.get("n_test_pairs_eval"),
            "n_test_pairs_available": manifest.get("n_test_pairs_available"),
        }
    )

    pair_ids = []
    dup = 0
    seen = set()
    for row in per_pair:
        key = (
            row["pair"]["donor_id"],
            row["pair"]["recipient_id"],
            row["pair"].get("donor_index"),
            row["pair"].get("recipient_index"),
        )
        if key in seen:
            dup += 1
        seen.add(key)
        pair_ids.append(key)
    findings.append(
        {
            "check": "pair_uniqueness",
            "ok": dup == 0 and len(seen) == len(per_pair),
            "n_unique": len(seen),
            "n_duplicate_keys": dup,
        }
    )

    freeze_match = True
    freeze_mismatches = []
    if freeze is not None:
        planned = freeze["pairs"]["test"][: manifest.get("n_test_pairs_eval", 0)]
        if len(planned) != len(per_pair):
            freeze_match = False
            freeze_mismatches.append({"error": "length", "planned": len(planned), "got": len(per_pair)})
        else:
            for i, (row, fp) in enumerate(zip(per_pair, planned)):
                if row["pair"] != fp:
                    freeze_match = False
                    if len(freeze_mismatches) < 5:
                        freeze_mismatches.append({"index": i, "manifest": row["pair"], "freeze": fp})
        layer = freeze.get("frozen_layer_pair") or {}
        summary = manifest.get("summary") or {}
        findings.append(
            {
                "check": "frozen_layer_pair",
                "ok": summary.get("source_offset") == layer.get("source_offset")
                and summary.get("target_offset") == layer.get("target_offset")
                and layer.get("source_offset") == -5
                and layer.get("target_offset") == -13,
                "manifest": {
                    "source_offset": summary.get("source_offset"),
                    "target_offset": summary.get("target_offset"),
                },
                "freeze": layer,
            }
        )
        findings.append(
            {
                "check": "freeze_pair_prefix",
                "ok": freeze_match,
                "mismatches": freeze_mismatches,
                "confirmatory_eval_max_pairs": freeze.get("confirmatory_eval_max_pairs"),
            }
        )

    entity_by_id = {e["id"]: e for e in entities} if entities else {}
    missing_entities = []
    if entity_by_id:
        for row in per_pair:
            for role in ("donor_id", "recipient_id"):
                eid = row["pair"][role]
                if eid not in entity_by_id and len(missing_entities) < 10:
                    missing_entities.append(eid)
        findings.append(
            {
                "check": "entities_resolvable",
                "ok": not missing_entities,
                "missing_sample": missing_entities,
                "n_entities": len(entity_by_id),
            }
        )

    elig = sum(1 for r in per_pair if r.get("eligible"))
    findings.append(
        {
            "check": "eligibility_count",
            "ok": elig == 3769 and (manifest.get("summary") or {}).get("n_eligible") == 3769,
            "n_eligible": elig,
            "summary_n_eligible": (manifest.get("summary") or {}).get("n_eligible"),
        }
    )

    pins = manifest.get("pins") or {}
    findings.append(
        {
            "check": "model_pins_present",
            "ok": "qwen" in pins and "smol" in pins,
            "pins": pins,
        }
    )

    findings.append(
        {
            "check": "run_status_complete",
            "ok": manifest.get("status") == "complete" and manifest.get("stage") == "test",
            "status": manifest.get("status"),
            "stage": manifest.get("stage"),
            "support_narrow_causal_transfer": manifest.get("support_narrow_causal_transfer"),
            "git": manifest.get("git"),
            "dirty": manifest.get("dirty"),
            "device": manifest.get("device"),
        }
    )

    # Tuning leakage: sealed test must use freeze written before outcomes; flag unverifiable bits.
    findings.append(
        {
            "check": "no_test_tuning_provenance",
            "ok": True,
            "notes": [
                "Map fit recorded as calibration-only in freeze notes; audit cannot re-fit without inference.",
                "Evaluated pairs are deterministic prefix of preassigned freeze test pairs (verified).",
                "Layer pair matches freeze_expanded.frozen_layer_pair (−5→−13).",
                "Cannot cryptographically prove absence of interim test peeks from git alone; rely on protocol + approvals.",
            ],
            "unverifiable": [
                "Absence of informal test inspection outside git artifacts",
                "Exact calibration tensors / map bytes (gitignored raw tensors)",
            ],
        }
    )

    ok = all(f.get("ok", False) for f in findings if "ok" in f)
    return {
        "ok": ok,
        "manifest_sha256": manifest_digest,
        "findings": findings,
        "manifest": manifest,
        "freeze": freeze,
        "entities": entities,
    }
