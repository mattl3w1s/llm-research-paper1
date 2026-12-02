# 001b dataset curation

**Date:** 2026-11-30 (America/Chicago)
**File:** `entities.jsonl`
**Count:** 294 unique entities
**sha256:** `f10763adab646988167bee5662bcc479e65957a540a01bccd6c7004cc4bed822`
**Prompt template (frozen):** `The capital of {name} is`
**Entity type:** subnational administrative divisions (not sovereign countries)

## Inclusion rules
- Public geographic names only (states, provinces, cantons, Länder, regions, prefectures, autonomous communities, union territories).
- One prompt per entity; stable `id` = `{class}:{name}`.
- Same template family as 001 (single factual capital-completion cue; final-prompt-token extraction).

## Exclusion / independence from pilot
- Entity class is **subnational**, not the 48-country sovereign list in `experiments/001/countries.txt`.
- Exact string overlap audit vs the 48 pilot country names: **0 matches**.
- Not a reshuffle or reuse of the pilot country list as the confirmatory set.

## Sources (public knowledge)
| Class | n | Source family |
|---|---:|---|
| us_state | 50 | US states |
| ca_province | 13 | Canadian provinces and territories |
| au_state | 8 | Australian states and territories |
| de_land | 16 | German Länder |
| ch_canton | 26 | Swiss cantons |
| it_region | 20 | Italian regions |
| es_community | 19 | Spanish autonomous communities and cities |
| br_state | 27 | Brazilian states and Federal District |
| mx_state | 32 | Mexican states and Mexico City |
| in_state | 36 | Indian states and union territories |
| jp_prefecture | 47 | Japanese prefectures |

## Duplicate / alias audit
- Unique entity display names: 294 / 294 (no duplicates).
- Capitals recorded in JSONL for documentation only; scorer uses prompts/ids, not capital strings.

## Split policy (locked in protocol)
Seed 42; entity-disjoint permutation; ~70% calibration / ~15% development / ~15% confirmatory test.
Development may be scored for diagnostics only; confirmatory test stays sealed until analysis freeze.
