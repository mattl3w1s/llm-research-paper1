# 002 offline statistical audit

**Verdict:** `qualified`  
**Archive:** `experiments/002/runs/test_1796069899836687000`  
**Output:** `experiments/002/audits/test_1796069899836687000_20261130T230627Z`  
**Bootstrap:** seed=42, n_resamples=10000  

This audit does **not** re-open the frozen confirmatory PASS as a new preregistered result. Cluster/geographic analyses are **retrospective robustness checks**.

## Provenance

- Manifest SHA-256: `338a3ff8ff8d3171983006b5cf8e281fa9a8cf43c538701c25eebe0b57781269`
- Provenance checks ok: **True**

| Check | OK |
|---|---|
| `sha256sums` | True |
| `manifest_sha256` | True |
| `campaign_checksum_match` | True |
| `campaign_CHECKSUMS_md` | True |
| `dataset_sha256` | True |
| `row_count` | True |
| `pair_uniqueness` | True |
| `frozen_layer_pair` | True |
| `freeze_pair_prefix` | True |
| `entities_resolvable` | True |
| `eligibility_count` | True |
| `model_pins_present` | True |
| `run_status_complete` | True |
| `no_test_tuning_provenance` | True |

## Independent recomputation (eligible pairs)

- Eligible count: **3769 / 4000**
- Primary mean: **1.386166** nats; median **0.915365**; 95% CI **[1.255476, 1.516090]**
- Within-model: mean **7.232012**; 95% CI **[7.041363, 7.424742]**
- Aligned gain: mean **7.291010**; 95% CI **[7.095567, 7.480754]**
- Controls (means): unrelated=4.541148, mean_patch=5.562511, random_norm=5.496878, shuffled=5.904844
- Two-choice transfer rate: **0.139029**
- Comparisons to stored summary ok: **True**

### Frozen acceptance criteria (recomputed)

- Within-model pass: **True**
- Primary LB > 0: **True**
- Aligned LB > 0: **True**
- Aligned beats negative controls: **True**
- Support narrow causal transfer (original criteria): **True**
- Retrospective δ₀=0.5 LB check: **True** (delta0_benchmark is retrospective vs power memo; not a frozen PASS criterion.)

## All-pair NaN investigation

- Estimand defined: **False**
- Null contrasts: 231 (ineligible with null: 231)
- Reason: Ineligible pairs were recorded without patching; primary_contrast is null for those rows. An all-pair mean that includes nulls is not estimable; substituting 0 would invent a different estimand.
- Recommended estimand: `eligible_primary (pairs with eligible==true and finite primary_contrast)`

## Geographic / dependence sensitivity (retrospective)

- Unique endpoints: 7538; shared endpoints (>1 use): **0**
- Answer components: 3049; largest fraction=0.006102414433536747
- Region either-endpoint giant component: **True** (sizes=[3769])
- Donor region counts: `{'fr': 1142, 'es': 1366, 'us': 296, 'mx': 399, 'in': 326, 'de': 163, 'gb': 77}`

### Cluster-aware primary intervals

| Scheme | n_clusters | mean | 95% CI | LB>0 | LB>0.5 |
|---|---:|---:|---|---|---|
| ordinary_pair | 3769 | 1.3862 | [1.2555, 1.5161] | True | True |
| donor_region | 7 | 1.3862 | [0.2283, 2.7282] | True | False |
| recipient_region | 7 | 1.3862 | [0.8983, 1.8406] | True | True |
| donor_recipient_region_interaction | 49 | 1.3862 | [0.6477, 2.2863] | True | True |
| shared_answer_component | 3049 | 1.3862 | [1.2542, 1.5218] | True | True |

- Effective cluster counts: `{'donor_region': 3.995083121209795, 'recipient_region': 4.108199503326819, 'donor_recipient_region_interaction': 16.33218744574759, 'shared_answer_component': 1724.579458540731}`
- Leave-one-donor-region-out: `{'n_clusters': 7, 'min_mean': 0.5697296727295077, 'max_mean': 1.9067466715731858, 'worst_omission': {'omitted_cluster': 'fr', 'omitted_n': 1142, 'remaining_n': 2627, 'mean': 0.5697296727295077, 'min': -13.233072916666668, 'max': 21.7734375}, 'all_means_gt_0': True, 'all_means_gt_0_5': True}`
- Leave-one-recipient-region-out: `{'n_clusters': 7, 'min_mean': 1.121407259898971, 'max_mean': 1.6167295501294787, 'worst_omission': {'omitted_cluster': 'es', 'omitted_n': 1362, 'remaining_n': 2407, 'mean': 1.121407259898971, 'min': -13.233072916666668, 'max': 21.7734375}, 'all_means_gt_0': True, 'all_means_gt_0_5': True}`

### Inventory notes

- Entity endpoints are unique across the 4000-pair eval (no shared-endpoint edges).
- Region either-endpoint connectivity links cross-country pairs into a giant component; cluster bootstrap uses one-way donor/recipient regions and answer components instead.
- Region labels derive from frozen entity id prefixes (wikidata_*_admin / us_county); no external geo hierarchy was fetched.

## Comparison to original Plato's Key report

- Original emphasizes generation transfer accuracy across many models/relations; 002 primary estimand is teacher-forced log-prob margin contrast on capitals only (Qwen→Smol).
- Original eligibility is dual recall; 002 uses fixed two-candidate preference.
- This audit confirms the **archived 002 numbers** and dependence sensitivity; it does not claim a full Plato's Key replication.

## Caveats

- No inference re-run; map tensors and hook fidelity are out of scope for this offline audit.
- Region labels are id-prefix proxies, not full admin hierarchies.
- Cross-country pairing induces a giant either-endpoint region component; one-way and interaction cluster bootstraps are reported instead of inventing a precise interval under that giant component.
- Shared-answer dependence exists but components remain small (max size 23).

## Commands

```bash
mise run research:audit 002 experiments/002/runs/test_1796069899836687000
mise run test  # includes audit unit tests
```

## Verdict rationale

`qualified` — provenance_ok=True, recompute_ok=True, cluster_hints={'ordinary_lb_gt_0': True, 'ordinary_lb_gt_0_5': True, 'all_cluster_schemes_lb_gt_0': True, 'all_cluster_schemes_lb_gt_0_5': False}.

