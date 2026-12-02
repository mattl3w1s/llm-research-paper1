# Literature review: Publication I (Track W)

**Scope.** This review supports a technical replication report on cross-model factual-key transfer. It is a targeted review, not a systematic one. Citation keys refer to [`references.bib`](references.bib). As of 2026-12-01, every entry was verified against a primary record (arXiv API metadata, a Crossref DOI record, an official proceedings or anthology page, or library catalogues for one book). Each entry's `note` field names the record. Corrections made during verification: the current title for Lan et al.; full author lists for Gekhman et al. and SmolLM2; and ACL Anthology author order retained for Petroni et al. and Aghajanyan et al. (it differs from arXiv).

**Peer-review status.** The replication target, Cheng et al. (2026) [`cheng2026platoskey`], is a lab blog post. It has not been peer reviewed. The page links no paper and no code. ArXiv-only preprints are marked as such in the bibliography.

---

## 1. Replication target: what the source states

Source: [`cheng2026platoskey`], fetched 2026-12-01 and read in full. We report only what the page states; exact denominators are given where the page gives them.

| Aspect | Source statement |
|---|---|
| Map | Centred keys; orthogonal/semi-orthogonal Procrustes from the thin SVD of the centred cross-product; ẑ_B = μ_B + s·R(z_A − μ_A). A single Frobenius-norm scale is chosen to match the recipient's overall spread. Fit in closed form on fewer than 5,000 training facts that both models recall. |
| Scale alternatives | Least-squares scale never significantly improves transfer and is worse than the rotation in 13 of 20 pairs. Ridge, whitened rotation and MLP maps significantly beat the rotation in about 7% of comparisons. Wasserstein Procrustes (no paired facts) reaches a median 87% of the rotation's accuracy. |
| Site | Hidden state ("key") at the last **subject** token, early-to-middle layers. Layers are chosen by validation transfer accuracy, which peaks at 22–38% of depth. Selecting layers by geometric similarity (mKNN) gives a median 4.5% transfer. |
| Models / data | 12 base LLMs from 8 families, 1.5B–27B parameters; 20 model pairs; 8,800 facts over 16 relations; subject-level split. |
| Transfer | Median 41% test transfer accuracy (range 34–46%) over 20 pairs. Self-swap ceiling: median 55%. The rotation retains a median 73% of self-swap. Best random/shuffled control per pair: 0.6–2.2%. |
| Transitivity | A→B→C chains vs direct A→C on facts all three models recall: median 99% of direct accuracy; 40 of 47 chains ≥95%; minimum 92.3%. |
| Dimensionality | Each model's keys are reduced to top principal components. Median relative accuracy vs the full rotation: 16 PCs 4%, 32 PCs 13%, 64 PCs 35%, 128 PCs 57%, 256 PCs 74%, 512 PCs 87%, 1,024 PCs 90%. |
| Dark memories | Defined after [`gekhman2025insideout`]. The miss pool is 2,600 donor-recalled, recipient-missed facts. A miss qualifies if the recipient passes any of: 3-shot in-context, paraphrase, or rank-1 among ≤50 same-relation answers. 1,463 of 2,600 (56%) qualify. Rotated donor keys recover 267 of 1,463 (18%); no control exceeds 1.1%. Described as a proof of concept. |

**Implications for our design.** (i) The source's headline metric is *generation transfer accuracy*; ours is a teacher-forced log-probability margin (§3 of the manuscript). (ii) The source's compression uses *per-model PCA*; ours truncates the *map's SVD*. These are different estimands. (iii) The source's dark-memory gate requires positive evidence of alternative retrieval; ours requires uniform failure across four paraphrases. (iv) The source reports peaks at 22–38% of the *recipient's* depth. Our frozen recipient layers are SmolLM2 block 11/24 (≈46–50%) in 002/003b/003c and OLMo block 3/16 (≈19–25%) in 003a—moderately above the band in 002, at or inside it in 003a. Comparing the band to the donor layer (Qwen 23/28) was a prior error; recipient depth is the relevant coordinate.

**Scale-formula discrepancy in the source (confirmed 2026-12-01).** The page prints s = ‖Z̃_A‖_F / ‖Z̃_B‖_F, with A the donor and B the recipient, and applies it as ẑ_B = μ_B + s·R(z_A − μ_A). The accompanying sentence says s is chosen to roughly match the recipient's overall spread, which requires the reciprocal. Our implementation follows the stated intent (recipient norm over donor norm). In our setting the two differ by a factor of about 3 (1.727 vs 0.579). The page also does not define how its depth percentages (22–38%) are counted, and links no paper or code.

