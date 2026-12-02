---
title: "Cross-Model Subject-State Transfer on Commodity Hardware: Replication, Correspondence Specificity, and Calibration-Limited Interface Rank"
author: "Matt Lewis"
date: "1 December 2026"
abstract: |
  *Plato's Key* [@cheng2026platoskey], an unreviewed research write-up, reports that a closed-form, centred, single-scale Procrustes map transfers last-subject-token hidden states between large language models well enough to change factual recall. It also reports that such maps compose, that a few hundred principal components suffice, and that donor states can surface facts a recipient fails to recall. We test these claims independently and narrowly on one laptop with three ≈1--2B base models and one relation (capital-of). Analyses were internally frozen before each held-out evaluation, and every run, including nulls and failures, is reported.

  Mapped states beat shuffled-correspondence maps in this setting, but the shared finding is narrower than entity-level factual transfer. On 3,769 eligible pairs (of 4,000 screened), mapping Qwen2.5-1.5B states into SmolLM2-1.7B raises the donor-vs-recipient answer log-probability margin by 1.386 nats more than shuffled maps (95% CI [1.255, 1.516]). Most test items are subject–answer name overlaps (≈83% of eligible donors), and a retrospective same-country-class split shrinks $\Delta$ from 1.712 cross-class to 0.364 same-class (and to −0.094 excluding French donors). The correspondence-specific flip excess over control patches is about five points in 002 (aligned 13.9% vs shuffled≈8.6%) and about one point in 003a, where composed and direct rates (5.9% / 6.1%) both sit near the nonspecific floor. Interpreting the results requires separating *geometric alignment*, *correspondence-specific contrast relative to shuffled maps* (not proven entity-level specificity), large *nonspecific margin shifts*, and *calibration-limited map rank*. On rank: grid ranks 8--128 lose a reliable amount of raw gain on development, miss 90% retention under a common null at four of five ranks, and the only held-out passing rank (299) equals $n_{\mathrm{cal}}-1$.

  Several results are fragile or uninformative by design. The 003a transitivity pass is cluster-fragile, and its absolute noninferiority margin is uninformative at the observed base rate. A dark-memory attempt found only 1 eligible fact among 123 screened (0/1 recovered), which is inconclusive under a recognition-failure rule on mostly name-overlapping items. Our endpoints differ from the source's, so we compare directions, not magnitudes.
documentclass: article
classoption: [11pt]
geometry: margin=1in
numbersections: true
colorlinks: true
linkcolor: "blue!50!black"
citecolor: "blue!50!black"
urlcolor: "blue!50!black"
link-citations: true
---

# Introduction

If two independently trained language models represent the same fact in geometrically compatible ways, a cheap linear map might let one model use the other's internal state. This possibility matters for model stitching, latent communication between models, and modular systems. Representational convergence across models is widely discussed [@huh2024platonic], but most evidence for it is *geometric*: similarity indices such as CKA [@kornblith2019cka] or held-out prediction error. Geometric compatibility does not establish that a recipient model can *use* a mapped state [@bansal2021stitching].

*Plato's Key* [@cheng2026platoskey] tests the functional question directly. It fits a centred orthogonal Procrustes map with one global scale between last-subject-token hidden states of two LLMs, swaps the mapped donor state into the recipient, and measures whether the recipient then generates the donor's answer. Across 20 model pairs from 12 base models (1.5B--27B) and 16 relations, it reports a median 41% transfer accuracy with controls at or below 2.2%. It also reports transitive chains retaining a median 99% of direct accuracy, a principal-component curve, and 18% recovery of qualified "dark memories". The write-up is a blog post with no linked paper or code.

**This report.** We replicate these claims narrowly: three base models of 1--2B parameters, one relation, a single laptop, and \$0 of paid compute. Our main conclusion is that mapped states beat shuffled maps in this setting, but that reading the result correctly requires separating four quantities and narrowing what "$\Delta > 0$" shows:

1. **Geometric alignment.** How well a fitted map predicts held-out states. This is distinct from causal usefulness; in our studies the two were measured at different layers and token sites.
2. **Correspondence-specific contrast.** How much more the aligned map moves the recipient's donor-vs-recipient margin than a shuffled-correspondence map fit the same way. This is the confirmatory estimand. It is *not* a demonstration of entity-level answer specificity: shuffled maps also destroy coarse class cues, and most capital-of test strings overlap their subjects.
3. **Nonspecific margin shifts.** Shuffled maps, unrelated subjects, mean patches and norm-matched noise all shift the answer margin substantially, and they also flip a non-trivial fraction of pairs. Raw patch gains and raw flip rates therefore overstate specificity.
4. **Calibration-limited interface rank.** A map fit on $n$ centred calibration points has at most $n-1$ data-identified directions. Every full map in these studies includes an unidentified completion; rank truncations must be read against that bound.

**Contributions.** We do not propose a new method. We provide: (i) an independent replication of cross-family subject-state transfer on a capital-of template, internally frozen before held-out evaluation, with a null suite that includes shuffled, unrelated, mean and norm-matched controls plus cluster-aware uncertainty; (ii) a frozen test of map composition; (iii) an interface-rank study that separates calibration-identified rank, transmitted payload and model size; (iv) an inconclusive but fully documented dark-memory attempt; (v) retrospective post-hoc strata (subject–answer overlap; same- vs cross-class) that bound how far correspondence-specific effects can be read as entity-level factual transfer; and (vi) three evaluation lessons for cross-model patching studies (Section 7.2). Of these, the noninferiority lesson restates a known statistical issue [@quartagno2020noninferiority] and the rank lesson is elementary linear algebra. We present both as cautions illustrated by our data, not as discoveries.

# Related work

**Representation similarity.** CCA-based [@raghu2017svcca] and kernel [@kornblith2019cka] indices quantify cross-network similarity. The Platonic Representation Hypothesis argues for convergence [@huh2024platonic]. Sparse-autoencoder feature spaces show partial universality across LLMs [@lan2024saeuniversal].

**Cross-space linear maps and stitching.** Orthogonal Procrustes has a closed-form SVD solution [@schonemann1966procrustes]. It became standard for aligning word-embedding spaces [@mikolov2013exploiting; @xing2015normalized; @smith2017offline; @conneau2018muse]. Relative representations and closed-form latent translation stitch independently trained encoders and decoders [@moschella2023relative; @maiorca2023translation]. Model stitching tests functional compatibility through learned interfaces [@lenc2015equivariance; @bansal2021stitching; @csiszarik2021similarity], and affine residual-stream stitching transfers features between LLMs within a family [@chen2025stitching].

**Causal interventions and factual recall.** Activation patching derives from causal mediation analysis [@vig2020causal; @geiger2021causal]. Factual associations are concentrated at subject positions in middle layers [@meng2022rome; @meng2023memit; @geva2021kv; @geva2023dissecting], and relation decoding is often approximately linear [@hernandez2024linearity]. Patching conclusions depend on the metric and corruption scheme [@zhang2024patching; @heimersheim2024patching], and patches can change behaviour through directions unrelated to the hypothesised mechanism [@makelov2023subspace]. Patchscopes patch states across models for inspection [@ghandeharioun2024patchscopes].

**Elicitation and hidden knowledge.** Measured factual knowledge depends on the prompt [@petroni2019lama; @jiang2020know] and is inconsistent across paraphrases [@elazar2021consistency]. Internal states can carry knowledge that outputs do not express [@burns2023latent; @gekhman2025insideout]. The source's "dark memories" follow @gekhman2025insideout.

