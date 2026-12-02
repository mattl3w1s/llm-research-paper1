#!/usr/bin/env python3
"""Build a sanitized private release candidate with fresh git history.

PUB1-E-RELEASE-HARDEN-01 / PUB1-E-LICENSE-RELEASE-01 — offline only.
Does not create remotes or change GitHub visibility.

Safety rules:
  - Exact tracked-file allowlist from a pinned source commit (git ls-tree).
  - Refuse an existing destination by default (no recursive delete).
  - Skip symlinks; never follow links outside the source tree.
  - Public candidate excludes private audit metadata, agent logs, queue, and
    absolute local paths; private audit mirrors stay under publication/paper1/release/.
  - Quarantine excluded-provenance entity rows; field-level Wikidata CC0 extract
    is derived, not a claim of identity with excluded originals.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]

# Prefix allowlist (relative paths). Only **tracked** files under these prefixes
# at the pinned commit are eligible. Broader trees are still filtered.
ALLOW_PREFIXES = [
    "LICENSE",
    "NOTICE",
    "DATA_NOTICE.md",
    "PAPER_LICENSE.md",
    "MODEL_NOTICE.md",
    "README.md",
    "AGENTS.md",
    "mise.toml",
    "pyproject.toml",
    "uv.lock",
    "models.lock.json",
    "models.toml",
    "src/",
    "scripts/",
    "tests/",
    "docs/",
    "research/agents/README.md",
    "research/agents/E.md",
    "research/agents/W.md",
    "research/agents/R.md",
    "research/agents/C.md",
    "experiments/000/result-memo.md",
    "experiments/001/protocol.md",
    "experiments/001/result-memo.md",
    "experiments/001/campaign/",
    "experiments/001b/protocol.md",
    "experiments/001b/result-memo.md",
    "experiments/001b/CURATION.md",
    "experiments/001b/campaign/",
    "experiments/002/protocol.md",
    "experiments/002/METHOD.md",
    "experiments/002/CURATION.md",
    "experiments/002/result-memo.md",
    "experiments/002/result-memo-dev.md",
    "experiments/002/freeze_expanded.json",
    "experiments/002/runs/",
    "experiments/002/audits/",  # frozen offline audits needed by reconcile_numbers.py
    "experiments/003a/",
    "experiments/003b/",
    "experiments/003c/",
    # Public-facing publication subset (not the whole private paper1 tree)
    "publication/paper1/REPRODUCE.md",
    "publication/paper1/manuscript/",
    "publication/paper1/tables/",
    "publication/paper1/figures/",
    "publication/paper1/archives/",
    "publication/paper1/analysis/rebuild.py",
    "publication/paper1/analysis/plot_figures.py",
    "publication/paper1/analysis/review_followup.py",
    "publication/paper1/docs/EVIDENCE.md",
    "publication/paper1/docs/DISCREPANCIES.md",
    "publication/paper1/docs/FIGURE_INDEX.md",
    "publication/paper1/docs/evidence_manifest.json",  # portable relative paths after rebuild fix
    # archive_inventory.json retains host-local notes — keep private-only.
]

# Never ship these even if they match a prefix (private / uncertain / excluded).
DENY_EXACT = {
    "todo.md",
    "research/agents/queue.json",
    "experiments/001/countries.txt",
    "experiments/001b/entities.jsonl",
    "experiments/002/entities.jsonl",
    "experiments/002/entities_expanded.jsonl",
    "publication/paper1/AI_PROVENANCE.md",
    "publication/paper1/RELEASE_AUDIT.md",
    "publication/paper1/RELEASE_QA.md",
    "publication/paper1/LICENSE_RELEASE.md",
    "publication/paper1/ARCHIVE_ERRATUM.md",
    "publication/paper1/HUMAN_LICENSE_DECISION.md",
    "publication/paper1/HANDOFF.md",
}

DENY_PREFIXES = {
    "publication/paper1/release/",
    "publication/paper1/drafts/",
    "experiments/002/expansion/",
    "artifacts/",
    ".venv/",
}

DENY_NAME_PARTS = {
    ".venv",
    ".pytest_cache",
    "__pycache__",
    ".ruff_cache",
    ".DS_Store",
    ".env",
    ".git",
}

DENY_SUFFIXES = {".safetensors", ".pt", ".npz", ".pyc"}

WIKI_HOST_RE = re.compile(r"(?i)(?:https?://)?(?:[a-z]+\.)?wikipedia\.org\b")
ABS_PATH_RE = re.compile(r"/(?:Users|home)/[^\s\"'<>]+")
SESSION_ID_RE = re.compile(
    r"\b(?:E|W|R|C)-bc-[0-9a-f-]{8,}|\bW-744db628\b|\bbc-[0-9a-f-]{8,}\b",
    re.I,
)
TEXT_SUFFIXES = {
    ".md",
    ".txt",
    ".py",
    ".toml",
    ".json",
    ".jsonl",
    ".csv",
    ".tsv",
    ".yml",
    ".yaml",
    ".ini",
    ".cfg",
    ".bib",
    ".tex",
    ".sh",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git_output(*args: str, cwd: Path = ROOT) -> str:
    return subprocess.check_output(["git", *args], cwd=cwd, text=True).strip()


def tracked_files_at(commit: str) -> set[str]:
    out = git_output("ls-tree", "-r", "--name-only", commit)
    return {line for line in out.splitlines() if line}


def allowed_by_prefix(rel: str) -> bool:
    for p in ALLOW_PREFIXES:
        if p.endswith("/"):
            if rel == p[:-1] or rel.startswith(p):
                return True
        elif rel == p:
            return True
    return False


def denied(rel: str) -> bool:
    if rel in DENY_EXACT:
        return True
    for p in DENY_PREFIXES:
        if rel == p.rstrip("/") or rel.startswith(p):
            return True
    parts = set(Path(rel).parts)
    if parts & DENY_NAME_PARTS:
        return True
    if any(part.startswith(".env") for part in Path(rel).parts):
        return True
    if Path(rel).suffix in DENY_SUFFIXES:
        return True
    return False


def resolve_confined(src_root: Path, rel: str) -> Path | None:
    """Return real path if it is a regular file confined under src_root; else None."""
    raw = src_root / rel
    if raw.is_symlink():
        return None
    if not raw.exists() or not raw.is_file():
        return None
    try:
        real = raw.resolve(strict=True)
        root_real = src_root.resolve(strict=True)
    except FileNotFoundError:
        return None
    if root_real not in real.parents and real != root_real:
        return None
    if real.is_symlink():
        return None
    return real


def sanitize_text_for_candidate(text: str, source_root: Path, rel: str) -> str:
    """Portable scrub for the public candidate (abs paths; session ids outside manuscript)."""
    root = str(source_root.resolve())
    text = text.replace(root, "<repo>")
    text = ABS_PATH_RE.sub("<abs-path-redacted>", text)
    if not rel.startswith("publication/paper1/manuscript/"):
        text = SESSION_ID_RE.sub("<agent-session-redacted>", text)
    return text


def copy_regular_file(src: Path, dest: Path, source_root: Path, rel: str) -> bool:
    """Copy a regular file; sanitize text payloads. Returns True if sanitized."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() in TEXT_SUFFIXES or src.name in {
        "LICENSE",
        "NOTICE",
        "SHA256SUMS",
        "uv.lock",
    }:
        raw = src.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            shutil.copyfile(src, dest)
            shutil.copymode(src, dest)
            return False
        new = sanitize_text_for_candidate(text, source_root, rel)
        dest.write_text(new)
        shutil.copymode(src, dest)
        return new != text
    shutil.copyfile(src, dest)
    shutil.copymode(src, dest)
    return False


