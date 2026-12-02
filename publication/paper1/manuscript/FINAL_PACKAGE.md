# Private final manuscript package — Publication I

**Status (current, `PUB1-W-RELEASE-FINAL-SYNC-02`, 2026-12-01):** private **submission candidate**. Nothing is released, uploaded or submitted. The sections under "Historical record" below describe earlier states and are kept unchanged for audit; this section supersedes them.

## Current pins

| Item | Value |
|---|---|
| Scientific claims | Manuscript **v0.5** science (unchanged; `reconcile_numbers.py` 76/76) |
| Evidence revision | `track-e-review-followup-01` (E `3bd7b7e`) on `track-e-final-corrections` |
| Release hardening synced | `PUB1-E-RELEASE-HARDEN-01` @ E `eb12de5` (`../RELEASE_HARDEN.md`; `../AI_PROVENANCE.md` §5) |
| Licences | Apache-2.0 code, CC BY 4.0 paper, CC0 eligible Wikidata fields (`../../../LICENSE`, `../../../PAPER_LICENSE.md`, `../../../DATA_NOTICE.md`) |
| Byline | Matt Lewis, Independent Researcher |

## Current checklist

- [x] Appendix A availability wording matches the hardened release design:
  - public subset prepared, not released;
  - allowlist build from a pinned revision; private records excluded;
  - redacted index-aligned 002 file, with 307 non-CC0, uncertain-provenance stubs;
  - full exclusions listed; byte-level differences from redacted paths disclosed;
  - offline coverage of the subset stated, including that the post-hoc report must be regenerated before the manuscript number check.
- [x] No snapshot-specific file counts or scan results in the paper. These belong to the final candidate build record.
- [x] AI disclosure aligned with `AI_PROVENANCE.md` §5:
  - Claude Code self-report;
  - operator-reported Cursor Opus/medium (unverified);
  - Cursor Auto (unknown models);
  - Fable-labelled AI review is not human peer review;
  - ChatGPT for coordination.
- [x] TeX source bundle regenerated (`build_arxiv_bundle.py` via `mise run publication:pdf`); PDF and bundle compiled and inspected.
- [x] Scientific claims unchanged (reconcile 76/76; changes confined to Appendix A, the Limitations "Evidence" bullet and the Acknowledgments).
- [ ] **C:** require an exact final candidate rebuild from the revision containing this manuscript, plus a secret scan of that exact tree/history. Recommended: also regenerate the post-hoc report and run `reconcile_numbers.py` inside the candidate. Only then consider public release.
- [ ] **Human:** decide whether and when to publish the subset (visibility/remote); CC BY-SA strategy for the 002 base set; provenance notices for 001/001b; re-check Wikimedia terms.
- [ ] **Human:** arXiv account/endorsement; arXiv distribution licence consistent with CC BY 4.0; explicit approval to submit (agents do not submit).
- [ ] Optional: provider exports to harden AI-tool attribution.

## Explicit non-actions (this task)

No upload, no public remote or visibility change, no submission, no inference, no licence-scope change, no archive mutation.

---

# Historical record (superseded by the current section above)

## Original package (`PUB1-W-FINAL-PACKAGE-01`)

**Status:** private coordinator-review package only.  
**Not authorized:** arXiv upload, public dissemination, license adoption, visibility changes, inference.

| Pin | Value |
|---|---|
| Scientific claims | Manuscript **v0.5** (presentation layers: schematics + byline/AI disclosure) |
| Evidence revision | `track-e-review-followup-01` / E `3bd7b7e` |
| Byline | **Matt Lewis**, Independent Researcher (no employer / university affiliation) |
| Diagrams | `fig_methods_*` + seven statistical figures |
| Provenance | `../AI_PROVENANCE.md` (accepted) |
| Submission plan | `SUBMISSION_PLAN.md` (disclosure reconciled) |
| Release QA | `../RELEASE_QA.md` + `../drafts/` (proposed; not applied) |

### Deliverables in this package

| Path | Role |
|---|---|
| `paper.md` / `paper.pdf` | Private final manuscript (byline + Acknowledgments AI disclosure) |
| `arxiv_bundle/` | Self-contained TeX source + portable figures + bibliography |
| `arxiv_bundle/README.md` | How to compile; arXiv flags |
| `SUBMISSION_PLAN.md` | Updated disclosure sync |
| This file | Checklist + residual human blockers |

### What changed vs science pin `7712205`

- Presentation schematics (DIAGRAMS) already on main.
- Author line set to Matt Lewis / Independent Researcher.
- Acknowledgments: AI disclosure with Opus/Fable operator reports, Auto unknowns, current Auto packaging, ChatGPT coordination, AI-review ≠ peer review; **no** claim of personal human numerical re-derivation of every statistic.
- Stale “forthcoming AI_PROVENANCE” wording removed from disclosure path.
- TeX bundle built and compile-tested offline.

Scientific numerical claims / claim matrix estimands: **unchanged** (reconcile harness still required green).

### Coordinator checklist (private)

