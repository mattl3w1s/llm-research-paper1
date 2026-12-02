# Revision log: manuscript v0.1 → v0.4 (Track W)

Responds item by item to "Publication I — Track W manuscript revision v0.2" in `todo.md` (commit `9292745`). Two version notes:
- The coordinator's "v0.2" revision is delivered as **v0.3**, because an intermediate build that only added the PDF pipeline and the resolved claim labels was already stamped v0.2 (commit `91ec603`).
- No experimental code, raw results, thresholds or archives were changed, and no inference was run.

| # | Coordinator item | Response | Where |
|---|---|---|---|
| 1 | Sharpen central argument; choose title | The introduction states one argument: transfer replicates in direction, and reading it requires separating geometric alignment, answer-specific contrast, nonspecific margin shifts and calibration-limited rank. Run-log material (aborted runs, budgets, test expansions, compute) moved to Appendix A. A side-by-side source comparison table replaces the scattered magnitude comparisons. Title chosen: *Cross-Model Factual Activation Transfer on Commodity Hardware: Replication, Specificity, and Calibration-Limited Interface Rank*. Rationale: "knowledge transfer" implies installing knowledge, which margins cannot show; "limits of low-rank alignment" implies low rank was shown to fail, whereas we only failed to demonstrate retention and found the rank was set by calibration size. | Abstract, §1, §6, App. A |
| 2 | Correct nonspecific-patch mechanism claims | The 62–81% figure is now presented as a descriptive ratio, not a decomposition. We state that a margin increase can come from donor-answer gain, recipient-answer loss or both. "Suppression" is now a hypothesis (H4), and the text avoids information-in-nats language. **Decomposition not possible from archives:** `causal/scoring.py` computes per-candidate log-probs, but the sealed 002, 003a and 003b archives (committed and local twins) store only margins; only smoke runs kept components. Requested from Track E (README): confirm whether any sealed-run raw store kept components. Otherwise a decomposition needs new inference (not authorised). Unnormalised summed log-probs, and hence possible answer-length effects, are noted. | §3.2, §5.2, §7.2, claim C6/H4 |
| 3 | Remove cross-metric magnitude overclaims; layer-optimum wording; verify depth and scale | Source and replication values are now reported separately (Table 7), and only directions are compared. The geometry-vs-causal layer difference is described as an observation under different token sites, scales, data and endpoints. The deep donor layer is an untested hypothesis. Depth indexing: block 23 of 28 (zero-based) is ≈ 82–86% depending on convention; the source does not define its convention. **Scale orientation verified against the source page:** the printed formula ‖Z̃_A‖/‖Z̃_B‖ (A = donor) is the reciprocal of the stated intent; ours follows the intent (1.727 vs 0.579 in our setting). | §3.1, §4, §6, C22/C23 |
| 4 | Reframe 003b as interface engineering | Rank 299 is described as removing the calibration-unidentified (non-unique) completion; ranks 8–128 "failed to demonstrate" retention. All figures verified against `interface_storage`: 5.14× fewer coordinates; 80.5% rank reduction; 1,196 + 64 = 1,260 vs 6,144 + 64 = 6,208 bytes (4.93×); static 4.30 vs 12.60 MB, both including means and scale. Raw, matched-null and common-null retention are distinguished; the 1.21 ratio is "consistent with" the difference in null strength, with the mechanism not established. PCA-vs-SVD comparison corrected. | §3.1, §5.4, C14–C20 |
| 5 | Refine 003a NI interpretation | Post-hoc counterfactual computed with the frozen bootstrap code: setting every composed success to 0 gives a difference of −0.061 and one-sided LB −0.070, which still passes −0.10. This is stated as a fact about the sample, not a theorem. Raw gain difference (0.091 [0.046, 0.136]) and difference of adjusted primaries (0.111 [0.045, 0.178]) are reported separately. The failing cluster bounds are named. Original decision and bound preserved. Cited as a known NI issue (Quartagno et al. 2020). | §5.3, Table 5, `analysis/posthoc_003a.{py,json}` |
| 6 | Terminology and methods audit | "Pre-registered" is replaced with "prospectively specified", "internally frozen (git-timestamped)" or "frozen". Timeline checked in git: 002, 003a and 003b plans precede their held-out runs; the 001b protocol was first committed with its results, which is disclosed. Gates verified in `transitivity/stats.py` (margin harm is computed but not a gate) and in the 002 protocol (δ₀ is a power target). Bootstrap counts and seeds are stated per study. 001 is described as a pilot and 003c as stopping at development. | §3.5, §5.2–5.3, App. A |
| 7 | Literature verification and novelty | All 45 entries verified (33 via the arXiv API, 7 via Crossref DOIs, the rest via venue pages or catalogues). Corrections: Lan title, Gekhman and SmolLM2 authors; ACL-order authors kept. Added Makelov et al. (patching illusions) and Quartagno et al. (NI margins). Focused novelty searches run; lessons (b)–(d) are framed as cautions, with (c) elementary and (d) known. Pandoc citeproc + `references.bib` is the single source; the build reports no unresolved citations. | `literature_review.md` §9–10, `references.bib` |
| 8 | Incorporate Track E corrections | **Blocked — Track E corrections have not landed** (as of `91ec603`). The manuscript labels all numbers "verified archived results, provisional". Writer-discovered issues remain listed for Track E in `README.md`. The local 003b figure is kept with provenance until a canonical corrected figure exists. Figure captions state eligible vs screened counts. Compute time is taken from memos and manifests, with unlogged failures excluded and disclosed. | README "Issues found for Track E" |
| 9 | Deliver v0.3, log, PDF, review packet | `paper.md` v0.3 built by `mise run publication:pdf`: 20 pages; no overfull boxes, missing glyphs or unresolved citations; equations, figure/table numbering and cross-references inspected visually. Review packet: `REVIEW_PACKET.md`. Track R review not started or self-certified. | this file; `REVIEW_PACKET.md` |

