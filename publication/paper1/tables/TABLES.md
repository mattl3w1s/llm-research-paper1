# Publication I — results tables

Machine-readable: `tables/results.json`, `tables/results.csv`.

Evidence revision: **track-e-final-corrections** (offline recomputation).

## Summary

| Experiment | Split | Design / claim mode | Primary result | n eligible / screened | Notes |
|---|---|---|---|---:|---|
| 001 | development campaign | exploratory | all 9 pairs beat shuffle; only −9→−9 beat target mean | 9 pairs / 12 dev entities | verified campaign |
| 001b | confirmatory test | confirmatory geometry (not causal) | H1 NMSE 0.5484653638502017 < shuffle 1.066570335160653 | 45 / 294 (cal 205, dev 44) | sealed confirmatory |
| 002 | sealed | confirmatory | narrow causal transfer; eligible contrast≈1.3861658169355127 nats | 3769 / 4000 | δ0=0.5; primary conditional on eligible |
| 003a | sealed | confirmatory (qualified) | transitivity success=True; cluster-fragile | 1835 / 2376 | NI/harm gates; fragile interpretation |
| 003b | heldout | exploratory | frozen rank 299 pass_cluster_fragile; confirmatory_success=false | 131 / 173 | report raw/matched/common-null separately |
| 003c | development | exploratory | **0/1** aligned recovery; `fail_null_controls`; inconclusive | 1 / 123 | not a meaningful zero population rate |

## Denominators (audit)

| Study | Screened | Eligible | Estimand conditioning |
|---|---:|---:|---|
| 001b | 294 entities | test n=45 | confirmatory metrics on sealed test |
| 002 | 4000 pairs | 3769 | primary contrast on eligible |
| 003a | 2376 pairs | 1835 | sealed decision on eligible |
| 003b heldout | 173 pairs | 131 | retention gates on eligible |
| 003c | 123 facts | 1 | recovery on eligible only |

## 003c eligibility funnel (independently counted)

```json
{
  "recipient_known": 117,
  "other": 2,
  "donor_known_recipient_mixed": 1,
  "donor_unknown_recipient_failed": 2,
  "darkmem_eligible": 1
}
```

## Reproduction labels

- `independently_recomputed_from_raw_observations` / `_margins`: numeric rebuild from raw rows.
- `verified_archived_campaign_result`: campaign manifest numbers verified; activations not in git.
- `memo_only`: no raw archive.
- Checksum verification alone is not independent numerical reproduction.

## Units and conventions

- 002/003a/003b margins: nats (log-prob).
- 003c recovery: binary prefer_canonical under two-choice; generation secondary separate.
- 003b: distinguish operator rank, calibration-supported rank (≤n_cal−1), latent payload bytes, map storage, and model parameter count — do not equate.
- Peak RSS: recorded for 003b; **unknown/not recorded** for 003c.
- Paid cost: $0 for authorized 003c campaign.
