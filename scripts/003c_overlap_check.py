"""Fail if a candidate 003c entities.jsonl overlaps prior Track A exposures (incl. 003b)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def _load_jsonl(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text().splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def prior_blocked_sets(root: Path) -> dict[str, set[str]]:
    ids: set[str] = set()
    subjects: set[str] = set()
    answers: set[str] = set()

    def add_entity(row: dict, subject_key="subject", answer_key="answer", id_key="id"):
        if row.get(id_key):
            ids.add(str(row[id_key]))
        if row.get(subject_key):
            subjects.add(str(row[subject_key]).casefold())
        if row.get(answer_key):
            answers.add(str(row[answer_key]).casefold())
        for a in row.get("subject_aliases") or []:
            subjects.add(str(a).casefold())
        for a in row.get("answer_aliases") or []:
            answers.add(str(a).casefold())

    for rel in (
        "experiments/002/entities.jsonl",
        "experiments/002/entities_expanded.jsonl",
        "experiments/001b/entities.jsonl",
        "experiments/003a/entities.jsonl",
        "experiments/003b/entities.jsonl",
    ):
        path = root / rel
        if not path.is_file():
            continue
        for row in _load_jsonl(path):
            if "entity" in row and "subject" not in row:
                subjects.add(str(row["entity"]).casefold())
                if row.get("id"):
                    ids.add(str(row["id"]))
                if row.get("capital"):
                    answers.add(str(row["capital"]).casefold())
            else:
                add_entity(row)

    countries = root / "experiments/001/countries.txt"
    if countries.is_file():
        for line in countries.read_text().splitlines():
            if line.strip():
                subjects.add(line.strip().casefold())

    for runs_rel in (
        "experiments/002/runs",
        "experiments/003a/runs",
        "experiments/003b/runs",
    ):
        runs = root / runs_rel
        if not runs.is_dir():
            continue
        for man in runs.glob("*/manifest.json"):
            data = json.loads(man.read_text())
            for row in data.get("per_pair") or []:
                pair = row.get("pair") or {}
                for key in ("donor_id", "recipient_id", "entity_id"):
                    if pair.get(key):
                        ids.add(str(pair[key]))
                for key in ("donor_answer", "recipient_answer", "answer"):
                    if pair.get(key):
                        answers.add(str(pair[key]).casefold())

    return {"ids": ids, "subjects": subjects, "answers": answers}


def check_candidate(candidate: Path, blocked: dict[str, set[str]]) -> list[dict]:
    hits = []
    for row in _load_jsonl(candidate):
        eid = str(row.get("id", ""))
        subj = str(row.get("subject", "")).casefold()
        ans = str(row.get("answer", "")).casefold()
        reasons = []
        if eid and eid in blocked["ids"]:
            reasons.append("id")
        if subj and subj in blocked["subjects"]:
            reasons.append("subject")
        for a in row.get("subject_aliases") or []:
            if str(a).casefold() in blocked["subjects"]:
                reasons.append("subject_alias")
                break
        if ans and ans in blocked["answers"]:
            reasons.append("answer")
        for a in row.get("answer_aliases") or []:
            if str(a).casefold() in blocked["answers"]:
                reasons.append("answer_alias")
                break
        if reasons:
            hits.append({"id": eid, "subject": row.get("subject"), "reasons": sorted(set(reasons))})
    return hits


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--allow-answer-overlap", action="store_true")
    args = parser.parse_args()
    if not args.candidate.is_file():
        raise SystemExit(f"Missing candidate file: {args.candidate}")
    blocked = prior_blocked_sets(args.root)
    hits = check_candidate(args.candidate, blocked)
    if args.allow_answer_overlap:
        hits = [h for h in hits if set(h["reasons"]) - {"answer", "answer_alias"}]
    print(
        json.dumps(
            {
                "candidate": str(args.candidate),
                "blocked": {k: len(v) for k, v in blocked.items()},
                "n_hits": len(hits),
                "hits_sample": hits[:20],
                "allow_answer_overlap": args.allow_answer_overlap,
            },
            indent=2,
        )
    )
    if hits:
        raise SystemExit(f"Overlap check FAILED with {len(hits)} hits")


if __name__ == "__main__":
    main()
