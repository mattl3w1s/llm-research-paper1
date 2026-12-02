"""Append fresh test-only capital entities; preserve existing cal/dev indices."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path.cwd()
ENTITIES = ROOT / "experiments/003a/entities.jsonl"
FREEZE = ROOT / "experiments/003a/freeze.json"
RAW_DIR = ROOT / "experiments/003a/expansion"
UA = "llm-research-003a-expand/0.1"

# Geographically diverse admin classes not saturated in current 003a pool / 002.
QUERIES = {
    "ch": "wd:Q70208",  # municipality of Switzerland
    "dk": "wd:Q217763",  # municipality of Denmark
    "fi": "wd:Q856076",  # municipality of Finland
    "ie": "wd:Q36747",  #? may fail — county of Ireland use Q17302705
    "cz": "wd:Q5153359",  # municipality of Czech Republic
    "hu": "wd:Q2590631",  # municipality of Hungary
    "ro": "wd:Q640364",  # commune of Romania
    "gr": "wd:Q13405448",  # municipal unit of Greece / municipality
    "tr": "wd:Q815366",  # district of Turkey
    "ar": "wd:Q17341027",  # municipality of Argentina
    "cl": "wd:Q211911",  # commune of Chile
    "co": "wd:Q2555896",  # municipality of Colombia
    "ph": "wd:Q24764",  # city of the Philippines
    "th": "wd:Q15253706",  # municipality of Thailand? 
    "id": "wd:Q3191695",  # kota/kabupaten Indonesia — regency
    "nz": "wd:Q11650568",  # territorial authority of NZ
    "za": "wd:Q1500352",  # local municipality of South Africa
    "au": "wd:Q515718",  # local government area of Australia
}


def sparql(query: str) -> dict:
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode(
        {"query": query, "format": "json"}
    )
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode())


def fetch(code: str, class_qid: str, limit: int = 6000) -> list[dict]:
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
        if el.startswith("Q") or cl.startswith("Q"):
            continue
        if len(el.strip()) < 2 or len(cl.strip()) < 2:
            continue
        if el.casefold() == cl.casefold():
            continue  # drop self-capitals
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
                "expansion": True,
                "test_only_expansion": True,
            }
        )
    return rows


def make_pairs(indices, entities, rng):
    remaining = list(indices)
    rng.shuffle(remaining)
    pairs = []
    used = set()
    pool = list(remaining)
    i = 0
    while i < len(pool):
        d = pool[i]
        i += 1
        if d in used:
            continue
        recip = None
        for j in range(i, len(pool)):
            r = pool[j]
            if r in used or r == d:
                continue
            if entities[r]["answer"].casefold() == entities[d]["answer"].casefold():
                continue
            recip = r
            break
        if recip is None:
            continue
        used.add(d)
        used.add(recip)
        unrelated = None
        for r in pool:
            if r in used:
                continue
            if entities[r]["answer"].casefold() in {
                entities[d]["answer"].casefold(),
                entities[recip]["answer"].casefold(),
            }:
                continue
            unrelated = r
            break
        pairs.append(
            {
                "donor_index": int(d),
                "recipient_index": int(recip),
                "donor_id": entities[d]["id"],
                "recipient_id": entities[recip]["id"],
                "donor_answer": entities[d]["answer"],
                "recipient_answer": entities[recip]["answer"],
                "unrelated_index": int(unrelated) if unrelated is not None else None,
            }
        )
    return pairs


def main():
    spec = importlib.util.spec_from_file_location(
        "overlap", ROOT / "scripts/003a_overlap_check.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    existing = [json.loads(l) for l in ENTITIES.read_text().splitlines() if l.strip()]
    freeze = json.loads(FREEZE.read_text())
    cal = list(freeze["calibration_indices"])
    dev = list(freeze["development_indices"])
    old_test = list(freeze["test_indices"])
    # Preserve entity objects at old indices
    assert freeze["frozen_layer_triple"] == {
        "a_offset": -9,
        "b_offset": -5,
        "c_offset": -13,
    }

    # Block against priors + current file contents
    blocked = mod.prior_blocked_sets(ROOT)
    for row in existing:
        blocked["ids"].add(row["id"])
        blocked["subjects"].add(row["subject"].casefold())
        blocked["answers"].add(row["answer"].casefold())

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    new_rows = []
    for code, qid in QUERIES.items():
        try:
            rows = fetch(code, qid)
            (RAW_DIR / f"{code}_admin.json").write_text(
                json.dumps({"n": len(rows), "sample": rows[:2]}, indent=2)
            )
            print(code, len(rows), flush=True)
            new_rows.extend(rows)
            time.sleep(1.2)
        except Exception as exc:
            print(code, "FAILED", repr(exc), flush=True)
            time.sleep(2)

    kept = []
    seen = set(blocked["ids"])
    for row in new_rows:
        if row["id"] in seen:
            continue
        if row["subject"].casefold() in blocked["subjects"]:
            continue
        if row["answer"].casefold() in blocked["answers"]:
            continue
        seen.add(row["id"])
        blocked["subjects"].add(row["subject"].casefold())
        blocked["answers"].add(row["answer"].casefold())
        kept.append(row)

    kept.sort(key=lambda r: r["id"])
    print("new kept", len(kept), flush=True)

    combined = existing + kept
    # New test indices = old test + new entity indices
    n_old = len(existing)
    new_test = old_test + list(range(n_old, n_old + len(kept)))
    assert set(cal) & set(dev) == set()
    assert set(cal) & set(new_test) == set()
    assert set(dev) & set(new_test) == set()
    assert len(cal) + len(dev) + len(new_test) == len(combined)

    ENTITIES.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in combined))
    ds_sha = hashlib.sha256(ENTITIES.read_bytes()).hexdigest()

    rng = np.random.default_rng(42 + 3)
    test_pairs = make_pairs(new_test, combined, rng)
    # Preserve original calibration/development pairs verbatim (indices unchanged)
    freeze_out = dict(freeze)
    freeze_out["kind"] = "003a_v1_test_expanded"
    freeze_out["dataset_sha256"] = ds_sha
    freeze_out["n_entities"] = len(combined)
    freeze_out["n_original_entities"] = n_old
    freeze_out["n_test_expansion_entities"] = len(kept)
    freeze_out["test_indices"] = new_test
    freeze_out["pair_counts"] = {
        "calibration": len(freeze["pairs"]["calibration"]),
        "development": len(freeze["pairs"]["development"]),
        "test": len(test_pairs),
    }
    freeze_out["pairs"] = {
        "calibration": freeze["pairs"]["calibration"],
        "development": freeze["pairs"]["development"],
        "test": test_pairs,
    }
    freeze_out["split_policy"] = (
        "cal/dev indices frozen from 003a_v1; test expanded with fresh disjoint entities; "
        "seed-42 pair rebuild on expanded test only"
    )
    freeze_out["map_calibration_n"] = 300
    freeze_out["scale_convention"] = "frobenius"
    freeze_out["notes"] = (
        freeze.get("notes", "")
        + " Test expansion for rate-NI power; no retune of layers/maps; no test outcome inspection."
    )
    FREEZE.write_text(json.dumps(freeze_out, indent=2) + "\n")

    # Overlap check on full file
    hits = mod.check_candidate(ENTITIES, mod.prior_blocked_sets(ROOT))
    # Existing 003a entities are fine to "overlap" themselves — check only new ids against priors
    prior = mod.prior_blocked_sets(ROOT)
    new_hits = []
    for row in kept:
        reasons = []
        if row["id"] in prior["ids"]:
            reasons.append("id")
        if row["subject"].casefold() in prior["subjects"]:
            reasons.append("subject")
        if row["answer"].casefold() in prior["answers"]:
            reasons.append("answer")
        if reasons:
            new_hits.append({"id": row["id"], "reasons": reasons})
    if new_hits:
        raise SystemExit(f"New entities overlap priors: {new_hits[:10]}")

    from collections import Counter

    print(
        json.dumps(
            {
                "n_combined": len(combined),
                "n_new": len(kept),
                "n_test_entities": len(new_test),
                "n_test_pairs": len(test_pairs),
                "sha256": ds_sha,
                "new_by_class": dict(Counter(r["class"] for r in kept)),
                "test_by_class": dict(
                    Counter(combined[i]["class"] for i in new_test)
                ),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
