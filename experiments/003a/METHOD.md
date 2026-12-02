# 003a method audit — Plato's Key transitivity / scale

**Status:** model C pinned (`olmo` in `models.lock.json`); real smoke authorized separately from development/test  
**Primary source:** Cheng, V., Liu, J., Yau, M., Ré, C. (2026). [Plato's Key](https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key). Stanford Hazy Research blog write-up (not peer-reviewed). Accessed 2026-11-30 (America/Chicago).

## Source methods relevant to 003a

| Aspect | Plato's Key (as stated) |
|---|---|
| Maps | Centered semi-orthogonal Procrustes + Frobenius scale \(s=\|Z_B\|_F/\|Z_A\|_F\) |
| Composition | Report discusses transfer across models; chaining / multi-hop claims appear in broader write-up — verify denominators before freezing confirmatory claims |
| Layer choice | Validation transfer accuracy, not geometric similarity |
| Scale variants | Source reports least-squares scale does **not** help transfer vs Frobenius |
| Models | Many families 1.5B–27B |

## This study (planned deviations)

| Aspect | 003a choice | Deviation? |
|---|---|---|
| Models | A=Qwen2.5-1.5B, B=SmolLM2-1.7B (existing pins); **C proposed, not pinned** | Adds third independently trained model |
| Relation / site | Same capitals template + subject-token residual hooks as 002 | Match 002 instrumentation |
| Composition | Fit A→B, B→C, A→C on calibration; compare **mathematical** composed A→B→C vs direct A→C on same donor vector into C | Explicitly **not** a forward pass through B |
| Intermediate layer | B extraction/patch layer frozen from development; must be identical for AB fit source-of-BC and BC fit, or separately justified | Documented freeze requirement |
| Scale exploration | Frobenius primary; optional least-squares / unit-scale as **development-only** sensitivity | Matches source caution on LS scale |
| Estimands | Paired direct vs composed margin gains; noninferiority on transfer rate (predeclared Δ); ratio only if direct reliably nonzero | Stronger than informal composition claims |
| Dependence | Report ordinary + geographic/answer cluster-aware intervals (retrospective lessons from 002 audit; not for tuning on 002 test) | Added robustness |

## Proposed model C (not pinned)

**Primary proposal:** `allenai/OLMo-2-0425-1B` (base)

| Field | Value |
|---|---|
| License | Apache 2.0 |
| Trainer | Ai2 (independent of Qwen / HuggingFaceTB) |
| Architecture | OLMo 2 decoder (~16 layers, hidden **2048**) |
| Tokenizer | OLMo 2 tokenizer (distinct from A/B) |
| Memory (est.) | ~2–3 GB weights bf16/fp16; sequential residency with A/B on 24–36 GB unified memory should be feasible |
| Hook risk | Residual hook path may differ from Llama-like `model.model.layers[i]`; must be verified in approved smoke before development |

**Alternates (if OLMo hooks prove awkward):** `google/gemma-2-2b` (Gemma ToU), `meta-llama/Llama-3.2-1B` (Meta license / gated). Prefer Apache when possible.

**Pinned:** `models.lock.json` → `olmo` @ `a1847dff35000b4271fa70afc5db10fd29fedbdf` (user-authorized). Hook path `model.model.layers[i]` verified compatible with existing causal hooks (16 blocks, width 2048).

## Non-claims

002 PASS (qualified audit) does not imply A→B→C composition preserves transfer. Geographic heterogeneity backlog must not retune 003a from 002 confirmatory outcomes.
