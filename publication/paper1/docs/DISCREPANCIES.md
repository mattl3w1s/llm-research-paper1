# Discrepancy ledger (Track E)

Severity: blocker > material > note.

Evidence revision: **track-e-final-corrections**.

## claim-mode-001b-003a-correction
- severity: **material**
- status: resolved
- finding: Initial Track E handoff labeled 001b and 003a as exploratory(/qualified). Original sealed protocols/memos: 001b confirmatory geometry-only; 003a confirmatory sealed with qualified (cluster-fragile) interpretation.
- action: Labels corrected in evidence_manifest, tables, HANDOFF; original decisions untouched.
- source: experiments/001b/result-memo.md; experiments/003a/result-memo-sealed.md; ANALYSIS_PLAN.md

## 002-denominator-eligible-vs-screened
- severity: **material**
- status: resolved
- finding: Primary 002 contrast is over 3769 eligible pairs of 4000 screened; must not label n=4000 as the eligible denominator.
- action: Tables/figures/manifest now distinguish n_screened=4000 and n_eligible=3769.
- source: experiments/002/runs/test_*/manifest.json summary + per_pair

## 002-recompute
- severity: **note**
- status: resolved
- finding: Offline recompute_from_rows comparisons_ok=True.
- action: None.

## 003a-recompute
- severity: **note**
- status: resolved
- finding: Offline recompute_003a_from_rows comparisons_ok=True.
- action: None.

## 003b-recompute
- severity: **note**
- status: resolved
- finding: Offline decide_rank_retention on heldout paired contrasts comparisons_ok=True.
- action: None.

## fragile-bits-polarity-003a-vs-003b
- severity: **note**
- status: documented
- finding: 003a fragile_bits true ⇒ scheme LB holds; 003b fragile_bits true ⇒ scheme fragile.
- action: Document in analysis notes; prefer reporting cluster intervals over bits alone.

## 003c-elapsed-cumulative-vs-stage
- severity: **note**
- status: reconciled_documented
- finding: dev manifest.elapsed_seconds includes cumulative_elapsed_before (smoke) = 417.24012899398804; budget ledger records stage-only smoke/dev elapsed summing to 417.5682351589203.
- action: Report both; do not double-count in prose.

## 003c-recompute-match
- severity: **note**
- status: resolved
- finding: Derived prefer_canonical recovery flags + decide_recovery match archived status.
- action: None.

## 003c-specificity-sidecar
- severity: **note**
- status: documented
- finding: recipient_known_controls.jsonl is an archive sidecar (not SHA256SUMS-listed); 117 recipient_known screened in eligibility; scientific denominators use eligible facts only.
- action: Do not treat sidecar rows as primary recovery denominators.

## 000-raw-missing
- severity: **blocker**
- status: open
- finding: No checksummed raw archive for experiment 000 beyond result-memo.md.
- action: Mark 000 claims as memo-only / unavailable for independent recompute; exclude unsupported quantitative claims.

## 003c-peak-memory-unknown
- severity: **note**
- status: documented
- finding: 003c peak RSS was not recorded in manifest/decision.
- action: Report as unknown; do not invent.

## early-lane-artifact-twins-no-sha256sums
- severity: **material**
- status: open
- finding: Inventory of artifacts/{campaigns,causal,transitivity} shows many run dirs without run-level SHA256SUMS (001/001b campaigns; 002 causal twins; 003a transitivity twins). Durable evidence should prefer committed slim runs under experiments/*/runs/ or campaign CHECKSUMS.md.
- action: Do not cite unchecksummed artifacts/ paths as immutable publication evidence.
- source: publication/paper1/docs/archive_inventory.json

## 002-sealed-run-slim
- severity: **note**
- status: documented
- finding: Committed experiments/002/runs/test_* has SHA256SUMS over slim set; full pair payload is embedded in manifest / gitignored artifact twin lacks SHA256SUMS.
- action: Treat sealed claims as independently recomputed from embedded per_pair rows.

## 003a-artifact-twins-no-sha256sums
- severity: **note**
- status: documented
- finding: Committed sealed run under experiments/003a/runs/test_* has SHA256SUMS; artifacts/transitivity/ twins for smoke/dev/test lack SHA256SUMS.
- action: Prefer committed run + decision/pairs for Track W.

## 003b-archive-md-stale-fail-line
- severity: **note**
- status: corrected
- finding: Historical experiments/003b/ARCHIVE.md line recorded offline audit FAIL while independent_recompute.json and runs/*/audit.json say PASS. Append-only erratum (2026-12-01, PUB1-E-ARCHIVE-ERRATUM-01) preserves the original FAIL wording and records authoritative offline audit PASS; SHA256SUMS-listed run files unchanged.
- action: Cite the append-only correction + audit sidecars as authoritative; keep historical FAIL line as provenance only.
- source: experiments/003b/ARCHIVE.md; publication/paper1/ARCHIVE_ERRATUM.md

## logprobs-not-archived
- severity: **note**
- status: documented
- finding: Per-candidate log-probabilities are not archived for 002/003a/003b test runs (margins only). Donor-up vs recipient-down decomposition needs new authorized inference.
- action: Report as unavailable without new authorization; do not invent.

