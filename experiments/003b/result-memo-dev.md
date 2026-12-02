# 003b development campaign — result memo

**Claim mode:** exploratory (`confirmatory_success=false`). Not a sealed confirmatory result.

## Authorization and run
- Preflight commit: `c96923d`
- Approval: `APPROVED_FREEZE.development_approved=true`; `sealed_test_approved=false`
- Pinned-model smoke: `artifacts/dimreduce/dev_1796132953562043000` (2 pairs, audit PASS, ~113 s wall)
- Campaign: `artifacts/dimreduce/dev_1796133074363762000` (audit PASS, elapsed 834.9 s, peak RSS 6842 MB, device `mps`)
- Combined budget used ≈ 968 s / 7200 s

## Eligibility / attrition
- Development pairs: 173; eligible: 129 (129 in eligibility file); attrition accounted as ineligible only (no silent substitutes).

## Rank–utility / selection
| rank | status | scientific_retention_success |
|---|---|---|
| 8 | fail | False |
| 16 | fail | False |
| 32 | fail | False |
| 64 | fail | False |
| 128 | fail | False |
| 299 | pass | True |

**Selected rank:** `299` — minimum_genuinely_compressed_rank_passing_all_gates (`freeze_selected_rank_before_sealed_test`).
- Operator ranks: full=1536, supported=299, numerical=299.
- Grid ranks {8,16,32,64,128} all **failed** development gates; only the numerical/supported rank 299 passed.

## Controls and storage
- Factorized path used; example interface_storage at selected rank: `{"rank": 299, "label": "R_r", "dtype_bytes": 4, "per_message_latent_payload_bytes": 1260, "per_message_note": "k latent coords + transmitted metadata; not model weights", "static_encoder_u_bytes": 1837056, "static_decoder_vt_bytes": 2449408, "static_means_scale_bytes": 14340, "static_factors_total_bytes": 4300804, "dense_baseline_storage_bytes": 12597252, "metadata_bytes_assumed": 64}`
- Mean within-Smol positive gain (selected): 3.4821
- Mean identity-patch gain (selected): -0.0003

## Power refresh (exploratory)
See `power_retention_scenarios.json` (empirical SD from development surplus). Confirmatory capacity remains constrained; **do not expand the dataset** until review. Propose exploratory continuation rather than weakening the 90% gate.

## Archive
- Immutable archive + SHA256SUMS + audit sidecar (`audit.json` verdict `PASS`).
- No sealed 003b / 003c run executed.

