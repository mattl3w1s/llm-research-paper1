# Publication I — private arXiv / preprint submission plan

**Task:** `PUB1-W-RELEASE-PREP-01`  
**Worker:** `W-bc-ce2d5161-fbb2-59ed-8fd6-a41d87ff48b5`  
**Status of this document:** private preparation only.  
**Human approval in force:** preparation for an arXiv preprint and open-source reproducibility release **in principle** (coordinator dispatch 2026-12-01).  
**Not authorized by this document or task:** uploading to arXiv, changing public visibility, adopting a license in the repository, or any other public dissemination.

Pinned scientific manuscript: **v0.5** @ commit `7712205f2a1ef0199a5827b44152f12c5edb1936` (presentation layers may add byline/schematics/disclosure without changing claims)  
Pinned evidence revision: `track-e-review-followup-01` (E deliverable `3bd7b7e5c93a2f36aee4e538e71c2dea6ade6498`)  
Coordinate with: `RELEASE_AUDIT.md` (accepted); `AI_PROVENANCE.md` (accepted); `RELEASE_QA.md` (accepted @ `3e1a1ef`); private final package `FINAL_PACKAGE.md` / `arxiv_bundle/` (`PUB1-W-FINAL-PACKAGE-01`).

Official policy pages below were re-checked on **2026-12-01** (America/Chicago). Prefer the live pages at submission time; policies can change.

---

## 1. Confirmed human decisions (as of 2026-12-01)

| Item | Decision | Still pending? |
|---|---|---|
| Human authorship | **Sole human author:** Matt Lewis | Confirmed (queue acceptance text / commit `d0e5187`) |
| Byline spelling | Exactly **Matt Lewis** | Confirmed |
| Institutional affiliation | **None.** Do **not** list Procore, any university, or imply employer sponsorship | Confirmed |
| Affiliation field if required | Descriptive label **Independent Researcher** (not an institution) | Confirmed as the allowed descriptor |
| Venue intent | arXiv preprint preparation | In principle only |
| Final licenses (paper + code + data) | Human conditional approval (`HUMAN_LICENSE_DECISION.md`, 2026-12-01) | **Applied privately** (PUB1-E-LICENSE-RELEASE-01): Apache-2.0 code, CC BY 4.0 paper, CC0 eligible Wikidata lists; arXiv distribution licence still a human choice at upload |
| Public submission / announcement | Explicit human approval still required | **Pending** |
| Wikidata-derived list republication terms | Confirm before OSS data release | **CC0 notice applied** (`DATA_NOTICE.md`); 002 Wikipedia-linked rows and 001/001b lists excluded; re-check Wikimedia terms before public release |
| 003b `ARCHIVE.md` historical FAIL line | Append-only correction | **Applied** (PUB1-E-ARCHIVE-ERRATUM-01, `ARCHIVE_ERRATUM.md`); manuscript Appendix A cites it |

**Metadata (applied in private final package; still not a public submission):**

```text
Authors: Matt Lewis (Independent Researcher)
```

Byline and AI disclosure are present in `paper.md` / `paper.pdf` for coordinator review only. Public upload remains unauthorized.

---

## 2. Official arXiv requirements (verified 2026-12-01)

### 2.1 Registration, self-submission, moderation