## v0.3 → v0.4: incorporating Track E final corrections (item 8)

Input: Track E commit `3b20ec8` (evidence revision `track-e-final-corrections`) and the revised `publication/paper1/HANDOFF.md`.

| Task | Result |
|---|---|
| Reconcile all numerical claims | New `analysis/reconcile_numbers.py` checks every number cited in `paper.md` against its source: Track E `recompute_*.json` (002, 003a, 003b, 003c, 001/001b), the frozen audits (cluster intervals and leave-one-out values, which Track E does not re-tabulate), or `posthoc_003a.json`. **59/59 match; no number changed.** The check now runs as the first step of `mise run publication:pdf`. |
| Replace provisional figures and tables | Adopted Track E's canonical figures. Added the new 001/001b geometry figure (Figure 1). Replaced the manuscript-local 003b figure with the corrected canonical one (Figure 4, equivalent content; local script and outputs retired). Kept 002, 003a and 003c figures with updated captions; 003a now includes within-C. Tables were already consistent with the corrected denominators (eligible/screened) and labels. |
| Update evidence provenance | "Provisional" wording removed. The date line cites the evidence revision. Limitations and Appendix A state which lanes are independently recomputed, campaign-verified, audit-sourced, post hoc or memo-only. Appendix B lists each lane's archive, recompute file and status. The claim matrix Status column was updated to match. |
| Verify Track E package | `mise run publication:rebuild` is idempotent for content (only git-head/timestamp metadata changes; tree restored afterwards). `tests/test_publication_rebuild.py`: 5 passed. Earlier writer-reported issues resolved or documented (README table). New cosmetic issue reported: footer/x-label overlap in three canonical figures. |
| Rebuild PDF | 21 pages; no overfull boxes, missing glyphs or unresolved citations. Figures, tables, cross-references and appendix layout inspected visually; a page break was added before the supplementary tables. |
| Review packet | `REVIEW_PACKET.md` finalized for Track R. |

## Unresolved blockers

1. ~~Track E evidence corrections not landed~~ — resolved in v0.4.
2. Margin decomposition into donor and recipient components is impossible from current archives (confirmed in HANDOFF blocker 4).
3. The source's printed scale formula conflicts with its stated intent. Only the source authors can resolve this.
4. Human decisions: authorship, venue, licence and release of Wikidata-derived lists; whether 000 remains memo-only; the authoritative 003b `ARCHIVE.md` audit line.
5. The compiled PDF is content-stable but not byte-identical across builds (tectonic metadata).
6. Cosmetic: footer/x-label overlap in three Track E figures (reported to Track E).


## v0.4 → v0.5: reviewer response (PUB1-W-REVIEW-01)

Input: Track R `reviewer_report.md`; accepted E follow-up `3bd7b7e` / `track-e-review-followup-01`; HANDOFF addendum.