def write_002_release_entities(src_root: Path, dst_root: Path) -> dict:
    """Derive index-aligned redacted 002 entities for offline strata.

    Preserves original row order/indices (required by sealed pair donor_index fields).
    - expansion rows: field-level Wikidata CC0-oriented extract (no wikipedia hosts)
    - non-expansion rows: redacted index stubs (subject/answer/class/id only; URLs removed)
      with uncertain provenance — **not** under the Wikidata CC0 dedication
    Not identical to excluded originals; private archives are not mutated.
    """
    src = src_root / "experiments/002/entities_expanded.jsonl"
    rel = "experiments/002/entities_expanded.release_redacted.jsonl"
    dest = dst_root / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    n_exp = 0
    n_stub = 0
    with src.open() as fin, dest.open("w") as fout:
        for line in fin:
            obj = json.loads(line)
            url = str(obj.get("source_url") or "")
            host = (urlparse(url).hostname or "").lower()
            is_wiki = bool(WIKI_HOST_RE.search(url) or "wikipedia.org" in host)
            is_wd = host in {"www.wikidata.org", "wikidata.org"}
            out = {
                "id": obj.get("id"),
                "subject": obj.get("subject"),
                "answer": obj.get("answer"),
                "class": obj.get("class"),
                "expansion": bool(obj.get("expansion")),
            }
            if obj.get("region") is not None:
                out["region"] = obj.get("region")
            if obj.get("expansion") is True and is_wd and not is_wiki:
                out["source_url"] = obj.get("source_url")
                out["license_basis"] = "wikidata_structured_data_cc0_field_extract"
                n_exp += 1
            else:
                # Index-alignment stub: no wikipedia URL / article text fields
                out["source_url"] = None
                out["license_basis"] = (
                    "redacted_index_stub_uncertain_provenance_not_cc0"
                )
                n_stub += 1
            # Refuse to emit wikipedia hosts even if misclassified
            blob = json.dumps(out, ensure_ascii=False)
            if WIKI_HOST_RE.search(blob):
                raise SystemExit("wikipedia host leaked into redacted 002 extract")
            fout.write(blob + "\n")
    return {
        "path": rel,
        "rows_total": n_exp + n_stub,
        "wikidata_expansion_rows": n_exp,
        "redacted_index_stubs": n_stub,
        "identity_claim": "derived_redacted_index_aligned_not_identical_to_excluded_originals",
    }