- [x] Byline Matt Lewis / Independent Researcher; no Procore/university  
- [x] AI disclosure folded; softened verification wording  
- [x] Diagrams present; figures visually inspected in rebuilt PDF  
- [x] TeX source package self-contained; tectonic compile OK  
- [x] `reconcile_numbers.py` green  
- [x] Official arXiv requirements flagged (endorsement, license, submit) — not executed  
- [ ] C acceptance of this package  
- [ ] Human: arXiv account/endorsement  
- [ ] Human: choose arXiv + code licenses  
- [ ] Human: explicit submit approval  

### Residual human blockers (not resolved by W)

From `RELEASE_QA.md` / `SUBMISSION_PLAN.md` / provenance:

1. Code `LICENSE` choice (repo currently unlicensed).  
2. Confirm Wikidata JSONL notice for public data ship.  
3. BY-SA strategy if any Wikipedia-linked 002 base rows are ever public.  
4. 001/001b provenance before public data ship.  
5. Human gate to **apply** append-only 003b `ARCHIVE.md` correction.  
6. Dedicated secret scanner (e.g. gitleaks) before publishing history.  
7. 000 raw archive missing (memo-only remains).  
8. arXiv endorsement/account readiness.  
9. Explicit human **submit** approval (prep ≠ submit).  
10. Optional: provider session exports to harden Opus/Fable attribution beyond operator report.

### Explicit non-actions

No arXiv submission; no public remote/visibility change; no `LICENSE` file added; no `ARCHIVE.md` mutation; no inference.


---

### Release synchronization (`PUB1-W-RELEASE-SYNC-01`, worker `W-744db628`, 2026-12-01)

**Status:** private **submission candidate**. The draft watermark has been removed from the PDF; nothing has been released, uploaded or submitted.

| Pin | Value |
|---|---|
| Scientific claims | unchanged from v0.5 (`reconcile_numbers.py` 76/76) |
| Evidence revision | `track-e-review-followup-01` (E `3bd7b7e`) |
| Licence / release candidate | `PUB1-E-LICENSE-RELEASE-01` @ E `113ca2e` (`../LICENSE_RELEASE.md`, `../release/`) |
| Archive erratum | `PUB1-E-ARCHIVE-ERRATUM-01` @ E `4139e2d` (`../ARCHIVE_ERRATUM.md`) |
| Base revision of this sync | `a0484274e644fc243474580eb104415ed7603e07` |

#### Changes

- `paper.md` Appendix A: the old "redistribution terms remain to be confirmed" line is replaced by a **Code and data availability** statement that matches the accepted release manifest. It states that the candidate is prepared but **not published** (no public availability is claimed), gives the scoped licences (Apache-2.0 code, CC BY 4.0 paper, CC0 eligible Wikidata lists, weights not redistributed), lists every exclusion (002 Wikipedia-linked base rows, 001/001b lists, activations, 000 raw), describes the reproducibility impact and the embedded-label trade-off, and reports the gitleaks result.
- `paper.md` Appendix A/B: the 003b archive erratum is cited (historical FAIL line retained; append-only correction records PASS). The Limitations "Evidence" bullet notes the label-reconstruction impact of the exclusions.
- `paper.md` Acknowledgments: the disclosure now includes the Claude Code session (self-reported Claude Opus 5.5, `claude-opus-5-5`; effort not visible) that wrote drafts v0.1–v0.4 and this sync. It is labelled as agent self-report.
- Date line set to "1 December 2026"; draft watermark removed (`latex/header.tex`, plain page style).
- New `latex/breakable-code.lua` pandoc filter: long code paths wrap instead of overflowing (0 material overfull boxes; two pre-existing 1.3 pt table-header cases remain).
- `arxiv_bundle/` is now rebuilt reproducibly by `build_arxiv_bundle.py`, run as part of `mise run publication:pdf`: pandoc → standalone `paper.tex` with citeproc-resolved references, nine figures copied from the canonical figure set, `PAPER_LICENSE.md` included, tectonic compile.
- `SUBMISSION_PLAN.md`: licence, Wikidata, erratum, release-candidate and checklist rows synchronized; Comments draft now reads 27 pages / 9 figures and "release prepared but not yet public".

#### Checks

- `mise run publication:pdf`: reconcile 76/76; `paper.pdf` and `arxiv_bundle/paper.pdf` both 27 pages; citeproc resolved every citation (no warnings).
- Visual inspection: title page (byline, date, no watermark), schematic and empirical figures, availability/erratum/disclosure pages, evidence map, supplementary tables. Bundle PDF inspected separately.

#### Residual human gates (as of release sync)

1. arXiv account and endorsement for the chosen category.
2. arXiv distribution licence at upload (consistent with CC BY 4.0 paper licence).
3. Explicit human approval to submit (agents do not submit).
4. Decision to publish the sanitized release candidate (visibility/remote), CC BY-SA strategy for excluded 002 rows, provenance notices for 001/001b, and a re-check of Wikimedia terms.
5. 000 remains memo-only.
6. Optional: provider exports to harden AI-tool attribution (Cursor Opus/Fable labels; this Claude Code session is self-reported).