| Task | Result |
|---|---|
| Point-by-point response | `response_matrix.md` covers M1–M7 and minors 1–10 |
| Narrow claims | Title/abstract/§1/§7.1 use correspondence-specific language; entity-level factual transfer not claimed |
| Integrate E strata | Overlap, class, flip baselines, map ranks, 003b raw-gain sensitivity cited from `analysis/review_followup/` with retrospective labels |
| Correct recipient depth | §4, Table 7, C23, Limitations, `literature_review.md` |
| Deliverables | Revised `paper.md`, claim matrix, response matrix, review packet; PDF via `mise run publication:pdf` |

Unresolved blockers unchanged: per-candidate logprobs; human ARCHIVE.md / authorship / licence / 000; optional new experiments not authorised.


## Presentation: schematic methods figures (PUB1-W-DIAGRAMS-01)

Added conceptual (non-empirical) Figures for the methods pipeline and composition/rank-k motifs; rebuilt PDF. Scientific v0.5 numerical claims unchanged. Verified seven existing statistical figure PDFs render non-blank. Fixed a stale hardcoded “Figure 5” cross-reference to the 003c eligibility funnel.

## PUB1-W-FINAL-PACKAGE-01 (private final package)

- Byline: Matt Lewis / Independent Researcher (title-page via `latex/header.tex`; no employer affiliation).
- Acknowledgments AI disclosure folded from AI_PROVENANCE + RELEASE-PREP residuals (Opus/Fable operator reports; Auto unknowns; ChatGPT coordination; AI-review ≠ peer review; no personal line-by-line numerical re-derivation claim).
- `SUBMISSION_PLAN.md` §3.2 softened and pins refreshed (RELEASE_QA / AI_PROVENANCE accepted).
- TeX bundle: `arxiv_bundle/` (tectonic compile OK; 26 pages); main `mise run publication:pdf` 76/76 reconcile.
- No submission, license adoption, or public dissemination.

## Release synchronization (`PUB1-W-RELEASE-SYNC-01`, W-744db628, 2026-12-01)

No scientific claim, number, estimand or figure changed (reconcile 76/76). Presentation and availability changes only:

| Change | Where |
|---|---|
| Code and data availability statement matching accepted release manifest (prepared, not published; scoped licences; all exclusions; reproducibility impact; gitleaks result) | paper Appendix A |
| 003b archive erratum cited | paper Appendix A and B |
| Limitations: label-reconstruction impact of release exclusions | paper §8 |
| AI disclosure: Claude Code session (self-reported `claude-opus-5-5`) for drafts v0.1–v0.4 and this sync | Acknowledgments |
| Draft watermark removed; date "1 December 2026" | `latex/header.tex`, YAML |
| Breakable inline code (Lua filter) | `latex/breakable-code.lua`, `pandoc.yaml` |
| Reproducible arXiv bundle builder, run by `publication:pdf` | `build_arxiv_bundle.py`, `mise.toml` |
| Submission plan, final package, READMEs synchronized | `SUBMISSION_PLAN.md`, `FINAL_PACKAGE.md`, `README.md`, `arxiv_bundle/README.md` |

## Final release synchronization (`PUB1-W-RELEASE-FINAL-SYNC-02`, W-744db628, 2026-12-01)

No scientific claim, number, estimand or figure changed (reconcile 76/76).

| Change | Where |
|---|---|
| Availability rewritten for the hardened release design: public subset not released; allowlist build from a pinned revision; must be rebuilt, scanned and checked from the exact final tree before release; redacted index-aligned 002 file with 307 non-CC0, uncertain-provenance stubs; full exclusions; byte differences from path redaction; subset reproducibility coverage (post-hoc report must be regenerated before the number check) | paper Appendix A |
| Removed snapshot-specific claims (file count; gitleaks result) from the paper | paper Appendix A |
| Limitations "Evidence" bullet aligned (002 base set shipped only as redacted stubs) | paper §8 |
| AI disclosure aligned with `AI_PROVENANCE.md` §5: Claude Code self-report vs operator-reported Cursor Opus/medium vs Cursor Auto unknowns; Fable-labelled review is not peer review; ChatGPT coordination | Acknowledgments |
| Current checklist added; earlier sections marked historical | `FINAL_PACKAGE.md` |
| README status / issue 4; submission-plan document control | `README.md`, `SUBMISSION_PLAN.md` |
