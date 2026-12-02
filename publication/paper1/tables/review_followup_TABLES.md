# Review follow-up tables (Track E / PUB1-E-REVIEW-01)

Label: **retrospective / post-hoc descriptive**. Frozen decisions unchanged. No inference. Evidence revision: `track-e-review-followup-01`.

## Subject–answer overlap rates

| Study | n entities | substring overlap | exact equal |
|---|---:|---:|---:|
| 002_expansion | 21574 | 0.800 | 0.345 |
| 003a | 5801 | 0.586 | 0.000 |
| 003b | 1735 | 0.516 | 0.000 |
| 003c | 615 | 0.436 | 0.000 |

002 eligible donors/recipients: 0.830 / 0.821; exact equal 0.356 / 0.367.

## 002 primary Δ strata (nats; pair bootstrap 10k seed 42)

| Stratum | n | mean | 95% CI | frac>0 |
|---|---:|---:|---|---:|
| all_eligible | 3769 | 1.3862 | [1.2555, 1.5161] | 0.608 |
| cross_class | 2857 | 1.7125 | [1.5592, 1.8705] | 0.625 |
| same_class | 912 | 0.3640 | [0.1603, 0.5745] | 0.552 |
| same_class_excl_fr_donors | 600 | -0.0942 | [-0.3423, 0.1612] | 0.508 |
| same_class_spanish_only | 504 | -0.0029 | [-0.2724, 0.2662] | 0.518 |
| donor_overlap | 3127 | 1.3956 | [1.2552, 1.5375] | 0.616 |
| donor_no_overlap | 642 | 1.3403 | [0.9863, 1.6948] | 0.569 |
| recipient_overlap | 3095 | 1.4356 | [1.2974, 1.5753] | 0.616 |
| recipient_no_overlap | 674 | 1.1591 | [0.8169, 1.5175] | 0.567 |
| aligned_minus_unrelated_same_class_unrelated | 945 | 1.0137 | [0.8119, 1.2214] | 0.608 |
| aligned_minus_unrelated_cross_class_unrelated | 2824 | 3.3308 | [3.1681, 3.4962] | 0.796 |

### Per donor-class Δ

| Class | n | mean | 95% CI |
|---|---:|---:|---|
| wikidata_es_admin | 1366 | 0.4704 | [0.2895, 0.6527] |
| wikidata_fr_admin | 1142 | 3.2643 | [3.0098, 3.5134] |
| wikidata_mx_admin | 399 | 0.1207 | [-0.2428, 0.4892] |
| wikidata_in_admin | 326 | 1.8913 | [1.4981, 2.2903] |
| wikidata_us_county | 296 | -0.3973 | [-0.8082, 0.0283] |
| wikidata_de_admin | 163 | -0.5151 | [-0.9726, -0.0533] |
| wikidata_gb_admin | 77 | 5.0777 | [4.0099, 6.1668] |

## 002 / 003a flip rates on eligible pairs

| Condition | 002 | 003a |
|---|---:|---:|
| aligned | 0.1390 | 0.0610 |
| within_model | 0.1244 | 0.0872 |
| shuffled_approx | 0.0857 | 0.0490 |
| mean_patch | 0.0907 | 0.0463 |
| random_norm | 0.0825 | 0.0480 |
| unrelated | 0.0756 | 0.0485 |

003a composed flip 0.0589; discordant pairs 22.

002 within−aligned mean -0.0590 CI [-0.18885531770863562, 0.0704042057676004].

## Map calibration / rank disclosure

- 002: n_cal=184, numerical rank=183 (dims 1536→2048).
- 003b: frozen rank 299 = n_cal−1; see `dev_rank_curve_sensitivity` for raw-gain loss at grid ranks.

## 003b held-out class split + raw-gain sensitivity

Same-class n=13: F mean=0.040877904647435896; cross-class F mean=1.0263809807556499.

| Rank | n | raw G_k−G_full mean | 95% CI | common-null surplus mean |
|---|---:|---:|---|---:|
| 8 | 129 | -0.2407 | [-0.3569, -0.1269] | -0.1809 |
| 16 | 129 | -0.1940 | [-0.2841, -0.1054] | -0.1343 |
| 32 | 129 | -0.1291 | [-0.2059, -0.0510] | -0.0693 |
| 64 | 129 | -0.1445 | [-0.2095, -0.0808] | -0.0847 |
| 128 | 129 | -0.1331 | [-0.1906, -0.0770] | -0.0733 |
| 299 | 129 | -0.0049 | [-0.0492, 0.0389] | 0.0549 |

## Documented gaps

- Per-candidate log-probabilities are not archived for the sealed 002 test (margins only). Donor-up vs recipient-down decomposition requires new authorized inference.
- Per-candidate log-probabilities are not archived for sealed 003a (margins only).
- Per-candidate log-probabilities are not archived for 003b test/dev (margins/gains only).
- 003b audit note: Historical ARCHIVE.md FAIL line was stale relative to independent_recompute.json and runs/*/audit.json (both PASS / ok). Append-only erratum (2026-12-01, PUB1-E-ARCHIVE-ERRATUM-01) retains the original FAIL wording for provenance and records authoritative offline audit PASS; checksummed archives unchanged.

## Caveats

- Do not claim causal mechanisms from overlap/class/length strata.
- Correspondence-specific (vs shuffled) ≠ proven entity-level answer specificity.
- Checksum verification ≠ independent numerical reproduction; these tables are the latter for listed estimands.
