# Milestone 002 — development result memo (sealed test not run)

**Status:** Development complete; power gate **blocks confirmatory sealed test**  
**Date:** 2026-11-30 (America/Chicago)  
**Campaign:** `artifacts/causal/dev_1796066843664462000/`  
**Tracked:** `experiments/002/campaign/`, `dev_decision.json`, `power_memo.md`  
**Elapsed:** 708.3 s (budget 3600 s) after instrumentation repairs  
**Pins:** unchanged from 001/001b  

## Prior failed invocations (preserved)

1. `artifacts/causal/dev_1796064388767115000/` — naive per-offset extract too slow; aborted.  
2. `artifacts/causal/dev_1796065606881638000/` — patch-scoring all pairs × 9 layers too slow; aborted.  
Repairs: multi-offset cache; eligible-only selection scoring; shared shuffle maps; mid-run deadlines.

## Frozen layer pair

| Item | Value |
|---|---|
| Source → target offsets | **−5 → −13** |
| Block indices | qwen 23, smol 11 |
| Eligible dev pairs | 29 / 30 (rate 0.967) |
| Within-model mean / 95% | 26.49 / [22.85, 29.72] — **pass** |
| Primary contrast mean / 95% | 10.88 / [8.95, 12.75] |

All nine searched pairs passed within-model positive control on development.

## Power gate

Pre-registered δ₀ = **0.5 nats**. Conservative required eligible n for 80% power ≫ 31 preassigned test pairs. See `power_memo.md`.

**Decision:** Do **not** open sealed confirmatory test under current freeze. Await user choice: expand sealed set, explicitly exploratory underpowered run, or stop.

## Non-claims

Geometric 001b (−9/−9) ≠ this causal freeze (−5/−13). Development signal is not a sealed confirmatory result. No dark-memory / chaining / 003 work.
