# Milestone 002 — sealed confirmatory result memo

**Status:** PASS — support narrow causal transfer (geometry≠causation caveats remain)  
**Date:** 2026-11-30 (America/Chicago)  
**Campaign:** `artifacts/causal/test_1796069899836687000/` (elapsed **5814 s**)  
**Tracked:** `experiments/002/campaign_test/`, `freeze_expanded.json`, `power_memo.md`, `SEALED_TEST_APPROVAL.md`  
**Layer pair (frozen):** **−5 → −13** (qwen block 23 → smol block 11)  
**Direction:** Qwen → Smol only  

## Design

| Item | Value |
|---|---|
| Map | Centered Frobenius-scaled semi-orthogonal; fit on original calibration only |
| Expansion test | Wikidata admin capitals; 21574 new entities; eval first **4000**/10787 pairs |
| Eligible | **3769 / 4000** (rate 0.942) |
| δ₀ (power) | 0.5 nats; capacity adequate (see power memo) |
| Wall-clock | Operational only (72h rail); not an experimental factor |

## Primary decision (protocol)

| Criterion | Result |
|---|---|
| Within-model positive (mean>0, LB>0) | **PASS** — mean 7.23, 95% [7.04, 7.42] |
| Primary contrast LB>0 (aligned−shuffled) | **PASS** — mean **1.386**, 95% [1.255, 1.516] |
| Aligned gain LB>0 | **PASS** — mean 7.29, 95% [7.10, 7.48] |
| Aligned mean > unrelated / mean-patch / norm-random | **PASS** — 7.29 > 4.54 / 5.56 / 5.50 |

**Verdict:** **Support narrow causal transfer** on this sealed expansion (accessible capitals; two models; one relation).

## Descriptive

| Metric | Value |
|---|---:|
| Two-choice transfer rate (eligible) | 0.139 |
| Shuffled gain mean | 5.905 |
| Dev primary mean (same layers; not sealed) | 10.88 |

Sealed primary mean is smaller than development (selection optimism / new entity distribution) but remains clearly above δ₀ and shuffle.

## Limitations

- Narrow scope: capitals only; Qwen→Smol; subject-token patches ≠ general reasoning transfer.
- Two-choice rate modest; margin gains can move without flipping the argmax.
- Expansion labels from Wikidata; residual alias/noise possible despite filters.
- Raw per-pair manifest (~3MB) stays under `artifacts/` (gitignored); slim summary tracked.

## Next

003 extensions remain separately gated. No claim of dark memories, chaining, or coding transfer.
