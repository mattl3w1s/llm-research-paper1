# Milestone 001b — confirmatory geometry result memo

**Status:** PASS (H1 supported; geometry only)  
**Date:** 2026-11-30 (America/Chicago)  
**Git SHA at run:** `2692f5b486ebdfe5842c64fd642f1a5cc9c13daa` (working tree had 001b prep dirty)  
**Campaign:** `artifacts/campaigns/1796060745873216000/` (local; gitignored)  
**Tracked record:** `experiments/001b/campaign/` (`report.md`, `manifest.json`, `prompts.jsonl`, `CHECKSUMS.md`)  
**Proposal:** [docs/proposals/track-a-post-001.md](../../docs/proposals/track-a-post-001.md) (mode **A**)  
**Command:** `mise run research:confirm`  
**Elapsed:** 48.3 s (budget 3600 s)  
**Decision:** Support H1 on sealed confirmatory test — allow design of milestone 002 causal protocol; **no causal claim** from this study alone.

## Exit / protocol check

| Check | Outcome |
|---|---|
| ≥200 independent entities | 294 subnational capitals; 0 overlap with 48 pilot countries |
| Mode A freeze (−9/−9 only) | 2 extractions; 1 pair |
| ≤3600 s / $0 | 48.3 s; local MPS; no paid spend |
| Confirmatory test sealed until freeze | Opened once; primary metrics below |
| H1: NMSE < 1 and NMSE < shuffled | **PASS** (0.548 < 1; 0.548 < 1.067) |

## Pins and digests (from campaign manifest)

| Item | Value |
|---|---|
| qwen | `Qwen/Qwen2.5-1.5B` @ `8faed761d45a263340a0528343f099c05c9a4323` |
| smol | `HuggingFaceTB/SmolLM2-1.7B` @ `effd688a12921b4cc83e3312b6feb579f70f9c71` |
| `models.lock.json` sha256 | `4f636114653941cc7fbafd35e84595e4b8b295d3ad07384def8371ca8c214df6` |
| `uv.lock` sha256 | `265f9db6a4cf7d7dc47901ce489dc4b5886a4f7f512d6e5f06912bc13e4a690b` |
| dataset | `experiments/001b/entities.jsonl` |
| dataset sha256 | `f10763adab646988167bee5662bcc479e65957a540a01bccd6c7004cc4bed822` |
| Prompt template | `The capital of {name} is` |
| Platform | macOS-26.5.2-arm64 (MPS via auto device) |
| Seed | 42; calibration n=205, development n=44, confirmatory test n=45 |

## Extraction trials

| Trial | Status | Seconds |
|---|---|---|
| qwen_9 | ok | 20.95 |
| smol_9 | ok | 20.02 |

## Primary result (−9 → −9, sealed confirmatory test)

| Metric | Value | Criterion |
|---|---:|---|
| NMSE | **0.5485** | < 1 ✓ |
| Shuffled NMSE | 1.0666 | NMSE < shuffled ✓ |
| Cosine | 0.9897 | descriptive |
| MSE gain-over-shuffle | 0.7707 | descriptive |
| Conditional bootstrap 95% (gain) | [0.625, 0.921] | single pre-registered contrast; not multiplicity theater |

**Falsification verdict:** H1 **supported** (geometry only).

## Development diagnostic (non-deciding)

| Metric | Value |
|---|---:|
| NMSE | 0.5624 |
| Shuffled NMSE | 1.0585 |
| Cosine | 0.9906 |

Consistent with confirmatory direction; not used for the decision.

## Limitations

- Geometric similarity ≠ causal transfer; no subject-token interventions run.
- Subnational capital prompts are still one factual template family; transfer to coding/other domains untested.
- High dimensionality vs sample size remains a caveat for map stability.
- MPS laptop only; CUDA timing/memory unknown.
- Raw activations (`.npz`) stay out of git under `artifacts/`.

## Recommended next

Draft `experiments/002/protocol.md` for subject-token causal swaps with positive/negative controls. Do **not** start causal execution until that protocol is reviewed.
