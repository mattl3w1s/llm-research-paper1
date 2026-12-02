# Track R — independent adversarial review

**Manuscript:** `paper.md` v0.4 (commit `7cef4ba`), "Cross-Model Factual Activation Transfer on Commodity Hardware".
**Evidence revision:** `track-e-final-corrections` (`3b20ec8`).
**Reviewer:** fresh context, separate from Track W and Track E. Date: 2026-12-01.
**Constraints honoured:** no model inference, no paid resources, no edits to data, experiment code or the manuscript. The 003c held-out split was not opened.

## Recommendation

**Major revision.** The reported numbers are accurate and the paper is unusually honest about nulls and fragility. But the central replication claim — that mapped states transfer *answer-specific factual* content — is not supported by the test data as the paper currently frames it. Re-analysis of the archived 002 rows shows that (a) most test "facts" are name-copy items, and (b) the primary contrast largely disappears when donor and recipient come from the same country class. Both can be fixed by narrowing claims and adding offline analyses; no new experiment is required.

Confidence: high on the numerical findings below (each recomputed from archived rows); medium on their mechanistic interpretation.

## Summary of the paper

The paper replicates the *Plato's Key* blog post on three 1–2B models and one relation (capital-of). It reports a sealed geometry test (001b), a sealed causal test on 3,769 eligible pairs with Δ = 1.386 nats over shuffled maps (002), a sealed composition test (003a), an exploratory rank study where only rank 299 = n_cal − 1 passes (003b), and an inconclusive dark-memory attempt with 1 eligible fact (003c). It stresses that control patches produce 62–81% of the raw gain.

## Strengths

- **Numbers reproduce.** I recomputed the 002, 003a and 003b headline statistics from raw rows with my own code (table below). All match to bootstrap noise.
- **Nulls and failures are reported**, including aborted runs, cluster fragility and the uninformative noninferiority margin.
- **Claim discipline is good.** The claim matrix, forbidden-claims list and "directions, not magnitudes" source comparison are the right structure.
- **The rank-identifiability argument (§3.1) is correct**, and the storage arithmetic checks out against `interface_storage`.
- **The NI counterfactual is correctly scoped** to this sample and leaves the frozen decision unchanged.

## What I verified independently

Scripts are in `reviewer_checks/` (run with `mise exec -- uv run --offline python <script>`). Bootstraps use 10,000 pair resamples with my own seeds, so third decimals can differ from the frozen values.

| Check | Paper | My recompute | Verdict |
|---|---|---|---|
| 002 eligible / screened | 3,769 / 4,000 | 3,769 / 4,000 | match |
| 002 Δ | 1.386 [1.255, 1.516] | 1.386 [1.255, 1.516] | match |
| 002 control means and ratios (Table 4) | 5.905 / 5.563 / 5.497 / 4.541; 0.81–0.62 | identical | match |
| 002 flip rate | 0.139 | 0.139 | match |
| 003a primaries | 0.173 [0.084, 0.261]; 0.284 [0.198, 0.371] | 0.173 [0.086, 0.261]; 0.284 [0.195, 0.374] | match |
| 003a rates, difference, one-sided LB | 0.061 / 0.059; −0.0022; −0.0065 | identical; 22 discordant | match |
| 003a NI counterfactual | −0.061; LB −0.070 | −0.061; LB −0.070 | match |
| 003b held-out F, C, D, common-null D | 0.929; 1.122; 0.286 [0.151, 0.423]; 0.080 [0.001, 0.161] | 0.929; 1.122; 0.286 [0.154, 0.425]; 0.080 [0.002, 0.160] | match |
| 003b raw gains | 2.802 vs 2.815 | 2.802 vs 2.815 | match |
| 003b dev rank table | Table 6 | all rows match | match |
| Storage arithmetic | 1,260 / 6,208 bytes; 4.30 / 12.60 MB | 299·4+64; 1536·4+64; 4,300,804; 12,597,252 | match |
| Git timeline (§3.5) | 002 freeze ≈1 min before run; 003a ≈2 h; 001b with results | 002 freeze 14:17:51, run 14:18:19 CST; 003a plan 20:03, run 21:54; 001b as stated | match |
| Source page (re-fetched 2026-12-01) | scale formula, 41%, 47 chains, 57% at 128 PCs, 267/1,463 | all confirmed | match, with one error (M4) |

