# 003a development approval

**Date:** 2026-11-30 (America/Chicago)  
**Authorization:** user directed “Proceed with development” after OLMo pin + real smoke.  
**Not authorized:** sealed confirmatory test (requires separate freeze + power approval).

## Pre-registered before inspecting development patched outcomes

| Item | Choice |
|---|---|
| Scale convention (primary) | Frobenius (Plato's Key); LS/unit = descriptive only if time |
| Layer grid | offsets ∈ {−5, −9, −13} for A, B, C (27 triples); B layer shared for A→B target and B→C source |
| Selection | Among triples with within-C positive control pass (mean>0 & LB>0) **and** direct primary mean>0 on eligible dev pairs, choose max mean **composed primary**; ties → lexicographic (a_off, b_off, c_off) |
| Direct primary | `direct_gain − mean(shuffled_direct×3)` |
| Composed primary | `composed_gain − mean(shuffled_chain×3)` |
| Paired difference | `composed_gain − direct_gain` (same pairs) |
| Noninferiority (rate, candidate) | composed two-choice − direct two-choice ≥ **−0.10** (not equivalence) |
| δ₀ for power (paired difference) | **0.5** nats (minimum scientifically meaningful \|shift\| of interest for sample-size planning) |
| Dev pair cap | 30 (deterministic prefix of development pairs) |
| Map fit | calibration entities only; deterministic |

## Dataset
`entities.jsonl` / `freeze.json` — seed-42 60/20/20; overlap check clean vs 001/001b/002.
