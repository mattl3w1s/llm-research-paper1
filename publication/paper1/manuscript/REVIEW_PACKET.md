# Independent review packet (Track R) — second round

**For PUB1-R-REVIEW-02 after W submission of PUB1-W-REVIEW-01.** Fresh reviewer context required: separate from Track W, Track E, and the first Track R session that produced `reviewer_report.md`. Read-only: do not change data or the manuscript, and run no model inference or paid compute. Write findings to a **new** second-round report path specified by the coordinator (do not overwrite `reviewer_report.md`).

## Revisions under review

| Item | Reference |
|---|---|
| Paper revision | manuscript **v0.5**: the commit that last changed `publication/paper1/manuscript/paper.md` |
| Prior review | `publication/paper1/manuscript/reviewer_report.md` (major revision) |
| W responses | `publication/paper1/manuscript/response_matrix.md` |
| Claim map | `publication/paper1/manuscript/claim_matrix.md` (v0.5) |
| Evidence revision (pinned) | `track-e-review-followup-01` (E deliverable commit `3bd7b7e5c93a2f36aee4e538e71c2dea6ade6498`) |
| HANDOFF | `publication/paper1/HANDOFF.md` (includes PUB1-E-REVIEW-01 addendum) |
| Source | https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key |

## Materials

| Item | Location |
|---|---|
| Manuscript | `publication/paper1/manuscript/paper.md`; PDF `paper.pdf` (`mise run publication:pdf`) |
| Response matrix | `response_matrix.md` (point-by-point to M1–M7 and minors) |
| Claim → evidence map | `claim_matrix.md` |
| Number reconciliation | `analysis/reconcile_numbers.py` → `analysis/reconcile_numbers.json` |
| E review follow-up | `../analysis/review_followup/`, `../tables/review_followup_TABLES.md`, figures `fig_002_posthoc_*`, `fig_003b_raw_gain_sensitivity` |
| Writer post-hoc (003a NI) | `analysis/posthoc_003a.py` → `posthoc_003a.json` |
| Evidence package | `publication/paper1/{HANDOFF.md, docs/, tables/, figures/, analysis/recompute_*.json, REPRODUCE.md}` |

## Reproduce offline (no weights, no inference)

```bash
mise install && mise run setup
mise exec -- uv run pytest -q tests/test_review_followup.py
mise exec -- uv run python publication/paper1/analysis/review_followup.py
mise exec -- uv run python publication/paper1/manuscript/analysis/posthoc_003a.py
mise exec -- uv run python publication/paper1/manuscript/analysis/reconcile_numbers.py
mise run publication:pdf
```

Do not commit `publication:rebuild` metadata churn if you run it; restore with `git checkout -- publication/paper1` afterwards.

## Focus for second-round review

1. Verify each required fix in `reviewer_report.md` (“Required fixes”) is materially addressed in v0.5 without reintroducing overclaims.
2. Check that post-hoc strata/flips are labelled retrospective and not treated as causal proof of class or lexical mechanisms.
3. Confirm recipient-depth correction (M4) is consistent in paper, claim C23, and `literature_review.md`.
4. Confirm 003b raw-gain / common-null wording matches tables (M5).
5. Confirm $n_{cal}$ / rank disclosure for 002/003a/003b (M6).
6. Spot-check new numbers against `review_followup/report.json` (overlap, class strata, flip rates, raw-gain CIs).
7. Residual issues only: do not require new experiments where narrowing claims suffices.

## Out of scope

New experiments, data changes, manuscript edits, submission, and 003d. Stop for human publication decision after the second-round report.
