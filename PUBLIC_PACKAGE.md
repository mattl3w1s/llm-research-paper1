# Platonic Swarm — Paper 1 public package

This repository is a **sanitized public snapshot** of the Paper 1 reproducibility package.
It is **not** a mirror of the private research monorepo history.

## Licenses
- **Apache-2.0** — original research code (`LICENSE`, `NOTICE`)
- **CC BY 4.0** — eligible paper materials (`PAPER_LICENSE.md`)
- **CC0** — Wikidata-derived structured entity fields (`DATA_NOTICE.md`)
- Subject-model weights are **not** redistributed (`MODEL_NOTICE.md`)

## Exclusions / limitations
- Wikipedia-linked 002 base entity rows are excluded; an index-aligned redacted file is shipped instead (`experiments/002/entities_expanded.release_redacted.jsonl`). The 307 non-expansion stubs are **not** CC0.
- `experiments/001/countries.txt` and `experiments/001b/entities.jsonl` are excluded (uncertain provenance).
- Raw activations under `artifacts/` are not included.
- Experiment 000 is memo-only.

## Offline verification (no inference)
```bash
mise install && mise run setup
mise exec -- uv run python publication/paper1/analysis/rebuild.py
mise exec -- uv run python publication/paper1/analysis/review_followup.py
mise exec -- uv run python publication/paper1/manuscript/analysis/reconcile_numbers.py
mise exec -- uv run pytest tests/test_publication_rebuild.py tests/test_review_followup.py -q
```

Wikidata structured-data terms rechecked 2026-12-02 (CC0). Wikipedia article text remains CC BY-SA and is not redistributed here.
