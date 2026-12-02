# 003a dataset curation

**Status:** curated + test-expanded for sealed-prep (2026-11-30 America/Chicago)

## Relation and template
Same as 002: public unambiguous subject→capital facts; prompt `The capital of {subject} is`.

## Source
Wikidata SPARQL admin classes with `P36` capital; English labels.
- Initial pool: `P31/P279*` probes (`scripts/curate_003a_entities.py`); raw under `experiments/003a/expansion/`.
- Test expansion wave1: additional country admin dumps via `scripts/expand_003a_test_entities.py`.
- Test expansion wave2: multi-country `P17`+admin+`P36` SPARQL (rate-limited; retries), appended test-only.

## Filters
1. Hard exclusion via `scripts/003a_overlap_check.py` against 001/001b/002 (ids, subjects, answers) — **0 hits** post-expansion.
2. Drop self-capitals (`subject.casefold() == answer.casefold()`).
3. Expansion entities must not collide with existing cal/dev ids, subjects, or answers; within-expansion subject labels unique.
4. Preserve original calibration/development indices and pairs; rebuild **test pairs only** (seed 42) on the expanded test pool.

## Freeze
`freeze.json` kind `003a_v1_test_expanded` — cal/dev frozen from `003a_v1`; test expanded.  
Map fit: deterministic first **300** sorted calibration indices. Dev eval cap **30** pairs.  
Frozen layers: **−9 / −5 / −13**; scale **Frobenius**.

## Counts (post-expansion)

| Item | Count |
|---|---|
| Total entities | 5801 |
| Original entities | 1312 |
| Test-expansion entities | 4489 |
| Test entities | 4752 |
| Calibration / development / test pairs | 393 / 131 / **2376** |
| Test geographic classes | 45 |
| Dataset sha256 | `9e378278eaf005f0f71bf1e012482b1fc7d2d65542fd05f864f04bf6bfa4948b` |

See `exclusion_digest.json` and `prep_validation.json`.

## Known label ambiguities (pre-existing, not expansion)
20 subject-label duplicate groups exist in the original 1312 (distinct Wikidata Q-ids, same English label, mostly Norwegian/Swedish municipalities). Expansion introduced **0** additional subject-label collisions. Pair construction uses entity indices/ids, not labels alone. **4** test pairs touch these entities — kept in primary analysis; optional sensitivity drop documented in `dependence_pretest.json` (not a silent size change). No `answer_aliases` / `subject_aliases` fields populated; two-choice scoring uses primary answer strings.
