# 003c closeout

**Status:** closed — insufficient eligibility (not “dark memories impossible”).  
**Sealed test:** not authorized; `sealed_test_approved=false`; held-out test split untouched.  
**Authorization:** one combined smoke+dev ≤7200s; consumed **417.57s**; ledger **closed**.

## Observed counts (development)
| Quantity | Value |
|---|---|
| Screened | 123 |
| recipient_known | 117 (0.951) |
| darkmem_eligible | 1 (0.0081) |
| donor_unknown_recipient_failed | 2 |
| donor_known_recipient_mixed | 1 |
| other | 2 |
| Eligible patched facts | 1 |
| Aligned recoveries | 0 / 1 |
| Union-negative recoveries | 0 / 1 |
| Spontaneous-generation recoveries | 0 / 1 |
| Clean / aligned margins (eligible) | −1.09375 / −2.203125 |
| Formal decision status | `fail_null_controls` |
| `scientific_recovery_success` | false |
| Exploratory / confirmatory | exploratory / false |

## Formal vs scientific reading
- **Formal gate:** failed (`fail_null_controls`) at n=1 with aligned LB ≤ 0.
- **Scientific interpretation:** **inconclusive** due to eligibility attrition (recipient already knows ~95% of development capitals). Insufficient dark-memory stratum to estimate a population recovery rate; report **0/1**, not a meaningful zero rate.
- Source Plato dark-memory protocol uses direct recall failure plus evidence of alternative retrieval; this campaign used strict four-paraphrase two-choice donor-known / recipient-failed eligibility. Do not equate this null with a failure to replicate the source across all settings.

## Smoke
Pinned numerical smoke PASS: 300-cal Frobenius map (1536→2048, rank 299); diagnostic patch `logits_moved=true`, `hook_fires=8`; archive audit PASS.

## Immutable published archives
Shareable copies (git-tracked under publication, verified against original `SHA256SUMS`):

- `publication/paper1/archives/003c/smoke_1796143470467781000/`
- `publication/paper1/archives/003c/dev_1796143550046303000/`
- `publication/paper1/archives/003c/COMBINED_BUDGET.original.json`
- `publication/paper1/archives/003c/COMBINED_BUDGET.closed.json`

Live working copy remains under gitignored `artifacts/darkmem/` (ledger status closed). Do not alter checksummed archive files.

## No further 003c execution
No held-out inference, no dataset expansion, no additional campaigns under this closeout.
