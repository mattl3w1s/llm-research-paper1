# 002 method audit — Plato's Key fidelity

**Status:** recorded before real-model execution  
**Primary source:** Cheng, V., Liu, J., Yau, M., Ré, C. (2026). [Plato's Key](https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key). Stanford Hazy Research blog write-up (not peer-reviewed). Accessed 2026-11-30 (America/Chicago).

## Source methods (as stated)

| Aspect | Plato's Key |
|---|---|
| Prompt / relation | Factual completion; capitals example: `The capital of {subject} is` |
| Intervention site | Last **subject** token key (early–middle layers); not the final prompt token |
| Alignment | Centered orthogonal / semi-orthogonal Procrustes + **one global scale** |
| Scale formula | \(s=\|Z_B\|_F/\|Z_A\|_F\) on centered key matrices (Frobenius ratio); source reports least-squares scale does **not** help transfer |
| SVD convention | Column-key form \(R\) from thin SVD of \(\tilde Z_B\tilde Z_A^\top\); equivalent row form used in code |
| Layer selection | Choose donor/recipient layers by **validation transfer accuracy**, not geometric similarity |
| Eligibility | Facts both models recall unaided |
| Metric | Transfer accuracy: recipient generates donor answer after swap; self-swap reference |
| Controls | Random and shuffled rotations; self-swap within recipient |
| Models | 12 base LLMs, 1.5B–27B, eight families; maps fit on &lt;5k training facts |

## This study (narrow independent replication)

| Aspect | 002 choice | Deviation? |
|---|---|---|
| Models | Pinned Qwen2.5-1.5B → SmolLM2-1.7B only; reverse deferred | Narrower than source |
| Dataset | ≥300 new public subject–capital facts; exclude all 001/001b entities/aliases | Fresh set; capitals-only (source used 16 relations) |
| Template | `The capital of {subject} is` | Matches capitals example |
| Token site | Last token overlapping subject span via offset mapping; fail on ambiguity | Intended match; 001/001b final-prompt maps **not reused** |
| Hidden states | Block-output residual at subject index via **forward hook** on `model.model.layers[block]` (same path as patch). Non-final blocks match `output_hidden_states[block+1]`; final `hidden_states[-1]` is post-`model.norm` on transformers 4.57 Llama-like stacks | Documented + numerical check in `causal.hooks` |
| Map | Centered scaled semi-orthogonal; **Frobenius scale** as primary (source); float64 fit | Differs from 001/001b least-squares scale in `geometry.fit_alignment` (geometry path unchanged) |
| Layers | Dev search offsets −5/−9/−13 (nine pairs); freeze one pair | Source uses broader depth search by transfer accuracy |
| Primary metric | Log-prob margin gain vs shuffled maps (teacher-forced candidate strings) | Source emphasizes generation transfer accuracy; we report both margin stats and two-choice rate |
| Controls | Clean, identity/self, within-model positive, shuffled×3, unrelated subject, target mean, norm-matched random | Broader negative suite than source summary |
| Eligibility | Both unpatched models prefer their own answer under fixed two-candidate scoring | Related to source “both recall” filter; scoring rule is ours |
| Scope | No dark-memory, chaining, or compression claims | Explicit non-goals (see 003 proposals) |

## Label if source unavailable

Source URL was reachable at audit time. If later unavailable, treat this as a **related causal pilot** and keep this deviation table.

## Non-claims

Geometric success in 001b does not imply causal transfer. A positive 002 result is narrow (one relation, two models, accessible facts), not evidence of novel learning or general reasoning transfer.
