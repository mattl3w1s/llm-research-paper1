# Research roadmap — Platonic Swarm

Status: Track A geometry 001/001b complete; causal milestone 002 sealed confirmatory **PASS** (narrow transfer); 003a/003b complete (exploratory where noted); **003c dark-memory preparation** in progress; first publication checkpoint after 003c.

## Objective
Discover whether learned capabilities can be identified, selectively compressed and composed into small open-weight systems that run on commodity hardware. Long-term application: code review and software engineering at competitive quality/cost without a frontier inference dependency.

Read [vision](vision.md), [knowledge geometry](avenues/knowledge-geometry.md), [functional compression](avenues/functional-compression.md), [composition](avenues/composition.md), and [experiment protocol](experiment-protocol.md).

## Milestones
Each milestone must end with a result memo, versioned artifacts, and a decision. Time estimates are deliberately omitted until pilot throughput is measured. IDs below are stable planned experiment IDs, not completed runs.

| ID | Smallest useful experiment | Exit criterion |
|---|---|---|
| 000 | Pin/pull Qwen2.5-1.5B and SmolLM2-1.7B; run smoke and verify | Two valid hidden-state outputs, exact revisions, resource log |
| 001 | Fit held-out factual representation alignment | Reproducible held-out geometry vs shuffled/random controls (PASS exploratory; confirmatory 001b PASS) |
| 002 | Implement subject-token causal swaps | Within-model positive control works; cross-model effects measured with negative controls |
| 003 | Compare scale conventions, relative layers and transitivity on a third model | Frozen analysis and uncertainty; replication report with deviations from source |
| CR-004 | Public code-review microbenchmark and repeated model evaluations | Validated labels, repository-disjoint splits, error matrix |
| CR-005 | Test geometric predictors of marginal ensemble utility | Held-out comparison against ability and behavioral baselines; paper A decision |
| CR-006 | Tiny synthetic capability students | Label, output-distilled and aligned-distilled baselines at fixed budget |
| 007 | Causal localization and structured pruning | Necessity/restoration controls plus real executable compression measurement |
| 008 | Code-review specialist distillation | Quality/size frontier on unseen repositories; paper B decision |
| 009 | Partition synthetic facts and operations among specialists | Text vs latent collaboration, joint success and information-transfer controls |
| 010 | Commodity code-review ensemble | Compute-matched baselines, no frontier coordinator, quality/cost and memory results |
| 011 | Executable coding tasks and distributed runtime | Held-out patch success and measured per-node/aggregate cost; paper C decision |

## Publication track A — Geometry of functional complementarity
Question: Does aligned latent geometry predict complementary capabilities beyond behavioral measures? Factual/geometry milestones 001–003c; coding complementarity path uses renumbered **CR-004 / CR-005** (formerly bare 004–005). Plato's Key specificity/interference studies use **PK-004 / PK-005** under `research/platos-key/` (see that folder’s `ID_MAP.md`). Deliver an early replication technical report after 003, then a self-contained paper after CR-005 (or an equivalent gated decision). A negative result is valid if powered, controlled and well characterized. Do not assume factual alignment transfers to coding.

## Publication track B — Selective functional compression
Question: Does representation supervision or circuit-informed extraction preserve narrow capabilities at lower executable model size than ordinary distillation? Milestones **CR-006**–008. Can start CR-006 independently of A; use synthetic operations first. If code review evaluation is delayed, close a smaller controlled study of synthetic capability retention. Compare against task-trained students and output-only distillation; do not equate trivia forgetting with freed parameters.

## Publication track C — Compositional intelligence on commodity hardware
Question: Can deliberately complementary specialists outperform compute-matched homogeneous systems, and does latent exchange improve on text? Milestones 009–011. Begin text baselines even if geometry or pruning fails. If latent interfaces do not work, document limits and evaluate the practical structured-text system separately. Frontier parity is an aspiration, not a publication condition.

