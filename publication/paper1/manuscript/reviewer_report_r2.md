# Track R — second-round independent review (PUB1-R-REVIEW-02)

**Manuscript:** `paper.md` / `paper.pdf` **v0.5** (commit `7712205f2a1ef0199a5827b44152f12c5edb1936`).  
**Evidence revision (pinned):** `track-e-review-followup-01` (E deliverable `3bd7b7e5c93a2f36aee4e538e71c2dea6ade6498`).  
**Prior review (referenced only as the required-fix list):** `reviewer_report.md` (major revision; v0.4).  
**Author response:** `response_matrix.md`.  
**Reviewer:** fresh context (`R-bc-b0bed94a-d45a-544f-9a16-a2ba4aa32b3a`), separate from Track W, Track E, and the first Track R session. Date: 2026-12-01 (America/Chicago).  
**Constraints honoured:** offline only; no manuscript edits; no data/archive edits; no model inference; no paid compute; 003c held-out not opened. Prior reviewer conclusions were treated as a checklist to verify, not as established facts.

## Recommendation

**Accept as revised** for the offline scientific-review gate.

The v0.5 manuscript materially corrects every required item from the first-round “Required fixes” list. Headline numbers match the pinned evidence package under independent offline recomputation; framing now matches what the tests actually support (correspondence-specific contrast vs shuffled maps on a capital-of / subject-state template, not entity-level factual transfer). Residual issues below are disclosure, human-process, or optional-experiment items — they do **not** require another author revision cycle before a human publication decision.

**Confidence:** high that the required corrections are present and numerically grounded; medium-high that no material overclaim was reintroduced in the revised abstract, §5–§7, claim matrix, or literature note. Lower confidence only on items this session did not recompute (cluster intervals; full bibliography).

This report **stops for human publication decision**. It does not authorize public submission, venue choice, authorship finalization, or licence/release actions.

## What was reviewed independently

Pins confirmed on objects `7712205` (manuscript package) and `3bd7b7e` (E follow-up). Working tree review used current `main` after the queue claim (`346603d`), with `paper.md` byte-identical to `7712205`.

Offline checks run in this session (no weights, no inference):

| Check | Result |
|---|---|
| `pytest tests/test_review_followup.py -q` | 5 passed |
| `python publication/paper1/analysis/review_followup.py` | ok; regenerates `report.json` |
| `python …/manuscript/analysis/reconcile_numbers.py` | **76/76** manuscript numbers matched evidence |
| `python …/manuscript/analysis/posthoc_003a.py` | NI counterfactual reproduces (−0.061; LB −0.070) |
| `reviewer_checks/check_002_strata.py` | independent archive recompute of 002 Δ, flips, overlap, class strata |
| `reviewer_checks/check_misc.py` | length correlations, eligibility-by-overlap, 003b C−F, 003c overlap |
| PDF inspect (`pdfinfo`) | 25 pages; title matches v0.5 |

Primary 002 Δ from independent strata script: mean **1.3861658169355127**, bootstrap 95% **[1.255, 1.516]** (seed 42, 10k) — matches pinned `report.json` and the manuscript. Same-class / cross-class means match exactly; bootstrap third decimals can differ across seeds/scripts as expected.

Not recomputed here: cluster-bootstrap intervals (taken as audit-cited); full 47-entry bibliography beyond structural consistency with the response package; source page re-fetch (M4/M7 corrections checked against manuscript + literature note text only).

## Verification of required first-round fixes

