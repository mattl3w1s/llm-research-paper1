# 003a development result memo

**Status:** freeze candidate selected — **not** a sealed confirmatory result  
**Date:** 2026-11-30 (America/Chicago)  
**Run:** `artifacts/transitivity/dev_1796084647143743000/` (elapsed **802 s**, MPS)  
**Prior aborted run:** `dev_1796082449436772000` (killed mid-grid; superseded)

## Frozen configuration

| Item | Value |
|---|---|
| Layer triple (A,B,C offsets) | **−9 → −5 → −13** |
| Scale | Frobenius |
| Map fit | 300 calibration entities (deterministic prefix) |
| Dev pairs evaluated | 30 (16 eligible) |
| Models | qwen / smol / olmo (locked pins) |

Composition remains **mathematical** A→B→C (not a forward through B). B layer −5 is shared for A→B target and B→C source.

## Development selection metrics (eligible n=16)

| Estimand | Mean | 95% bootstrap CI |
|---|---:|---|
| Within-C positive | 2.310 | [0.748, 4.013] — **pass** |
| Direct primary | 2.124 | [0.646, 3.888] — mean>0 |
| Composed primary | 2.361 | [0.823, 4.143] — **selection winner** |
| Paired diff (composed−direct) | 0.070 | [−0.107, 0.240] |
| Two-choice rates (direct / composed) | 0.188 / 0.188 | gap 0.00 |

## Interpretation (development only)

Direct and composed both show positive primary contrasts on this small eligible set. Paired difference is near zero with a CI that crosses zero — **do not** claim noninferiority or superiority from development. Rate gap is 0 on 16 pairs (noisy).

## Next (gated)

Power memo + **separate** sealed-test approval required before `research:transitivity-test`. `APPROVED_FREEZE.sealed_test_approved` remains **false**.
