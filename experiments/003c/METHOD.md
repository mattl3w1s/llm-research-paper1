# 003c method audit — Plato's Key dark memories

**Status:** recorded before real-model execution (preparation only)  
**Primary source:** Cheng, V., Liu, J., Yau, M., Ré, C. (2026). [Plato's Key](https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key). Stanford Hazy Research blog write-up (not peer-reviewed). Accessed 2026-12-01 (America/Chicago).  
**Map convention source of truth:** `experiments/002/METHOD.md` and validated 002/003b Qwen→Smol pins (not blog denominators).

## Source §3 methods (as stated)

| Aspect | Plato's Key §3 |
|---|---|
| Definition | Facts the recipient **stores but fails to recall** (“dark memories”) |
| Miss pool | Donor recalls on a direct prompt; recipient does not — **2,600** misses / 20 model pairs |
| Dark-memory gate | ≥1 of: (1) correct with **3 ICL examples**, (2) correct under **paraphrase**, (3) ranks correct first among ≤**50** same-relation answers → **56%** of misses (**1,463**) |
| Intervention | Rotated + scaled **donor key** for the **same subject** swapped into the recipient (Fig. 5) |
| Result | Recovers **18%** of dark memories (**267**); controls ≤**1.1%** |
| Map | Same closed-form rotation + Frobenius scale as §1; fit on training facts both models recall |
| Models / relations | 12 base LLMs, 16 relations; proof-of-concept across pairs |
| Non-claim in source | Failure can be ineffective key/representation rather than missing weights; recovery does not by itself prove prior storage without the qualification checks |

## This study (narrow independent replication / extension)

| Aspect | 003c choice | Replication vs extension |
|---|---|---|
| Models | Pinned `qwen` → `smol` only (`models.lock.json`) | Narrower than 12-model source |
| Map | **−5 → −13**, Frobenius scale, calibration-only fit (≤300 cal entities) | **Replication** of validated 002 convention; no test-time retune |
| Relation | **capital-of** only (`The capital of {subject} is` + fixed paraphrases) | Extension/narrowing vs 16 relations |
| Dataset | Fresh public capital facts; exclude all 001/001b/002/003a/003b ids/subjects/(answers) | Fresh; capitals-only |
| Activation site | Last token overlapping **subject** span (002 hooks) | Intended match |
| Primary eligibility | **Donor-known / recipient-failed** on a **fixed** unpatched paraphrase set + two-candidate scoring | Related to source miss pool; scoring rule is ours |
| Dark-memory qualification | Fixed paraphrases + optional rank-among-relation probe (documented); **ICL examples not used in primary** (leakage / prompt-injection concern for sealed design) | **Documented deviation** from source 3-check gate |
| Primary endpoint | Recovery rate among locked eligible failures: aligned patch flips recipient to correct under primary probe | Related to source recovery %; denominator/CI conventions are ours |
| Continuous secondaries | Log-prob / margin gain; free-generation when enabled | Broader instrumentation than source summary |
| Controls | Aligned donor; shuffled map; unrelated donor subject; norm-matched random; mean/identity; within-recipient alternative-prompt / self-key activation | Broader negative + elicitation-vs-injection suite |
| Claim mode | Confirmatory only if predeclared power is met; otherwise **exploratory** (do not weaken thresholds) | Prospective |
| Scope | No claim of proven prior storage, new learning, or genuinely absent memory; elicitation ≠ injection | Matches proposal non-claims |

## Exact mapping conventions (frozen unless prospectively justified)

| Item | Value |
|---|---|
| Donor | `Qwen/Qwen2.5-1.5B` @ pin in `models.lock.json` |
| Recipient | `HuggingFaceTB/SmolLM2-1.7B` @ pin in `models.lock.json` |
| Offsets | source **−5**, target **−13** |
| Scale | Frobenius \(s=\|Y_c\|_F/\|X_c\|_F\) on centered keys |
| Fit | Calibration-only; `map_calibration_n ≤ 300` |
| Prompt (primary) | `The capital of {subject} is` |
| Scoring | Teacher-forced continuation logprobs; leading-space `" {answer}"`; two-candidate margins for eligibility/rates |

## Denominators and reporting

Report at every stage:

1. Facts screened  
2. Donor-known count  
3. Recipient-failed among donor-known  
4. Locked eligible dark-memory set (after paraphrase/alias rules)  
5. Attrition reasons  
6. Recovery among locked eligible under aligned vs each matched control  

Do **not** treat blog 18% / 1.1% as pass thresholds. Predeclare a minimum meaningful recovery contrast vs strongest negative control with paired intervals.

## Memory / compute estimates (local, sequential residency)

From 002/003b sealed/dev campaigns under one-model-at-a-time load:

- Map extract + fit on ≤300 cal entities: order tens of minutes on Apple Silicon / similar  
- Per-fact eligibility + controls dominate wall clock; 003b-scale campaigns used multi-hour local caps  
- Prep assignment: **no real-model inference**; synthetic/mock only  
- Budget placeholders in `freeze.json` / `DEV_APPROVAL_REQUEST.md` (paid = 0)

## Non-claims

- Recipient failure under probes ≠ absence of knowledge in weights.  
- Recovery under aligned patch ≠ proof of prior storage.  
- Aligned recovery without matched controls that rule out generic answer bias / subject identity / donor answer injection is not interpretable as dark-memory elicitation.  
- Capitals-only Qwen→Smol results do not generalize to the source's 16-relation / 12-model claim.
