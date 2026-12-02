# 003b development archive (immutable)

**Campaign run:** `experiments/003b/runs/dev_1796133074363762000`  
**Live artifact twin:** `artifacts/dimreduce/dev_1796133074363762000` (byte-identical for checksummed files)

## Why `decision.json` looked incomplete
The archived `decision.json` is **~1.05 MB** (mostly nested bootstrap/`cluster_sensitivity` payloads plus singular values). Some UIs truncate large JSON. The file on `main` is complete; verify with:

```bash
wc -c experiments/003b/runs/dev_1796133074363762000/decision.json  # expect 1051047
shasum -a 256 experiments/003b/runs/dev_1796133074363762000/decision.json
# expect: 58377d112ba473f42bd0f87b243ea3d97a8eaac25095a1a2e86853d80f410c1d
```

## Checksummed files (immutable)
See `SHA256SUMS` in the run directory. Sidecars **not** in the checksum set: `audit.json`, `cli_result.json`, plus review aids `rank_curve_summary.json` and `paired_contrasts_rank299.jsonl`.

| file | sha256 | bytes |
|---|---|---|
| `manifest.json` | `0a626dae2f836bbc3a9e5f260edf7666f428d44f80541fde8857770a55c93f43` | 407 |
| `eligibility.jsonl` | `2c076b85b2aac8fad9a073a3bec75ebc863e1049ff4eb97b716b9eab0541fac1` | 88211 |
| `pairs.jsonl` | `e0f981ac19efebcfcce276fdf15b2dc3fb384ac224ba5e9e60c466f0e8e134d9` | 1007100 |
| `decision.json` | `58377d112ba473f42bd0f87b243ea3d97a8eaac25095a1a2e86853d80f410c1d` | 1051047 |
| `report.md` | `64d5f4bbb255b9755d04169ccf263f02e4c19b5a7e4a0c85bbf10c5ba71e6577` | 114 |
| `checkpoint_identity.json` | `0dbc116267644fc1d3ddd270c86836780d4854ba8b50be682921e660bad2a644` | 1588 |

## Review aids (derived; do not replace archive)
- `rank_curve_summary.json` — slim gates + compact cluster LBs
- `paired_contrasts_rank299.jsonl` — per-pair G/S/D primary and common-null contrasts
- `../independent_recompute.json` — independent gate recompute + integrity

## Independent recompute
- Selected rank recomputed: **299** (stored 299)
- Discrepancies: **0**
- Offline audit verdict: **FAIL**

## Correction (2026-12-01)

**Date:** 2026-12-01 (human-authorized append-only documentation correction via queue task `PUB1-E-ARCHIVE-ERRATUM-01`)  
**Evidence revision references:** `publication/paper1/RELEASE_AUDIT.md` §4; `publication/paper1/RELEASE_QA.md` §6; Track E review-followup `track-e-review-followup-01`; same-commit artifacts from `2373631`.

The historical line above stating “Offline audit verdict: **FAIL**” is retained for provenance. It is **inconsistent** with machine artifacts introduced in the same commit that added this file (`2373631`):

- `experiments/003b/independent_recompute.json` — `ok: true`, `audit_verdict: "PASS"`, empty discrepancies / failed checks  
- `experiments/003b/runs/dev_1796133074363762000/audit.json` — `verdict: "PASS"`  
- `experiments/003b/runs/test_1796139177895605000/audit.json` — `verdict: "PASS"`

**Authoritative offline audit status for readers:** PASS (recompute / audit sidecars).  
**Checksummed archive inputs:** unchanged; this correction is documentation-only. No scientific results or raw archived bytes were modified. Experiment 000 remains memo-only; no inference was performed.

