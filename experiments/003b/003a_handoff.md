# 003a → 003b handoff

**Status:** 003a sealed confirmatory closed as **qualified success** (cluster-fragile).  
**Archives:** immutable under `experiments/003a/runs/` and `experiments/003a/audits/`. Do not retune on sealed outcomes.

## Qualified confirmatory summary

| Item | Value |
|---|---|
| Run | `experiments/003a/runs/test_1796097257131362000` |
| Eligible | **1835 / 2376** (77.2%) |
| Status | pass; scientific transitivity success **True** |
| Direct primary mean | **0.173** nats (95% [0.084, 0.261]) |
| Composed primary mean | **0.284** nats (95% [0.198, 0.371]) |
| Direct / composed flip rates | **6.10%** / **5.89%** |
| Rate NI (10pp) | pass (one-sided LB −0.0065 > −0.10) |
| Cluster-robust | **fragile** (donor/recipient region and shared-answer schemes) |

Interpretation: statistical NI and causal transfer gates passed; geographic robustness remains qualified. **Donor-geography heterogeneity stays a separate exploratory backlog** — not part of 003b primary scope.

## What 003b reuses

- Validated **002** direction only: Qwen → Smol, offsets **−5 → −13**, Frobenius scale, subject-token intervention, exact model revisions in `models.lock.json`.
- 003a is context and a prior exposure pool for **disjointness**, not a map or layer source for 003b.

## What 003b must not do

- Inspect or tune on 002/003a sealed patched outcomes.
- Inspect 003b patched test outcomes during development.
- Conflate latent interface width with executable model parameter compression.
- Start paid compute, sealed 003b inference, or 003c without separate approval.
