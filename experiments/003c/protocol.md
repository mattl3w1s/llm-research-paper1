# 003c protocol — dark memories (readiness-corrected)

## Question
Can an aligned donor activation elicit a capital fact the recipient fails to retrieve under a fixed baseline probe set?

## Map / models (frozen)
- Direction: pinned `qwen` → `smol` (`models.lock.json`)
- Offsets: **−5 → −13**; scale: **Frobenius**; fit: calibration-only (≤300 entities)

## Dataset
- Relation: **capital-of** only; 615 answer-disjoint facts (seed-42 60/20/20)
- No expansion in readiness corrections

## Eligibility (lock before any patch)
1. Score unpatched donor and recipient on frozen paraphrases with two-candidate margins.
2. Donor-known: strict majority floor(n/2)+1 with finite scores; ties excluded.
3. Recipient-failed: all baseline paraphrases fail.
4. Incomplete/errored probes ⇒ compromised (not eligible).
5. Persist full probe boards; separate recipient-known stratum.

## Intervention
Mapped donor subject-token key → recipient target offset. No answer-bearing text in primary aligned condition. Sequential one-model residency.

## Controls (all mandatory)
Shuffled map (3 seeds OR’d), unrelated donor, norm-matched random, identity (strict mean < aligned). Within-recipient alt-prompt logged separately. Missing any mandatory control ⇒ inconclusive.

## Endpoints
- **Primary:** recovery among locked failures; contrast vs per-fact union of negatives; min contrast **0.05** LB.
- **Secondary (mandatory):** free-generation under frozen greedy settings; margin gains; specificity on recipient-known.

## Operational integrity
Positive finite CLI limits (dev ≤7200s); cumulative elapsed across resumes; monotonic deadlines in loops; exact config binding; reject completed/synthetic dirs as real evidence; atomic manifests; eligibility lock before patches; immutable archive once; audit after exit. No CLI confirmatory override.

## Approvals
`development_approved` / `sealed_test_approved` remain false until explicit human authorization after this correction review.
