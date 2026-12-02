# 003c analysis plan (predeclared; readiness-corrected)

## Units
Locked eligible dark-memory facts (donor-known / recipient-failed) on the active split. Pairing is within-fact across conditions (aligned vs controls).

## Eligibility (strict)
- Frozen paraphrases (`DEFAULT_PARAPHRASES`, n=4); probe ids frozen.
- Donor-known / recipient-known: **strict majority** `floor(n/2)+1` successful probes (3/4).
- Recipient-failed (primary): **all** baseline probes fail.
- Preference requires **strictly positive** finite margin (ties ≠ success).
- Missing/errored/nonfinite probes ⇒ `compromised_probes` (never known/failed).
- Foils: deterministic, type-matched length preference; no canonical/alias/subject collision.
- Persist every clean probe score before any patch; recipient-known stratum separate.

## Primary estimands
1. Aligned recovery rate \(p_A\)
2. Union negative rate \(p_U\): per-fact **OR** of shuffled ∪ unrelated ∪ norm-matched recovery events (report individual rates too; shuffled uses 3 seeds OR’d)
3. Contrast \(\Delta = I_A - I_U\)

## Confidence intervals
Primary: two-sided 95% percentile bootstrap LB (2.5th percentile).  
Small-sample sensitivity: discordant-pair exact/mapped interval (Clopper–Pearson on discordant composition). Wilson intervals reported for rates. Bootstrap boundary collapse documented when discordant=0.

## Decision hierarchy
1. **Inconclusive** if empty eligible set or **any** mandatory control missing (shuffled, unrelated, norm-matched, identity).
2. **fail_null_controls** if aligned LB ≤ 0 or contrast LB ≤ 0.
3. **fail_min_effect** if contrast LB ≤ `min_recovery_contrast` (0.05).
4. **fail_identity_sanity** if identity mean recovery rate ≥ aligned mean (**strict**; equality fails).
5. **pass** / **pass_cluster_fragile** if scientific gates hold.

Fragile if region or shared-answer cluster contrast LB ≤ **0.05** or \(n_{\mathrm{eff}} < 5\), or sensitivity impossible without row identities.

`scientific_recovery_success` requires gates through identity sanity.  
`confirmatory_success` only if `claim_mode=confirmatory` and non-fragile pass. **Exploratory never yields confirmatory_success.**

## Secondaries (mandatory generation + descriptive)
- Free-generation recovery under frozen greedy decoding (`max_new_tokens=8`, newline stop, exact canonical/alias normalization).
- Margin gains; within-recipient alt-prompt (logged separately; not a hard fail gate).
- Recipient-known retention / false-recovery specificity.

## Missingness
Extraction/scoring errors → compromised or ineligible; counted in attrition. No silent redefinition of eligibility after patch errors. No imputation into primary denominators.

## Claim mode
Exploratory unless separately powered and approved. CLI cannot override exploratory → confirmatory.
