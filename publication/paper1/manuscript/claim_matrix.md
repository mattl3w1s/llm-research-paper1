# Claim matrix (Track W, manuscript v0.5)

Every claim in the abstract, results and discussion of [`paper.md`](paper.md) is listed here with its evidence, estimand, uncertainty, claim mode and qualification. A claim not in this table should not appear in the manuscript.

**Claim types.** **R** = replicative (tests a source claim). **O** = observation from our data (a caution or illustration; not claimed as new). **H** = hypothesis (not evidence).

**Evidence status** (pinned evidence revision `track-e-review-followup-01`, E deliverable commit `3bd7b7e`; layered on `track-e-final-corrections`):
- *Recomputed*: independently recomputed offline from archived per-pair rows or raw margins (`publication/paper1/analysis/recompute_*.json`).
- *Campaign*: verified against an archived campaign manifest; activations not archived.
- *Audit*: from the frozen offline audit outputs; used for cluster intervals and leave-one-out values.
- *Post hoc (E follow-up)*: `publication/paper1/analysis/review_followup/` — retrospective/descriptive; frozen decisions unchanged.
- *Post hoc (Track W)*: `manuscript/analysis/posthoc_003a.*` — descriptive only.
- *Memo-only*: no checksummed archive.

`analysis/reconcile_numbers.py` checks cited numbers against these sources on every `mise run publication:pdf`.

## Claim modes (resolved 2026-12-01)

- 001 exploratory pilot; 001b confirmatory (geometry only); 002 confirmatory (narrow); 003a confirmatory, qualified (cluster-fragile); 003b/003c prospectively exploratory.

| Study | Plan committed (first add) | Held-out run start (from run-id timestamp) |
|---|---|---|
| 002 | freeze + approval 14:17:51 | ≈14:18 (CST); run git `286fac5` |
| 003a | analysis plan 20:03 | ≈21:54; provenance in `checkpoint_identity.json` |
| 003b | analysis plan 06:57 | ≈09:32 |
| 001b | protocol first committed with results (11:47) | ≈11:45 |

## Abstract and results claims

