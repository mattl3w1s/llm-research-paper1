"""Curate fresh 003b capital entities from Wikidata; exclude 001/001b/002/003a."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
OUT = ROOT / "experiments/003b/entities.jsonl"
RAW_DIR = ROOT / "experiments/003b/expansion"
UA = "llm-research-003b/0.1 (research curation; local)"

# Admin / territorial classes largely unused in 003a's successful country set
# (003a used it/nl/be/pt/se/no/at/br/jp/pl/ca/kr). Prefer distinct P36 seats.
QUERIES = {
    "fr_dept": "wd:Q6465",
    "de_district": "wd:Q106658",
    "es_muni": "wd:Q2074737",
    "mx_muni": "wd:Q1952852",
    "ch_muni": "wd:Q70208",
    "dk_muni": "wd:Q2177636",
    "fi_muni": "wd:Q856076",
    "ie_county": "wd:Q179872",
    "ro_commune": "wd:Q659103",
    "tr_district": "wd:Q1147395",
    "nz_ta": "wd:Q15063111",
    "za_muni": "wd:Q1500352",
    "id_regency": "wd:Q3191695",
    "pe_province": "wd:Q509686",
    "bo_province": "wd:Q1062593",
    "bg_muni": "wd:Q1906268",
    "vn_province": "wd:Q2824645",
    "cn_county": "wd:Q1289426",
    "pl_county": "wd:Q247073",
}


def sparql(query: str) -> dict:
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode(
        {"query": query, "format": "json"}
    )
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode())


def fetch_class(code: str, class_qid: str, limit: int = 8000) -> list[dict]:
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
        # Reject self-capitals (common for some commune schemas)
        if el.casefold() == cl.casefold() or eid == cid:
            continue
        rows.append(
            {
                "id": f"wikidata_{code}:{eid}",
                "subject": el,
                "prompt": f"The capital of {el} is",
                "answer": cl,
                "answer_aliases": [],
                "subject_aliases": [],
                "class": f"wikidata_{code}",
                "source_url": f"https://www.wikidata.org/wiki/{eid}",
                "capital_qid": cid,
                "expansion": True,
            }
        )
    return rows


def main():
    spec = importlib.util.spec_from_file_location(
        "overlap", ROOT / "scripts/003b_overlap_check.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    blocked = mod.prior_blocked_sets(ROOT)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    all_rows = []
    for code, qid in QUERIES.items():
        try:
            rows = fetch_class(code, qid)
            (RAW_DIR / f"{code}.json").write_text(
                json.dumps({"n": len(rows), "sample": rows[:3]}, indent=2) + "\n"
            )
            print(code, len(rows), flush=True)
            all_rows.extend(rows)
            time.sleep(1.2)
        except (TimeoutError, OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
            print(code, "FAILED", repr(exc), flush=True)
            time.sleep(2)

    by_id = {row["id"]: row for row in all_rows}
    # Also dedupe by subject casefold
    seen_subj = set()
    kept = []
    for row in sorted(by_id.values(), key=lambda r: r["id"]):
        if row["id"] in blocked["ids"]:
            continue
        if row["subject"].casefold() in blocked["subjects"]:
            continue
        if row["answer"].casefold() in blocked["answers"]:
            continue
        if row["subject"].casefold() in seen_subj:
            continue
        seen_subj.add(row["subject"].casefold())
        kept.append(row)

    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept))
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    print(
        json.dumps(
            {
                "n_fetched": len(all_rows),
                "n_kept": len(kept),
                "sha256": digest,
                "blocked_ids": len(blocked["ids"]),
                "blocked_subjects": len(blocked["subjects"]),
                "blocked_answers": len(blocked["answers"]),
                "out": str(OUT),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
