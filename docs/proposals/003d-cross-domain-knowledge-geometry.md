# 003d — Cross-Domain Knowledge Geometry (planning only)

**Status:** planning document only. **Not authorized** for data collection, model runs, or displacement of 004–005 coding milestones. Must not delay the first standalone replication report after 003c.

## Goal
Test whether factual representation geometry and closed-form transfer generalize **across relation types** (not only capital-of), and whether domains behave as approximately independent subspaces under matched calibration/compute.

## Links
- Multi-relation follow-up sketch: `experiments/003b/MULTI_RELATION_FOLLOWUP_PROPOSAL.md`
- Geographic heterogeneity: `docs/proposals/geographic-alignment-heterogeneity.md`
- Track A extensions: `docs/proposals/track-a-003-extensions.md`
- Program overview: `docs/research.md` (integrate pointer when this proposal is accepted into the roadmap)

## Candidate datasets (verify coverage, licenses, overlap before any collection)
| Source | Role | Risks |
|---|---|---|
| Wikidata / T-REx-style triples | Broad relation coverage | License/dump freshness; entity overlap with 001–003c |
| LAMA / ParaRel | Prompt paraphrases; relation templates | Contamination with LM pretraining evaluation sets |
| CounterFact | Local edits / neighborhood facts | Different estimand than dark-memory elicitation |
| Curated public factual QA | Generation scoring | Answer aliases; difficulty imbalance |

Prefer licensed sources already compatible with Track A pipelines; run explicit overlap checks against 001–003c blocked sets.

## Design sketch
1. **Balanced splits:** entity-, answer-, and relation-disjoint calibration / development / test where feasible; report residual collisions.
2. **Contrasts:** same-relation transfer vs held-out-relation generalization under matched map calibration budget.
3. **Prompts:** paraphrases + free generation in addition to two-candidate margins.
4. **Geometry:** global vs local/mixture alignment; low-rank compression; subspace overlap / principal angles vs dimension-matched random baselines.
5. **Independence:** distinguish **empirical orthogonality** of relation subspaces from **functional independence** (causal transfer / interference tests).
6. **Controls:** shuffled maps, unrelated subjects, lexical/semantic foils, norm-matched random.

## Power / pilot
- Pilot eligibility and effect sizes on development only under separate approval.
- Predeclare primary paired contrast, cluster design effects by relation and region, and confirmatory vs exploratory claim mode before sealing.
- Do not weaken thresholds to fit multi-relation scarcity.

## Competing explanations
- Shared lexical surface form rather than relational geometry
- Answer-frequency / typicality bias
- Tokenization and string-length confounds
- Calibration leakage across relations

## Costs / gates
- Local sequential residency first; paid compute only under explicit approval
- Separate human gates for: dataset freeze, development, sealed test
- Must not block 003c publication checkpoint or 004–005 without review

## Non-goals for this document
No code, no downloads, no model inference, no checklist authorization.
