# Compositional inference and commodity deployment

## Hypothesis
Small specialists with complementary capabilities can compose solutions better than equivalent-budget homogeneous sampling, and latent communication may provide an accuracy or bandwidth advantage over structured text.

## Interfaces
Begin with typed JSON/text and executable verifiers. Then try aligned residual vectors, learned multi-vector adapters, and only later attention-cache translation. A shared geometric space does not imply compatibility of arbitrary computation or attention caches. Document layer, token positions, dtype, normalization and architecture assumptions. Frozen components plus a small adapter are preferred initially; include adapter cost.

## Experiments
C1: generate synthetic worlds after base training; partition facts/operations among independently adapted models. Test single-step transfer and held-out multi-hop problems that require both specialists. Keep random facts out of recipient training; distinguish retrieval from novel information transfer. Compare independent, text, aligned latent, shuffled latent and oracle systems.
C2: choose code-review specialists by measured marginal utility. Start with parallel independent findings and deduplication; then structured consultation, then latent exchange. Compare best small model, repeated samples, random teams, selected teams, monolith and oracle. A lightweight router may be trained on development data; no frontier coordinator at inference.
C3: move from reviews to executable patches on public repository-disjoint issues. Use tests, static checks and human adjudication where tests are insufficient. Assess joint success beyond any individual solution, not just selecting the best candidate.
C4: deploy on separate commodity GPU nodes or simulate constrained residency before actual multi-node measurement. Record per-node and aggregate peak memory, total compute, p50/p95 latency, bytes exchanged, throughput and actual rental cost. Include failed jobs and retries. Compare quality-cost Pareto curves against larger open and, where permitted, fixed frontier reference models. External frontier references are evaluation only.

## Stop conditions
If oracle coverage is poor, improve specialists rather than routing. If oracle coverage is high but realized gain is low, study verification/routing. If latent communication loses to text, retain text as the practical baseline and publish the limits. Scale beyond small models only after a reproducible result.

## Output
Candidate paper: compositional inference with small specialists for software engineering. Frontier parity is aspirational; a statistically credible quality/cost or per-node-memory advantage at defined task quality is independently valuable.
