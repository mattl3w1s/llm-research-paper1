# 003a real-model smoke (instrumentation)

**Status:** complete  
**Date:** 2026-11-30 (America/Chicago)  
**Run:** `artifacts/transitivity/smoke-real_1796081785249393000/` (elapsed ~33 s, device MPS)  
**Scope:** pin/pull/verify OLMo + bounded A/B/C hook/map smoke — **not** development or confirmatory.

## Pins

| Alias | Repo | Revision |
|---|---|---|
| qwen | Qwen/Qwen2.5-1.5B | `8faed761…` (unchanged) |
| smol | HuggingFaceTB/SmolLM2-1.7B | `effd688a…` (unchanged) |
| olmo | allenai/OLMo-2-0425-1B | `a1847dff35000b4271fa70afc5db10fd29fedbdf` |

## Results

- `models:verify olmo` — OK (16 blocks / 17 hidden states, width **2048**)
- Hook path `model.model.layers[i]` matches existing causal helpers
- Sequential A/B/C extract + identity patch + composed A→B→C patch into OLMo: **44/44 checks passed**
- Widths: qwen 1536, smol 2048, olmo 2048 (B→C square; A→B/A→C rectangular)

## Non-claims

Not a layer freeze, power estimate, or transfer result. Development remains fail-closed until `APPROVED_FREEZE.json`.