---

## 2. Representation similarity and the Platonic Representation Hypothesis

Huh et al. [`huh2024platonic`] argue that representations in sufficiently capable models converge toward a shared statistical model of reality. The source frames its results as functional evidence for this hypothesis. Classical similarity measures include CCA variants [`raghu2017svcca`] and CKA [`kornblith2019cka`]. These quantify geometric similarity with different invariances, but they do not test whether one model can *use* another's representation. Recent work finds partially universal SAE feature spaces across LLMs [`lan2024saeuniversal`]. The source and our 001/001b result both show that geometric similarity and functional transfer can come apart: mKNN-selected layers transfer poorly in the source, and our geometry-optimal pair (−9/−9 on final-prompt tokens) was not the causal pair (−5/−13 on subject tokens).

## 3. Procrustes and cross-space linear maps

Orthogonal Procrustes has a closed-form SVD solution [`schonemann1966procrustes`]. Linear and then orthogonal maps between word-embedding spaces became standard for bilingual lexicon induction [`mikolov2013exploiting`, `xing2015normalized`, `smith2017offline`, `conneau2018muse`]. In those settings orthogonality acts as a regulariser that preserves distances. Relative representations [`moschella2023relative`] and closed-form latent-space translation [`maiorca2023translation`] extend this to stitching encoders and decoders across independently trained networks. The source's contribution is applying centred, single-scale Procrustes to *subject-token hidden states of decoder LLMs* and judging it by *causal transfer of factual recall*. Our replication tests that specific combination; it does not claim the method is new.

## 4. Model stitching

Stitching tests functional compatibility by joining one network's bottom to another's top through a learned (often affine) layer [`lenc2015equivariance`, `bansal2021stitching`, `csiszarik2021similarity`]. Chen et al. [`chen2025stitching`] stitch residual streams between LLMs of the same family with affine maps and transfer SAEs, probes and steering vectors. They flag cross-family stitching as future work. Our setting differs in three ways: it is cross-family (Qwen → SmolLM2, plus OLMo 2), it uses one-token interventions rather than full-stream stitching, and the map is closed-form and fit on at most 300 facts.

## 5. Causal interventions and factual recall

Activation patching and causal mediation [`vig2020causal`, `geiger2021causal`] are the basis of our intervention design. Causal tracing localised factual associations to mid-layer MLPs at the last subject token [`meng2022rome`], and mass editing built on this [`meng2023memit`]. Feed-forward layers act as key–value memories [`geva2021kv`]. Attribute extraction at subject positions has been dissected in detail [`geva2023dissecting`]. Relation decoding is often well approximated linearly [`hernandez2024linearity`]. Methodological guidance warns that patching metrics (probability vs logit difference) and corruption choices change conclusions [`zhang2024patching`, `heimersheim2024patching`]. That warning motivates our reporting of margin gains together with two-choice flip rates, and our broad null suite. Patchscopes [`ghandeharioun2024patchscopes`] also patch hidden states across models to decode information. Our intervention is closest to a cross-model activation patch at the subject position, scored by teacher-forced answer log-probabilities.

## 6. Factual elicitation and hidden knowledge

Cloze-style probing [`petroni2019lama`] treats LMs as knowledge bases. Prompt choice substantially changes measured knowledge [`jiang2020know`], and models are inconsistent across paraphrases [`elazar2021consistency`]. Unsupervised probes can recover latent truth directions [`burns2023latent`]. Gekhman et al. [`gekhman2025insideout`] define hidden factual knowledge as cases where internal scoring exceeds external expression, and report a sizeable average gap. The source's "dark memories" follow this definition. This literature shows that "failure to recall" depends on the probe. Our strict four-paraphrase two-choice failure rule is therefore a probe-specific definition, not a measurement of absent knowledge.

## 7. Low-rank interfaces and latent communication

Low intrinsic dimensionality of adaptation [`aghajanyan2021intrinsic`] and low-rank adapters [`hu2022lora`] motivate testing whether cross-model interfaces are low rank. Cache-to-Cache [`fu2026c2c`] passes information between LLMs through learned KV-cache projections and reports gains over text communication. The source's PCA experiment suggests that about 256 principal components capture most transferable signal. Our 003b asks a narrower question: how far can the *fitted map* be SVD-truncated before causal utility falls below 90% of the full map? A key subtlety is that a map fit on n calibration points has data-supported rank at most n − 1. The remaining directions are an arbitrary orthogonal completion.

