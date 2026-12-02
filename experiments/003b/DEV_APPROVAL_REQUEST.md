# 003b — local development approval request

**Request:** authorize one bounded **local** real-model development campaign on pinned Qwen/Smol.  
**Not requested:** paid compute, sealed confirmatory inference, 003c, dataset expansion, or self-approval.

## Configuration binding (exact)
When approving, set `experiments/003b/APPROVED_FREEZE.json` with:
```json
{
  "development_approved": true,
  "dataset_sha256": "8b5d921ac0ade441be168471480001660fdbf806d160f216f80896b18398c817",
  "source_offset": -5,
  "target_offset": -13,
  "scale_convention": "frobenius",
  "rank_convention": "map_svd",
  "retention_fraction": 0.9
}
```
The runner rejects boolean-only approval if these fields disagree with the live freeze/dataset.

## Campaign
| Item | Value |
|---|---|
| Command | `mise run research:dimreduce-dev` (≤7200 s cumulative; resume via `--run-dir`) |
| Objects | `R_full`, `R_r`, `R_k` for k∈{8,16,32,64,128} |
| Selection | minimum genuinely compressed rank passing all gates |
| Positive control | Smol **donor-subject** → recipient prompt (002 convention) |
| Residency | single-model load/release (003a pattern) |
| Scoring | factorized encode/decode for rank-k |
| Claim mode | exploratory (`confirmatory_success` false) |

## Deliverables after approval
Rank–utility curve, matched nulls, common-null sensitivity, payload/static bytes, timing/memory, eligibility/attrition, geographic sensitivity, smallest passing rank or no candidate; archive+audit; empirical power refresh — then stop for review. No sealed test / 003c without separate approval.

## Readiness evidence (pre-approval)
See `prep_validation.json`. Execution-path defects from review of `031b9b1` addressed; approvals remain false until you flip them.
