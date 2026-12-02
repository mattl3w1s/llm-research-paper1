# Data notice — Wikidata-derived structured lists (CC0 1.0)

**Effective for the private release candidate built under `PUB1-E-LICENSE-RELEASE-01`.**  
Based on `publication/paper1/RELEASE_QA.md` and the human conditional approval in `HUMAN_LICENSE_DECISION.md` (2026-12-01).

## Eligible files (CC0 1.0)

The following curated JSONL files contain structured fields obtained via the Wikidata Query Service (`P36` capital facts, entity QIDs, English labels) using repository curation scripts:

- `experiments/003a/entities.jsonl`
- `experiments/003b/entities.jsonl`
- `experiments/003c/entities.jsonl`
- Wikidata expansion fields inside `experiments/002/entities_expanded.release_redacted.jsonl` (derived **field-level** extract; index-aligned with the private full list — **not** identical to excluded originals)

Per [Wikidata:Licensing](https://www.wikidata.org/wiki/Wikidata:Licensing) (rechecked 2026-12-01 and 2026-12-02), **structured data** on Wikidata is released under **Creative Commons CC0 1.0 Universal**. To the extent this project holds any copyright in the packaging of those structured fields, that packaging interest is also dedicated to the public domain under CC0 1.0.

Full legal code: https://creativecommons.org/publicdomain/zero/1.0/legalcode

Users should still:

1. Attribute **curation and packaging** to Matt Lewis / this project when feasible.
2. Re-check current Wikimedia terms before bulk republication.
3. Not treat narrative Wikipedia article text as CC0.

## Excluded from this dedication (not shipped)

| Material | Reason |
|---|---|
| `experiments/002/entities.jsonl` (307 rows) | `source_url` → English Wikipedia articles (CC BY-SA 4.0 obligations) |
| Non-expansion rows inside `entities_expanded.jsonl` | Same Wikipedia linkage |
| Redacted index stubs for those 307 rows inside `entities_expanded.release_redacted.jsonl` | URLs removed; subject/answer/class kept only for sealed-pair index alignment; **not** CC0; uncertain provenance — reproducibility scaffolding, not a public data dedication |
| `experiments/001/countries.txt` | Source/license not machine-traced |
| `experiments/001b/entities.jsonl` | “Public knowledge” without machine-readable source URLs |
| Any fabricated experiment-000 raw pair archives | Unavailable; memo-only |

**No blanket relicensing:** Wikipedia-linked or uncertain-provenance material is excluded until separately cleared. Sealed numeric archives that embed pair rows may still support offline numeric checks without redistributing excluded entity label files; label reconstruction for Wikipedia-linked 002 base rows is a known tradeoff (see release report).
