# Reproduce Publication I Track E evidence (offline)

No model-weight download and **no inference** are required to regenerate tables/figures from published archives.

## Setup
```bash
git clone <this-repo>
cd llm-research
mise install          # python 3.12 + uv
mise run setup        # uv sync --group dev
```

Pins: `models.lock.json` (weights needed only for historical real-model commands below).  
Python: 3.12 (see `mise.toml`).

## Offline evidence rebuild
```bash
mise run publication:rebuild
# equivalent:
# uv run python publication/paper1/analysis/rebuild.py
# uv run python publication/paper1/analysis/plot_figures.py
```

This revision (`track-e-final-corrections`) independently recomputes:
- **002** from embedded `per_pair` rows (eligible primary, controls, acceptance)
- **003a** from `pairs.jsonl` via `decide_sealed`
- **003b** held-out rank 299 from `paired_contrasts_rank299.jsonl` (+ cluster rows); reads full dev rank curve
- **003c** recovery flags from finite margins / `prefer_canonical`, then `decide_recovery`
- **001/001b** verified archived campaign metrics (activations not in git)

Verify 003c published archives:
```bash
# see publication/paper1/archives/003c/VERIFY.md
```

Targeted tests (archive-backed; 002/003a bootstrap recomputes ~1 min):
```bash
mise exec -- uv run pytest tests/test_publication_rebuild.py -q
```

Outputs:
- `publication/paper1/docs/evidence_manifest.json`, `EVIDENCE.md`, `DISCREPANCIES.md`, `FIGURE_INDEX.md`, `archive_inventory.json`
- `publication/paper1/tables/{results.json,results.csv,TABLES.md}`
- `publication/paper1/figures/*.{pdf,svg,png}` (incl. 001 geometry + full 003b curve)
- `publication/paper1/analysis/{recompute_*.json,discrepancies.json,rebuild_meta.json,output_hashes.txt}`

`output_hashes.txt` checksums publication artifacts only; historical experiment archives are never altered.

## Data / license / provenance
- Capital-of entities curated from Wikidata dumps/scripts under `scripts/curate_003*.py` and experiment `CURATION.md` files.
- **Legal:** redistribution of Wikidata-derived entity lists is believed compatible with Wikidata CC0 for *facts*, but confirm current Wikidata terms before bulk republication of derived files; flag unresolved licensing for human review rather than assuming permission for third-party text corpora (T-REx/LAMA/etc. used only in planning docs).
- Model weights (Qwen2.5-1.5B, SmolLM2-1.7B, etc.) remain under their upstream licenses; **not** redistributed in git.

## Hardware / measured times (003c authorized campaign)
| Stage | Device | Elapsed | Notes |
|---|---|---:|---|
| Smoke | MPS (`auto`) | 67.4 s | full 300-cal map + diagnostic patch |
| Development | MPS | 350.2 s | 123 facts screened |
| Combined | — | 417.6 / 7200 s | ledger closed |
| Peak RSS | — | **unknown** (not recorded) | do not invent |
| Paid cost | — | $0 | |

## Historical model-execution commands (DO NOT re-run without new approval)
```bash
# Authorized once; already executed and closed:
mise run research:darkmem-smoke-real
mise run research:darkmem-dev
```
Re-running consumes a new budget and is **not** authorized by Track E.

## Known limitations
- Experiment **000**: memo-only; raw archive missing (blocker for independent recompute). Treat as infrastructure-only.
- 001/001b activations live under gitignored `artifacts/`; campaign manifests are the verified archive.
- 003c scientific reading is inconclusive (1 eligible / 123); report **0/1**, not a population rate.
- `artifacts/` is gitignored; shareable 003c copies live under `publication/paper1/archives/003c/`.
- Early-lane artifact twins often lack run-level SHA256SUMS (see `docs/archive_inventory.json`).
