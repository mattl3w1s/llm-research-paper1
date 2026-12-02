# Functional compression and capability extraction

## Hypothesis
A compact student can retain a narrow teacher capability more efficiently than a general-purpose compressed model, and targeted internal supervision may improve retention or interoperability over output distillation alone.

## Distinct mechanisms
- Feature discovery: sparse autoencoder $h \approx b + Da$, optimize reconstruction plus sparsity. Feature interpretation is correlational until tested by interventions.
- Circuit localization: optimize task loss plus $\lambda$ times mask sparsity over heads, MLP channels or blocks. Measure necessity and sufficiency with ablation, restoration and matched random masks. Sparse masks do not automatically reduce runtime or create standalone circuits.
- Structural extraction: remove blocks/channels or factor matrices; preserve residual dimensions, normalization and positional assumptions; benchmark actual dense executable student size and latency. Compare with same-budget student trained from scratch.
- Distillation: output supervision plus $\alpha$ times aligned latent loss, with a fixed small student architecture or explicit size constraint. Fit adapters on training data only, freeze teacher, compare output-only, latent-aligned, random/shuffled latent and circuit-informed variants. A learned adapter must not hide teacher-scale computation.

## Ladder
F1: choose a narrow synthetic task (modular arithmetic or symbolic substitution). Verify teacher competence first. Train a tiny student on labels, then teacher logits, then selected aligned states. Hold out operand ranges and compositional depths. Compare identical parameter and training budgets.
F2: test pruning and causal feature restoration on the same task; only proceed to structural extraction if there is evidence of a useful circuit. Failure to localize does not block distillation.
F3: choose a licensed 7B-class teacher with demonstrated code-review ability, evaluate 0.5–1.5B students as exploratory targets. Start with a single defect category and grow to multiple. Use repository-disjoint public patches, known defects, clean negatives and adjudicated findings. Compare against generalist same-size, task fine-tuning and output-only distillation.
F4: measure unrelated knowledge (e.g. literature trivia) and shared prerequisites (language comprehension, general reasoning). Reduced trivia is not proof of parameter savings; intentionally erasing knowledge is not required. Report Pareto frontiers of target utility versus size and measured memory/latency.

## Evaluation
Precision, recall, false positives per PR, localization, calibration, severity-stratified recall, unseen repositories and languages; teacher quality is not ground truth. Set a retention/noninferiority margin before final evaluation based on pilot utility. Report training compute, student and adapter sizes, peak memory and confidence intervals. Publish negative results if internal supervision offers no advantage.

## Output
Candidate paper: selective functional compression of language models, with a controlled comparison of aligned versus conventional distillation. Code review is a practical extension, not a prerequisite for the synthetic study.