def scan_tree_for_leaks(root: Path) -> dict:
    """Content scan beyond source_url host counts.

    Wikipedia mentions in manuscript/license prose are expected; wikipedia hosts inside
    JSON/JSONL/CSV data payloads are treated as quarantine failures.
    Session ids in manuscript AI disclosure are allowed; elsewhere they are flagged.
    Absolute local paths are always flagged.
    """
    wiki_data_hits: list[str] = []
    wiki_prose_hits: list[str] = []
    abs_hits: list[str] = []
    session_hits: list[str] = []
    symlink_hits: list[str] = []
    data_suffixes = {".json", ".jsonl", ".csv", ".tsv"}
    for path in root.rglob("*"):
        rel = str(path.relative_to(root)).replace("\\", "/")
        if ".git" in path.parts:
            continue
        if path.is_symlink():
            symlink_hits.append(rel)
            continue
        if not path.is_file():
            continue
        if path.suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg", ".svg", ".bin"}:
            continue
        if path.stat().st_size > 8_000_000:
            continue
        try:
            text = path.read_text(errors="replace")
        except Exception:
            continue
        if WIKI_HOST_RE.search(text):
            if path.suffix.lower() in data_suffixes:
                wiki_data_hits.append(rel)
            else:
                wiki_prose_hits.append(rel)
        if ABS_PATH_RE.search(text):
            abs_hits.append(rel)
        if SESSION_ID_RE.search(text):
            if not rel.startswith("publication/paper1/manuscript/"):
                session_hits.append(rel)
    return {
        "wikipedia_in_data_files": wiki_data_hits,
        "wikipedia_in_prose_files": wiki_prose_hits,
        "absolute_local_path_files": abs_hits,
        "session_id_files_outside_manuscript": session_hits,
        "symlink_files": symlink_hits,
    }


