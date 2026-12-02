# Figure index (Track E)

| Figure | Files | Caption ingredients |
|---|---|---|
| `fig_003c_eligibility_funnel` | pdf/svg/png under `figures/` | 003c funnel counts from eligibility.jsonl; darkmem_eligible=1 / 123 screened |
| `fig_003c_single_observation` | pdf/svg/png under `figures/` | single eligible fact margins; 0/1 recovery; not a population rate |
| `fig_003a_primary_effects` | pdf/svg/png under `figures/` | 003a sealed within/direct/composed/paired with CIs; n_eligible/n_screened; confirmatory cluster-fragile |
| `fig_003b_rank_curve` | pdf/svg/png under `figures/` | 003b full dev rank curve + held-out 299; matched vs common-null; exploratory |
| `fig_002_causal_contrasts` | pdf/svg/png under `figures/` | 002 sealed contrasts vs δ0; n_eligible=3769 / 4000 screened |
| `fig_001_geometry_nmse` | pdf/svg/png under `figures/` | 001 exploratory grid + 001b confirmatory −9→−9 NMSE vs shuffle |

Generate: `uv run python publication/paper1/analysis/plot_figures.py`

Determinism: SVG hashsalt fixed; PDF CreationDate omitted.

## Review follow-up (PUB1-E-REVIEW-01)
| Figure | Files | Caption ingredients |
|---|---|---|
| `fig_002_posthoc_strata` | pdf/svg/png under `figures/` | 002 eligible Δ strata: class / overlap; post-hoc |
| `fig_002_posthoc_class_delta` | pdf/svg/png | per donor-class Δ; sign heterogeneity |
| `fig_003b_raw_gain_sensitivity` | pdf/svg/png | 003b dev raw G_k−G_full vs rank |

Generate: `mise exec -- uv run python publication/paper1/analysis/review_followup.py`