| # | Claim | Type | Mode | Estimand | Estimate (95% CI) | Evidence | Status | Qualification |
|---|---|---|---|---|---|---|---|---|
| C1 | All 9 pilot maps beat shuffled maps on NMSE; only −9→−9 beat the target mean | R | exploratory | NMSE, final token, LS scale | 0.700 vs shuffled 1.255 | `experiments/001/` | campaign | n_dev 12; convenience sample |
| C2 | 001b H1 supported: NMSE < 1 and < shuffled | R | confirmatory (geometry) | NMSE −9→−9 | 0.5485 vs 1.0666; gain 0.771 [0.625, 0.921] | `experiments/001b/` | campaign | Geometry only. Protocol not separately git-timestamped. |
| C3 | Geometry-selected and causally selected layers differ, but this is not a controlled finding | O | descriptive | — | −9/−9 final token vs −5/−13 subject token | 001b, 002 memos | — | Token site, scale, data and endpoint also differ |
| C4 | Narrow correspondence-specific transfer vs shuffled maps supported (Qwen→SmolLM2, capitals) | R | confirmatory | Δ = aligned − mean shuffled gain | 1.386 [1.255, 1.516]; 3,769 / 4,000 | 002 test + recompute | recomputed | **Not** entity-level factual proof; see C25–C27 |
| C5 | All frozen 002 criteria held | R | confirmatory | within/aligned/Δ LBs; aligned > 3 controls | within 7.23 [7.04, 7.42]; aligned 7.29 [7.10, 7.48] | same | recomputed | Criterion 4 compares means only |
| C6 | Control patches produce large nonspecific margin shifts (62–81% of aligned raw gain) | O | descriptive | control/aligned gain ratios | shuffled 0.81, mean 0.76, norm 0.75, unrelated 0.62 | 002 | recomputed | Not a decomposition; H4 remains hypothesis |
| C7 | 002 aligned flip 13.9%; control flips non-trivial; specific excess ≈5.3 pp | R | descriptive | flip rates | aligned 0.139; within 0.124; shuffled≈0.086; mean 0.091; norm 0.083; unrelated 0.076 | review_followup | post hoc (E) | Not comparable to source generation accuracy |
| C8 | Donor-region heterogeneity in 002 | O | retrospective | cluster bootstrap; LOO | [0.228, 2.728]; drop FR 0.570, drop ES 1.907 | 002 audit | audit | Region is a proxy (H2) |
| C9 | 003a frozen gates all held | R | confirmatory | gates 1–5 | within 3.357; direct 0.173; composed 0.284; rate diff −0.0022, LB −0.0065; n=1,835/2,376 | 003a | recomputed | Both rates near control flip floor |
| C10 | 003a is cluster-fragile; failing bounds named | R | robustness | region bootstraps | direct donor [−0.080, 0.464], etc. | 003a audit | audit | — |
| C11 | NI margin uninformative on this sample | O | post hoc | all-composed-zero counterfactual | diff −0.061; LB −0.070 > −0.10 | posthoc_003a | post hoc (W) | Plus control-floor reason (M3) |
| C12 | Raw gain difference ≠ difference of adjusted primaries | O | post hoc | composed−direct | 0.091 [0.046, 0.136]; 0.111 [0.045, 0.178] | posthoc_003a | post hoc (W) | No superiority claim |
| C13 | Composition matches direct in direction near control floor | R | qualified | rates; primaries | 0.059 vs 0.061; 0.284 vs 0.173; control flips ≈0.046–0.049 | 003a + follow-up | recomputed + post hoc (E) | Not equivalence |
| C14 | Ranks 8–128 fail 90% matched-null retention; lose raw gain on development | R/O | exploratory | D; raw $G_k-G_{full}$ | e.g. k=8 raw −0.241 [−0.357, −0.127]; common-null UBs <0 at 8/16/64/128 | 003b + follow-up | recomputed + post hoc (E) | Matched-null “includes 0” ≠ no loss |
| C15 | Rank 299 = $n_{cal}-1$; dropped directions are unidentified completion | O | structural | numerical rank | 003b σ₂₉₉≈26.2; 002 rank 183 / n_cal 184 | 003b decision; follow-up | archived + post hoc (E) | Completion non-unique |
| C16 | Rank-299 held-out exploratory pass (matched null) | R | exploratory | D | 0.286 [0.151, 0.423]; F 0.929; n=131/173 | 003b | recomputed | Underpowered; cluster-fragile; depends on weaker matched null |
| C17 | Interface engineering storage arithmetic | O | descriptive | bytes / MB | 1,260 vs 6,208; 4.30 vs 12.60 MB | interface_storage | archived | Not model compression |
| C18 | Near-retention at rank 299 on raw gain | O | exploratory | raw gains; common-null D | 2.802 vs 2.815; −0.013 [−0.082, 0.054]; common-null 0.080 [0.001, 0.161] | 003b + follow-up | recomputed + post hoc (E) | Narrow setting |
| C19 | Matched-null ratio 1.21 consistent with null-strength difference | O | descriptive | shuffled gains | matched 1.68 vs full 1.89; C−F 0.193 [0.056, 0.331] | 003b + follow-up | derived / post hoc (E) | Not superiority |
| C20 | Spectral energy ≠ causal retention | O | descriptive | retained energy | rank 8: 99.28%, fails gate | 003b decision | archived | — |
| C21 | 003c: 1 eligible of 123; 0/1 recovered; inconclusive | R | exploratory | eligibility; recovery | 0.81%; Wilson [0, 0.79] | 003c archives | recomputed | Recognition-failure; overlap caveat |
| C22 | Source printed scale formula is reciprocal of stated intent | O | source audit | — | 1.727 vs 0.579 | source page | — | Flag for source authors |
| C23 | Recipient depth vs source band | R (deviation) | structural | recipient block fraction | SmolLM2 11/24 ≈46–50% (002/003b/c); OLMo 3/16 ≈19–25% (003a) | protocols; source | — | 002 moderately above band; 003a at/inside; donor depth is not the source peak coordinate |
| C24 | One laptop, $0, ≈3.4 h logged | — | factual | wall clock | Appendix A | memos/manifests | memo/manifest | Aborted times incomplete |
| C25 | High subject–answer overlap in sealed tests | O | retrospective | substring overlap | 002 elig. donors/recipients 0.830/0.821; expansion 0.800; 003a/b/c 0.586/0.516/0.436 | review_followup | post hoc (E) | Lexical hypothesis, not causal proof |
| C26 | Same-class Δ much smaller than cross-class; near zero excl. FR | O | retrospective | stratified Δ | cross 1.712 [1.559, 1.870]; same 0.364 [0.160, 0.575]; excl FR −0.094 [−0.342, 0.161] | review_followup | post hoc (E) | Confounded strata; not “only class” proof |
| C27 | Per-donor-class Δ changes sign | O | retrospective | class means | FR 3.26, GB 5.08, IN 1.89, ES 0.47, MX 0.12, US −0.40, DE −0.52 | review_followup | post hoc (E) | Descriptive |
| C28 | Every causal full map includes unidentified completion | O | structural | n_cal / rank | 002: 184/183; 003a: 300/≤299; 003b: 300/299 | manifests / checkpoint / decision | archived + follow-up | Shuffled maps share deficiency |
| C29 | Within-model positive control ≈ aligned; not a ceiling | O | descriptive | within−aligned; flips | −0.059 [−0.189, 0.070]; within flip 0.124 | review_followup | post hoc (E) | Source self-swap 55% is different endpoint |

## Hypotheses (allowed only as hypotheses)

| # | Hypothesis | Required hedge |
|---|---|---|
| H1 | Recipient layers nearer the source’s 22–38% band might change transfer | untested; 003a already used a shallow recipient layer with weak effects |
| H2 | Regional/class heterogeneity reflects frequency, tokenization or baseline difficulty | region/class are proxies; confounded with overlap/length |
| H3 | A source-faithful dark-memory test needs recall-based misses and lower-recall recipients | planning only |
| H4 | Nonspecific shifts reflect suppression of the recipient answer | requires per-candidate log-probs (not archived) |
| H5 | Within-class shuffled controls would isolate entity-level correspondence | optional experiment; not authorised |

## Forbidden claims (checked absent from v0.5)

- Dark memories proven or disproven; “failed to replicate”.
- Entity-level factual transfer / answer-specific knowledge installation as established findings.
- 0/1 as a rate; retention >100% as superiority; interface rank cut as model compression.
- Equivalence of composed and direct maps; superiority of composition.
- Source magnitudes compared with ours as estimates.
- Blanket “pre-registered”; novelty or firstness.
- “Our grid never sampled the source’s reported depth band” (corrected: recipient depth).
