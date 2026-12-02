# Publication I manuscript (Track W)

**Status:** v0.5 science pin. Private **submission candidate**, synchronized with the hardened release design (PUB1-W-RELEASE-FINAL-SYNC-02, 2026-12-01). Nothing is released, uploaded or submitted. The current checklist and human gates are in `FINAL_PACKAGE.md`.

| File | Purpose |
|---|---|
| [`paper.md`](paper.md) | Manuscript. **Single source of truth.** |
| `paper.pdf` | Compiled manuscript (21 pages) |
| [`claim_matrix.md`](claim_matrix.md) | Every claim mapped to its artifact, estimand, uncertainty, claim mode and evidence status |
| [`literature_review.md`](literature_review.md) | Source summary, related work, prior-work/contribution matrix |
| [`references.bib`](references.bib) | Bibliography; every entry verified, with its record named in `note` |
| [`analysis/reconcile_numbers.py`](analysis/reconcile_numbers.py) | Checks every cited number against Track E recomputes, frozen audits and post-hoc outputs (→ `reconcile_numbers.json`) |
| [`analysis/posthoc_003a.py`](analysis/posthoc_003a.py) | Post-hoc, descriptive 003a analyses (NI counterfactual; raw vs adjusted differences) using frozen code |
| [`REVISION_LOG.md`](REVISION_LOG.md) | Responses to the coordinator's revision items, and open blockers |
| [`REVIEW_PACKET.md`](REVIEW_PACKET.md) | Brief for the independent Track R reviewer |
| `pandoc.yaml`, `latex/header.tex` | PDF build settings |

Empirical figures are Track E's canonical figures (`../figures/`). Conceptual methods schematics `fig_methods_pipeline` and `fig_methods_composition_rank` are Track W presentation figures (PUB1-W-DIAGRAMS-01). The manuscript-local 003b figure used in v0.1–v0.3 was retired in v0.4, because Track E's corrected `fig_003b_rank_curve` is equivalent; see git history for its script.

## Build

The source of truth is `paper.md` (pandoc Markdown). The PDF build uses:

- **pandoc ≥ 3.1** from the system (`brew install pandoc`; built here with 3.14). It is not pinned in mise because mise 2026.6.10 fails GitHub attestation verification for `jgm/pandoc` releases, and we do not disable that check.
- **tectonic 0.16.9**, pinned in `mise.toml` (`mise install`). It is a self-contained XeTeX engine; the first build downloads the TeX packages it needs and caches them.
- **citeproc**, built into pandoc. It formats citations and the reference list from `references.bib` in the default Chicago author-date style.

Run from the repo root:

```bash
mise run publication:pdf
```

This first runs `reconcile_numbers.py` and stops if any cited number fails to match its evidence source. It then writes `paper.pdf`. No inference is run and no model weights are needed. Settings are in `pandoc.yaml`; LaTeX preamble additions are in `latex/header.tex` (Unicode fallbacks, compact tables, draft header).

Conventions: the abstract lives in YAML metadata; sections are numbered automatically; tables and figures are numbered by LaTeX in order of appearance; appendices follow `\appendix`. Cite as `[@key]` (in-text form: `@key`). Prefer `.pdf` figures for vector output.

Determinism: the compiled PDF is content-stable but not byte-identical across builds, because tectonic embeds build-specific metadata despite `SOURCE_DATE_EPOCH`.

## Inputs and constraints

- Evidence: `../HANDOFF.md`, `../analysis/recompute_*.json`, and `../analysis/review_followup/` at pinned evidence revision `track-e-review-followup-01` (Track E commit `3bd7b7e`). No experimental code, raw results, thresholds or archives were changed. No model inference was run.
- Source: the *Plato's Key* page, fetched and read in full on 2026-12-01.

## Issues reported to Track E

| # | Issue | Status after Track E final corrections |
|---|---|---|
| 1 | `publication:rebuild` deleted hand-added discrepancy entries | **Resolved.** Rebuild re-run on 2026-12-01: tables, figures, recomputes and `DISCREPANCIES.md` are byte-identical; only git-head/timestamp metadata changes. Track E tests pass (5/5). |
| 2 | `fig_003b_rank_curve` rendered empty | **Resolved.** Canonical figure now shows the full development curve and the held-out point; adopted as Figure 4. |
| 3 | `fig_002` title showed n=4000 as if eligible | **Resolved.** Title now shows 3769 eligible / 4000 screened. |
| 4 | `experiments/003b/ARCHIVE.md` says audit FAIL; audits say PASS | **Resolved** by an append-only erratum (PUB1-E-ARCHIVE-ERRATUM-01); cited in paper Appendix A. `docs/DISCREPANCIES.md` now marks it `corrected` (PUB1-E-RELEASE-HARDEN-01). |
| 5 | `fragile_bits` polarity differs (003a vs 003b) | **Documented** in HANDOFF and the recompute files; the manuscript reports intervals, not bits. |
| 6 | Per-candidate log-probabilities not archived | **Confirmed unavailable** (HANDOFF blocker 4); decomposition needs new authorised inference. |
| 7 | Claim-mode labels (001b, 003a) | **Resolved**: both confirmatory; 003a qualified. |
| 8 | *New (minor):* in `fig_002`, `fig_003a` and `fig_003c_eligibility_funnel`, the grey status/source footer overlaps the x-axis label | **Open (cosmetic).** Suggested fix in `plot_figures.py`: move the footer to `fig.text` below `tight_layout(rect=...)`, as `fig_001`/`fig_003b` already do. Captions in the manuscript carry the same information. |

## Open before submission

- [x] First-round independent review (`reviewer_report.md`).
- [ ] Second-round independent review (PUB1-R-REVIEW-02), fresh context; coordinator-gated.
- [x] Verify every bibliography entry; expand author lists (2026-12-01).
- [x] Confirm the source's scale-ratio orientation: the printed formula is the reciprocal of its stated intent (see paper §3.1).
- [x] Reconcile all numbers with Track E final corrections (59/59) and adopt canonical figures.
- [x] Compile the PDF (`mise run publication:pdf`); figure and table cross-references checked visually.
- [ ] Human decisions: whether 000 stays memo-only; public release of the sanitized candidate; arXiv licence, endorsement and submit approval.
- [x] Response matrix and v0.5 revision (PUB1-W-REVIEW-01).
- [ ] After second-round R + human decision: submission-readiness memo with venue requirements verified.
