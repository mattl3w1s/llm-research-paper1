# 003a pre-test analysis plan (sealed confirmatory)

**Date:** 2026-11-30 (America/Chicago)  
**Status:** finalized for sealed-test approval review. **Not authorized to execute.**  
**Frozen transform:** A/B/C offsets **−9 / −5 / −13**; scale **Frobenius**; map fit on first **300** sorted calibration entities; models pinned in `models.lock.json`.  
**Dataset:** `entities.jsonl` sha256 `9e378278eaf005f0f71bf1e012482b1fc7d2d65542fd05f864f04bf6bfa4948b` (5801 entities; 2376 test pairs).  
**Dependence pretest:** `dependence_pretest.json` (structural only; no patched outcomes).

## Primary estimands (identical eligible held-out pairs)

| Estimand | Definition |
|---|---|
| Direct primary | `direct_gain − mean(shuffled_direct × 3)` |
| Composed primary | `composed_gain − mean(shuffled_chain × 3)` |
| Paired margin difference | `composed_gain − direct_gain` |
| Two-choice transfer rates | Prefer donor answer over recipient under teacher-forced two-candidate scoring after patch (leading-space); same pairs for direct and composed |
| Paired rate difference | `composed_rate − direct_rate` |

Composition is mathematical A→B→C (affine composition of maps), **not** a forward pass through B.

## Eligibility (fixed before inspecting patched outcomes)

A pair is eligible iff clean (unpatched) two-candidate scoring on A and C prefers the true answer on both endpoints (and B where within-model controls require it), using the same rules as development. Eligibility is computed once on clean scores, persisted to `eligibility.jsonl`, and locked before any patched held-out outcome is inspected.

## Decision hierarchy (scientific transitivity success)

**CI convention:** paired bootstrap, **10,000** resamples, seed **42**, percentile method.
- **Two-sided 95%** intervals (causal gates, descriptive rate CI): **2.5th / 97.5th** percentiles.
- **One-sided 95% rate-NI lower bound** (α=0.05 decision): **5th** percentile of the bootstrap distribution of the paired rate difference — **not** the two-sided LB.
- Causal gates pass if two-sided LB > 0. Rate NI passes if one-sided LB > **−0.10**.

A **scientific transitivity success** claim requires **all** of:

1. Within-C positive control: mean > 0 and LB > 0  
2. Direct causal transfer: direct primary LB > 0  
3. Composed causal transfer: composed primary LB > 0  
4. Paired rate noninferiority: rate-difference one-sided LB > **−0.10**  
5. Eligible n ≥ planning floor **505**; attrition ≤ 5% of eligible; freeze/pin identity OK  

**Rate NI alone** (step 4 without 1–3) is **not** scientific transitivity success — report separately as `rate_ni_alone` if it occurs.  
**Do not** claim equivalence from nonsignificance or from a CI containing zero.

### Margin-harm reporting (descriptive; not a substitute for steps 1–4)

- Report whether paired margin-difference CI excludes large harm: LB > **−0.5** nats (δ₀)  
- Ratio composed/direct reported **only if** direct primary LB > 0  

### Status labels

| Status | Meaning |
|---|---|
| `pass` | Steps 1–5 all hold |
| `ni_fail` | Steps 1–3 and 5 hold; rate NI fails |
| `inconclusive` | Control / direct / composed causal gate fails, or compromised attrition / identity |
| `inconclusive_underpowered` | Causal gates hold but eligible n < 505 |

Implementation: `platonic_swarm.transitivity.stats.decide_sealed`.

## Primary confirmatory rate noninferiority

- **Null to reject for NI:** composed_rate − direct_rate ≤ **−0.10**  
- **Pass NI:** one-sided LB > **−0.10**  
- Pair-level bootstrap remains the **primary** interval (preserved for comparability with prep planning)

## Missing data

- Ineligible pairs excluded from primary estimands; report eligibility count and rate  
- Eligible pairs with scoring errors counted as attrition; if attrition > 5% of eligible, mark **compromised** and do not claim success  
- No imputation  

## Dependence and cluster-aware sensitivity (predeclared)

Structural pretest (`dependence_pretest.json`):

- **Endpoints unique** across 2376 test pairs (no shared-endpoint edges)  
- **Region either-endpoint** connectivity is a **giant component** (cross-region pairing) — do **not** treat donor×recipient interaction cells as independent sampling units  
- Effective class counts ≈ **14–16** (Kish); structural DE proxies are upper-bound warnings if ICC≈1  
- Shared answer identities across either role inventoried; answer-component graph nearly disconnected (giant fraction ≈ 0.001)  
- Leave-one-region-out **structural** remaining-n reported pre-test; outcome LOO at analyze time  
- 20 pre-existing subject-label duplicate groups (original pool); **4** test pairs touch them — **kept** in primary (distinct Q-ids); optional sensitivity drop documented, not silent shrink  
- No alias lists in jsonl; scoring uses primary answer strings  

**Robustness (cannot upgrade a primary fail to a pass):** extend the same donor/recipient/answer schemes to **within-C**, **direct primary**, **composed primary**, **paired margin difference**, and **rate NI**. Interaction-cell bootstrap remains descriptive only (giant-component limitation). Leave-one-region-out reported for each contrast.

Qualify a primary pass as **fragile** if an essential causal LB (>0) or rate-NI LB (> −0.10) fails under donor-region, recipient-region, or shared-answer schemes (interaction excluded from fragility).

## Controls (sealed runner)

Same eligible pairs, recipient C, frozen patch site: clean C; identity/self; within-C positive control; direct A→C; composed A→B→C; shuffled-direct ×3; shuffled-chain ×3; unrelated subject; mean patch; norm-matched random.

## What is frozen (do not retune)

Layer offsets −9/−5/−13; Frobenius; 300-cal map fit; prompt template; model pins; eligibility rules; controls set; δ₀=0.5 nats; NI margin 10pp; decision hierarchy above; cal/dev indices and pairs. No refit or layer search on test entities.