| Requirement | Official source | Notes for this paper |
|---|---|---|
| Registered author; self-submit expected | [Submission Overview](https://info.arxiv.org/help/submit/index.html) | Third-party submission needs prior admin authorization — **not** planned |
| Agree to Submittal Agreement, Code of Conduct, moderation & privacy policies | same | Human submitter must click-through at upload time |
| Grant irrevocable distribution license chosen at submit | same + [Licenses](https://info.arxiv.org/help/license/index.html) | License choice is **irrevocable** per version |
| Subject to moderation (not peer review) | [Content Moderation](https://info.arxiv.org/help/moderation/index.html) | Scholarly form, topical fit, originality/interest standards apply |
| Rate limits | moderation page / rate-limit announcement | ≤2 new submissions / calendar month; ≤3 active (confirm live page at submit) |

### 2.2 Endorsement

| Requirement | Official source | Notes |
|---|---|---|
| Endorsement required before first paper **or** first submission to a new category | [Endorsement](https://info.arxiv.org/help/endorsement.html) | Institutional email + claimed coauthored papers can expedite; personal endorsement otherwise |
| How to seek personal endorsement | same | Start submission → endorsement email with code → contact a known, field-knowledgeable endorser (do not mass-email) |

**Open human action:** confirm whether the intended arXiv account already has endorsement for the chosen primary category (likely `cs.LG` and/or `cs.CL`; see §4). If not, plan endorsement **before** the final “Submit Article” click.

### 2.3 Authorship and affiliation honesty

| Requirement | Official source | Application |
|---|---|---|
| No misrepresentation of identity or organizational affiliation | [Metadata / Authors](https://info.arxiv.org/help/prep.html) | Use Matt Lewis; Independent Researcher only as descriptive; **no** Procore / university claim |
| Anonymous submissions not accepted | same | N/A |
| Generative AI tools must **not** be listed as authors | prep.html + moderation AI policy | Disclose in manuscript text instead (§3) |

### 2.4 Generative AI disclosure

From [Content Moderation — Policy for authors’ use of generative AI language tools](https://info.arxiv.org/help/moderation/index.html) (policy introduced / blogged 2023-01-31; page re-checked 2026-12-01):

1. Report significant use of sophisticated tools, including **text-to-text generative AI**, consistent with subject standards for methodology.  
2. Human author(s) take **full responsibility** for all content regardless of how it was generated.  
3. Generative AI language tools **must not** be listed as authors.

There is **no** separate arXiv metadata checkbox for AI use; disclosure belongs **in the work** (and optionally Comments). See also [arXiv blog, 2023-01-31](https://blog.arxiv.org/2023/01/31/arxiv-announces-new-policy-on-chatgpt-and-similar-tools/) (points to the live moderation page for current text).

### 2.5 Source package / formats

| Requirement | Official source | Plan |
|---|---|---|
| Preferred: (La)TeX / PDFLaTeX source | [Submission Overview](https://info.arxiv.org/help/submit/index.html), [Submit TeX](https://info.arxiv.org/help/submit_tex.html) | Build a TeX source bundle from `paper.md` via pandoc **or** submit a carefully prepared PDF-only package if TeX rebuild is deferred — **prefer TeX**. arXiv does **not** accept PDF generated from TeX/LaTeX as a substitute for source when the work is TeX-based |
| Figures: PDF/JPG/PNG with PDFLaTeX | same | Existing Track E figures are PDF; keep filenames portable (`a-zA-Z0-9_-+.,=`) |
| No omitted figures | same | All referenced figures must be in the upload |
| Ancillary code/data | [ancillary files help](https://info.arxiv.org/help/submit/index.html) (linked) | Prefer linking a public Git tag **after** OSS license; do not dump secrets or `artifacts/` weights |

**Engineering note (private):** current build is pandoc → tectonic PDF (`mise run publication:pdf`). Private TeX upload tree lives at `manuscript/arxiv_bundle/` (`.tex` + portable figures; bibliography resolved by citeproc). Not uploaded; human still owns endorsement, license choice, and explicit submit approval.

### 2.6 License options at arXiv upload

From [Licenses](https://info.arxiv.org/help/license/index.html) (2026-12-01): CC BY 4.0; CC BY-SA 4.0; CC BY-NC-SA 4.0; CC BY-NC-ND 4.0; arXiv perpetual non-exclusive 1.0; CC0. **Human must choose**; this plan does not select one. Coordinate with code/data licenses in `RELEASE_AUDIT.md` (repo currently has **no** root `LICENSE` — OSS blocker).

---

## 3. Draft disclosures (for manuscript insertion only after human OK)

### 3.1 Human contribution (truthful summary)

Matt Lewis is the sole human author. He directed the research program, set scientific gates and approvals, specified experiment protocols and claim modes, authorized (or withheld) inference and compute, reviewed agent outputs, and remains solely responsible for the scientific content and for any future public submission.

AI coding/writing agents (Cursor Cloud / local Cursor sessions and a Claude Code session, under human direction) assisted with implementation, offline analysis packaging, manuscript drafting/revision, and process documentation. Agents are **tools**, not authors.

### 3.2 AI-agent-use disclosure (folded into manuscript Acknowledgments; keep Comments short)

Canonical disclosure now lives in `paper.md` Acknowledgments (private final package). Summary for Comments / plan sync:

> **Use of AI tools.** Portions of code, offline analyses, and manuscript prose used Cursor LLM agents (cloud/local) and Claude Code. Drafts v0.1–v0.4 and the release-sync pass: Claude Code, self-reported model Claude Opus 5.5 (`claude-opus-5-5`), effort not visible to the agent. Operator-reported: writing Opus 5.5 medium; AI-assisted review Fable 5.2 medium (not session-export verified). Engineering/experimentation and current packaging sessions: Auto/default with unknown underlying model ids. Coordination also used ChatGPT. AI-assisted review ≠ traditional human peer review. Automated reconcile scripts check cited numbers against archives; the human author accepts full responsibility but does **not** claim personal line-by-line re-derivation of every statistic. No generative AI system is an author. See `AI_PROVENANCE.md`.

**Coverage caveat:** Opus/Fable labels are operator-reported and partially attributable; Auto underlying models remain unknown. Do not invent per-request model ids.

### 3.3 What not to claim in disclosure

- Do not list model names as coauthors.  
- Do not imply institutional compute sponsorship.  
- Do not claim public preregistration (plans were internally git-frozen).  
- Do not expand scientific claims beyond manuscript **v0.5** / claim matrix.

---

## 4. Title and category recommendation

**Recommended title (keep v0.5):**  
*Cross-Model Subject-State Transfer on Commodity Hardware: Replication, Correspondence Specificity, and Calibration-Limited Interface Rank*

Rationale: matches the narrowed correspondence-specific framing accepted in R2; avoids overclaiming “factual” entity-level transfer.

**Primary category (recommendation only):** `cs.LG` (Machine Learning)  
**Cross-list candidates:** `cs.CL` (Computation and Language); optionally `cs.AI`  
Human should confirm category fit against current arXiv category descriptions before endorsement/submit.

**Comments field draft (optional):**  
`27 pages, 9 figures; correspondence-specific subject-state transfer replication; AI tool use disclosed in Acknowledgments; code/data release prepared but not yet public`

(Counts from private FINAL-PACKAGE compile 2026-12-01; re-check at submit.)

---

## 5. Coordination with E release audit / provenance

| Dependency | Path / task | How this plan uses it | Blocking? |
|---|---|---|---|
| Release inventory & license blockers | `RELEASE_AUDIT.md` + `RELEASE_QA.md` (both accepted) | Sanitized private release candidate built (allowlist, fresh history, gitleaks 8.21.2: 0 findings) with scoped licences; public Git still needs explicit human approval | Blocks **public OSS release**, not private arXiv PDF/source prep |
| 003b ARCHIVE note | `ARCHIVE_ERRATUM.md` (accepted) | Append-only erratum applied; manuscript cites the corrected status | Resolved |
| AI provenance inventory | `PUB1-E-AI-PROVENANCE-01` → `AI_PROVENANCE.md` (accepted) | §3.2 / Acknowledgments reconciled in FINAL-PACKAGE | Done for private package; optional provider-export hardening still human/optional |
| Scientific freeze | manuscript v0.5 + claim matrix | No claim edits in this task | Hard pin |

---

## 6. arXiv-ready checklist (private; do not execute submit)

### A. Account & policy

- [ ] Human arXiv account registered; ORCID optional but useful  
- [ ] Endorsement confirmed for primary category (or endorser lined up)  
- [ ] Human has read Submittal Agreement + license implications  
- [ ] Explicit human **submit** approval recorded (separate from prep-in-principle)

### B. Manuscript content

- [x] Apply byline: Matt Lewis (Independent Researcher) in PDF/source (private package)  
- [x] Insert AI-tool disclosure (§3.2) in Acknowledgments  
- [x] Preserve v0.5 scientific claims / claim matrix; no widening  
- [ ] Abstract ≤1920 characters ASCII for metadata; title/authors ASCII per [prep.html](https://info.arxiv.org/help/prep.html) (human verify at submit)  
- [x] Diagrams present; Comments page/figure counts should be refreshed at submit; all figures render in private PDF

### C. Source package

- [x] TeX source package prepared under `arxiv_bundle/` (private; not uploaded)  
- [x] All figures copied with portable filenames; no absolute local paths  
- [x] Bibliography resolved via citeproc into TeX  
- [x] `mise run publication:pdf` / TeX compile clean on private candidate  
- [x] Number reconciliation still passes on pinned evidence

### D. License & OSS (parallel track)

- [ ] Human selects arXiv distribution license  
- [x] Code/paper/data licences applied privately under conditional human approval (PUB1-E-LICENSE-RELEASE-01)  
- [x] Wikidata-derived CC0 notice applied; Wikipedia-linked and 001/001b material excluded  
- [x] Sanitized private release candidate prepared (exclude activations/secrets; gitleaks clean)  
- [ ] Human approves public release of the candidate (visibility/remote)  
- [ ] Optional: ancillary pointer or Git URL in Comments **after** public visibility approved

### E. Final human gate

- [ ] Coordinator acceptance of this plan + E audit + provenance summary  
- [ ] Human explicit approval to submit to arXiv  
- [ ] Submitter performs upload (self-submit); agents do not submit

---

## 7. Explicit non-actions

This preparation does **not**:

1. Submit or schedule an arXiv announcement.  
2. Change GitHub visibility or remotes.  
3. Change licence scope (licences were applied by PUB1-E-LICENSE-RELEASE-01 under conditional human approval).  
4. Edit sealed experiment archives or frozen numerical claims.  
5. Run model inference or paid compute.  
6. Finalize journal choice, copyright transfer, or funder mandates (none recorded).

---

## 8. Suggested next human decisions (ordered)

1. Confirm arXiv account + endorsement path for `cs.LG` (and cross-lists).  
2. Choose the arXiv distribution licence consistent with the applied paper licence (CC BY 4.0 in `PAPER_LICENSE.md`).  
3. Decide whether and when to publish the sanitized release candidate (and the CC BY-SA strategy for excluded 002 rows).  
4. Re-check current Wikimedia terms immediately before any public data release.  
5. After private package QA: explicit **submit** approval.

---

## 9. Document control

| Field | Value |
|---|---|
| Created for | `PUB1-W-RELEASE-PREP-01` |
| Policy access date | 2026-12-01 |
| Scientific pin | manuscript v0.5 @ `7712205` |
| Evidence pin | `track-e-review-followup-01` / `3bd7b7e` |
| E audit pin | `RELEASE_AUDIT.md` @ `3bc02e4` (submitted; C acceptance may follow) |
| Release-sync update | `PUB1-W-RELEASE-SYNC-01` (2026-12-01): licence rows, erratum, private release candidate (E `113ca2e`) and erratum (E `4139e2d`) synchronized; no public action |
| Final-sync update | `PUB1-W-RELEASE-FINAL-SYNC-02` (2026-12-01): availability wording aligned with hardened release design (E `eb12de5`); AI disclosure aligned with `AI_PROVENANCE.md` §5; no public action |
