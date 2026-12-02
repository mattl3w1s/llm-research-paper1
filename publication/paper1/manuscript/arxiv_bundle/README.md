# Private arXiv-oriented TeX source bundle

**Status:** private submission candidate (draft watermark removed). Not uploaded or released.  
**Not authorized:** arXiv upload, public dissemination, license adoption.

## Contents

| Path | Role |
|---|---|
| `paper.tex` | Self-contained pandoc→LaTeX source (citeproc citations resolved into the document; byline set via included header) |
| `latex/header.tex` | Preamble additions copied for audit (already inlined into `paper.tex`) |
| `references.bib` | Source bibliography kept for audit; not required to compile this `.tex` |
| `figures/*.pdf` | Nine portable figure PDFs referenced by `\includegraphics` |
| `paper.pdf` | Offline tectonic compile proof (27 pages) |
| `PAPER_LICENSE.md` | CC BY 4.0 notice for eligible paper materials (copied from repo root) |

## Rebuild (reproducible)

Regenerated from `../paper.md` by `../build_arxiv_bundle.py`, which `mise run publication:pdf` runs. Do not hand-edit `paper.tex`.

## Compile (offline)

```bash
tectonic -X compile paper.tex
```

No model weights; no inference.

## arXiv flags (human; not executed)

- Prefer TeX source upload ([submit TeX](https://info.arxiv.org/help/submit_tex.html)).
- Human chooses distribution license ([licenses](https://info.arxiv.org/help/license/index.html)).
- Endorsement/account and explicit submit approval remain human gates.

## Provenance

Task `PUB1-W-FINAL-PACKAGE-01`; synchronized and made reproducible by `PUB1-W-RELEASE-SYNC-01`. Scientific claims remain manuscript **v0.5**.