| ID | Required fix | Verdict in v0.5 | Evidence of correction |
|---|---|---|---|
| M1 | Overlap rates; stratify; qualify “factual” | **Addressed** | Abstract + §5.2 report 0.830/0.821 eligible overlap, expansion 0.800, 003a/b/c 0.586/0.516/0.436; donor-overlap Δ 1.396 vs 1.340; title/abstract narrowed to subject-state / capital-of; Limitations + C25. “Factual transfer/recall” remain only as source description or **negated** claims. |
| M2 | Same-/cross-class + narrow “answer-specific” | **Addressed** | §5.2 + figures: cross 1.712 [1.559, 1.870]; same 0.364 [0.160, 0.575]; excl. FR −0.094 [−0.342, 0.161]; Spanish −0.003; per-class signs; aligned−unrelated by class. Explicitly **not** causal proof / not entity-level specificity. Zero hits for “answer-specific” in `paper.md`. C26–C27 labelled retrospective. |
| M3 | Control flip baselines + weak positive control | **Addressed** | Table 4/5 control flip rows; excess ≈5.3 pp (002) and ≈1 pp (003a); within−aligned −0.059 [−0.189, 0.070]; within-vs-shuffled 1.327; source self-swap 55% cited as different endpoint. Independent flip recomputes match (aligned 0.139, within 0.124, shuffled≈0.086, …). |
| M4 | Recipient depth everywhere | **Addressed** | §4, Table 7, Limitations, C23, `literature_review.md`: SmolLM2 **11/24** (≈46–50%); OLMo **3/16** (≈19–25%). “Grid never sampled the band” absent. H1 softened (003a already shallow with weak effects). Donor 82–86% retained only as non-coordinate aside. |
| M5 | 003b raw-gain / common-null honesty | **Addressed** | Dev table leads with raw $G_k-G_{full}$ (intervals exclude 0 at 8–128); common-null UBs <0 at 8/16/64/128 stated; matched-null “includes 0” not treated as no-loss. Held-out raw 2.802 vs 2.815 (−0.013); matched-null weakness disclosed. Fig. raw-gain sensitivity present. |
| M6 | $n_{\mathrm{cal}}$ / rank for every causal map | **Addressed** | §3.1 + Table 2: 002 **184/183**; 003a **300/≤299** (rank not archived); 003b **300/299**. Unidentified completion stated for every full map; shuffled maps share it. C15/C28 consistent. |
| M7 | Narrow abstract / §7.1 shared claim | **Addressed** | Abstract and §7.1 state mapped ≻ shuffled correspondence only; composition bullet notes both rates near control floor; §6 comparison paragraph matches the narrowed shared claim. |
| Minors 1–4 | Identity noise; 286fac5 disclosure; length; Δ distribution | **Addressed** | §3.2/§5.3 identity floor; §3.5 `286fac5` after freeze `19cb60a`; length corrs −0.44 / +0.16 and clean margin −18.4; Δ median 0.915, frac>0 0.608. |

Point-by-point `response_matrix.md` is consistent with the manuscript passages inspected; claim-matrix forbidden-claim list matches the observed hygiene (no reintroduction of entity-level proof language).

## Spot-checks against pinned evidence

| Quantity | Manuscript | Pinned / recomputed | Match |
|---|---|---|---|
| 002 n eligible/screened | 3,769 / 4,000 | 3769 / 4000 | yes |
| 002 Δ | 1.386 [1.255, 1.516] | 1.386165… [1.2555, 1.5161] | yes |
| Same-class excl. FR | −0.094 [−0.342, 0.161], n=600 | −0.09422…, n=600 | yes |
| Overlap donors/recipients | 0.830 / 0.821 | 0.82966 / 0.82117 | yes (reported to 3 dp) |
| 002 flips aligned/within/shuffled≈ | 0.139 / 0.124 / 0.086 | 0.13903 / 0.12444 / 0.08570 | yes |
| 002 n_cal / rank | 184 / 183 | 184 / 183 (`map_diagnostics`) | yes |
| 003b raw $G_8-G_{full}$ | −0.241 [−0.357, −0.127] | report −0.2407 [−0.3569, −0.1269] | yes |
| Reconcile harness | — | 76/76 | yes |

Post-hoc strata/flips are labelled retrospective / post hoc in prose, tables, claim modes, and Limitations, and are not used to overturn frozen decisions.

## Residual issues (non-blocking for this gate)

Scientific / evidence residuals already disclosed; **do not** require new experiments for acceptance of the revised claims:

1. **Per-candidate log-probabilities** still absent → donor-up vs recipient-down (H4) remains untestable offline.
2. **Cluster intervals** remain audit-cited; this round did not recompute them.
3. **003b `ARCHIVE.md` FAIL line** vs authoritative offline PASS still needs **human** confirmation (documented gap; not rewritten).
4. **Optional experiments** from round 1 (within-class shuffle; non-overlap verified set; harder foils) remain unauthorised — narrowing claims was the correct fix path.
5. **Cosmetic E item:** static encoder U/V storage label mismatch (not a prose blocker).
6. **Soft framing residual:** the title still contains “Replication.” The abstract and §6–§7 immediately scope this to a narrow directional shared claim; no further text change is required for this gate, but a human editor may still prefer a softer title word before public posting.
7. **Human publication blockers (outside R):** authorship/affiliations; venue; licence; Wikidata-derived release terms; whether 000 stays memo-only; public submission approval.

## What this review does *not* do

- Does not edit `paper.md` or evidence archives.
- Does not mark the queue task complete (coordinator only).
- Does not authorize inference, spending, or public dissemination.
- Does not treat Track C acceptance notes as scientific authority.

## Bottom line for the human

v0.5 is a satisfactory response to the major-revision review: the empirical package is reproducible offline under the pinned evidence revision, and the claims now fit the tests. **Publication (if any) is a human decision**, contingent on the residual process/legal items above—not on another Track R or Track W cycle for the issues listed as required fixes in round 1.
