# Response matrix — Track R review → manuscript v0.5 (PUB1-W-REVIEW-01)

**Review:** `reviewer_report.md` (major revision; 2026-12-01).  
**Manuscript:** `paper.md` v0.5.  
**Pinned evidence:** `track-e-review-followup-01` (E deliverable commit `3bd7b7e5c93a2f36aee4e538e71c2dea6ade6498`).  
**Constraints:** offline writing only; no inference; no public submission.

Post-hoc numerical values below are taken from `publication/paper1/analysis/review_followup/` / `tables/review_followup_TABLES.md` unless marked otherwise. Frozen sealed decisions are unchanged.

## Major concerns

| ID | Reviewer concern | Response | Where |
|---|---|---|---|
| M1 | Most 002 “facts” are name-copy items; “factual transfer” overclaims | Reported subject–answer overlap rates for 002 eligible donors/recipients (0.830 / 0.821), expansion (0.800), and 003a/b/c entity lists (0.586 / 0.516 / 0.436). Stratified Δ by donor overlap. Narrowed framing from factual recall to subject-state / capital-of template transfer; title and abstract revised. Added Limitations + claim-matrix qualifications. Optional non-overlap experiment listed under Future work (not authorised). | Abstract; §1; §5.2; §8; title; `claim_matrix.md` |
| M2 | Answer-specific contrast mostly class-level | Added same- vs cross-class Δ, France-exclusion, Spanish-only, per-donor-class signs, and aligned−unrelated by unrelated-subject class (all labelled retrospective/post-hoc). Stated entity-level specificity is **not** established; replaced “answer-specific” with “correspondence-specific relative to shuffled maps”. Distinguished class/lexical hypotheses from causal proof. 003a same-class n=91 noted as uninformative; 003b held-out same-class n=13 reported descriptively. | Abstract; §1; §5.2; Fig. posthoc strata; §7.1; §7.3; claims C4/C25–C27 |
| M3 | Flip rates lack control baselines; weak positive control | Added control flip rows to 002/003a tables (aligned/within/shuffled≈/mean/norm/unrelated). Stated specific excess ≈5.3 pp (002) and ≈1 pp (003a). Added within−aligned (−0.059 [−0.189, 0.070]) and within-vs-shuffled (1.327). Cited source self-swap median 55% for contrast (different endpoint). Table 7 updated. | §5.2 Table 4; §5.3 Table 5; §6 Table 7 |
| M4 | Depth comparison used donor instead of recipient | Corrected everywhere to recipient depth: SmolLM2 11/24 (≈46–50%) in 002/003b/c; OLMo 3/16 (≈19–25%) in 003a. Removed “grid never sampled the band.” Softened H1. Fixed `literature_review.md`. | §4; Table 7; §8; C23; H1; literature review |
| M5 | 003b text contradicted table on low-rank loss | Rewrote §5.4: lead with raw $G_k-G_{full}$ (intervals exclude 0 at ranks 8–128); note common-null surplus UBs < 0 at 8/16/64/128; clarify matched-null “includes 0” is not evidence of no loss. Split Table 6 into development vs held-out; added held-out raw-gain and matched-shuffle intervals. Added Fig. raw-gain sensitivity. | §5.4; Tables 6–6b; Fig. |
| M6 | Rank deficiency only discussed for 003b | Extended §3.1: 002 $n_{cal}=184$, rank 183; 003a $n_{cal}=300$ (≤299, rank not archived); 003b rank 299. Clarified every full map includes unidentified completion; shuffled maps share it. Table 2 now states split units and $n_{cal}$/rank. | §3.1; Table 2; C15/C28 |
| M7 | “Replicates in direction” overstates shared evidence | Rewrote abstract opening and §7.1 to the narrowed shared claim (mapped ≻ shuffled correspondence). Composition bullet now notes both rates near control flip floor. | Abstract; §6; §7.1 |

## Minor concerns

| # | Concern | Response | Where |
|---|---|---|---|
| 1 | Identity not exactly zero | Corrected §3.2: 002 identity max-abs 0.102 from archived rows; 003a 79% nonzero (SD 0.013, max 0.047) from E follow-up. | §3.2; §5.3 |
| 2 | 002 code change between freeze and run | Disclosed git `286fac5` (dataset loader) 23 s after freeze `19cb60a`. | §3.5 |
| 3 | Length confound | Reported corr(clean margin, len diff)=−0.44; corr(Δ, len diff)=+0.16; mean clean margin −18.4 nats. Descriptive only. | §5.2 |
| 4 | Δ distribution | Mean 1.386, median 0.915, frac>0 0.608. | §5.2 |
| 5 | Independence | Stated each 002/003a entity appears in ≤1 eligible pair/role. | §3.4 |
| 6 | 003a unrelated null | Mean 1.89 over 1,834 non-null rows; one null noted. | §5.3 |
| 7 | Storage U/V label | Left to Track E (cosmetic); not a prose blocker. | — |
| 8 | Table 3 mixed 003b cells | Summary Table 3 wording clarified; 003b detail split into two tables. | Table 3; §5.4 |
| 9 | “Broader null suite than source” | Softened contribution wording. | §1 |
| 10 | 003a provenance | Cited `checkpoint_identity.json` (hashes, `map_calibration_n`). | §3.5 |

## Required-fix checklist (reviewer §)

1. Overlap + stratify + qualify “factual” — **done** (M1).  
2. Same-/cross-class + narrow “answer-specific” — **done** (M2).  
3. Control flips + within-model contrast — **done** (M3).  
4. Recipient depth everywhere — **done** (M4).  
5. 003b low-rank / raw-gain lead — **done** (M5).  
6. $n_{cal}$ and map rank per study — **done** (M6).  
7. Abstract / §7.1 narrowed — **done** (M7).  
8. Minors 1–4 — **done**.

## Author questions (brief)

1. Non-overlap + harder foil eligibility fraction: not recomputed beyond E overlap/eligibility-by-overlap rates; optional experiment remains unauthorised.  
2. French-class anomaly: reported (within-class FR mean 1.25); mechanism not claimed (tokenisation / naming / calibration composition remain hypotheses).  
3. Within-class contrast before review: not examined in sealed analyses; first appears in R review and E follow-up (retrospective).  
4. Donor-up vs recipient-down: still unavailable (margins only; HANDOFF blocker).  
5. 003a agreement on non-control-flip pairs: not computed in E package; not required for acceptance once rates are contextualised against control floor.

## Residual blockers (not W-resolvable)

- Per-candidate log-probabilities (needs authorised inference).  
- Human: 003b `ARCHIVE.md` audit line; authorship/venue/licence; Wikidata-derived release terms; whether 000 stays memo-only.  
- Optional new experiments listed by R (within-class shuffle; non-overlap set) — not authorised.
