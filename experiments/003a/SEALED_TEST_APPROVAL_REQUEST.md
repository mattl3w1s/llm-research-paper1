# 003a sealed-test approval request

**Date:** 2026-11-30 (America/Chicago)  
**Ask:** Approve sealed confirmatory execution on the frozen transform + expanded test pool.  
**Current gate:** `APPROVED_FREEZE.json` has `sealed_test_approved=false` — keep false until you explicitly approve.

## Frozen design (unchanged from development)

| Item | Value |
|---|---|
| Layers A/B/C | **−9 / −5 / −13** |
| Scale | Frobenius |
| Map fit | 300 calibration entities (deterministic sorted prefix) |
| Models | qwen / smol / olmo pins in `models.lock.json` |
| δ₀ (margin harm) | 0.5 nats (descriptive) |
| Rate NI margin | **10 pp** |
| Scientific success | within-C ∧ direct LB>0 ∧ composed LB>0 ∧ rate NI ∧ n≥505 |
| Cal / dev | indices & pairs **preserved** |

## Sample size & dependence

| Item | Value |
|---|---|
| Dataset sha256 | `9e378278eaf005f0f71bf1e012482b1fc7d2d65542fd05f864f04bf6bfa4948b` |
| Test pairs | **2376** (recommended 952) |
| Expected eligible @0.53 | **~1259** (recommended 505) |
| Planning | π_disc=0.30, DE=2.0, elig=0.53, 90% power |
| Dependence | Unique endpoints; region giant component; n_eff(class)≈14–16 as ICC warning; primary remains pair-level |

## Runner (implemented; not executed for real held-out)

- `platonic_swarm.transitivity.test.run_test` — eligibility persistence, maps on 300-cal, full controls, checkpoint/resume + identity, analyze via `decide_sealed`
- `mise run research:transitivity-test` includes `--confirm-real-run`; fail-closed without `sealed_test_approved`
- `mise run research:transitivity-test-validate` — pins/hashes/layers only (no inference)
- Offline analyze: `--stage analyze --resume RUN_DIR`

## Validation evidence (this prep)

| Check | Result |
|---|---|
| Unit + sealed synthetic tests | **43 passed** |
| `research:transitivity-smoke` | OK |
| `--validate-only` | OK (`real_patched_held_out_inference=false`) |
| Dependence pretest | `dependence_pretest.json` |
| Overlap vs priors | 0 hits |
| Real patched held-out inference | **not run** |

## Runtime estimate
Local MPS sequential: **~8–14 hours** for ~1259 eligible pairs. Paid: **$0**.

## Limitations
- Dev n=16 discordance uncertain; DE/ICC upper-bound warnings from class n_eff
- Geographic imbalance (IR/LV/LT largest); cluster fragility flag predeclared
- 4 test pairs touch pre-existing subject-label dups (kept; optional sensitivity)
- No answer aliases in jsonl
- Conservative planning cell still tight if elig≈0.40 and DE=3

## Please approve (pick)
1. **Approve sealed test** — set `sealed_test_approved=true` and authorize `research:transitivity-test`
2. **Hold** — request design changes (do not silently weaken 10pp NI or causal gates)
3. **Exploratory framing** — if you prefer descriptive NI despite adequate recommended capacity
