# 001b: confirmatory cross-model geometry (mode A)

**Status:** approved for one bounded local campaign  
**Depends on:** [experiments/001/result-memo.md](../001/result-memo.md), [docs/proposals/track-a-post-001.md](../../docs/proposals/track-a-post-001.md)  
**Pins unchanged:** `models.lock.json` / `uv.lock` as of 001

## Question and hypothesis

On an independently curated factual entity set (≥200 entities), with layer offsets frozen from the 001 pilot, does a calibration-only scaled semi-orthogonal map still predict held-out target final-prompt-token vectors better than (i) a target-mean predictor and (ii) shuffled-correspondence maps?

**H1 (primary).** For frozen pair **−9 → −9**, sealed confirmatory-test NMSE < 1 **and** NMSE < shuffled NMSE (same scoring as 001).

## Dataset (locked)

| Field | Value |
|---|---|
| File | `experiments/001b/entities.jsonl` |
| Curation | [CURATION.md](CURATION.md) |
| n | 294 subnational capital prompts |
| Template | `The capital of {name} is` |
| Independence | Subnational classes only; 0 string overlap with the 48 pilot countries |
| Splits | Seed 42; entity-disjoint permutation; 70% calibration / 15% development / 15% confirmatory test |
| Development | Diagnostics only; not the confirmatory decision |
| Test | Sealed until analysis freeze; opened once |

## Layer freeze (mode A)

Pilot sweep closed. Extractions: qwen −9, smol −9 only. One pair comparison: −9 → −9.

## Controls and metrics

Same as [experiments/001/protocol.md](../001/protocol.md) / `platonic_swarm.campaign.score`:

- Fit scaled semi-orthogonal (Procrustes) map on **calibration only**.
- Primary metrics on sealed confirmatory test: NMSE vs calibration target mean; mean cosine.
- Negative control: three deterministic shuffled-calibration maps (seed 42).
- Baseline: target-mean predictor (NMSE = 1 by construction).
- Report conditional paired bootstrap on MSE gain-over-shuffle; not multiplicity-corrected confirmatory p-values beyond the single pre-registered primary contrast.

## Analysis freeze

1. Dataset hash, split policy, prompt template, mode A, primary −9→−9 locked here.
2. Scorer path: existing `platonic_swarm.campaign.score` (no ad hoc metric swaps).
3. Extract and fit using calibration; development diagnostics optional and non-deciding.
4. Open confirmatory test once; write result memo; no post-hoc offset fishing.

## Budget

| Cap | Value |
|---|---|
| Extractions | ≤2 (qwen−9, smol−9) |
| Pair comparisons | ≤1 (−9→−9) |
| Wall-clock | ≤3600 s |
| Paid spend | $0 |
| Campaign invocations | 1 (`mise run research:confirm`) |
| Device | local auto (MPS/CUDA/CPU); offline HF after cache |

Stop on first hard failure, missing pin/cache, or deadline. Preserve manifests and logs.

## Falsification

| Outcome | Criterion |
|---|---|
| Falsify H1 | Confirmatory NMSE ≥ shuffled NMSE, **or** NMSE ≥ 1 |
| Support H1 (geometry only) | NMSE < 1 and NMSE < shuffled NMSE on sealed test |
| Inconclusive | Beat only one control, fragile/abort |
| Hard stop | New hypothesis/models/paid GPU/causal patches |

Success authorizes **writing** the 002 protocol, not running causal swaps in this campaign.

## Command

```bash
mise run test
mise run research:smoke
mise run research:confirm
```