def write_sums(dst_root: Path) -> Path:
    lines: list[str] = []
    for path in sorted(dst_root.rglob("*")):
        if not path.is_file() or ".git" in path.parts:
            continue
        if path.name == "SHA256SUMS":
            continue
        rel = str(path.relative_to(dst_root)).replace("\\", "/")
        lines.append(f"{sha256_file(path)}  {rel}")
    out = dst_root / "SHA256SUMS"
    out.write_text("\n".join(lines) + "\n")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--out",
        type=Path,
        default=ROOT.parent / "llm-research-private-rc",
        help="Destination directory for the private release candidate",
    )
    ap.add_argument(
        "--source-commit",
        default="HEAD",
        help="Pinned source commit for the tracked-file allowlist (default HEAD)",
    )
    ap.add_argument(
        "--force-empty",
        action="store_true",
        help="If set, delete destination only when it looks like a prior candidate "
        "(has PRIVATE_RELEASE_CANDIDATE.md or is empty). Never deletes arbitrary paths.",
    )
    ap.add_argument("--no-fresh-git", action="store_true")
    args = ap.parse_args()
    out: Path = args.out.resolve()
    fresh = not args.no_fresh_git
    source_commit = git_output("rev-parse", args.source_commit)

    if out.exists():
        marker = out / "PRIVATE_RELEASE_CANDIDATE.md"
        is_empty = out.is_dir() and not any(out.iterdir())
        looks_like_rc = marker.is_file() or (out / "SHA256SUMS").is_file()
        if not args.force_empty:
            raise SystemExit(
                f"Refusing to write into existing path {out}. "
                "Pass --force-empty only for a prior candidate or empty dir."
            )
        if not (is_empty or looks_like_rc):
            raise SystemExit(
                f"Refusing recursive delete of {out}: not empty and not a prior "
                "release candidate (missing PRIVATE_RELEASE_CANDIDATE.md/SHA256SUMS)."
            )
        shutil.rmtree(out)

    out.mkdir(parents=True)

    tracked = tracked_files_at(source_commit)
    selected = sorted(
        rel for rel in tracked if allowed_by_prefix(rel) and not denied(rel)
    )

    copied: list[str] = []
    sanitized_files: list[str] = []
    skipped_symlink: list[str] = []
    missing_on_disk: list[str] = []
    for rel in selected:
        real = resolve_confined(ROOT, rel)
        if real is None:
            # Distinguish symlink vs missing checkout
            raw = ROOT / rel
            if raw.is_symlink() or (raw.exists() and not raw.is_file()):
                skipped_symlink.append(rel)
            else:
                missing_on_disk.append(rel)
            continue
        if copy_regular_file(real, out / rel, ROOT, rel):
            sanitized_files.append(rel)
        copied.append(rel)

    extract_meta = write_002_release_entities(ROOT, out)
    copied.append(extract_meta["path"])

    overlay = f"""# Private release candidate

Built: {datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
Pinned source commit: `{source_commit}`
Task: `PUB1-E-RELEASE-HARDEN-01`

This tree is a **private** sanitized snapshot with **fresh git history** and **no remotes**.
It is not a public remote. Do not push or change GitHub visibility without separate human authorization.

Licenses:
- Apache-2.0 — original code (`LICENSE`, `NOTICE`)
- CC BY 4.0 — eligible paper materials (`PAPER_LICENSE.md`)
- CC0 field extract — Wikidata-derived structured lists (`DATA_NOTICE.md`)
- Models — not vendored (`MODEL_NOTICE.md`)

Derived index-aligned redacted 002 entities: `{extract_meta["path"]}`
({extract_meta["rows_total"]} rows; {extract_meta["wikidata_expansion_rows"]} Wikidata field extracts;
{extract_meta["redacted_index_stubs"]} non-CC0 redacted index stubs without Wikipedia URLs).
**Not** identical to excluded originals; private archives unchanged.

Private audit metadata (gitleaks JSON, absolute build paths, session-heavy provenance audits)
is **not** shipped here; it remains on the private research tree under `publication/paper1/release/`.
"""
    (out / "PRIVATE_RELEASE_CANDIDATE.md").write_text(overlay)
    copied.append("PRIVATE_RELEASE_CANDIDATE.md")

    sums = write_sums(out)
    leaks = scan_tree_for_leaks(out)

    if fresh:
        subprocess.check_call(["git", "init"], cwd=out)
        subprocess.check_call(["git", "add", "-A"], cwd=out)
        env = os.environ.copy()
        env["GIT_AUTHOR_NAME"] = "Matt Lewis"
        env["GIT_AUTHOR_EMAIL"] = "release-candidate@local"
        env["GIT_COMMITTER_NAME"] = env["GIT_AUTHOR_NAME"]
        env["GIT_COMMITTER_EMAIL"] = env["GIT_AUTHOR_EMAIL"]
        subprocess.check_call(
            ["git", "commit", "-m", "Private sanitized release candidate (fresh history)"],
            cwd=out,
            env=env,
        )
        remotes = subprocess.check_output(["git", "remote"], cwd=out, text=True).strip()
        if remotes:
            raise SystemExit(f"unexpected remotes in candidate: {remotes}")

    file_count = len([p for p in out.rglob("*") if p.is_file() and ".git" not in p.parts])
    # Public meta (no absolute paths)
    public_meta = {
        "built_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pinned_source_commit": source_commit,
        "copied_tracked_files": len(copied) - 1,  # exclude overlay before extract nuance
        "file_count_excluding_git": file_count,
        "entities_002_redacted": extract_meta,
        "skipped_symlinks_or_nonregular": skipped_symlink,
        "missing_tracked_on_disk": missing_on_disk,
        "abs_path_sanitized_files": sanitized_files,
        "content_scan": {
            k: {"count": len(v), "samples": v[:20]} for k, v in leaks.items()
        },
        "fresh_git": fresh,
        "remotes": [],
        "force_empty_used": bool(args.force_empty),
    }
    (out / "CANDIDATE_BUILD_META.public.json").write_text(
        json.dumps(public_meta, indent=2) + "\n"
    )
    # refresh sums to include public meta
    sums = write_sums(out)

    # Private audit mirror (absolute paths OK) — stays on research tree only
    private_dir = ROOT / "publication/paper1/release"
    private_dir.mkdir(parents=True, exist_ok=True)
    private_meta = {
        **public_meta,
        "source_root": str(ROOT),
        "candidate_root": str(out),
        "sha256sums_path": str(sums),
        "allow_prefixes": ALLOW_PREFIXES,
        "deny_exact": sorted(DENY_EXACT),
        "deny_prefixes": sorted(DENY_PREFIXES),
        "content_scan_full": leaks,
    }
    (private_dir / "candidate_build_meta.json").write_text(
        json.dumps(private_meta, indent=2) + "\n"
    )
    shutil.copy2(sums, private_dir / "CANDIDATE_SHA256SUMS")
    (private_dir / "candidate_content_scan.json").write_text(
        json.dumps(leaks, indent=2) + "\n"
    )

    # Fail closed on data-plane wikipedia provenance, residual abs paths, session
    # ids outside manuscript, or symlinks.
    hard = (
        leaks["wikipedia_in_data_files"]
        or leaks["absolute_local_path_files"]
        or leaks["session_id_files_outside_manuscript"]
        or leaks["symlink_files"]
    )
    if hard:
        print(json.dumps(public_meta, indent=2))
        raise SystemExit(
            "Candidate content scan failed "
            "(data wikipedia / abs paths / session ids / symlinks). "
            f"wiki_data={leaks['wikipedia_in_data_files'][:10]} "
            f"abs={leaks['absolute_local_path_files'][:10]} "
            f"sessions={leaks['session_id_files_outside_manuscript'][:10]} "
            f"symlinks={leaks['symlink_files'][:10]}"
        )

    print(json.dumps(public_meta, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