## Immediate next work
- [x] Clone/pull, install with mise, run setup/test/smoke.
- [x] Pin models, commit lockfiles, pull and verify on actual hardware.
- [x] Record GPU/RAM, versions, cache size and elapsed time.
- [x] Read primary Plato's Key methodology and record exact citation and replication differences (`experiments/002/METHOD.md`).
- [x] Define a small factual prompt dataset with entity-disjoint splits, then implement paired extraction and alignment evaluation.
- [x] Compare held-out results to shuffled pairing and random maps; store metrics and plot.
- [x] Write 001 result memo before starting causal interventions.
- [x] Confirmatory geometry follow-up ([proposals/track-a-post-001.md](proposals/track-a-post-001.md) → [experiments/001b/](../experiments/001b/)): ≥200 independent entities; mode A −9/−9; H1 **supported** (geometry only). See [001b result memo](../experiments/001b/result-memo.md).
- [x] Draft [002 protocol](../experiments/002/protocol.md) and [agent handoff](../research/prompts/002.md); real-model execution remains gated.
- [x] Implement 002 causal CLI + synthetic/tiny tests (`research/prompts/002.md`); see `experiments/002/APPROVAL_REQUEST.md`.
- [x] Approve 002 development budget, frozen dataset, and pre-registered \(\delta_0=0.5\); ran `research:causal-dev` (freeze **−5→−13**).
- [x] Power memo + sealed expansion (`EXPANSION.md`); confirmatory test **PASS** — narrow causal transfer supported (`experiments/002/result-memo.md`).
- [x] After 002, review [003 replication extensions](proposals/track-a-003-extensions.md): 003a transitivity/scale, 003b dimensionality reduction, 003c dark memories. Each requires separate approval.
- [x] Close 003c as insufficient eligibility (exploratory; sealed not run). Evidence: `experiments/003c/CLOSEOUT.md`, `publication/paper1/archives/003c/`.
- [ ] Planning only: [003d Cross-Domain Knowledge Geometry](proposals/003d-cross-domain-knowledge-geometry.md) — no execution; must not delay the post-003c report.
- [ ] Planning only: [003d retrieval-qualification note](proposals/003d-retrieval-qualification-note.md) — spontaneous vs recognition vs unresolved knowledge; no execution.

## Gates and scope discipline
Do not scale model size or number before a pilot establishes feasibility. Do not train a router before measuring oracle coverage; do not claim structural extraction from masking alone. Use one active confirmatory study at a time, with exploratory notes separated. Freeze primary outcomes after development and before final evaluation. If a milestone fails, repair the instrumentation, narrow the question or publish a defensible null result instead of indefinitely adding scope.

## Original hypotheses retained
H1: alignment across model families with calibration/test separation. H2: residual geometry versus behavioral complementarity with ability/difficulty adjustment. H3: causal transfer and composition, distinguishing retrieval from unseen information. H4: accuracy-cost Pareto scaling against best individual, same-family, heterogeneous, text, latent and oracle controls. Full protocols are in the avenue documents.

## Research infrastructure
Use raw PyTorch hooks, Hugging Face and reproducible mise/uv tasks. Add NNsight, TransformerLens, PEFT or SAE tools when a study demands them, not as prerequisites. Local analysis and rented GPUs with persistent cache, artifact manifests and measured budget. Keep model weights and proprietary data out of git. No paid resources or experiments have been launched.

Paper titles are working titles. Literature review and independent novelty verification are mandatory before submission.

## Publication track D — Cross-substrate computational alignment
Independent optional study, with milestones D000–D006 in [the biological alignment protocol](avenues/cross-substrate-alignment.md). Begin with a dataset audit and matched artificial navigation networks; then held-out biological geometry/dynamics and causal interventions in the artificial recipient. Integration with an LLM is optional and requires outperforming an equally informed numeric/text interface. A standalone result does not depend on Tracks A–C succeeding. Keep the immediate active milestones 000–001 unchanged; D is a separate research backlog.

## Reading program
See [the prioritized annotated bibliographies](bibliography/README.md) for all four tracks. Read only the papers needed for the active milestone first.

## Autonomous execution milestone (000A)
Validate the synthetic campaign and bounded Track A pilot using [the harness](autonomous-research.md). Review all pilot results before approving follow-up runs. No change to publication track ordering.
