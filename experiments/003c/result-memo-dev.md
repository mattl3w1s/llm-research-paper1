# 003c development result memo (exploratory)

**Date:** 2026-12-01 (America/Chicago)  
**Commit at execution:** `56ffa76`  
**Claim mode:** exploratory  
**Scientific recovery success:** **false**  
**Confirmatory success:** false (forbidden under exploratory)  
**Sealed test:** not run (`sealed_test_approved=false`)

## Runs
| Stage | Run dir | Elapsed (s) | OK |
|---|---|---:|---|
| Smoke (pinned numerical) | `artifacts/darkmem/smoke_1796143470467781000` | 67.4 | yes |
| Development (123 facts) | `artifacts/darkmem/dev_1796143550046303000` | 350.2 | yes |
| Combined budget consumed | `artifacts/darkmem/COMBINED_BUDGET.json` | **417.6 / 7200** | open |

Device: MPS (`auto`). Resume: disabled. Paid compute: $0.

## Smoke
- Production path: Qwen extract → Smol map/patch/generate; Frobenius map on frozen 300 calibration identities.
- Map diag: source_dim=1536, target_dim=2048, rank=299, scale≈1.727.
- Smoke sample: 4 development facts screened; 0 darkmem-eligible; 3 recipient-known.
- Diagnostic production patch (excluded from scientific denominators): hook_fires=8, `logits_moved=true`, finite vector shape `[2048]`.
- Archive audit: PASS.

## Development eligibility funnel (n=123)
| Bucket | Count | Fraction |
|---|---:|---:|
| recipient_known | 117 | 0.951 |
| darkmem_eligible | 1 | 0.008 |
| donor_unknown_recipient_failed | 2 | 0.016 |
| donor_known_recipient_mixed | 1 | 0.008 |
| other | 2 | 0.016 |

Almost all development facts are already known to the recipient (Smol), so the dark-memory stratum is tiny.

## Primary recovery (eligible n=1)
- Entity: `wikidata_mx_state:Q2485604` / subject `Santa Isabel`
- Clean margin: −1.094 (recipient fails two-choice)
- Aligned margin: −2.203 (margin_gain −1.109) → **not recovered**
- Shuffled ∪ unrelated ∪ norm-matched recoveries: **0**
- Identity / within-alt recoveries: **0**
- Decision status: `fail_null_controls` (aligned LB ≤ 0 at n=1; identity_ok false because identity rate ≮ aligned rate when both are 0)
- `scientific_recovery_success=false`; fragile / small-sample boundary collapse noted in decision JSON
- Cluster n_eff=1; answer-cluster fragile

## Secondary free-generation
- Clean recipient generation ok: false; aligned generation ok: false
- Generation recovery (clean-fail → patched-ok): **0 / 1**
- Per-seed shuffled generation: all failed (observed flags, not hardcoded)

## Recipient-known specificity
- 117 recipient-known facts screened; sidecar `recipient_known_controls.jsonl` written for known stratum checks during the run.
- Primary scientific denominators use only the 1 darkmem-eligible fact.

## Resources
- Wall-clock smoke+dev: ~7 minutes combined on MPS
- Remaining combined budget: ~6782 s (unused; campaign complete)
- No automatic retries; no resume

## Interpretation
This exploratory local campaign does **not** support a dark-memory recovery claim under the predeclared 5pp union-negative gate. The dominant limitation is **eligibility attrition**: recipient already knows ~95% of the development capitals, leaving n_eligible=1. The single eligible fact did not recover under aligned patching. A null/insufficient-eligible outcome is an acceptable stop; no redesign, expansion, or sealed run under this authorization.

## Artifacts
- Smoke archive + `SHA256SUMS` + `audit.json`
- Dev archive + `SHA256SUMS` + `audit.json` (audit ok; n_facts=1)
- Budget ledger: `artifacts/darkmem/COMBINED_BUDGET.json`
- Consoles: `artifacts/darkmem/smoke_real_console.txt`, `artifacts/darkmem/dev_real_console.txt`
