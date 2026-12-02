# 003b — sealed test approval request

**Not self-approved.** `sealed_test_approved` remains **false** until human gate §142.

## Frozen configuration
| Field | Value |
|---|---|
| Compressed rank | **299** (`R_r`) |
| Baseline | exact `R_full` (dev operator rank 1536) |
| Offsets / scale | −5 → −13 / Frobenius |
| Retention gate | 90% primary surplus LB>0 + mandatory controls |
| Dataset SHA256 | `8b5d921ac0ade441be168471480001660fdbf806d160f216f80896b18398c817` |
| Development archive | `experiments/003b/runs/dev_1796133074363762000` |
| Independent recompute | PASS (`independent_recompute.json`) |

## Claim mode recommendation
**Exploratory held-out** (same 90% gate; `confirmatory_success=false`).  
Corrected power: optimistic eligible n≈**1358** vs test capacity **173**; conservative n≈**48863**. Expansion proposal prepared but **not executed**.

## To authorize later
Set in `APPROVED_FREEZE.json` (exact binding):
```json
{
  "sealed_test_approved": true,
  "dataset_sha256": "8b5d921ac0ade441be168471480001660fdbf806d160f216f80896b18398c817",
  "source_offset": -5,
  "target_offset": -13,
  "scale_convention": "frobenius",
  "frozen_compressed_rank": 299,
  "retention_fraction": 0.9,
  "claim_mode": "exploratory",
  "confirmatory_claim_authorized": false
}
```
Then: `mise run research:dimreduce-test` (no paid compute / no auto-run from this prep).

## Validation evidence (this prep)
- Archive integrity + independent gate recompute
- Corrected `power_retention_scenarios.json` / `power_memo.md`
- Sealed scaffolding + fail-closed tests / synthetic sealed / validate-only
- No real held-out patched inference in this assignment
