# Knowledge geometry and complementarity

## Questions
Can small independently trained models be aligned? Can aligned residual geometry predict which models complement one another on unseen tasks beyond behavioral evidence alone?

## Mathematics
For paired row-major activations $X,Y$, fit $T(x) = \mu_Y + s (x-\mu_X) R$ via rectangular Procrustes, $R=UV^\top$ from SVD of centered $X^\top Y$. Compare the existing least-squares scaling with the source paper's exact convention after verifying the primary methodology. Rectangular maps do not preserve all distances in both directions.

Estimate residuals relative to an independent reference or a cross-fitted shared component. Do not center a pair around its joint mean: the residuals are then negatives of each other. Use principal angles from singular values of $Q_i^\top Q_j$, rank-matched overlap, whitened sensitivity analysis and shuffled nulls. Avoid fitting alignment and measuring transfer on the same entities.

Behavioral complementarity: fit ability/difficulty baseline $p_{ij} = \mathrm{sigmoid}(\theta_i-\beta_j)$, estimate residuals with repeated samples, measure double faults, conditional marginal gain and oracle coverage. Oracle coverage is an upper bound for selection, not realized ensemble accuracy. Conditional information $I(Y; Z_B \mid Z_A)$ is a conceptual objective; held-out predictive log-loss improvement is an operational proxy, not a direct mutual-information estimate.

## Experiments
G1: Qwen2.5-1.5B and SmolLM2-1.7B, matched factual prompts, entity-disjoint calibration/development/test. Start with a small pilot, then scale to thousands of prompts if stable. Sweep relative layer depths on development only; collect held-out cosine, normalized MSE, rank and cycle consistency.
G2: causal subject-token activation swap with matched token spans; compare no-patch, same-model swap, random and norm-matched/shuffled donor. Record answer accuracy and probability change. Verify original paper's token/layer protocol before calling this a replication; current extractor captures final prompt token only.
G3: expand to a diverse pool (target 8–12 models if budget permits), build factual and code-review capability matrices, predict held-out marginal gains with geometry versus behavioral-only baselines. Split by model family and repository/task group where possible; account for nonindependence of model pairs. Bootstrap by entity/repository and report intervals. If geometry adds no predictive value, report that negative finding.

## Output
Reproducible alignment benchmark and a candidate paper on whether representational geometry predicts functional complementarity. No need to solve specialist training or build a swarm first.
