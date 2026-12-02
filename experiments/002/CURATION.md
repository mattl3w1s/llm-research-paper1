# 002 dataset curation

**Date:** 2026-11-30 (America/Chicago)
**n:** 307 subject–capital facts
**dataset sha256:** `2fb91bfe5015a1b6984a46ac734210d94363b5e7325e4cfa0a3e46a6eedc2bd0`
**freeze sha256:** `239fef627d60de336027f7a6f7c30cb8a135a2bbf2d862ff02adb0379fca6e64`
**Template:** `The capital of {subject} is`

## Inclusion
- Public unambiguous subject→capital facts with Wikipedia source URLs in JSONL.
- One relation only; canonical answer string per subject for primary scoring.
- Stable id `{class}:{subject}`.

## Exclusion / independence
- Excluded all 48 pilot countries from `experiments/001/countries.txt`.
- Excluded all 001b entity display names and ids (subnational set).
- Skipped bare `Georgia` (collides with US state in 001b).

## Classes
- country (remaining vs 001), cn_province, ng_state, id_province, ar_province, za_province, fr_region, uk_country

## Splits and pairs
- Seed 42; 60/20/20 entity-disjoint permutation.
- Answer groups recorded before pairing; donor/recipient pairs require distinct answers; no index reuse within a split.
- Development pairs for layer search only; test pairs sealed.

## Licensing
Public geographic names only; no private or employer data.
