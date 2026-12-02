# Proposed follow-up: multi-relation factual transfer/compression

**Status:** documentation only — **not authorized for execution**. Do not alter 003b or delay the publication checkpoint after 003c.

## Goal
Test whether low-rank interface retention generalizes across factual relation types (not only capital-of), with balanced, canonical, entity-disjoint splits.

## Design sketch
- **Relations:** multiple Wikidata (or similarly licensed) factual relations with clear subject→object answers.
- **Splits:** entity-disjoint calibration/development/test; relation and answer grouping; matched difficulty and tokenization length.
- **Prompts:** include paraphrases; report both teacher-forced two-choice margins and free generation.
- **Contrasts:** same-relation vs held-out-relation generalization; lexical/semantic controls; paired retention surplus at a frozen interface rank.
- **Power:** prospectively powered for primary paired surplus before sealing; report cluster design effects by relation and region.

## Datasets / licenses
Assess public sources (Wikidata dumps, curated factual QA sets) and license compatibility before any collection. Prefer sources already used in 001–003b pipelines when possible to reduce leakage risk.

## Relation to 003b
- **Extension**, not a silent redesign of 003b capital-of sealed evidence.
- 003b remains the capital-of interface-retention study; publication checkpoint still after 003c.

## Non-goals for this note
No code changes, no data expansion, no model runs under this proposal until separately authorized.
