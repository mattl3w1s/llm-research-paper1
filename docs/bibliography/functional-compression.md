# Track B — Annotated bibliography: functional compression

P1 = read before implementation; P2 = methods/application. Source pages checked 2026-11-30; notes are abstract/research-description based.

## P1
1. Hinton, G., Vinyals, O., Dean, J. (2015). [Distilling the Knowledge in a Neural Network](https://research.google/pubs/distilling-the-knowledge-in-a-neural-network/). Foundational distillation work: a compact learner can use teacher soft targets instead of hard labels alone. Establish output-only distillation as a mandatory baseline; it does not guarantee isolation of capabilities.
2. [Compact Language Models via Pruning and Knowledge Distillation](https://proceedings.neurips.cc/paper_files/paper/2024/hash/4822991365c962105b1b95b1107d30e5-Abstract-Conference.html) (2024, NeurIPS). Evaluates structured depth/width/attention/MLP pruning combined with distillation and architecture selection. Strong practical precedent for making genuinely smaller executable networks rather than masked full-size ones. Compare real runtime and target-task retention.
3. Elhage et al. (2022). [Toy Models of Superposition](https://www.transformer-circuits.pub/2022/toy_model/index.html). Research report. Sparse features can occupy overlapping directions in a smaller space; features need not correspond to individual neurons. Explains why deleting irrelevant facts may damage related computations.
4. Bricken et al. (2023). [Towards Monosemanticity: Decomposing Language Models With Dictionary Learning](https://transformer-circuits.pub/2023/monosemantic-features/). Research report. Sparse autoencoders identify more interpretable directions than individual neurons in studied networks. Use feature ablation/restoration and random controls; SAE features alone do not form standalone executable specialists.

## P2
5. [Benchmarking and Studying the LLM-based Code Review](https://arxiv.org/abs/2509.01494) (2025, arXiv preprint). Introduces SWRBench, a PR-oriented benchmark with manually verified examples and project context. Candidate evaluation source; audit licensing, label validity and repository leakage.
6. [SWE-PRBench: Benchmarking AI Code Review Quality Against Pull Request Feedback](https://arxiv.org/abs/2603.26130) (2026, arXiv preprint). Human-annotated PR feedback and model-based evaluation; reported results show substantial gaps in issue detection. Useful for precision/recall protocol, but human feedback is incomplete and judges can err.
7. [A Survey of Code Review Benchmarks and Evaluation Practices in Pre-LLM and LLM Era](https://arxiv.org/abs/2602.13377) (2026, arXiv preprint). Map of evaluation practices; consult before freezing benchmark selection.
8. [CodeReviewBench: An Automated Benchmark for Evaluating the Software Factory](https://arxiv.org/abs/2611.26942) (2026, recent preprint). Candidate automated review evaluation; audit methods rather than treating judge judgments as ground truth.

## Gap to test
At equal executable student size/training budget, does aligned intermediate supervision or circuit-informed extraction improve narrow capability retention over standard distillation? Measure generalization, not just removal of trivia. Plato's Key and model stitching (Track A) are cross-references.