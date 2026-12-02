# 003c curation manifest

## Scope
Preserve **capital-of** replication. Fresh Wikidata `P36` seats from admin/territorial classes largely distinct from 003a/003b primary yields.

## Exclusion
Block all of:
- `experiments/001/countries.txt`
- `experiments/001b/entities.jsonl`
- `experiments/002/entities.jsonl` + `entities_expanded.jsonl`
- `experiments/003a/entities.jsonl`
- `experiments/003b/entities.jsonl`
- donor/recipient/entity endpoints and answers from `experiments/{002,003a,003b}/runs/*/manifest.json`

Checks: entity `id`, subject (+ aliases) casefold, answer (+ aliases) casefold via `scripts/003c_overlap_check.py`.

## Policy
1. Prefer **answer-and-entity-disjoint** if ≥200 survivors.
2. Else keep **entity/subject-disjoint** with answer overlap **documented** (`curation_policy` in `exclusion_digest.json` / freeze). Do **not** silently change relation or weaken recovery thresholds.
3. Drop self-capitals; dedupe subjects casefold.

## Splits
Seed 42; class-balanced round-robin; 60% calibration / 20% development / 20% test; entity-disjoint. Map calibration uses ≤300 calibration indices. Dark-memory facts are single-subject; `unrelated_index` drawn within-split with different answer when possible.

## Provenance
Scripts: `scripts/curate_003c_entities.py`, `scripts/build_003c_freeze.py`, `scripts/003c_overlap_check.py`.  
Raw class digests: `experiments/003c/expansion/*.json` (`n` + sample only).  
Hashes: `exclusion_digest.json`, `freeze.json` `dataset_sha256`.

## Selection bias
Wikidata class availability and English labels bias toward certain countries/admin schemas. Report region/class counts; treat geography dependence in analysis.
