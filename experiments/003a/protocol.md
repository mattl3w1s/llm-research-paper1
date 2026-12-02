# 003a — transitivity and scale conventions

**Status:** development complete; test expanded; sealed runner implemented. Sealed confirmatory **not** approved (`sealed_test_approved=false`).  
Frozen transform: **−9 → −5 → −13**, Frobenius, 300-cal map fit. Pre-test analysis plan: [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md). Power: [power_memo.md](power_memo.md). Dependence: [dependence_pretest.json](dependence_pretest.json).  
Runner: `mise run research:transitivity-test` (fail-closed); `research:transitivity-test-validate` for config-only checks.  
Depends on 002 sealed PASS (retained) with qualified offline audit. Geographic heterogeneity is a **separate** exploratory backlog; do not tune 003a using 002 confirmatory outcomes.

## Question
Do independently fitted maps A→B and B→C, when **mathematically composed**, preserve causal subject-token transfer into C compared with a direct A→C map fitted on the same calibration facts?

## Models
| Role | Model | Pin status |
|---|---|---|
| A (donor) | Qwen2.5-1.5B | Existing `models.lock.json` |
| B (intermediate) | SmolLM2-1.7B | Existing `models.lock.json` |
| C (recipient) | OLMo-2-0425-1B (`olmo` pin) | Pinned; see models.lock.json |

Direction primary: A→C direct vs composed A→B→C. Reverse and other permutations deferred.

## Data
Fresh capitals entities, entity-disjoint from all 001/001b/002 pools (see CURATION.md). Dataset sha256 `9e378278…a4948b` (5801 entities; **2376** test pairs after expansion; cal/dev indices preserved). Deterministic seed-42 splits; test pairs rebuilt on expanded test pool only. Construct disjoint donor/recipient pairs within each evaluation split; **identical eligible held-out pairs** for direct and composed conditions. Eligibility is fixed from clean (unpatched) two-candidate scoring on A and C (and B where within-model controls require it) **before** inspecting patched outcomes.

## Instrumentation
Reuse 002 subject-token residual hooks and teacher-forced continuation scoring. Document C’s layer module path before development. Fit centered Frobenius-scaled semi-orthogonal maps on calibration only (float64). **Composition** = affine composition of A→B and B→C maps (offsets + scales). Explicitly **not** a forward pass through B.

### Intermediate B coordinate
The B layer used when fitting A→B (target) must be the **same** layer used when fitting B→C (source), unless a predeclared and frozen justification says otherwise. Record exact block indices for A, B, C.

## Stages
1. **Smoke (authorized in prep):** synthetic three-width tiny models; composition identities; fail-closed real stages.
2. **Development (separately approved):** after pin/pull C; search relative-depth offsets on development only; freeze one layer triple + scale convention; within-model positive controls on C; estimate variance for power.
3. **Sealed test (separately approved):** one confirmatory campaign on frozen config; archive + audit.

## Conditions (same eligible pairs, recipient C, same patch site)
- Clean C; identity/self patch
- Within-C positive control (C donor→C recipient at frozen layer)
- Direct A→C mapped patch (primary direct)
- Composed A→B→C mapped patch (primary indirect)
- Shuffled-chain composition (shuffled calibration correspondence on AB and/or BC; ≥3 seeds, mean per pair)
- Unrelated subject / mean patch / norm-matched random controls (as in 002)
- Optional development-only: least-squares scale vs Frobenius vs unit scale

## Metrics and decision
For each pair, margin = log P(donor answer) − log P(recipient answer) under teacher-forced scoring (leading-space convention). Intervention gain = patched − clean margin.

| Estimand | Definition |
|---|---|
| Direct primary | aligned_direct − mean shuffled_chain (or shuffled direct maps — freeze one definition in development approval) |
| Composed primary | aligned_composed − mean shuffled_chain |
| Paired difference | composed_gain − direct_gain (same pairs) |
| Transfer rates | two-choice preference flip; optional greedy generation accuracy with predeclared alias handling and denominators |
| Ratio | composed/direct **only if** direct primary LB > 0 |

**Scientific transitivity success** requires within-C LB>0 **and** direct primary LB>0 **and** composed primary LB>0 **and** paired rate NI (LB > **−0.10**) **and** eligible n≥505 with attrition≤5%. Rate NI alone is not a success claim. Margin harm (paired-diff LB > **−0.5** nats) and cluster schemes are descriptive/robustness. Full hierarchy: [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md); code: `platonic_swarm.transitivity.stats.decide_sealed`.

## Uncertainty
Paired bootstrap (10,000 resamples, seed 42) remains primary. Predeclared robustness: donor/recipient region, region-interaction, and shared-answer-component cluster bootstraps of the rate difference; design-effect proxies; leave-one-region-out. Sensitivity cannot upgrade a primary fail. Interaction cells are not independent (giant region component — see dependence pretest).

## Power plan (after development, before sealed test)
1. Pre-register noninferiority margin (10pp on two-choice rate) and δ₀=0.5 nats — **done** (DEV_APPROVAL).
2. Estimate variance / eligibility on development — **done** (n=16; elig≈0.53 planning).
3. Compute required eligible n for 90% power with discordance/DE/eligibility sensitivity — **done** (`power_rate_ni_scenarios.json`; recommended 505 eligible / 952 pairs).
4. Expand held-out test pool — **done** (2376 test pairs; see power_memo).
5. Written analysis plan + power memo + explicit human approval before sealed test — **awaiting approval**.

## Budget (prep proposal)
Local MPS/CPU; $0; sequential model residency. Smoke ≤120 s. Development/test caps TBD at approval (operational rails only). No paid compute without separate approval.

## Deliverables
METHOD.md, protocol, approval request, proposed C, curation/exclusion checks, composition implementation + synthetic smoke/tests, later: freeze, power memo, campaign archive, audit, result memo (including nulls).

## Stop
Prep stops before pinning C or real inference. No automatic 003b/c.
