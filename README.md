# LLM Research

Initial project: Platonic Swarm — representation alignment, functional complementarity and latent composition of open-weight language models.

## Setup
Install mise, then:
```sh
mise trust
mise install
mise run setup
mise run test
mise run smoke
```
Commit the generated uv.lock for reproducibility. Use macOS MPS for preliminary work and NVIDIA CUDA on Linux for larger experiments. GPU drivers are host-managed. No cloud resources are provisioned.

## First experiment
Create JSONL prompts with unique id and prompt fields; use entity-disjoint calibration/test splits. Extract aligned final-token hidden states from Qwen/Qwen2.5-1.5B and independent model families (pin model revision SHAs; check licenses).
```sh
mise exec -- uv run python -m platonic_swarm.extract --model Qwen/Qwen2.5-1.5B --revision MODEL_COMMIT_SHA --input prompts.jsonl --output artifacts/qwen.npz --layer -5
```
Replace MODEL_COMMIT_SHA with the actual Hugging Face revision. Match prompt IDs across models. Fit alignment on calibration data only. See docs/research.md for controls and next steps. This is a scaffold, not a verified replication of Plato's Key. Real-model extraction and activation injection have not been validated.

## Local model management

After setup, run:
```sh
mise run models:pin
mise run models:pull
mise run models:list
mise run models:verify
```
The first command resolves immutable Hugging Face commit SHAs into
`models.lock.json`. Commit this lockfile and skip pinning on subsequent
machines unless intentionally upgrading the models. The initial registry
contains two independent base models: Qwen2.5-1.5B and SmolLM2-1.7B.
Downloads use the standard Hugging Face cache (override with HF_HOME).
Allow roughly 7–8 GB of disk space for weights. Verification loads models
sequentially, offline, and checks that hidden states are finite; it is a
smoke test, not an alignment benchmark. Use the revision from the lockfile
when running extraction. To operate on just one model, append its alias,
for example `mise run models:pull qwen`.

## Research program
- [Research roadmap and publication milestones](docs/research.md)
- [Vision and practical goals](docs/vision.md)
- [Knowledge geometry and complementarity](docs/avenues/knowledge-geometry.md)
- [Functional compression and extraction](docs/avenues/functional-compression.md)
- [Compositional inference and deployment](docs/avenues/composition.md)
- [Experiment and publication protocol](docs/experiment-protocol.md)
- [Track A post-001 confirmatory proposal](docs/proposals/track-a-post-001.md) (approved; executed as [001b](experiments/001b/result-memo.md))

- [Cross-substrate biological/artificial alignment](docs/avenues/cross-substrate-alignment.md)
- [Prioritized reading guide and four annotated bibliographies](docs/bibliography/README.md)

## Autonomous research
See [agent-independent harness](docs/autonomous-research.md) and [launch prompt](research/prompts/track-a.md).
