# 003c conventions (readiness-corrected)

| Item | Rule |
|---|---|
| Models | Pinned qwen → smol |
| Offsets | −5 → −13 |
| Scale | Frobenius |
| Map fit | Calibration-only |
| Probes | Frozen 4 paraphrases; ids `paraphrase_0..3` |
| Majority | floor(n/2)+1 (3/4) for known strata |
| Recipient-failed | All baseline probes fail (primary) |
| Margins | Strict `>` ; ties not success |
| Foils | Deterministic; no alias/subject collision |
| Negatives | Mandatory shuffled (3-seed OR), unrelated, norm-matched |
| Comparator | Per-fact union OR of negatives |
| Identity | Mean rate strictly < aligned; atol `1e-5` for state equality checks |
| Within-alt | Logged separately |
| Generation | Mandatory secondary; greedy; max_new_tokens=8 |
| Primary CI | Two-sided 95% bootstrap LB (2.5%) |
| Min contrast | 0.05 |
| Fragile | Cluster LB ≤ 0.05 or n_eff < 5 |
| Approvals | Fail-closed; both false until human review |
| Claim mode | Exploratory; CLI cannot promote confirmatory |
| Dev time cap | (0, 7200] seconds cumulative |