## 8. Dependence-aware evaluation

Our test pairs are crossed (each donor/recipient pair joins entities from possibly different countries), and entities cluster by country and by shared answers. We therefore report cluster bootstrap sensitivity [`cameron2008cluster`] and Kish-style effective cluster counts [`kish1965survey`] alongside pair-level percentile bootstrap intervals [`efron1979bootstrap`]. For tiny binary denominators we report exact/score intervals [`clopper1934confidence`, `wilson1927probable`]. We froze analyses before opening test data, following preregistration practice [`nosek2018preregistration`].

---

## 9. Prior-work / contribution matrix

| Question | Closest prior work | What this report adds | Novelty qualification |
|---|---|---|---|
| Do closed-form scaled rotations transfer factual subject keys across LLM families? | [`cheng2026platoskey`]; stitching [`bansal2021stitching`, `chen2025stitching`]; latent translation [`maiorca2023translation`] | Independent sealed test on one pair (Qwen2.5-1.5B → SmolLM2-1.7B), capitals, 3,769 eligible pairs, with broader nulls and cluster sensitivity | Replicative. Not new as a method. |
| Is geometric similarity the same as causal usefulness? | [`kornblith2019cka`]; source's mKNN result | The geometry-optimal layer pair differs from the causal pair; NMSE results reported separately | Consistent with the source; not new |
| Do composed maps A→B→C match direct A→C? | [`cheng2026platoskey`] §transitivity | Sealed paired test with noninferiority framing and cluster robustness, plus a design flaw we identify (the rate margin is uninformative at low base rates) | Replicative, with methodological caveats |
| How low-rank can the interface be? | Source PCA curve; [`aghajanyan2021intrinsic`, `hu2022lora`] | Map-SVD truncation with matched, common and equal-information nulls. The only passing rank equals the calibration bound n_cal − 1. Retention above 100% under matched nulls is a null-choice artefact. | Potentially useful methodological observation; not a compression result |
| Can aligned keys elicit facts the recipient fails to retrieve? | [`cheng2026platoskey`], [`gekhman2025insideout`] | Under a strict eligibility rule, the recipient already knew 117 of 123 screened facts, so only 1 was eligible. 0/1 recovered. | Inconclusive; not a replication failure |
| How should cross-model patching be evaluated statistically? | [`zhang2024patching`, `heimersheim2024patching`] | Shows that a large share of the raw patch effect is reproduced by shuffled, unrelated, mean and norm-matched patches, so the specific aligned contrast is much smaller than raw gains | Practical observation for evaluators; not claimed as new |

**Novelty statement (qualified, after focused searches on 2026-12-01).** We claim no new method. Contribution (a), an independent frozen replication on commodity hardware with complete null reporting, is the main one. The three evaluation lessons are framed as cautions illustrated by our data:
- **(b) Nonspecific patch effects.** The interpretability literature already warns about patching metrics and unintended directions [`zhang2024patching`, `heimersheim2024patching`, `makelov2023subspace`]. We found no source quantifying how much of a *cross-model* subject-state patch effect is reproduced by shuffled, unrelated, mean and norm-matched patches, but we do not claim firstness.
- **(c) Rank-deficient Procrustes completion.** That a centred cross-covariance from n points has rank ≤ n − 1, and that the rest of the semi-orthogonal solution is unidentified, is elementary linear algebra. We found no LLM-transfer study that makes this point explicit for interface truncation; recent embedding-alignment work discusses rank deficiency and rectangular completions in other settings.
- **(d) Absolute noninferiority margins at low base rates.** This is well established in clinical-trial methodology [`quartagno2020noninferiority`]; our contribution is only the illustration.

## 10. Open items before submission

- [x] Verify every bibliography entry against primary metadata (2026-12-01).
- [x] Expand "et al." author lists where needed (Gekhman et al. full list; SmolLM2 first eight of 22 with "others").
- [x] Confirm the source's scale-ratio orientation (printed formula is the reciprocal of its stated intent).
- [x] Check for a paper or code version of the source (none linked as of 2026-12-01).
- [x] Focused novelty searches for (b)–(d) (framing above).
- [ ] Repeat the source check and novelty search immediately before any submission; recent preprints move fast.
