# 003a approval request — preparation complete

**Date:** 2026-11-30 (America/Chicago)  
**Ask:** Prep accepted; **pin C + real smoke authorized**. Still **not** development or sealed-test approval.

## Inventory (verified this prep)

| Item | Status |
|---|---|
| Existing causal runner / 002 archive / audit | Intact; 002 tasks unmodified |
| Baseline `mise run test` | Green (includes new transitivity unit tests) |
| Baseline `mise run research:causal-smoke` | Green |
| New `mise run research:transitivity-smoke` | Synthetic only |
| `research:transitivity-dev` / `test` | Implemented, **fail closed** without `APPROVED_FREEZE.json` |

## Proposed model C (not pinned)

**`allenai/OLMo-2-0425-1B`** (base, Apache 2.0, Ai2, ~1B, hidden 2048).  
Alternates: Gemma-2-2B, Llama-3.2-1B (licenses/gating less favorable).  
Details: [METHOD.md](METHOD.md). Hook path for OLMo must be verified after pull.

### Resource estimate (local)
| Phase | Estimate |
|---|---|
| Download C | ~2–3 GB disk |
| Peak RAM (sequential A/B/C) | Likely feasible on Apple silicon with 32–64 GB; measure in approved smoke |
| Dev wall-clock | TBD after smoke throughput; operational rail only |
| Paid | **$0** unless separately approved |

## Dataset
Curation plan + exclusion rules: [CURATION.md](CURATION.md). Overlap checker: `scripts/003a_overlap_check.py`. No new confirmatory jsonl committed until curated and hashed under approval.

## Protocol draft
[protocol.md](protocol.md) — composition vs direct, controls, noninferiority Δ=10pp (candidate), power gate, no equivalence-from-nonsignificance.

## Explicit non-requests
- No download/pin of C until you say so  
- No development layer search  
- No sealed test  
- No 003b/c  
- No retuning from 002 confirmatory geographic findings (backlog only)

## Please approve (pick)
1. **Prep accepted** — wait  
2. **Pin C** — allow `models.lock.json` update + `models:pull` for OLMo-2-0425-1B only  
3. **Pin C + real smoke** — bounded hook/memory smoke on C with A/B  
4. Request a different model C or protocol change
