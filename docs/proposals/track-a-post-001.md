# Proposal: Track A confirmatory geometry (post-001)

**Status:** approved — mode A; one bounded local confirmatory campaign (`experiments/001b/`)  
**Date:** 2026-11-30 (America/Chicago)  
**Depends on:** [experiments/001/result-memo.md](../../experiments/001/result-memo.md) (PASS, exploratory)  
**Blocks:** milestone [002](../research.md) causal subject-token swaps  
**Pins unchanged:** `models.lock.json` / `uv.lock` as of 001; no model upgrades in this study

## Motivation

Milestone 001 found an exploratory held-out geometry signal on a 48-country convenience sample: best pair **−9 → −9** beat both the target-mean baseline (NMSE 0.70 < 1) and shuffled-calibration maps (shuffled NMSE 1.25; cosine 0.996). All nine offset pairs beat shuffle; only −9/−9 beat the mean baseline. That is enough to justify one confirmatory geometry study and **not** enough for causal interventions or a publishable claim.

## Question and hypothesis

**Question.** On an independently curated factual entity set (≥200 entities), with layer offsets frozen from the 001 pilot, does a calibration-only scaled semi-orthogonal map still predict held-out target final-prompt-token vectors better than (i) a target-mean predictor and (ii) shuffled-correspondence maps?

**Primary hypothesis (H1).** For the frozen primary pair **−9 → −9**, held-out NMSE < 1 **and** held-out NMSE < shuffled NMSE (same scoring as 001).

**Secondary (only if shortlist mode is approved).** Pre-registered offset pairs from the shortlist below each beat shuffle; multiplicity handled by treating −9/−9 as sole primary and the rest as descriptive, or by a single pre-registered family-wise rule (see Analysis freeze).

This remains geometry-only. Geometric similarity ≠ causal transfer; no subject-token patches in this study.

## Dataset (≥200, independently curated)

| Requirement | Spec |
|---|---|
| Size | ≥200 unique entities; one prompt per entity |
| Independence | New curation — **not** a reshuffle of `experiments/001/countries.txt`. Prefer entity types / sources disjoint from the pilot list; if countries are reused as a class, exclude the 48 pilot names from the confirmatory test split (ideally from the whole confirmatory set). |
| Prompt form | Same template family as 001 (single factual completion cue; final-prompt-token extraction). Document exact template before extraction. |
| Splits | Entity-disjoint; deterministic hash/seed split. Provisional: ~70% calibration / ~15% development / ~15% confirmatory test (exact fractions locked in the future protocol). Development may guide sanity checks only; **confirmatory test stays sealed** until analysis freeze. |
| Labels / IDs | Stable entity ids; JSONL with `id` + `prompt`; dataset file hash recorded in the campaign manifest. |
| Licensing | Public factual names only; no private or employer data. |

Curation checklist before any run: source list and inclusion rules written down; duplicate / alias audit; pilot-overlap audit; prompt template frozen; dataset hash committed or attached to the protocol.

## Layer freeze

Pilot sweep (−1/−5/−9 × both models) is **closed**. No new layer search in this study.

| Mode | Extractions offsets | Pair comparisons | When to use |
|---|---|---|---|
| **A — primary only (default)** | −9 on qwen, −9 on smol | One pair: −9 → −9 | Prefer; matches strongest pilot pair and minimizes multiplicity |
| **B — shortlist** | −9 and optionally −5 (if needed for listed pairs) | Pre-register ≤3 pairs, e.g. −9→−9 (primary), −5→−9, −9→−5 | Only if user wants a thin depth check without reopening the full 3×3 |

Choose A or B in the approval note. Do not run the full nine-pair matrix again.

## Controls and metrics (same as 001)

Unchanged from [experiments/001/protocol.md](../../experiments/001/protocol.md) and the campaign scorer:

