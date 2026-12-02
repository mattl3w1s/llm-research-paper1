# Evidence map (Publication I Track E)

Generated from git `1ff6ef707f2975fe52c5887ee302f1eb080a8d0e`.

Evidence revision: `track-e-final-corrections`.

| Experiment | Status | Raw archive | Claim mode | Limitations |
|---|---|---|---|---|
| 000 | blocker_raw_missing | `—` | memo_only | No checksummed raw archive located in repo; memo-only evidence. Exclude unsupported quantitative scientific claims. |
| 001 | verified_archived_campaign_result | `experiments/001/campaign` | exploratory | Campaign manifest present; activations under artifacts/ not in git. |
| 001b | verified_archived_campaign_result | `experiments/001b/campaign` | confirmatory_geometry | Confirmatory geometry-only; activations under artifacts/ not in git. |
| 002 | independently_recomputed_from_raw_observations | `experiments/002/runs/test_1796069899836687000` | confirmatory_sealed | Sealed run dir is slim (manifest/report/SHA256SUMS); pair rows embedded in manifest. |
| 003a | independently_recomputed_from_raw_observations | `experiments/003a/runs/test_1796097257131362000` | confirmatory_sealed_qualified | Prospective confirmatory sealed study; geographic/cluster robustness qualifies the success. |
| 003b | independently_recomputed_from_raw_observations | `{"dev": "experiments/003b/runs/dev_1796133074363762000", "heldout": "experiments/003b/runs/test_1796139177895605000"}` | exploratory |  |
| 003c | independently_recomputed_from_raw_margins | `{"smoke": "publication/paper1/archives/003c/smoke_1796143470467781000", "dev": "publication/paper1/archives/003c/dev_1796143550046303000"}` | exploratory |  |

## 003c verification
See `archives/003c/VERIFY.md`.

## Blockers
- Experiment **000**: memo-only; raw archive missing.
- Peak memory for **003c**: unknown.
- Early lanes (**001/001b/002/003a**): gitignored `artifacts/` twins often lack run-level `SHA256SUMS`; use committed `experiments/*/runs` or campaign `CHECKSUMS.md` (see `archive_inventory.json`).

## Inventory
Full lane scan: `publication/paper1/docs/archive_inventory.json`.
