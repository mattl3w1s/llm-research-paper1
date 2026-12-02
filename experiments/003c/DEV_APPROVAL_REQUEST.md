# 003c development authorization (bounded smoke+dev)

**Status:** authorized after focused preflight.  
`development_approved=true`, `sealed_test_approved=false`.

## Scope
One combined local pinned-model **smoke + development** campaign, **≤7200s**, **$0**.  
Resume **disabled**. Shared monotonic budget ledger: `artifacts/darkmem/COMBINED_BUDGET.json`.

## Frozen bindings
| Item | Value |
|---|---|
| Dataset | `ee91d929…218d7b` (615 facts) |
| Freeze | `df20188f…ba6a22` |
| Models lock | `247539d3…3a4b5b` |
| Offsets / scale | −5 → −13 / Frobenius |
| Min contrast | 0.05 |
| Claim mode | exploratory |
| Generation | `full_prefix_use_cache_false_reapply_subject_patch` |
| Resume | false |

## Commands
```bash
mise run research:darkmem-smoke-real   # production numerical smoke
mise run research:darkmem-dev          # 123-fact development (remaining budget)
```

## Stop
No held-out / sealed inference. Null/inconclusive outcomes are acceptable.
