# 003a power / sample-size memo (post-expansion, pre-sealed)

**Date:** 2026-11-30 (America/Chicago)  
**Frozen triple:** −9 → −5 → −13  
**Pre-registered δ₀ (paired composed−direct):** 0.5 nats (DEV_APPROVAL)  
**Pre-registered rate NI margin:** 10 percentage points  
**Scenarios file:** `power_rate_ni_scenarios.json` (from `scripts/003a_rate_ni_power.py`)  
**Dependence pretest:** `dependence_pretest.json`

## Development variance (eligible n=16)

Paired-diff bootstrap 95% CI [−0.107, 0.240] ⇒ rough σ ≈ **0.35** nats; conservative σ×1.5 ≈ **0.53**.

| Target | Conservative n (80% / 90% @ δ₀=0.5, α=.05 two-sided) |
|---|---|
| Paired difference | ~9 / ~12 eligible pairs |

Observed mean paired diff ≈ 0.07 (<< δ₀). Detecting a **0.5-nat** mean difference is easy; rate NI remains the binding sample-size constraint.

## Rate noninferiority — planning assumptions

Paired rate difference (composed − direct); NI margin **0.10**; one-sided α=0.05.  
Normal approximation under equal rates: σ² ≈ π_discordant (McNemar-style). Development n=16 cannot estimate discordance; sensitivity spans π∈{0.15…0.50}, design effect ∈{1,1.5,2,3}, eligibility ∈{0.40,0.53,0.70}.

| Planning case | Power | π_disc | DE | elig | n_eligible | n_total_pairs | ≈test entities |
|---|---|---|---|---|---|---|---|
| **Recommended** | 90% | 0.30 | 2.0 | 0.53 | **505** | **952** | ~2114 |
| Conservative | 90% | 0.40 | 3.0 | 0.40 | 1014 | 2533 | ~5629 |

Full grid: `power_rate_ni_scenarios.json`.

## Dependence-aware sensitivity (pre-test, no patched outcomes)

| Structural finding | Implication |
|---|---|
| Unique endpoints across 2376 pairs | No shared-endpoint dependence |
| Region either-endpoint = giant component | Interaction cells are **not** independent units |
| Kish n_eff (donor/recip class) ≈ 14–16 | If ICC≈1, effective n collapses; treated as **upper-bound warning**, not a rewritten primary n |
| Structural DE proxy n/n_eff ≫ 3 | Not used to enlarge dataset; pairing policy (not scarcity) drives the giant component |

**Primary power inputs unchanged** (pair-level CI; DE∈{2,3} sensitivity). Cluster/rate schemes remain robustness at analyze time. Dataset **not** enlarged further.

## Expanded sealed capacity

| Item | Value |
|---|---|
| Dataset sha256 | `9e378278eaf005f0f71bf1e012482b1fc7d2d65542fd05f864f04bf6bfa4948b` |
| Total entities | **5801** (original 1312 + expansion 4489) |
| Test entities | **4752** (45 geographic classes) |
| Preassigned test pairs | **2376** |
| Cal / dev pairs (unchanged) | 393 / 131 |
| Expected eligible @0.53 | **~1259** |
| Expected eligible @0.40 | **~950** |

**Verdict:** capacity **meets recommended 90% planning**. Conservative cell residual risk unchanged. Label-dup ambiguity touches **4** pairs (kept; optional sensitivity drop — not a silent size change).

## Runtime estimate (local MPS, sequential A/B/C)

Development (~30 pairs) **~802 s**. Scale to ~1259 eligible ⇒ order **8–14 hours** sealed patched evaluation, plus eligibility screen and 300-cal map fit. Operational rail only.

## Gate

No sealed execution until `APPROVED_FREEZE.sealed_test_approved=true`. Keep false until human approval.
