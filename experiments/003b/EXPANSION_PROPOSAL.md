# 003b held-out expansion proposal (not executed)

## Status
**Do not expand** the frozen test pool until human review of corrected power.

## Current capacity
- Test pairs: **173** (frozen)
- Corrected optimistic eligible need: **~1358** (r=1.0, empirical SD)
- Conservative need: **tens of thousands** of eligible pairs

## If expansion is approved later
1. Preserve all existing calibration/development/test assignments and rows exactly.
2. Add geographically diverse Wikidata capital entities, answer- and entity-disjoint from 001/001b/002/003a/003b pools.
3. Leakage checks: subjects, aliases, canonical IDs, answers, region balance.
4. Recompute feasible pair counts, cluster balance, and compute estimates before any sealed run.
5. Keep 90% retention gate unchanged.

## If expansion is not approved
Run prospectively **exploratory** sealed/held-out evaluation with the same 90% gate and `confirmatory_success=false`. Do not silently relax thresholds.
