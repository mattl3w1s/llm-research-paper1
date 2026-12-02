# Milestone 000 — result memo

**Status:** PASS (exit criteria met)  
**Date:** 2026-11-30 (America/Chicago)  
**Host:** Matt's MacBook — Apple M2 Pro, arm64, macOS 26.5.2  
**Decision:** Proceed to milestone 001 pilot on the same machine (local MPS); no paid GPU required for the capped pilot.

## Exit criteria checklist

| Criterion | Outcome |
|---|---|
| Pin Qwen2.5-1.5B and SmolLM2-1.7B | Done; revisions locked in `models.lock.json` |
| Pull / cache weights | Done; both snapshots present under HF hub cache |
| Smoke | Pass (`mise run research:smoke`, synthetic campaign complete) |
| Verify | Pass (`mise run models:verify`) — two valid hidden-state outputs |
| Exact revisions recorded | Yes (below) |
| Resource log | Yes (below) |

## Git and lock SHAs

| Artifact | SHA / value |
|---|---|
| `main` at memo authoring | `5217600760124b319c1be3e9f49bfd23fdb39b96` |
| Merge of PR #1 | `77e57068f1f8d0f7f32862449770888ab800eff9` ([PR](https://github.com/mattl3w1s/llm-research/pull/1)) |
| Campaign commit (pre-merge) | `218a883213d17d3b6e116c05e009ab72668b2351` |
| `qwen` revision | `8faed761d45a263340a0528343f099c05c9a4323` (`Qwen/Qwen2.5-1.5B`) |
| `smol` revision | `effd688a12921b4cc83e3312b6feb579f70f9c71` (`HuggingFaceTB/SmolLM2-1.7B`) |

`uv.lock` and `models.lock.json` are committed on `main` for reproducibility.

## Commands run

```sh
mise run setup          # previously satisfied; uv sync --group dev
mise run test           # 4 passed
mise run research:smoke # synthetic campaign complete
mise run models:list
mise run models:verify  # local_files_only; no re-pin / re-pull
```

Pins were not refreshed: lock already matched cached snapshots. `models:pin` / `models:pull` were intentionally skipped to avoid tip drift.

## Verify outcome

| Alias | Device | Hidden states | Width | Cache snapshot path |
|---|---|---|---|---|
| qwen | mps | 29 | 1536 | `~/.cache/huggingface/hub/models--Qwen--Qwen2.5-1.5B/snapshots/8faed761d45a263340a0528343f099c05c9a4323` |
| smol | mps | 25 | 2048 | `~/.cache/huggingface/hub/models--HuggingFaceTB--SmolLM2-1.7B/snapshots/effd688a12921b4cc83e3312b6feb579f70f9c71` |

## Resource log

| Resource | Value |
|---|---|
| CPU | Apple M2 Pro, 12 cores |
| RAM | 32 GiB |
| Accelerator | Apple Metal / MPS (no CUDA) |
| Disk free (`/System/Volumes/Data`) | ~163 GiB available (~82% used) |
| HF hub cache (total) | ~6.1 G |
| qwen on-disk | ~2.9 G (list reports 3.10 GB cached) |
| smol on-disk | ~3.2 G (list reports 3.43 GB cached) |
| Python | 3.12.16 |
| torch | 2.15.0 |
| numpy | 2.5.5 |
| mise | 2026.6.10 |
| `models:verify` wall time | 16.18 s real |
| `research:smoke` wall time | 0.18 s real |
| `test` wall time | 0.57 s real (4 passed in 0.28 s) |

## Limitations

- Verification is a load + hook smoke, not an alignment benchmark.
- Host is MPS-only; CUDA latency/memory characteristics are unmeasured.
- No paid or rented GPU used; no cloud spend.
- Warning observed during verify: `torch_dtype` is deprecated in favor of `dtype` (non-blocking).

## Next

Milestone 001 pilot: `mise run research:pilot` under the budget in `experiments/001/protocol.md` (≤6 extractions, ≤9 pair comparisons, ≤1800 s). Exploratory only; no confirmatory or causal-transfer claims.
