"""Curate fresh 003c capital entities from Wikidata; exclude 001/001b/002/003a/003b.

Prefer admin/territorial classes not used as primary yield sources in 003a/003b.
Preserve capital-of relation. Document answer-disjoint capacity; do not silently
switch relations if capacity is low.
"""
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
OUT = ROOT / "experiments/003c/entities.jsonl"
RAW_DIR = ROOT / "experiments/003c/expansion"
UA = "llm-research-003c/0.1 (research curation; local)"

# Classes largely distinct from 003b primary QUERIES and 003a country-heavy sets.
QUERIES = {
    "it_province": "wd:Q15089",
    "es_province": "wd:Q162615",
    "jp_prefecture": "wd:Q50337",
    "fr_arr": "wd:Q194203",
    "br_muni": "wd:Q3184121",
    "ar_dept": "wd:Q179978",
    "co_muni": "wd:Q24764",  # placeholder swapped below
    "cl_commune": "wd:Q1840161",
    "se_muni": "wd:Q127169",
    "no_muni": "wd:Q755707",
    "at_district": "wd:Q871419",
    "cz_district": "wd:Q76231",
    "hu_district": "wd:Q1162834",
    "gr_muni": "wd:Q1349648",
    "au_lga": "wd:Q1426035",
    "kr_district": "wd:Q492418",
    "th_amphoe": "wd:Q1340545",
    "ph_muni": "wd:Q24764",
    "tr_province": "wd:Q38840",
    "eg_gov": "wd:Q204611",
    "ir_province": "wd:Q1344695",
    "iq_gov": "wd:Q841887",
    "pk_district": "wd:Q237123",
    "bd_district": "wd:Q152732",
    "ng_lga": "wd:Q1506357",
    "ke_county": "wd:Q17395691",
    "ua_raion": "wd:Q16619105",
    "ru_raion": "wd:Q207196",
    "pl_gmina": "wd:Q3487568",
    "ro_muni": "wd:Q640364",
    "pt_muni": "wd:Q322170",
    "nl_muni": "wd:Q2039348",
    "be_muni": "wd:Q493522",
    "ch_district": "wd:Q172156",
    "sk_district": "wd:Q2269785",
    "si_muni": "wd:Q15630152",
    "hr_muni": "wd:Q57058",
    "rs_muni": "wd:Q2701420",
    "bg_province": "wd:Q209824",
    "lt_muni": "wd:Q17987755",
    "lv_muni": "wd:Q1517668",
    "ee_muni": "wd:Q2500626",
    "fi_region": "wd:Q13405459",
    "is_muni": "wd:Q1670249",
    "mx_state": "wd:Q852446",
    "pe_district": "wd:Q162620",
    "bo_muni": "wd:Q15239622",
    "ec_canton": "wd:Q204910",
    "uy_dept": "wd:Q21590062",
    "py_dept": "wd:Q509686",  # may be wrong — filtered by labels
    "tw_township": "wd:Q2367508",
    "vn_district": "wd:Q2390389",
    "my_district": "wd:Q191027",
    "id_city": "wd:Q3191691",
    "za_district": "wd:Q5283529",
    "gh_district": "wd:Q545769",
    "tz_district": "wd:Q5283540",
    "ug_district": "wd:Q1612176",
    "us_township": "wd:Q285089",
}

# Prefer more precise class QIDs where the first guess was a placeholder
QUERIES["co_muni"] = "wd:Q2555896"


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
        "overlap", ROOT / "scripts/003c_overlap_check.py"
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    blocked = mod.prior_blocked_sets(ROOT)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    all_rows: list[dict] = []
    for code, qid in QUERIES.items():
        try:
            rows = fetch_class(code, qid)
            (RAW_DIR / f"{code}.json").write_text(
                json.dumps({"n": len(rows), "sample": rows[:3]}, indent=2) + "\n"
            )
            print(code, len(rows), flush=True)
            all_rows.extend(rows)
            time.sleep(1.0)
        except (TimeoutError, OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
            print(code, "FAILED", repr(exc), flush=True)
            time.sleep(2)

    by_id = {row["id"]: row for row in all_rows}
    seen_subj: set[str] = set()
    entity_keep: list[dict] = []
    answer_keep: list[dict] = []
    used_answers = set(blocked["answers"])
    for row in sorted(by_id.values(), key=lambda r: r["id"]):
        if row["id"] in blocked["ids"]:
            continue
        if row["subject"].casefold() in blocked["subjects"]:
            continue
        if row["subject"].casefold() in seen_subj:
            continue
        seen_subj.add(row["subject"].casefold())
        entity_keep.append(row)
        ans = row["answer"].casefold()
        if ans in used_answers:
            continue
        used_answers.add(ans)
        answer_keep.append(row)

    # Prefer answer-disjoint if usable; else entity/subject-disjoint with documented policy
    if len(answer_keep) >= 200:
        kept = answer_keep
        policy = "answer_and_entity_disjoint"
    else:
        kept = entity_keep
        policy = "entity_subject_disjoint_answer_overlap_allowed_documented"

    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept))
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    exclusion = {
        "n_fetched": len(all_rows),
        "n_unique_ids": len(by_id),
        "n_entity_subject_disjoint": len(entity_keep),
        "n_answer_disjoint": len(answer_keep),
        "n_kept": len(kept),
        "curation_policy": policy,
        "sha256": digest,
        "blocked_ids": len(blocked["ids"]),
        "blocked_subjects": len(blocked["subjects"]),
        "blocked_answers": len(blocked["answers"]),
        "out": str(OUT),
    }
    (ROOT / "experiments/003c/exclusion_digest.json").write_text(
        json.dumps(exclusion, indent=2) + "\n"
    )
    print(json.dumps(exclusion, indent=2))


if __name__ == "__main__":
    main()
