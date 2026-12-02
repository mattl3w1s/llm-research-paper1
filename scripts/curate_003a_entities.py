"""Curate fresh 003a capital entities from Wikidata; exclude all 001/001b/002 exposures."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
OUT = ROOT / "experiments/003a/entities.jsonl"
RAW_DIR = ROOT / "experiments/003a/expansion"
UA = "llm-research-003a/0.1 (research curation; local)"

# Admin classes with P36 capitals — countries largely unused in 002 sealed pool.
QUERIES = {
    "it": "wd:Q747074",  # comune of Italy
    "nl": "wd:Q2039348",  # municipality of the Netherlands
    "be": "wd:Q493522",  # municipality of Belgium
    "pt": "wd:Q13217644",  # municipality of Portugal
    "se": "wd:Q127448",  # municipality of Sweden
    "no": "wd:Q755707",  # municipality of Norway
    "at": "wd:Q667509",  # municipality of Austria
    "br": "wd:Q3184121",  # municipality of Brazil
    "jp": "wd:Q1137833",  # city of Japan
    "pl": "wd:Q349376",  # urban municipality / gmina — may be sparse
    "ca": "wd:Q27676428",  # municipality in Canada (broad)
    "kr": "wd:Q2904885",  # city of South Korea
}


def sparql(query: str) -> dict:
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode(
        {"query": query, "format": "json"}
    )
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode())


def fetch_country(code: str, class_qid: str, limit: int = 8000) -> list[dict]:
    query = f"""
    SELECT ?entity ?entityLabel ?capital ?capitalLabel WHERE {{
      ?entity wdt:P31/wdt:P279* {class_qid} .
      ?entity wdt:P36 ?capital .
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }}
    LIMIT {limit}
    """
    data = sparql(query)
    rows = []
    for b in data["results"]["bindings"]:
        el = b["entityLabel"]["value"]
        cl = b["capitalLabel"]["value"]
        eid = b["entity"]["value"].rsplit("/", 1)[-1]
        cid = b["capital"]["value"].rsplit("/", 1)[-1]
        if el.startswith("Q") or cl.startswith("Q"):
            continue
        if len(el.strip()) < 2 or len(cl.strip()) < 2:
            continue
        rows.append(
            {
                "id": f"wikidata_{code}_admin:{eid}",
                "subject": el,
                "prompt": f"The capital of {el} is",
                "answer": cl,
                "answer_aliases": [],
                "subject_aliases": [],
                "class": f"wikidata_{code}_admin",
                "source_url": f"https://www.wikidata.org/wiki/{eid}",
                "capital_qid": cid,
                "expansion": True,
            }
        )
    return rows


def main():
    spec = importlib.util.spec_from_file_location(
        "overlap", ROOT / "scripts/003a_overlap_check.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    blocked = mod.prior_blocked_sets(ROOT)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    all_rows = []
    for code, qid in QUERIES.items():
        try:
            rows = fetch_country(code, qid)
            (RAW_DIR / f"{code}_admin.json").write_bytes(
                json.dumps({"n": len(rows), "sample": rows[:3]}, indent=2).encode()
            )
            print(code, len(rows), flush=True)
            all_rows.extend(rows)
            time.sleep(1.5)
        except Exception as exc:
            print(code, "FAILED", repr(exc), flush=True)
            time.sleep(2)

    by_id = {row["id"]: row for row in all_rows}
    kept = []
    for row in by_id.values():
        if row["id"] in blocked["ids"]:
            continue
        if row["subject"].casefold() in blocked["subjects"]:
            continue
        if row["answer"].casefold() in blocked["answers"]:
            continue
        kept.append(row)

    kept.sort(key=lambda r: r["id"])
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept))
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    print(
        json.dumps(
            {
                "n_kept": len(kept),
                "n_raw": len(by_id),
                "sha256": digest,
                "out": str(OUT),
                "by_class": {
                    c: sum(1 for r in kept if r["class"] == c)
                    for c in sorted({r["class"] for r in kept})
                },
            }
        )
    )


if __name__ == "__main__":
    main()
