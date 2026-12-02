# 003b — low-rank interface retention (validated 002 direction)

**Status:** readiness corrections complete; synthetic smoke/validate authorized. Real-model development and sealed inference **not** approved (`development_approved=false`).  
**Depends on:** 002 sealed PASS (retained). 003a qualified confirmatory success is recorded but not a map source.  
**Handoff:** [003a_handoff.md](003a_handoff.md). Analysis: [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md). Power: [power_memo.md](power_memo.md).

## Question
How small can the transferred **latent interface** become (rank-k truncation of the calibration-only Frobenius map) while retaining causal utility relative to the full map, in the validated **002** Qwen→Smol direction (−5 → −13)?

This compresses **interface dimensionality**, not executable model parameters or memory footprint of the models themselves.

## Primary hypothesis
A low-rank interface at the **minimum** development-selected compressed rank (from the predeclared grid / supported map) retains ≥ **90%** of the full-map paired causal gain, conditional on a reliably positive full-map effect, a passing within-recipient positive control, and a positive compressed-vs-shuffled effect.

## Models and instrumentation
| Role | Model | Pin |
|---|---|---|
| Donor (source) | Qwen2.5-1.5B | `models.lock.json` `qwen` |
| Recipient (target) | SmolLM2-1.7B | `models.lock.json` `smol` |

Reuse exact revisions, subject-token residual hooks, teacher-forced continuation scoring, and Frobenius-scaled centered semi-orthogonal maps from 002. Frozen offsets: **source −5, target −13**. No layer retuning unless a justified deviation is separately approved.

### Reference methodology note
Original Plato's Key report used related activation-alignment and intervention ideas; this study verifies the **repository 002** convention (Frobenius scale, subject-token last-overlap index, two-candidate margins) and treats deviations from any external blog numbers as documented, not silently corrected. See 002 `METHOD.md`.

## Mathematical convention (primary)
**Map SVD truncation (primary):** Fit the exact 002 Frobenius alignment (`R_full = U @ Vt`). Numerical cross-covariance rank `r` uses relative singular-value tolerance. Calibration-supported `R_r = U[:, :r] @ Vt[:r, :]` is always a separate condition. Rank-k maps use `U[:, :k] @ Vt[:k, :]` with the same means and Frobenius scale. Factorized encode/decode via `(U_k, Vt_k)` must match dense `R_k`.

**Source activation PCA (secondary / exploratory):** PCA on centered source activations; fit reduced map; lift to ambient. Not primary unless prospectively redesignated before test.

**Rank grid (compression candidates):** 8, 16, 32, 64, 128 clipped to `[1, r]` — **excludes** `R_full`. Development selects the **minimum** genuinely compressed rank that passes all gates.

## Controls (same eligible pairs)
- `R_full` — retention denominator (not a compression candidate)
- `R_r` and `R_k` — compressed conditions
- Rank-matched shuffled calibration maps for each k (frozen seeds) and full-map shuffled controls
- Independent random orthonormal bases **and** random projection of the learned alignment at matched rank
- Unrelated-subject mapped patch; target calibration mean patch; norm-matched random vector
- Within-recipient positive control (Smol→Smol at frozen target layer; required gate)

Task-aware projection is secondary and only if fit exclusively on calibration with algorithm frozen before test.

## Data
Fresh capital entities, **entity-/subject-/answer-/alias-disjoint** from 001, 001b, 002, and 003a pools. Deterministic seed-42 60/20/20 splits. Disjoint donor/recipient pairs within splits; distinct answers. Eligibility from **unpatched** two-candidate scoring before any patched inspection. Geographic diversity retained; cluster imbalance and crossed donor/recipient dependence reported pre-test.

## Stages
1. **Smoke / validate (readiness):** synthetic known-rank maps, controls, retention taxonomy, min-rank selection, archive/audit, fail-closed approval.  
2. **Development (separate explicit approval):** real pinned models via `research:dimreduce-dev`; calibration-only map fit; development eligibility before patching; min passing compressed rank; no test inference.  
3. **Sealed test (separate approval):** one confirmatory campaign at frozen rank; archive + audit.

## Metrics and decision
See [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md). Primary estimands are paired causal margin gains (nats). Flip rates are **secondary** (002 sealed rate ~14%; 003a rates ~6% — absolute NI alone is uninformative here).

## Budget
Local MPS/CPU preferred; $0 in prep. No paid compute. Smoke ≤120 s. Dev/test caps set at approval. Sequential model residency.

## Deliverables (prep)
Protocol, analysis plan, curation/freeze, rank truncation + stats, power memo, mise tasks, synthetic tests, secondary-extensions note, development approval request. Stop before real-model development.

## Stop
No sealed 003b inference and no 003c in this assignment.


## Frozen sealed candidate
- Rank **299** (`R_r`); offsets −5→−13; Frobenius; 300 calibration entities; Qwen/Smol pins unchanged.
- Sealed runner: single-rank test-split evaluation; fail-closed without sealed approval binding.
- Capacity: confirmatory power infeasible at 173 test pairs under corrected primary surplus SD — prefer exploratory held-out unless expansion approved.
