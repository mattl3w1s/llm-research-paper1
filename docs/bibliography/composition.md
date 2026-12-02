# Track C — Annotated bibliography: compositional inference

P1 = read first; P2 = next when implementing. Source pages checked 2026-11-30; notes based on abstracts and research descriptions.

## P1
1. Shen et al. (2024). [Learning to Decode Collaboratively with Multiple Language Models](https://aclanthology.org/2024.acl-long.701/). ACL. Learns token-level decisions about when a base model should delegate generation to assistant models. A direct precedent for generalist-specialist collaboration and a baseline against latent exchange.
2. [Cache-to-Cache: Direct Semantic Communication Between Large Language Models](https://proceedings.iclr.cc/paper_files/paper/2026/hash/474ada926b331d78f06d95e8913111cc-Abstract-Conference.html) (2026, ICLR). Uses learned projections and fusion of model KV caches to convey information directly. Important evidence that cross-model internal communication is feasible, but learned adapters and task/context requirements must be counted in our comparison.
3. Zou et al. (2026). [Latent Collaboration in Multi-Agent Systems](https://proceedings.mlr.press/v306/zou26k.html). ICML. Studies collaboration via latent representations; directly overlaps our proposed communication mechanism. Read implementation and ablations before claiming novelty.
4. Jimenez et al. (2024). [SWE-bench: Can Language Models Resolve Real-world GitHub Issues?](https://proceedings.iclr.cc/paper_files/paper/2024/hash/edac78c3e300629acfe6cbe9ca88fb84-Abstract-Conference.html). ICLR. Repository-level patch generation evaluated through tests. Use for later end-to-end coding experiments, not as a substitute for code-review recall/precision.

## P2
5. [Latent Space Communication via K-V Cache Alignment](https://arxiv.org/abs/2601.06123) (2026, arXiv preprint). Studies cache alignment for inter-model collaboration. Check architecture assumptions and compare against simple hidden-state mapping.
6. [Dual-Cache Latent Space Communication between Heterogeneous Language Models](https://arxiv.org/abs/2608.20617) (2026, arXiv preprint). Studies sender/receiver contexts and cache translation without shared-input assumptions. Relevant to genuinely partitioned knowledge; reported gains need independent validation.
7. [Beyond tokens: a unified framework for latent communication in LLM-based multi-agent systems](https://arxiv.org/abs/2606.05711) (2026, arXiv survey). Organizes protocols by transmitted representation, alignment, and fusion mechanism. Use as a map for related work rather than a primary efficacy result.

## Gap to test
Does deliberately trained functional complementarity plus aligned communication beat compute-matched repeated sampling and text collaboration, without a frontier inference coordinator? Include Track A diversity audit and Track B review benchmarks.