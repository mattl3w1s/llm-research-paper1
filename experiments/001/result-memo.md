# Milestone 001 — pilot result memo

**Status:** PASS (campaign complete; reproducible geometry vs shuffle on all 9 pairs)  
**Date:** 2026-11-30 (America/Chicago)  
**Git SHA:** `ea96b77c23795bae828465d0844e36c46357a7fa`  
**Campaign:** `artifacts/campaigns/1796051855284360000/` (local; gitignored)  
**Tracked record:** `experiments/001/campaign/` (`report.md`, `manifest.json`, `prompts.jsonl`, `CHECKSUMS.md`)  
**Command:** `mise run research:pilot`  
**Elapsed:** 77.4 s (budget 1800 s)  
**Decision:** Exploratory signal is present vs shuffled maps; do **not** treat as confirmatory. Before 002, propose a larger independent factual dataset and freeze layer selection — do not run causal interventions yet.

## Exit / protocol check

| Check | Outcome |
|---|---|
| ≤6 extractions | 6/6 ok (`qwen`/`smol` × offsets −1/−5/−9) |
| ≤9 pair comparisons | 9/9 scored |
| ≤1800 s | 77.4 s |
| Held-out vs shuffled / mean baseline | Reported below |
| Confirmatory claim | None (development-only convenience sample) |

## Pins and digests (from campaign manifest)

| Item | Value |
|---|---|
| qwen | `Qwen/Qwen2.5-1.5B` @ `8faed761d45a263340a0528343f099c05c9a4323` |
| smol | `HuggingFaceTB/SmolLM2-1.7B` @ `effd688a12921b4cc83e3312b6feb579f70f9c71` |
| `models.lock.json` sha256 | `4f636114653941cc7fbafd35e84595e4b8b295d3ad07384def8371ca8c214df6` |
| `uv.lock` sha256 | `265f9db6a4cf7d7dc47901ce489dc4b5886a4f7f512d6e5f06912bc13e4a690b` |
| dataset sha256 | `048f5e1be8c1ab478d5be66d3fa7106c40d406c3de1c570c2d7dc2d74a5f65c7` |
| Platform | macOS-26.5.2-arm64 (MPS via auto device) |
| Seed | 42; calibration n=36, development n=12 |

## Extraction trials

| Trial | Status | Seconds |
|---|---|---|
| qwen_1 | ok | 9.71 |
| qwen_5 | ok | 6.83 |
| qwen_9 | ok | 6.10 |
| smol_1 | ok | 9.64 |
| smol_5 | ok | 6.72 |
| smol_9 | ok | 7.17 |

## Pair results (source → target layer offsets)

All nine fitted maps beat their shuffled-calibration controls on NMSE. Only one pair beat the target-mean baseline (NMSE < 1).

| Source | Target | NMSE | Shuffled NMSE | Cosine |
|---|---|---|---|---|
| −1 | −1 | 1.3156 | 1.7090 | 0.9366 |
| −1 | −5 | 1.3729 | 1.6953 | 0.8532 |
| −1 | −9 | 1.1530 | 1.3699 | 0.9933 |
| −5 | −1 | 1.2676 | 1.7074 | 0.9388 |
| −5 | −5 | 1.2964 | 1.6888 | 0.8621 |
| −5 | −9 | 1.1345 | 1.3673 | 0.9934 |
| −9 | −1 | 1.1545 | 1.4817 | 0.9442 |
| −9 | −5 | 1.1429 | 1.4732 | 0.8781 |
| −9 | −9 | **0.6998** | 1.2548 | **0.9959** |

Best pair: **−9 → −9** (NMSE 0.70 < baseline 1.0; shuffled 1.25; cosine 0.996). Conditional bootstrap 95% on MSE gain-over-shuffle for that pair: [0.131, 0.465] — exploratory only, not multiplicity-corrected.

## Limitations

- Small curated country set; entity-disjoint but not an independent confirmatory split.
- High dimensionality vs sample size → unstable maps possible.
- Geometric similarity ≠ causal transfer; no subject-token interventions run.
- MPS laptop only; CUDA timing/memory unknown.
- Raw activations (`.npz`) and logs under `artifacts/` stay out of git; manifests/summaries are mirrored under `experiments/001/campaign/`. Copy local `.npz` elsewhere before wiping the machine.

## Recommended next (not executed)

One follow-up: enlarge to an independently curated factual entity set (≥200 entities), freeze offsets to the best exploratory depth (−9/−9 or a pre-registered shortlist), re-run with the same controls, and only then design 002 causal swaps. Budget proposal and falsification criterion require user approval before any new campaign.

**Proposal (draft only):** [docs/proposals/track-a-post-001.md](../../docs/proposals/track-a-post-001.md) — do not run until approved.
