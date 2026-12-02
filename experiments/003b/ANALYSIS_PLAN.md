# 003b — pre-test analysis plan

Frozen before real-model development outcomes and before any patched test inspection.
Readiness corrections (post-49913fb) are reflected here.

## Map objects

| Object | Definition |
|---|---|
| **R_full** | Exact 002 Frobenius semi-orthogonal map `R = U @ Vt` (thin SVD; may include near-null orthogonal completion) |
| **r** | Numerical cross-covariance rank (`s_i > 1e-8 s_0`), capped by `min(d_in, d_out, n_cal−1)` |
| **R_r** | Calibration-supported `U[:, :r] @ Vt[:r, :]` — always its own condition |
| **R_k** | Truncation at nominal grid k ∈ {8,16,32,64,128} clipped to `1..r` |

`R_full` is the retention **denominator**, not a compression candidate. `R_r` qualifies only if `operator_rank(R_r) < operator_rank(R_full)`.

## Estimands (eligible pairs only)

For each pair, margin = log P(donor answer) − log P(recipient answer) under teacher-forced scoring (leading-space convention). Intervention gain = patched − clean margin.

| Name | Definition |
|---|---|
| Full primary | aligned(`R_full`) − mean(full shuffled maps) |
| Compressed primary | aligned(`R_k`) − mean(rank-matched shuffled maps at k) |
| Retention surplus | compressed_primary − **0.9** × full_primary |
| Within-recipient | within-Smol gain (positive control) |
| Common-null sensitivity | descriptive surplus using the same full-shuffle null on both sides |
| Random orthonormal / random projection of alignment | equal-information nulls at matched rank |
| Compressed − full | descriptive harm contrast |
| Flip rates | secondary only |

## Decision hierarchy

**Within-recipient positive control** (LB > 0) is required. Then:

1. **Full-map gate:** two-sided 95% LB of full primary > 0. Failure ⇒ **inconclusive** (unreliable denominator).  
2. **Compressed causal gate:** LB of compressed-vs-shuffled > 0. Failure ⇒ **fail_null_causal**.  
3. **Retention gate:** LB of retention surplus > 0. Failure ⇒ **fail_retention**.

Also require genuinely lower operator rank than `R_full`. Harm (descriptive): LB(compressed − full) > −0.5 nats.

**Taxonomy:** inconclusive (empty/compromised/unreliable full/failed positive control); fail_null_causal; fail_retention; qualified pass; pass_cluster_fragile.  
**Exploratory claim_mode** can never set `confirmatory_success=true`.

**Cluster robustness** (every essential gate): donor-region, recipient-region, shared-answer-component bootstraps + leave-one-group-out. Cannot upgrade a fail. Crossed interaction cells are not independent units. Pair-level primary retained.

## CI / alpha conventions

- Paired percentile bootstrap, **10,000** resamples, seed **42**.  
- Two-sided 95% intervals: **2.5th / 97.5th** percentiles.  
- Gates use the **two-sided LB** (2.5th) > 0 — **not** a one-sided α=0.05 LB (5th percentile).

## Rank selection (development only)

Among genuinely compressed ranks (`R_k` and eligible `R_r`) that pass all gates on development, select the **minimum** rank. If none pass ⇒ no confirmatory candidate; report full curve and stop for redesign/review. Freeze the selected rank before sealed test.

## Missingness and attrition

- Eligibility from clean two-candidate scores before patching.  
- Nonfinite patched scores ⇒ fail the run.  
- Attrition > 5% ⇒ compromise flag.  
- Empty eligible ⇒ inconclusive.

## Interface reporting

Separate **per-message latent payload** (`k × dtype_bytes + metadata`) from **static** encoder/decoder factors, means/scale, and dense baseline storage. Factorized encode/decode must match dense `R_k` within float64 tolerance. Report cross-covariance spectral energy separately from source-PCA explained variance and causal retention.

## Within-Smol positive control (mandatory)

Missing within control ⇒ inconclusive (never a pass). Construction matches 002: extract **donor-subject** activation with Smol at the target layer, patch into the **recipient** prompt; identity patch is a negative sanity check. See `CONVENTIONS.md`.

## Common-null sensitivity (descriptive)

`(G_k − S_full) − 0.9·(G_full − S_full)` from raw patched−clean gains and mean full-map shuffled gain. Do not apply `S_full` to already matched-null-adjusted primaries.

## Code

`platonic_swarm.dimreduce.stats.decide_rank_retention`, `select_rank_on_development`; maps in `rank_maps.py`; campaign in `dev.py`.


## Sealed single-rank plan (frozen after development)

- **Frozen compressed rank:** 299 (`R_r` numerical/supported). Grid ranks are not re-searched.
- **Baseline:** exact `R_full` (operator rank 1536 in development).
- **Primary surplus:** `D_i=(G_299−S_299)−0.9·(G_full−S_full)` with matched shuffle means.
- **Claim mode:** default exploratory for this freeze capacity; confirmatory only if separately authorized (`confirmatory_claim_authorized`) after powered capacity or accepted risk.
- **No test-patched inference** until `APPROVED_FREEZE.sealed_test_approved=true` with full binding.
- **Code:** `platonic_swarm.dimreduce.test.run_sealed_test`; CLI `--stage test`.