**Latent communication and low rank.** Learned KV-cache projections can carry information between LLMs [@fu2026c2c]. Low intrinsic dimension [@aghajanyan2021intrinsic] and low-rank adaptation [@hu2022lora] motivate asking whether cross-model interfaces are low rank.

# Method

## Alignment map

Let model A (donor) and model B (recipient) have residual widths $d_A$ and $d_B$. For $n$ calibration facts we collect hidden states $X \in \mathbb{R}^{d_A\times n}$ and $Y \in \mathbb{R}^{d_B\times n}$, one column per fact, at matched token sites. Centre them: $\tilde X = X - \mu_A \mathbf{1}^\top$ and $\tilde Y = Y - \mu_B \mathbf{1}^\top$. With the thin SVD of the cross-covariance,

$$
M = \tilde Y \tilde X^\top = U \Sigma V^\top, \qquad R = U V^\top \in \mathbb{R}^{d_B \times d_A},
$$

$R$ is a semi-orthogonal maximiser of $\operatorname{tr}(R^\top \tilde Y \tilde X^\top)$ [@schonemann1966procrustes]. The causal studies (002--003c) use one global Frobenius scale and the affine map

$$
s = \frac{\lVert \tilde Y\rVert_F}{\lVert \tilde X\rVert_F}, \qquad f_{A\to B}(x) = \mu_B + s\, R\,(x - \mu_A).
$$

Fits use float64 and calibration facts only. The geometry studies (001/001b) used the repository's earlier least-squares scale with final-prompt-token states.

**Scale orientation.** The source states that the scale is chosen to match the recipient's overall spread. Our $s$ (recipient norm over donor norm) does that for the map above. As printed on the source page (accessed 2026-12-01), however, the formula is $\lVert\tilde Z_A\rVert_F/\lVert\tilde Z_B\rVert_F$ with A the donor, which is the reciprocal. The difference is large: for the 002 layer pair, refit on 300 facts in 003c, $s \approx 1.727$, versus $\approx 0.579$ under the printed formula. We follow the stated intent and flag the printed formula as unresolved.

**Rank and identifiability.** Centring gives $\operatorname{rank}(M) \le \min(d_A, d_B, n-1)$. This bound applies to every causal map in the paper, not only the 003b rank study. With the 003b/003c calibration size $n = 300$ and $d_A = 1536$, at most 299 singular values are non-zero; numerically $\sigma_{299} \approx 26.2$ and $\sigma_{300} \approx 2.4\times10^{-10}$. The sealed 002 map was fit on $n_{\mathrm{cal}} = 184$ facts and has archived numerical rank 183 of 1,536 (`map_diagnostics.rank`). The 003a maps were fit on $n_{\mathrm{cal}} = 300$ facts (`map_calibration_n` in the sealed checkpoint); their numerical ranks are not separately archived but are bounded by 299. Any semi-orthogonal $R$ that agrees with $U_{:,1:r}V_{:,1:r}^\top$ on the calibration span attains the same objective. The remaining $d_A - r$ directions of the thin-SVD solution are therefore *not identified* by the calibration data---about 88% of the 002 map's directions and, for $r = 299$, $1536 - 299 = 1237$ directions in the 003b full map. The particular completion returned depends on the numerical SVD; shuffled maps share the same deficiency. We call $R_r = U_{:,1:r}V_{:,1:r}^\top$ with $r = n_{\mathrm{cal}}-1$ the *calibration-supported* map when that rank is used as a candidate.

**Rank-$k$ interface (003b).** $R_k = U_{:,1:k}V_{:,1:k}^\top$, with the same means and scale. It factorises into an encoder $z = V_{:,1:k}^\top (x - \mu_A) \in \mathbb{R}^k$ and a decoder $\hat y = \mu_B + s\,U_{:,1:k}\,z$, so a message is $k$ numbers. This truncates the map in its cross-covariance basis; the source instead projects each model onto its own principal components.

**Composition (003a).** With $f_{A\to B}$ and $f_{B\to C}$ fit on the same calibration facts at a shared B layer, the composed map $f_{B\to C} \circ f_{A\to B}$ is computed algebraically, with no forward pass through B. It is compared with a direct $f_{A\to C}$ fit on the same facts.

## Intervention and scoring

For the prompt `The capital of {subject} is`, we locate the last token overlapping the subject span using offset mappings, failing closed on ambiguity. We read the block-output residual at that index with a forward hook on decoder block $\ell$. For a donor/recipient pair $(d, r)$ with distinct answers $a_d \ne a_r$, we overwrite the recipient's state at its own subject index with $f(h_A(d))$ and run the remaining blocks unchanged (no KV cache). Identity patches are a numerical noise floor rather than an exact zero: in 002, eligible identity gains have mean $\approx 0$ with max absolute value 0.102 nats; in 003a, 79% of eligible pairs have a non-zero identity gain (SD 0.013, max absolute 0.047 nats; Track E follow-up).

Each answer string is scored by its summed, teacher-forced continuation log-probability with a fixed leading space. The scores are not length-normalised. On the recipient prompt the *margin* is $m = \log P(a_d) - \log P(a_r)$, and the *gain* of condition $c$ is $g_c = m_c - m_{\text{clean}}$. A positive gain can come from a higher donor-answer probability, a lower recipient-answer probability, or both. Our archives store only margins, so these components cannot be separated after the fact. The *primary contrast* is

$$
\Delta = g_{\text{aligned}} - \frac{1}{3}\sum_{j=1}^{3} g_{\text{shuffled},j},
$$

where the shuffled maps are fit identically after permuting calibration correspondences with fixed seeds. $\Delta$ estimates *correspondence-specific* movement relative to this comparator: shuffled maps destroy entity-level pairings and also coarse cues such as country class. A positive $\Delta$ therefore does not by itself establish entity-level answer specificity. Margins are log-odds-like quantities between two candidates; we do not interpret them as amounts of information transferred.

The *two-choice transfer rate* is the fraction of eligible pairs whose patched recipient prefers $a_d$. Eligibility requires each unpatched model to prefer its own correct answer under the same two-candidate rule (on A and C in 003a), so the clean rate is 0 by construction. Eligibility is computed and stored before any patched outcome is examined. Control flip rates are likewise defined on eligible pairs (a pair flips under condition $c$ when $m_{\text{clean}} + g_c > 0$).

## Controls