- Fit scaled semi-orthogonal (Procrustes) map on **calibration only**.
- Primary metrics on sealed held-out entities: **NMSE** vs calibration target mean; **mean cosine** of predicted vs true vectors.
- Negative control: **shuffled-calibration** maps (same three deterministic permutations / seed policy as 001).
- Baseline: target-mean predictor (NMSE = 1 by construction on the normalization used in 001).
- Exploratory interval: paired bootstrap over held-out entities for MSE gain-over-shuffle, conditional on fitted maps — report but do not treat as multiplicity-corrected confirmatory p-values unless a single primary contrast is pre-registered.

Do not change model pins, dtype/device policy, token endpoint, or the alignment objective without a new proposal.

## Analysis freeze (before opening confirmatory test)

1. Lock dataset hash, split indices, prompt template, mode A or B, and primary contrast (−9→−9).
2. Lock scorer code path (existing `platonic_swarm` campaign scoring; no ad hoc metric swaps).
3. Run extractions and fit using calibration (+ optional development diagnostics only).
4. Open confirmatory test once; write the result memo; no post-hoc offset fishing.

## Budget (proposed; needs approval)

Local machine only (same class as 001: macOS MPS or existing CUDA host). **No paid provisioning, downloads beyond already-cached pinned weights, or remote uploads.**

| Cap | Mode A | Mode B (shortlist ≤3 pairs) |
|---|---|---|
| Extractions | ≤2 (qwen−9, smol−9) | ≤4 |
| Pair comparisons | ≤1 | ≤3 |
| Wall-clock | ≤3600 s campaign deadline | ≤3600 s |
| Paid spend | $0 | $0 |
| Campaign invocations | 1 bounded run | 1 bounded run |

Stop on first hard failure, missing pin/cache, or deadline. Preserve manifests and logs for nulls. Scale expectation from 001 (~77 s for 48 entities × 6 extractions): ~200 entities × 2 extractions should remain well under 3600 s on the same host; if not, stop and report — do not widen scope.

Synthetic / unit harness must pass before real-model extraction (`mise run test`, `mise run research:smoke`).

## Falsification and decision rules

| Outcome | Criterion | Decision |
|---|---|---|
| **Falsify H1** | Primary −9→−9 held-out NMSE ≥ shuffled NMSE, **or** NMSE ≥ 1 | Do not proceed to 002 on geometry grounds; document null; optionally narrow instrumentation — no layer re-sweep without a new proposal |
| **Support H1 (geometry only)** | NMSE < 1 and NMSE < shuffled NMSE on sealed test | Allow design of milestone 002 causal protocol; still no causal claim from this study alone |
| **Inconclusive** | Beat shuffle but not mean baseline (or the reverse), fragile to seed/split, or budget abort mid-campaign | Report; do not claim confirmation; user decides repair vs stop |
| **Hard stop** | Need new hypothesis, new models, paid GPU, or causal patches | Return to user; do not self-expand |

Success here authorizes **writing** the 002 protocol, not running causal swaps inside this campaign.

## Explicit non-goals

- No subject-token interventions, no third model, no scale/convention bake-off (those are 002 / 003).
- No treating pilot development entities as confirmatory.
- No significance theater from a single bootstrap on a flexible analysis.
- No execution of this proposal until the user approves budget, mode A/B, and dataset plan.

## Deliverables if approved later

1. `experiments/001b/` (or agreed id) with `protocol.md`, dataset file + hash, campaign mirror under git, and result memo.  
2. Update [docs/research.md](../research.md) milestone 001 exit / next-work checkboxes from this proposal’s decision.  
3. Only then draft `experiments/002/protocol.md`.

## Approval checklist (user)

- [x] Approve mode **A** or **B** — **A** (primary −9/−9 only)  
- [x] Approve dataset plan (≥200, independent curation rules)  
- [x] Approve budget table ($0, caps above)  
- [x] Approve falsification rules  
- [x] Authorize one bounded local campaign (separate message)

Execution lives under `experiments/001b/` (`mise run research:confirm`).