Not verified: 001/001b numbers beyond the archived manifests (activations are not archived); cluster-bootstrap intervals (taken from frozen audits, not recomputed by me); the bibliography (I confirmed only that the source's links match the cited dark-memory and PRH entries; I did not re-verify the 47 entries).

## Major concerns

### M1. Most 002 test "facts" are name-copy items, so "factual transfer" is not what was tested

**Severity: critical for framing. Fix: narrow claims plus offline stratification.**

In the 002 test expansion, the answer contains or is contained in the subject string for 83% of eligible donors and 82% of eligible recipients. For 36% the two strings are identical. Examples from the datasets: "Horn District" → "Horn", "Laterns" → "Laterns-Thal". The overlap rate is 80% across all 21,574 expansion entities, 59% in 003a, 52% in 003b and 44% in 003c.

Consequences:

- **Eligibility is close to trivial.** 97% of pairs with an overlapping donor are eligible, against 82% otherwise. A model "prefers its own answer" by copying the subject name, not by recalling a capital. With one random foil, eligibility would be a weak test of knowledge even without overlap.
- **The calibration and test distributions differ in kind.** The 002 map was fit on 184 original entities (85 countries plus provinces; 15% overlap) and tested on municipalities with 83% overlap. The paper mentions a "shift to a different entity distribution" only as a possible cause of the dev-to-test drop.
- **It offers a concrete account of the nonspecific shifts.** Control gains are smaller when the recipient's answer overlaps its subject (mean patch 5.18 vs 7.33 nats), so the picture is not simply "overwriting the subject kills the copy"; but the paper currently says nothing about item type at all.
- **003c's "SmolLM2 already knew 117 of 123 facts" is not evidence of knowledge** under this scoring, for the same reason.

The paper never states the overlap rate. The title, abstract and §1 say "factual recall". Δ is similar for overlapping and non-overlapping donors (1.40 vs 1.34), so the effect is not purely a copy artefact, but see M2 for what it more likely is.

**Required:** report overlap rates per study; report every primary estimand stratified by overlap; replace "factual" framing with something the data support (for example "subject-state transfer on a capital-of template"); add this to Limitations and to the claim matrix. **Optional new experiment:** a test set filtered to non-overlapping, independently verified facts.

### M2. The answer-specific contrast is mostly class-level, not entity-level

**Severity: critical for the main claim. Fix: add the offline analysis and narrow the claim.**

The shuffled-map control destroys all correspondence, including coarse cues such as the donor's country or language. So Δ > 0 does not show that the map carries the donor's *specific* answer. A French donor state could raise the probability of any French-looking string. Pairs where donor and recipient share a country class remove that cue, and the archive allows the test:

| 002 stratum | n | Δ (nats) | 95% CI |
|---|---|---|---|
| All eligible | 3,769 | 1.386 | [1.255, 1.516] |
| Donor and recipient in different classes | 2,857 | 1.712 | [1.557, 1.870] |
| Same class | 912 | 0.364 | [0.160, 0.575] |
| Same class, excluding French donors | 600 | −0.094 | [−0.338, 0.157] |
| Same class, Spanish only | 504 | −0.003 | — |

By donor class over all pairs, Δ is 3.26 (FR), 5.08 (GB), 1.89 (IN), 0.47 (ES), 0.12 (MX), −0.40 (US) and −0.52 (DE). It is negative in two of seven classes. The paper reports leave-one-region-out means but not that the sign varies or that the within-class contrast is near zero outside France.

The unrelated-subject control shows the same pattern. Aligned minus unrelated is 3.33 nats when the unrelated subject is from a different class than the donor and 1.01 when it is from the same class.

003b held-out agrees, on tiny n: F = 0.04 for the 13 same-class pairs against 1.03 for the rest. 003a has only 91 same-class pairs and is uninformative here.

These are post-hoc, descriptive reviewer analyses with unequal strata, and class is confounded with name overlap, tokenisation and answer length. They do not show the effect is *only* class-level. They do show the paper cannot claim more than this: the aligned map moves the margin more than a shuffled map, and most of that difference is attributable to information shared within a country class. §7.3 treats heterogeneity as a side issue motivating local maps; it is instead the main threat to construct validity.

**Required:** add the same-class versus cross-class analysis for 002, 003a and 003b as labelled post-hoc results; state the per-class signs; revise the abstract's "answer-specific contrast" to "correspondence-specific contrast relative to shuffled maps", and say plainly that entity-level specificity is not established. **Optional new experiment:** a within-class shuffled control (permute correspondences only within class).

### M3. Flip rates are reported without their control baselines, and the positive control is no ceiling

**Severity: major. Fix: add rows to Tables 4 and 5 from archived data.**

§3.2 says the clean flip rate is 0 by construction, and the paper then reports 13.9% (002) and 6.1% / 5.9% (003a) with no comparator. Control flip rates follow from archived rows (flip iff clean margin + gain > 0):

| Condition | 002 flip rate | 003a flip rate |
|---|---|---|
| Aligned / direct | 13.9% | 6.1% |
| Composed | — | 5.9% |
| Within-model positive control | 12.4% | 8.7% |
| Shuffled (from mean of 3 gains; approximate) | 8.6% | 4.9% |
| Mean patch | 9.1% | 4.6% |
| Norm-matched random | 8.3% | 4.8% |
| Unrelated subject | 7.6% | 4.9% |

So the correspondence-specific flip excess is about 5 points in 002 and about 1 point in 003a. Three consequences:

- Table 7 sets "two-choice flip 13.9%" beside the source's 41% with controls ≤ 2.2%. Our matching control figure is 8–9%, which the table omits.
- **The 003a rate-noninferiority gate compares two rates that are both about one point above the nonspecific floor.** The 22 discordant pairs are mostly noise around that floor. This is a second, independent reason the gate is uninformative, beyond the base-rate argument in §5.3.
- **The within-model positive control does not bound the effect.** In 002 the aligned cross-model gain equals the recipient's own state for the donor subject (7.29 vs 7.23; difference −0.06 [−0.19, 0.07]), and the positive control's own contrast over shuffled is 1.33, slightly below Δ. A recipient's own state for the donor subject flips only 12.4% of pairs. The patch site therefore carries little answer-determining information even within one model, which fits M1 and M2. The source reports a self-swap median of 55%; the paper should cite that for contrast. The paper lists the positive control only as a passed gate.

**Required:** add control flip rates; state the specific excess; add the within-model contrast and discuss what a weak positive control implies.

### M4. The depth comparison with the source uses the wrong model

**Severity: major (factual error about the source). Fix: text.**

The source states that transfer peaks at 22–38% of the **recipient's** depth. §4, Table 7, claim C23, Limitations and `literature_review.md` compare this band with the **donor** layer (Qwen block 23 of 28, "82–86%"). The relevant figure is the recipient layer: SmolLM2 block 11 of 24, about 46–50%, in 002, 003b and 003c; and OLMo block 3 of 16, about 19–25%, in 003a. So 002 sits moderately above the band, not far outside it, and 003a is at or inside it. "Our grid never sampled the source's reported band" is wrong for 003a, and hypothesis H1 ("shallower layers would raise transfer") loses most of its motivation, since 003a used a shallow recipient layer and found the weakest effects.

### M5. 003b text contradicts its own table on whether low ranks lose effect

**Severity: major (internal inconsistency). Fix: text.**

§5.4 says ranks 8–128 "were not shown to lose effect, since the compressed-minus-full contrast includes 0 at every grid rank". That holds only for the matched-null contrast C_k − F, whose null weakens with rank. On comparators that do not change with rank, loss is demonstrated:

- Raw gain, rank k minus full, on development: −0.241 [−0.357, −0.129] at k = 8; −0.194 [−0.286, −0.105] at 16; −0.129 [−0.205, −0.051] at 32; −0.144 [−0.208, −0.083] at 64; −0.133 [−0.190, −0.078] at 128. Every interval excludes 0.
- The paper's own common-null surplus column has upper bounds below 0 at ranks 8, 16, 64 and 128, which means retention below 90% under that null.

The same section recommends common nulls (§7.2, lesson 2). The honest statement is that grid ranks lose a small but reliable amount of raw gain (about 5–10%), and miss 90% retention of the specific effect under a common null at four of five ranks.

Related: the held-out primary pass at rank 299 depends on the weaker matched null. C − F is +0.193 [0.057, 0.330], which arises because rank-matched shuffles are weaker than full shuffles by 0.207 [0.092, 0.326], while raw gains differ by −0.013 [−0.083, 0.054]. The paper says this in words; it should give these intervals and lead with the raw-gain comparison, which is the cleanest evidence of near-retention.

### M6. Rank deficiency applies to every causal study, not only 003b

**Severity: major (methods disclosure). Fix: text and one table column.**

§3.1 discusses identifiability only for n = 300. The 002 confirmatory map was fit on 184 facts and has numerical rank 183 of 1,536 (`map_diagnostics.rank`). About 88% of the directions of the map behind the paper's headline result are unidentified completion. The shuffled maps share this property. The paper gives neither the 002 calibration size nor its rank (Table 2 says "original cal/dev"). Table 7's "300 facts (003a–c)" is also the only place 003a's map size appears, while Table 2 lists "393" for 003a calibration, in units of pairs.

**Required:** give n_cal and numerical rank for every fitted map; say that the full map in every study includes an arbitrary completion; clarify the units in Table 2.

### M7. "Replicates in direction" overstates what the evidence shares with the source

**Severity: major (framing).**

Given M1–M3, the two studies share only the sign of "mapped beats shuffled". The source measures generation of the donor's answer with controls near 2%; here the specific flip excess is 1–5 points over a floor of 5–9%, on mostly name-copy items, with the within-class contrast near zero outside one class. The abstract's opening result sentence and §7.1's three bullet claims should be rewritten to that level. "Composed maps perform like the direct map" should add that both are within about one point of the control flip rate.

## Minor concerns

1. **Identity patch.** §3.2 says identity patches leave logits unchanged. That holds in 002 (exactly 0) but not in 003a (non-zero in 79% of pairs, SD 0.013, max 0.047 nats) or 003b (max 0.0625). This is small against 0.17 nats but should be stated as a noise floor.
2. **Code change between freeze and sealed run.** The 002 run records git `286fac5`, a 5-line change to `causal/dataset.py` committed 23 seconds after the freeze commit and 5 seconds before launch. It appears to be a loader fix, but §3.5 should disclose it.
3. **Length confound.** Margins are unnormalised sums. In 002 the clean margin correlates −0.44 with the donor-minus-recipient answer length, and Δ correlates +0.16. Mean clean margin is −18.4 nats, so most pairs cannot flip under any patch. Report a length-normalised sensitivity analysis or stratify.
4. **Δ distribution.** Mean 1.386, median 0.915, and only 61% of pairs have Δ > 0. Report these.
5. **Independence.** Each 002 and 003a entity appears in one pair and in one role, which supports the pair bootstrap. Say so; it is a strength.
6. **003a unrelated control** has one null among eligible pairs; the reported 1.89 is a mean over 1,834.
7. **Storage labels.** `static_encoder_u_bytes` is 299 × 1,536 × 4, which is the V factor. Cosmetic, for Track E.
8. **Table 3** gives 003b a point estimate with "dev" and "held-out" mixed in one cell; split it.
9. **"Broader null suite than the source summarises"** (§1) is hard to verify: the source lists random and shuffled rotations and several alternative maps. Soften.
10. **003a manifest** has no git SHA field that I could find; the 002 manifest does. Confirm provenance is recorded elsewhere (for example `checkpoint_identity.json`) and cite it.

## Questions for the authors

1. What fraction of eligible items would remain if eligibility required the answer not to overlap the subject, and a harder foil than one random capital?
2. Why is the French class so different (Δ = 3.26; 1.25 within class)? Tokenisation, commune naming, or the 11 French regions in the calibration set?
3. Was the within-class contrast examined at any point before this review?
4. Is there any archived evidence that separates donor-answer gain from recipient-answer loss for even a subset of pairs?
5. For 003a, does the composed-versus-direct agreement survive restricting to the pairs that flip under neither control?

## Assessment of the suggested spot checks

| # | Check | Result |
|---|---|---|
| 1 | Margin vs probability | Statements stay within what margins allow. Suppression is correctly a hypothesis. |
| 2 | Null controls | Table 4 ratios reproduce. Control flip rates are missing (M3). |
| 3 | Rank and completion | Argument correct; arithmetic correct; scope too narrow (M6); low-rank text inconsistent (M5). |
| 4 | NI counterfactual | Reproduces; correctly scoped. A second reason for uninformativeness exists (M3). |
| 5 | Frozen design, claim modes | Timeline and labels accurate. One undisclosed code commit (minor 2). |
| 6 | Clustering | Not recomputed. Reported bounds are consistent with the audits as cited. Class heterogeneity is under-interpreted (M2). |
| 7 | 003c eligibility | Definition is accurate and no storage claim is made. "Knew 117 of 123" needs the M1 caveat. |
| 8 | Source comparability | Scale-formula discrepancy confirmed on the source page. Depth comparison is wrong (M4). Self-swap 55% omitted. |
| 9 | Citations | Not independently verified beyond the source page. |
| 10 | Figures | Captions match denominators and dev/held-out labels. Footer overlap is cosmetic, as already logged. |

## Required fixes (no new experiments)

1. Report subject–answer overlap and stratify all primary estimands by it; drop or qualify "factual" (M1).
2. Add same-class versus cross-class analyses and per-class signs; narrow "answer-specific" to "correspondence-specific" (M2).
3. Add control flip rates and the within-model contrast to Tables 4, 5 and 7 (M3).
4. Correct the depth comparison to recipient depth everywhere, including `literature_review.md` and claim C23 (M4).
5. Correct the 003b low-rank statement and lead with raw-gain comparisons (M5).
6. State n_cal and map rank for every study (M6).
7. Rewrite the abstract and §7.1 claims to the narrowed level (M7).
8. Address minor items 1–4.

## Optional new experiments (not required; all need separate approval)

- A within-class shuffled control, and a test set of non-overlapping verified facts.
- Per-candidate log-probabilities, to separate donor gain from recipient loss.
- A harder eligibility rule (multiple foils or free generation).

## Items for Track E (evidence, not prose)

- Add the stratified analyses in M1–M3 to the offline rebuild as labelled post-hoc outputs, so the manuscript can cite reconciled numbers rather than this report's.
- Confirm 003a run provenance (git SHA) and fix the U/V storage labels.
- Recompute cluster intervals offline; they are currently audit-only.

## Unverifiable evidence

- 000 (memo-only) and 001/001b beyond campaign manifests.
- That the 001b protocol preceded its run.
- Any decomposition of margins into per-candidate probabilities.