Every condition is scored on every pair: clean recipient; identity patch; within-model positive control (the recipient's own state for the donor subject, patched into the recipient prompt); aligned map; three shuffled maps; the aligned map applied to an unrelated subject with a different answer; the recipient's calibration mean; and a norm-matched random vector. 003b adds rank-matched shuffled maps, random orthonormal bases and random projections at matched rank. 003c uses a per-fact union of negative controls.

## Statistics

Primary intervals are paired percentile bootstraps with the pair as the unit [@efron1979bootstrap]: 10,000 resamples with seed 42 in 002, 003a and 003b. In 002 and 003a each entity appears in at most one eligible pair and in one role, which supports treating pairs as exchangeable for that bootstrap; class and region strata remain dependent across pairs that share a country class. Causal gates require the two-sided 95% lower bound (2.5th percentile) to exceed 0. The 003a rate noninferiority gate uses the one-sided 5th percentile. As robustness checks only, we resample by donor region, recipient region and shared-answer component [@cameron2008cluster] and report Kish effective cluster counts [@kish1965survey]. Region labels are proxies derived from Wikidata entity-id prefixes. A pass is called *cluster-fragile* if an essential lower bound fails under one of these schemes; this never reverses a decision. For very small binary denominators we report Wilson [@wilson1927probable] and Clopper--Pearson [@clopper1934confidence] intervals. Subject–answer overlap rates and same- versus cross-class contrasts reported below are *retrospective / post-hoc descriptive* analyses from evidence revision `track-e-review-followup-01`; they do not change frozen decisions.

## Design discipline and claim modes

Studies were specified prospectively in versioned protocols. Frozen configurations and analysis plans were committed to git before held-out evaluation; we did not register them publicly. Git history shows the 002 freeze and approval committed about one minute before the sealed run started, the 003a analysis plan about two hours before, and the 003b plan before its held-out run. The sealed 002 run records git SHA `286fac5`, a six-line loader change in `causal/dataset.py` committed 23 seconds after the freeze commit `19cb60a` and seconds before launch; provenance for 003a is recorded in `checkpoint_identity.json` (dataset/freeze hashes and `map_calibration_n`) rather than a git SHA field on the manifest. The 001b protocol was first committed together with its results, so git cannot show it was frozen first; the experiment record states that it was approved beforehand. Table 3 gives each study's claim mode. 001 is a pilot without a held-out set, and 003c stopped at development.

## Conceptual overview (schematic)

The following figures are **schematics**. They summarize the measurement pipeline and two design motifs; they do not report empirical magnitudes and do not claim entity-level knowledge transfer.

![Schematic methods pipeline: donor and recipient models, centred Procrustes calibration (with shuffled-correspondence controls), held-out subject-state intervention, and two-answer margin scoring. Conceptual only; not empirical results.](../figures/fig_methods_pipeline.pdf){width=100%}

![Schematic: direct versus algebraically composed maps (003a) and rank-$k$ encoder/decoder interface (003b). Conceptual only; empirical composition and rank results appear later.](../figures/fig_methods_composition_rank.pdf){width=100%}

# Experimental setup

Table: Models. All are base models; revisions are pinned in `models.lock.json`. Block counts are from verified hidden-state counts (Qwen, SmolLM2) and the model configuration (OLMo).

| Role | Model | Revision (pinned) | Blocks / width |
|------------------|----------------------------------|---------------------------------------|--------------|
| A (donor) | Qwen2.5-1.5B [@qwen2024qwen25] | `8faed761d45a…` | 28 / 1536 |
| B (recipient; intermediate in 003a) | SmolLM2-1.7B [@allal2025smollm2] | `effd688a1292…` | 24 / 2048 |
| C (recipient in 003a) | OLMo-2-0425-1B [@olmo2025olmo2] | `a1847dff3500…` | 16 / 2048 |

All studies use the template `The capital of {subject} is`. Facts come from public geographic names (001/001b) and Wikidata `P36` (capital) statements on administrative entities (002 test expansion and 003a--c) [@vrandecic2014wikidata]. Each study is entity-disjoint from all earlier ones; 003b and 003c are also answer-disjoint, which limited their size. Splits are deterministic (seed 42) and entity-disjoint, and donor/recipient pairs have distinct answers.

Table: Datasets, splits and frozen configurations. Layer offsets count back from the final block; block indices are zero-based. For 002 the cal/dev columns are entity counts on the original list; the sealed test evaluates pairs from the expansion. For 003a--c the cal/dev/test columns are *pair* counts (003b/003c also list entity totals in the Entities column). Map calibration size $n_{\mathrm{cal}}$ is the number of facts used to fit the Procrustes map.

| Study | Entities | Split units (cal / dev / test) | $n_{\mathrm{cal}}$ (map) / numerical rank | Layers (offset → block) |
|--------|-------------------------|------------------------------|----------------------------------|------------------------------------------------|
| 001 | 48 countries | entities: 36 / 12 / --- | 36 / (geometry) | final prompt token; grid of −1/−5/−9 |
| 001b | 294 subnational | entities: 205 / 44 / 45 | 205 / (geometry) | −9 → −9, final prompt token |
| 002 | 307 + 21,574 test expansion | original entity cal/dev; 4,000 of 10,787 test *pairs* evaluated | 184 / 183 | Qwen −5 (23) → SmolLM2 −13 (11) |
| 003a | 5,801 | *pairs:* 393 / 131 / 2,376 | 300 / ≤299 (not archived) | Qwen −9 (19), SmolLM2 −5 (19), OLMo −13 (3) |
| 003b | 1,735 | *pairs:* 520 / 173 / 173 | 300 / 299 | as 002; rank grid {8, 16, 32, 64, 128} ∪ {r} |
| 003c | 615 | entities: 369 / 123 / 123 | 300 / ≤299 | as 002 (map refit on 300 facts) |

**Layer grid.** Development searched only offsets {−5, −9, −13}. The source reports transfer peaking at 22--38% of the *recipient's* depth (counting convention unstated). The relevant comparison is therefore the recipient block, not the donor block: SmolLM2 block 11 of 24 (≈46--50%) in 002, 003b and 003c, and OLMo block 3 of 16 (≈19--25%) in 003a. So 002 sits moderately above the reported band, while 003a is at or inside it. The donor layer in 002 (Qwen block 23 of 28, ≈82--86%) is deep, but that is not the source's stated peak coordinate. We did not run a controlled depth sweep.

# Results

Table: Summary of all studies. Counts are eligible / screened where eligibility applies.

| Study | Claim mode | $n$ | Primary result | Decision |
|--------|-------------------------------|------------|--------------------------------------------------|-------------------------------------|
| 000 | infrastructure | --- | pinned models load; valid hidden states | memo only; no quantitative claim |
| 001 | exploratory pilot | 12 dev | 9/9 pairs beat shuffle on NMSE; 1/9 beat target mean | geometry signal |
| 001b | confirmatory (geometry only) | 45 test | NMSE 0.548 vs shuffled 1.067 | H1 supported |
| 002 | confirmatory (narrow) | 3,769 / 4,000 | $\Delta$ = 1.386 nats [1.255, 1.516]; correspondence-specific, not entity-proof | narrow transfer vs shuffled supported |
| 003a | confirmatory | 1,835 / 2,376 | composed − direct rate −0.0022; primaries 0.173 / 0.284 nats; both near control flip floor | pass; qualified (cluster-fragile) |
| 003b | exploratory (prospective) | 131 / 173 | held-out rank 299; grid ranks lose raw gain (dev); matched-null pass | exploratory pass; cluster-fragile |
| 003c | exploratory (prospective) | 1 / 123 | 0/1 recovered | `fail_null_controls`; inconclusive |

Experiment 000 verified that both pinned models load and return hidden states (Qwen 29 states of width 1536; SmolLM2 25 of width 2048). It has no checksummed raw archive and supports no scientific claim.

## Geometric alignment (001, 001b)

In the 001 pilot (36 calibration and 12 development countries; final prompt token), all nine fitted maps had lower held-out normalised MSE (NMSE, relative to the calibration target mean) than shuffled maps (Appendix Table 9). Only −9→−9 beat the target-mean baseline (0.700 vs shuffled 1.255). Cosine similarities were 0.85--0.996 even for maps with NMSE above 1, so cosine discriminated poorly between maps. The confirmatory geometry test 001b froze −9→−9 on a new subnational set and evaluated it once on 45 test entities. It supported H1: NMSE 0.5485 vs shuffled 1.0666, with a gain over shuffle of 0.771 (conditional bootstrap 95% [0.625, 0.921]).

![Held-out geometric alignment. Left: 001 exploratory pilot, all nine layer pairs (development, 12 entities): fitted-map vs shuffled-map NMSE; dashed line is the target-mean baseline (NMSE = 1). Right: 001b confirmatory test of the frozen −9→−9 pair (45 test entities); annotation gives the gain over shuffle with its conditional bootstrap interval. NMSE is relative to the calibration target mean; final prompt token. Source: Track E evidence package (verified archived campaign manifests).](../figures/fig_001_geometry_nmse.pdf){width=100%}

These results establish held-out geometric alignment only. The causal configuration chosen later in 002 used a different token site, layers, scale convention, dataset and endpoint. So the fact that the geometry-selected and causally selected layers differ is an observation about our choices, not a controlled finding about where each kind of optimum lies.

## Correspondence-specific transfer and nonspecific shifts (002)

The frozen configuration was selected on 30 development pairs (29 eligible; $\Delta$ = 10.88 [8.95, 12.75]). A pre-test power analysis targeting $\delta_0 = 0.5$ nats (with σ inflated 1.5×) required about 2,053 eligible pairs. A fresh test set was therefore curated and approved before any test outcome was seen (Appendix A). Of the 4,000 test pairs evaluated, 3,769 were eligible. Ineligible pairs were not patched, so all estimands are defined on eligible pairs. The frozen decision rule required lower bounds above 0 for the within-model control, the aligned gain and $\Delta$, and an aligned mean above the unrelated, mean and norm-matched means. $\delta_0$ was a power target, not a gate. All criteria held (Table 4, Figure 2), and an offline audit recomputed every statistic with no discrepancies.

Table: 002 test results (3,769 eligible of 4,000 screened pairs). Gains in nats; 95% paired bootstrap.

| Condition / contrast | Mean gain | 95% CI | Ratio to aligned | Frozen criterion |
|--------------------------------------|---------|------------------|----------|------------|
| Within-model positive control | 7.232 | [7.041, 7.425] | 0.99 | LB > 0 ✓ |
| Aligned map | 7.291 | [7.096, 7.481] | 1.00 | LB > 0 ✓ |
| Shuffled maps (mean of 3) | 5.905 | --- | 0.81 | --- |
| Target mean patch | 5.563 | --- | 0.76 | aligned > ✓ |
| Norm-matched random | 5.497 | --- | 0.75 | aligned > ✓ |
| Unrelated subject | 4.541 | --- | 0.62 | aligned > ✓ |
| **Aligned − shuffled ($\Delta$)** | **1.386** | **[1.255, 1.516]** | --- | LB > 0 ✓ |
| Two-choice flip rate (aligned) | 0.139 | --- | --- | descriptive |
| Within-model / shuffled≈ / mean / norm / unrelated flip | 0.124 / 0.086 / 0.091 / 0.083 / 0.076 | --- | --- | post hoc |

The aligned map moves the margin more than shuffled-correspondence maps. The lower bound of $\Delta$ is about 2.5 times the power target. That contrast is *correspondence-specific relative to shuffled maps*; it is not, by itself, entity-level factual transfer. Several observations qualify how it should be read (post-hoc quantities from evidence revision `track-e-review-followup-01` unless noted):

- **Subject–answer overlap.** Among eligible pairs, the answer string contains or is contained in the subject for 83.0% of donors and 82.1% of recipients (exact equality 35.6% / 36.7%). Expansion-wide overlap is 80.0% of 21,574 entities, against ≈15% on the 184 calibration facts. Eligibility is higher for overlapping donors (97% vs 82%). $\Delta$ is similar for overlapping and non-overlapping donors (1.396 vs 1.340), so the sealed effect is not purely a copy artefact, but the test distribution is mostly name-overlap items and is not interchangeable with the calibration distribution.
- **Class-level structure (retrospective).** Same-country-class pairs yield $\Delta$ = 0.364 [0.160, 0.575] (n = 912) against 1.712 [1.559, 1.870] cross-class (n = 2,857). Excluding French donors, same-class $\Delta$ is −0.094 [−0.342, 0.161] (n = 600); Spanish-only same-class is −0.003 (n = 504). Per donor class over all pairs, mean $\Delta$ is 5.08 (GB), 3.26 (FR), 1.89 (IN), 0.47 (ES), 0.12 (MX), −0.40 (US) and −0.52 (DE). Aligned−unrelated is 3.331 when the unrelated subject is cross-class to the donor and 1.014 when same-class. These strata are unequal and confounded with overlap, tokenisation and length; they are hypotheses about mechanism, not causal proof that the effect is *only* class-level. They do show that entity-level specificity is not established.
- **Large nonspecific margin shifts and flip baselines.** Every control patch raised the margin by 4.5--5.9 nats (62--81% of the aligned gain). Control flip rates are also non-trivial: the correspondence-specific excess of aligned over shuffled is about 5.3 points (0.139 − 0.086). Because only margins were archived, donor-up versus recipient-down cannot be separated; suppression remains hypothesis H4. Raw gains or raw flip rates overstate specificity.
- **Weak within-model positive control.** Aligned and within-model mean gains are nearly equal (difference −0.059 [−0.189, 0.070]); the within-model contrast over shuffled is 1.327, slightly below $\Delta$. The positive control flips only 12.4% of pairs. The patch site therefore carries limited answer-determining information even within one model. The source reports a self-swap median of 55% under generation accuracy; the endpoints are not comparable, but the contrast in scale is worth noting.
- **$\Delta$ distribution and length.** Mean $\Delta$ is 1.386, median 0.915, and 60.8% of pairs have $\Delta > 0$. Clean margins are strongly negative on average (−18.4 nats), so most pairs cannot flip under any patch. Clean margin correlates −0.44 with donor-minus-recipient answer length, and $\Delta$ correlates +0.16 (descriptive; margins are unnormalised sums).
- **Regional heterogeneity (retrospective audit).** Resampling by donor region (7 regions, effective count ≈ 4.0) gives [0.228, 2.728], still above 0. Omitting French donors (n = 1,142) gives a mean of 0.570; omitting Spanish donors gives 1.907. Recipient-region [0.898, 1.841] and answer-component [1.254, 1.522] intervals are narrower. Region is a coarse proxy.

The development estimate was about eight times the test estimate. Layer-selection optimism and the shift from low-overlap calibration entities to high-overlap Wikidata administrative units are plausible contributors.

![002 test contrasts in nats: means and 95% paired bootstrap intervals over the 3,769 eligible of 4,000 screened pairs. The top two rows are raw gains; the bottom row is $\Delta$. Dotted line: power target $\delta_0 = 0.5$, which was not a decision gate. Source: Track E evidence package (independently recomputed from per-pair rows).](../figures/fig_002_causal_contrasts.pdf){width=72%}

![002 retrospective strata of $\Delta$ (nats; means and 95% pair-bootstrap intervals): cross-class vs same-class, France-exclusion, and overlap splits. Label: post-hoc descriptive; frozen decision unchanged. Source: `track-e-review-followup-01`.](../figures/fig_002_posthoc_strata.pdf){width=85%}

## Composition (003a)

Recipient C was OLMo-2-1B. The composed Qwen→SmolLM2→OLMo map and the direct Qwen→OLMo map were evaluated on the same 1,835 eligible pairs (of 2,376). The frozen gates were:

1. within-C positive control: lower bound > 0;
2. direct primary: lower bound > 0;
3. composed primary: lower bound > 0;
4. noninferiority of the composed two-choice rate: one-sided lower bound of (composed − direct) > −0.10;
5. at least 505 eligible pairs and attrition ≤ 5%.

A margin-harm check (paired lower bound > −0.5 nats) was reported descriptively and was not a gate. All gates passed, and an offline audit reproduced the decision.

Table: 003a test results (1,835 eligible of 2,376 pairs). Nats except rates; 95% intervals. Bold cluster intervals include 0.

| Estimand | Mean | Pair CI | Donor-region CI | Recipient-region CI |
|-------------------------------------|---------------|--------------------------|----------------------|----------------------|
| Within-C positive control | 3.357 | [3.142, 3.574] | [2.706, 4.118] | [2.498, 4.497] |
| Direct primary (vs shuffled direct) | 0.173 | [0.084, 0.261] | **[−0.080, 0.464]** | **[−0.005, 0.332]** |
| Composed primary (vs shuffled chain) | 0.284 | [0.198, 0.371] | **[−0.058, 0.640]** | [0.137, 0.430] |
| Raw gain difference, composed − direct | 0.091 | [0.046, 0.136] | **[−0.123, 0.360]** | [0.031, 0.171] |
| Difference of primaries (post hoc) | 0.111 | [0.045, 0.178] | --- | --- |
| Two-choice rate, direct / composed | 0.061 / 0.059 | --- | --- | --- |
| Control flip rates (within-C / shuffled≈ / mean / norm / unrelated) | 0.087 / 0.049 / 0.046 / 0.048 / 0.049 | --- | --- | post hoc |
| Rate difference, composed − direct | −0.0022 | [−0.0071, 0.0027]; one-sided LB −0.0065 | [−0.0077, 0.0030] | [−0.0067, 0.0034] |

The composed and direct maps agree closely in direction: 22 of 1,835 pairs (1.2%) are discordant in flip outcome, and both shuffled-relative primaries are positive. Both flip rates also sit only about one point above the nonspecific control floor (≈4.6--4.9%), so "composed maps perform like the direct map" here means agreement of two weak signals near that floor. Subject–answer overlap on the 003a entity list is 58.6%; only 91 eligible pairs are same-class, so class stratification is uninformative for 003a (same-class direct primary 0.412 [0.122, 0.710] on n = 91). The 003a unrelated-subject mean gain 1.89 is over the 1,834 non-null unrelated rows (one eligible pair has a null unrelated control).

Four qualifications apply:

1. **Cluster fragility.** Under donor-region resampling (44 regions, effective ≈ 14), the lower bounds of both the direct and composed primaries fall below 0. Under recipient-region resampling (effective ≈ 16), the direct primary's lower bound does too. The rate-difference intervals stay well inside the margin under all schemes.
2. **Small specific effects near the control floor.** Both primaries are under 0.3 nats. The raw direct gain (2.31) only modestly exceeds the unrelated (1.89), mean (1.89) and norm-matched (2.05) gains. The raw gain difference (0.091) and the difference of control-adjusted primaries (0.111) subtract different nulls and should not be equated; neither supports a claim that composition is superior.
3. **An uninformative absolute margin.** The 10-point margin was set when development showed a 0.19 rate on 16 pairs. On the test sample, the direct rate was 0.061. A post-hoc rerun of the frozen rate bootstrap with *every* composed success set to 0 gives a difference of −0.061 and a one-sided lower bound of −0.070. That would still pass the −0.10 gate (`manuscript/analysis/posthoc_003a.json`). Absolute margins become uninformative when the reference rate is low [@quartagno2020noninferiority]. Separately, the rate-NI gate compares two rates that are each only about one point above the control flip floor, so the 22 discordant pairs are mostly noise around that floor. The frozen decision stands as recorded. We do not claim equivalence.
4. **Identity noise floor.** Identity gains are non-zero for 79% of eligible pairs (Section 3.2); the effect is small against a 0.17-nat primary but should not be described as exact invariance.

![003a test effects in nats (means and 95% paired bootstrap intervals; 1,835 eligible of 2,376 pairs): within-C positive control, direct and composed primaries (each aligned minus its mean shuffled gain), and "paired diff", the raw gain difference composed − direct. The cluster intervals in Table 5 are wider and include 0 for the direct and composed primaries under donor-region resampling. Source: Track E evidence package (independently recomputed from per-pair rows).](../figures/fig_003a_primary_effects.pdf){width=95%}

## Interface rank (003b)

003b asked how far the 002 map can be truncated while keeping at least 90% of its specific effect. Let $F$ be the full map's specific effect (aligned minus full-rank shuffled) and $C_k$ the rank-$k$ specific effect (aligned minus rank-matched shuffled). The per-pair surplus is $D = C_k - 0.9F$, and passing requires $\mathrm{LB}(D) > 0$ along with the control, full-map and compressed-vs-shuffled gates. The study was prospectively exploratory: confirmatory power needed at least 1,358 eligible pairs, against a test capacity of 173 pairs.

Table: 003b development retention by rank (nats; 95% paired bootstrap; 129 eligible of 173). Development $F$ = 0.598 [0.350, 0.874].

| Rank $k$ | $C_k$ (matched null) | Surplus $D$ | Common-null $D$ | Raw $G_k-G_{\mathrm{full}}$ |
|-----------|---------------------------|---------------------------|---------------------------|---------------------------|
| 8 | 0.501 [0.267, 0.754] | −0.037 [−0.203, 0.127] | −0.181 [−0.284, −0.078] | −0.241 [−0.357, −0.127] |
| 16 | 0.547 [0.272, 0.840] | 0.009 [−0.142, 0.166] | −0.134 [−0.217, −0.050] | −0.194 [−0.284, −0.105] |
| 32 | 0.604 [0.308, 0.926] | 0.066 [−0.097, 0.240] | −0.069 [−0.148, 0.012] | −0.129 [−0.206, −0.051] |
| 64 | 0.500 [0.282, 0.735] | −0.038 [−0.164, 0.096] | −0.085 [−0.146, −0.023] | −0.144 [−0.209, −0.081] |
| 128 | 0.490 [0.265, 0.732] | −0.048 [−0.159, 0.068] | −0.073 [−0.127, −0.021] | −0.133 [−0.191, −0.077] |
| 299 (dev) | 0.888 [0.650, 1.152] | 0.350 [0.237, 0.470] | 0.055 [0.005, 0.105] | −0.005 [−0.049, 0.039] |

Table: 003b held-out frozen rank 299 (131 eligible of 173). Held-out $F$ = 0.929 [0.584, 1.299].

| Estimand | Mean | 95% CI |
|---|---:|---|
| $C_{299}$ (matched null) | 1.122 | [0.780, 1.490] |
| Surplus $D = C-0.9F$ | **0.286** | **[0.151, 0.423]** |
| Common-null surplus | 0.080 | [0.001, 0.161] |
| Raw $G_{299}-G_{\mathrm{full}}$ | −0.013 | [−0.082, 0.054] |
| Matched-shuffle gain difference (compressed − full) | −0.207 | [−0.324, −0.088] |
| $C-F$ (matched null) | 0.193 | [0.056, 0.331] |

**Ranks 8--128.** Every grid rank had a matched-null specific effect clearly above 0, but none demonstrated 90% retention under the frozen matched-null surplus gate. On comparators that do not weaken with rank, loss *is* demonstrated: raw compressed-minus-full gain is negative with intervals excluding 0 at every grid rank (about 5--10% of the full raw gain), and the common-null surplus has upper bounds below 0 at ranks 8, 16, 64 and 128. The matched-null compressed-minus-full contrast can include 0 because the null itself changes with rank; that is why Section 7.2 recommends common nulls. Rank 8 keeps 99.3% of the cross-covariance spectral energy yet does not pass, so spectral energy is not a proxy for causal retention.

**Rank 299 as interface engineering.** The only passing rank equals $n_{\text{cal}} - 1$. $R_{299}$ keeps every data-identified direction and drops only the unidentified completion (Section 3.1). The cleanest held-out near-retention evidence is the raw-gain comparison (2.802 vs 2.815 nats; difference −0.013 [−0.082, 0.054]). The held-out matched-null primary pass ($D$ = 0.286) depends on a weaker matched shuffle: $C-F$ = 0.193 [0.056, 0.331] arises because rank-matched shuffles are weaker than full shuffles by 0.207 [0.088, 0.324] in gain, while raw gains barely differ. The common-null surplus 0.080 [0.001, 0.161] is the more conservative retention summary. Practically:

- the transmitted interface shrinks from 1,536 to 299 coordinates (5.14× fewer; an 80.5% rank reduction);
- a float32 message shrinks from 6,144 + 64 = 6,208 bytes to 1,196 + 64 = 1,260 bytes (4.93×), assuming 64 bytes of metadata either way;
- static map storage shrinks from 12.60 MB to 4.30 MB (both including means and scale).

This does not show a compact knowledge subspace, and it compresses no model parameters. A larger calibration set would raise $r$.

**Retention above 100%.** The matched-null ratio for rank 299 is 1.122 / 0.929 ≈ 1.21. Rank-matched shuffled maps produced smaller gains (1.68) than full-rank shuffled maps (1.89). The ratio is consistent with this difference in null strength, and the common-null comparison is far smaller. We therefore do not read it as superiority, and we have not established the mechanism.

**Robustness, class split and comparison.** Under donor-region resampling (11 regions, effective ≈ 5.3) the held-out surplus lower bound is −0.010, so the result is cluster-fragile. On the tiny held-out same-class subset (n = 13), full-map $F$ is 0.041 against 1.026 cross-class (n = 118); this agrees in direction with the 002 class split but is not a powered test. Subject–answer overlap on the 003b entity list is 51.6%. The source's per-model PCA curve (for example, a median 57% of full accuracy at 128 components) measures a different estimand under a different metric. Our results neither confirm nor contradict it.

![003b rank–utility. Left: rank-$k$ specific effect $C_k$ (aligned minus rank-matched shuffled). Right: retention surplus $D = C_k - 0.9F$ (blue: development, 129 eligible; orange: held-out frozen rank 299, 131 eligible of 173 screened) and the descriptive common-null surplus (grey). Development $F$ and held-out $F$ are in the tables above. Bars are 95% paired bootstrap intervals (10,000 resamples, seed 42). Source: Track E evidence package (independently recomputed from paired contrasts and the archived development curve).](../figures/fig_003b_rank_curve.pdf){width=100%}

![003b development raw-gain sensitivity: compressed minus full raw gain by rank (post-hoc; intervals exclude 0 at grid ranks). Source: `track-e-review-followup-01`.](../figures/fig_003b_raw_gain_sensitivity.pdf){width=75%}

## Dark memories (003c)

003c asked whether an aligned donor state can elicit a capital the recipient fails to retrieve. The operational definition was strict:

- **Donor-known:** the donor prefers the correct answer on at least 3 of 4 frozen paraphrases under two-candidate scoring.
- **Recipient-failed:** the recipient fails all four. This is a *recognition* failure; spontaneous free generation was recorded as a secondary outcome.
- **Primary endpoint:** recovery of the two-choice preference, contrasted with a per-fact union of negative controls.

The source's eligibility differs. It starts from misses in direct recall and requires evidence that the fact can be retrieved another way (in-context examples, a paraphrase, or ranking), which qualified 56% of 2,600 misses.

Under the two-candidate scoring rule, SmolLM2 preferred the listed answer on 117 of the 123 development facts (95.1%). That is *not* independent evidence of capital knowledge: 43.6% of 003c entities have subject–answer string overlap, so many "known" items can be solved by name copying. Only 1 fact was eligible (0.81%; eligibility funnel figure below). That fact was not recovered: its margin moved from −1.094 to −2.203. No control and no greedy-generation probe recovered it either. Aligned recovery is 0/1 (Wilson 95% [0, 0.79]; Clopper--Pearson [0, 0.975]). The formal status is `fail_null_controls`, but the result is scientifically inconclusive. It neither estimates a recovery rate nor bears on whether the recipient stores the fact. Under its approval, the held-out split was not opened and no further runs were made.

![003c development eligibility funnel (123 facts screened, 1 eligible). Source: Track E evidence package (counts independently recomputed from raw margins).](../figures/fig_003c_eligibility_funnel.pdf){width=70%}

# Comparison with the source

Table: Source and replication side by side. Values are reported separately because the endpoints differ.

| Aspect | Source [@cheng2026platoskey] | This report |
|--------------|--------------------------------|--------------------------------|
| Models, pairs | 12 base LLMs (1.5B--27B), 20 pairs | 3 base models (1--2B); 1 pair, 1 triple |
| Relations | 16 | 1 (capital-of); mostly name-overlap test items in 002 |
| Layer selection | validation transfer accuracy; peak at 22--38% of *recipient* depth | offsets {−5, −9, −13}; recipient SmolLM2 11/24 (≈46--50%) in 002/003b/c; OLMo 3/16 (≈19--25%) in 003a |
| Map fit | < 5,000 facts both models recall | $n_{\mathrm{cal}}$ = 184 (rank 183) in 002; 300 (rank ≤299 / 299) in 003a--c |
| Scale | stated: match recipient spread; printed ratio $\lVert\tilde Z_A\rVert_F/\lVert\tilde Z_B\rVert_F$ | $\lVert\tilde Y\rVert_F/\lVert\tilde X\rVert_F$ (recipient / donor) |
| Transfer endpoint | generation accuracy: median 41% (controls ≤ 2.2%); self-swap median 55% | $\Delta$ = 1.386 nats; aligned flip 13.9% with control flips ≈7.6--12.4% |
| Eligibility | facts both models recall | both prefer own answer (two-candidate); often trivial under name overlap |
| Composition | median 99% of direct accuracy (47 chains) | flip rates 0.059 vs 0.061 (both ≈1 pp above control floor); primaries 0.284 vs 0.173 nats |
| Dimensionality | per-model PCA; 128 PCs → median 57%, 256 → 74% | map-SVD; grid ranks lose raw gain; 299 = $n_{\text{cal}}-1$ passes held-out matched null |
| Dark memories | 267 / 1,463 qualified recovered (18%); controls ≤ 1.1% | 0 / 1 eligible recovered (recognition-failure rule) |

Only a narrow directional claim is shared: mapped states beat shuffled-correspondence controls. The source measures generation of the donor's answer with controls near 2%; here the correspondence-specific flip excess is about 1--5 points over a 5--9% control floor, on mostly name-overlap items, with within-class $\Delta$ near zero outside one donor class. Composition agreement likewise concerns two weak rates near that floor. Endpoints, layers, eligibility and models differ too much for magnitudes to be compared.

# Discussion

## What the evidence supports

Within one relation and small base models, three claims hold under frozen, held-out evaluation:

- calibration-only Procrustes maps capture held-out geometry beyond chance correspondence;
- mapped subject states raise the donor-vs-recipient margin more than shuffled-correspondence maps do (*correspondence-specific* contrast);
- algebraically composed maps behave like direct maps at similarly weak flip rates near the nonspecific control floor.

The supporting effects are specific relative to shuffled maps, but they sit on top of large nonspecific margin shifts and non-trivial control flip rates. Retrospective strata show that most of the 002 $\Delta$ is carried by cross-class pairs and that same-class $\Delta$ is near zero outside French donors; subject–answer overlap is high. Several lower bounds depend on how dependence is modelled. The results show that a linear interface between these models carries some correspondence-related signal on a capital-of template. They do **not** establish entity-level factual transfer, quantify knowledge moved, or show that the recipient acquires anything it lacked.

## Lessons for evaluating cross-model patching

1. **Report the full null suite and raw gains.** In our data, shuffled maps, unrelated subjects, mean patches and norm-matched noise produced 62--81% of the aligned raw gain. Single-control contrasts or raw flip rates would overstate specificity. Related work warns that patches can act through unintended directions [@makelov2023subspace; @heimersheim2024patching]. Storing per-candidate log-probabilities would let future studies separate donor-answer gains from recipient-answer losses.
2. **Read interface rank against calibration rank.** With $n$ centred calibration points, at most $n-1$ map directions are identified. Truncation studies should keep candidate ranks well below $n$, and should report results under a common null, because matched-rank nulls change strength with rank.
3. **Scale noninferiority margins to the base rate.** An absolute rate margin larger than the reference rate cannot discriminate [@quartagno2020noninferiority]. Relative margins, or margin-scale estimands, are more informative when transfer rates are low.

## Heterogeneity and construct validity

002 and 003a show effects that vary by region, and the retrospective class split makes clear that heterogeneity is a construct-validity issue rather than a side note: within-class correspondence is weak outside one donor class. Local or mixture-of-maps alignment remains a hypothesis for future work. With 7--44 regions, effective cluster counts of 4--16, region inferred from id prefixes, and class confounded with overlap and length, frequency, tokenization or baseline difficulty could equally explain the pattern. That LMs encode geographic structure [@gurnee2024spacetime] does not by itself imply region-specific alignment.

## Non-claims

These results do not show independent semantic modules, new learning, the presence or absence of stored but unexpressed facts, model compression, equivalence of composed and direct maps, or any transfer relevant to reasoning or coding.

# Limitations

- **Scope.** One relation; three small base models; one direction for 002, 003b and 003c, and one triple for 003a. The sealed 002 test is dominated by subject–answer name-overlap items.
- **Construct.** Correspondence-specific $\Delta$ is not entity-level proof; same-class and overlap strata are retrospective and confounded.
- **Layers.** Relative to the source's stated *recipient* depth band (22--38%), 002/003b/003c sit moderately above it (≈46--50%) and 003a is at or inside it (≈19--25%). Layers were selected on 16--30 development pairs; no controlled depth sweep was run.
- **Dependence.** Effective cluster counts are small, several results are cluster-fragile, and regions/classes are proxies.
- **Power.** 003b was underpowered (131 vs ≥ 1,358 eligible needed) and 003c had $n = 1$; both are exploratory.
- **Design.** The frozen plans were internal and git-timestamped, not publicly preregistered. The 001b freeze is not separately timestamped. Test sets for 002 and 003a were expanded after development, though before any test outcome. Class/overlap/flip-baseline analyses are retrospective (evidence revision `track-e-review-followup-01`).
- **Measurement.** Margins sum token log-probabilities without length normalisation and use one canonical answer string. Wikidata labels may be noisy. Per-candidate log-probabilities were not archived.
- **Evidence.** Primary 002/003a/003b/003c numbers are independently recomputed offline from archived rows or raw margins. Post-hoc strata and flip baselines come from `publication/paper1/analysis/review_followup/`. 001/001b are campaign-verified (activations not archived). Cluster intervals come from frozen audits; some 003a quantities are Track W post-hoc. 000 is memo-only; peak memory was mostly not recorded. The planned public subset excludes the 001/001b entity lists and raw activations and ships the 002 base set only as redacted index stubs (Appendix A), so labels and sources for those sets would not be reconstructible from a release alone.
- **Source.** The source is an unreviewed post without code, and its printed scale formula conflicts with its stated intent.

# Future work

None of the following is authorised:

1. A within-class shuffled control and/or a non-overlapping, independently verified fact set; store per-candidate log-probabilities.
2. A controlled recipient-depth sweep around the source's reported band, selecting on flip rate as well as margin.
3. Run a rank study with calibration $n \ge 5{,}000$ that compares map-SVD truncation with per-model PCA under a common null.
4. Run a source-faithful dark-memory study with recall-based misses and alternative-retrieval qualification.
5. Run a frozen test of region-local versus global maps with balanced strata.
6. Add generation accuracy as an endpoint.


# Acknowledgments {-}

**Authorship.** Matt Lewis is the sole human author (Independent Researcher; no institutional or employer affiliation is claimed).

**Use of AI tools.** Portions of the experiment code, offline analyses and manuscript prose were drafted or revised with large-language-model coding and writing agents under the author's direction. Experimental engineering used Cursor agents with Auto/default model routing; the underlying model versions are not available from retained logs. Manuscript drafts v0.1–v0.4 and the release-synchronisation passes were prepared in Anthropic's Claude Code, whose session configuration identified the model as Claude Opus 5.5 (`claude-opus-5-5`); this is the agent's self-report, not a provider export, and the reasoning-effort setting was not visible to it. The major revision following the first AI-assisted review was prepared in Cursor writing sessions that the operator reported as Opus 5.5 at medium effort; that label was not verified against session exports and is distinct from the Claude Code self-report. Later Cursor packaging sessions used Auto/default routing with unknown underlying models. The AI-assisted reviews were operator-reported as Fable 5.2 at medium effort; they are a tool-mediated process and are **not** traditional human peer review. Project coordination also used ChatGPT. Automated scripts reconcile the cited numbers against the archived evidence; the human author directed the research and accepts full responsibility for the contents, but does **not** claim personal line-by-line re-derivation of every archived statistic. No generative AI system is an author of this work. Subject-model weights used as experimental materials (Qwen2.5-1.5B, SmolLM2-1.7B, OLMo-2-1B) are pinned separately in `models.lock.json` and are not authoring tools.

# References {-}


::: {#refs}
:::

\appendix

# Study conduct and compute

**Hardware.** All studies ran on one Apple M2 Pro laptop (12 CPU cores, 32 GiB unified memory, Metal/MPS) with Python 3.12.16 and torch 2.15.0, loading one model at a time. Paid cost was \$0.

Table: Logged wall-clock time of successful stages, taken from memos and manifests.

| Stage | Wall clock (s) | Peak RSS |
|----------------------------------------|----------------|------------------|
| 000 verify | 16.2 | not recorded |
| 001 pilot / 001b test | 77.4 / 48.3 | not recorded |
| 002 development / test | 708.3 / 5,814 | not recorded |
| 003a development / test | 802 / 3,172 | not recorded |
| 003b smoke / development / held-out | ≈113 / 834.9 / 370.8 | --- / 6,842 MB / 5,971 MB |
| 003c smoke / development | 67.4 / 350.2 | not recorded |
| **Total** | **≈12,370 (≈3.4 h)** | --- |

**Conduct notes.**

- Two 002 development invocations and one 003a development invocation were aborted for runtime reasons and preserved; their elapsed times are not fully logged and are excluded above.
- One 003a test launch failed on a null unrelated-subject index before scoring; it is retained, and the fix landed before the analysed run.
- 002's pre-test power gate showed the original 31 test pairs were inadequate, so a 21,574-entity Wikidata test expansion was approved before any test outcome; the first 4,000 of 10,787 preassigned pairs were evaluated.
- 003a's test pool was likewise expanded before testing.
- 003c used 417.6 s of a 7,200 s budget; its manifest records cumulative time, which we report per stage.

**Reproducibility.** Code, protocols, frozen configurations, approvals and memos are version-controlled. Models are pinned by revision and dependencies by `uv.lock`. Test and held-out runs for 002, 003a and 003b, and the 003c runs, are archived with SHA-256 manifests and offline audits. `mise run publication:rebuild` independently recomputes the primary 002, 003a, 003b and 003c statistics from archived per-pair rows or raw margins with the frozen seeds and procedures (base evidence revision `track-e-final-corrections`). Retrospective reviewer-follow-up strata live under `publication/paper1/analysis/review_followup/` (evidence revision `track-e-review-followup-01`, deliverable commit `3bd7b7e`). `manuscript/analysis/reconcile_numbers.py` checks cited numbers against those outputs, and `mise run publication:pdf` builds this document. Gaps: 000 is memo-only; 001/001b activations are not archived; 002 is checksummed at manifest level, with pair rows embedded in the manifest.

**Code and data availability.** All code, protocols, frozen configurations, archived runs and offline analyses are held in a private repository. A public subset is being prepared but **has not been released**, and no public repository or archive is claimed here. The subset is built by a script from an explicit allowlist of tracked files at a pinned source revision; private coordination records, release-audit notes, agent logs and local paths are left out. Before any release the subset must be rebuilt from the final source revision, secret-scanned and checked offline from the candidate tree itself; its build manifest, checksums and scan results are recorded with the release, not in this paper. Licences on release:

- original research code: Apache-2.0;
- eligible paper materials (this manuscript and the paper-facing tables and figures): CC BY 4.0;
- Wikidata-derived structured fields: CC0 1.0, for the 003a–c entity lists and the 21,574 Wikidata expansion rows behind the 002 test set, consistent with Wikidata's CC0 licensing of structured data [@vrandecic2014wikidata];
- model weights: not redistributed; they are pinned by revision and remain under their upstream Apache-2.0 terms.

The 002 entity list is shipped only as a derived, index-aligned redacted file (`entities_expanded.release_redacted.jsonl`). Its 21,574 Wikidata expansion rows carry their structured fields. The 307 rows of the original 002 base set are reduced to subject, answer and class stubs without source URLs, kept only so that archived pairs stay index-aligned. These stubs are not covered by the CC0 dedication, their provenance is uncertain, and the file is not identical to the private original. Excluded altogether are the original 002 entity files (linked to Wikipedia articles; CC BY-SA obligations not addressed), the 001 and 001b entity lists (source provenance not machine-traceable), raw activations, and the experiment-000 raw outputs, which were never archived. A few archived manifests have local paths redacted in the public subset, so those files differ byte-wise from the private archives.

From the public subset alone, the offline rebuild recomputes the primary 001/001b, 002, 003a, 003b and 003c statistics from the shipped archives with the frozen seeds, and the retrospective strata analyses run from the shipped scripts. The pre-generated post-hoc report is not shipped, so it must be regenerated before `reconcile_numbers.py` can check this manuscript's numbers inside the subset. Experiment 000 is memo-only. Entity labels for the 001/001b sets and source URLs for the 002 base set cannot be reconstructed from the subset.

**Archive erratum.** A historical line in the 003b development archive notes (`experiments/003b/ARCHIVE.md`) recorded the offline audit as FAIL, contradicting the audit outputs and the independent recompute, which both report PASS. A dated, append-only erratum (2026-12-01) records the correction. The original line, the checksummed run files and all reported results are unchanged.

# Evidence map

Paths are relative to the repository root. Pinned evidence revision for this manuscript: `track-e-review-followup-01` (E deliverable commit `3bd7b7e`), layered on `track-e-final-corrections` (see `publication/paper1/HANDOFF.md`). Each entry gives the archive, the offline recompute output and the evidence status.

- **000.** *Memo-only*; no quantitative claim.
    - `experiments/000/result-memo.md`
- **001, 001b.** *Verified archived campaign result* (activations not archived).
    - `experiments/001/campaign/`, `experiments/001b/campaign/`
    - `publication/paper1/analysis/recompute_001_geometry.json`
- **002.** *Independently recomputed from per-pair rows*; post-hoc strata/flips from review follow-up.
    - `experiments/002/runs/test_1796069899836687000/`
    - `publication/paper1/analysis/recompute_002.json`
    - cluster intervals: `experiments/002/audits/`
    - post hoc: `publication/paper1/analysis/review_followup/report.json`
- **003a.** *Independently recomputed from per-pair rows*; flip baselines from review follow-up.
    - `experiments/003a/runs/test_1796097257131362000/`
    - `publication/paper1/analysis/recompute_003a.json`
    - cluster intervals: `experiments/003a/audits/`
    - post hoc: `publication/paper1/manuscript/analysis/posthoc_003a.py`; `review_followup/report.json`
- **003b.** *Independently recomputed*; raw-gain sensitivity from review follow-up; cluster intervals from `decision.json`.
    - `experiments/003b/runs/dev_1796133074363762000/`
    - `experiments/003b/runs/test_1796139177895605000/`
    - `publication/paper1/analysis/recompute_003b.json`
    - archive notes: `experiments/003b/ARCHIVE.md` (historical FAIL line retained; append-only erratum, 2026-12-01, records audit PASS)
    - post hoc: `review_followup/report.json` (`dev_rank_curve_sensitivity`)
- **003c.** *Independently recomputed from raw margins.*
    - `publication/paper1/archives/003c/`
    - `publication/paper1/analysis/recompute_003c.json`
    - closeout: `experiments/003c/CLOSEOUT.md`
- **Number reconciliation.** `publication/paper1/manuscript/analysis/reconcile_numbers.py`

\newpage

# Supplementary tables

Table: 001 pilot, final prompt token, development $n = 12$.

| Source → target offset | NMSE | Shuffled NMSE | Cosine |
|---------------|-----------|---------------|--------|
| −1 → −1 | 1.316 | 1.709 | 0.937 |
| −1 → −5 | 1.373 | 1.695 | 0.853 |
| −1 → −9 | 1.153 | 1.370 | 0.993 |
| −5 → −1 | 1.268 | 1.707 | 0.939 |
| −5 → −5 | 1.296 | 1.689 | 0.862 |
| −5 → −9 | 1.135 | 1.367 | 0.993 |
| −9 → −1 | 1.155 | 1.482 | 0.944 |
| −9 → −5 | 1.143 | 1.473 | 0.878 |
| −9 → −9 | **0.700** | 1.255 | 0.996 |

Table: Pre-test power planning against achieved eligible sample sizes.

| Study | Planning target | Planning $n$ (eligible) | Achieved eligible |
|--------|--------------------------------------------|--------------------------------------------|-------------------|
| 002 | $\delta_0$ = 0.5 nats, σ ×1.5 | 2,053 (80%) / 2,748 (90%) | 3,769 |
| 003a | rate NI 10 pp, 90%, DE 2, $\pi_{\text{disc}}$ = 0.30 | 505 (recommended); 1,014 (conservative) | 1,835 |
| 003b | 90% retention, 90% power | 1,358 (optimistic); 48,863 (conservative) | 131 (exploratory) |
| 003c | contrast LB > 0.05 | not reachable under conservative cells | 1 (exploratory) |
