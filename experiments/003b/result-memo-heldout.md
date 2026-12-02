# 003b held-out exploratory result memo

**Claim mode:** exploratory. `confirmatory_success=false` irrespective of gates.
**Not confirmatory.** Underpowered relative to corrected planning (eligible ≪ ~1358).

## Run
- Archive: `experiments/003b/runs/test_1796139177895605000`
- Authorization: todo `12dc598`; APPROVED_FREEZE sealed exploratory binding
- Elapsed: 370.8s; peak RSS: 5971 MB; device: `mps`
- Frozen rank: **299**; baseline operator rank: 1536

## Eligibility
- Test pairs: 173; eligible: **131**; attrition = ineligible only

## Primary outcomes (matched-null adjusted)
- Status: **pass_cluster_fragile** (`qualified_pass_cluster_fragile`)
- scientific_retention_success: True
- confirmatory_success: False
- Full primary mean / 95% CI: 0.9286 / [0.5837998407184319, 1.2990378809339218]
- Compressed-vs-shuffled mean / 95% CI: 1.1219 / [0.7804757698194975, 1.4903771630983615]
- Retention surplus D mean / 95% CI: 0.2862 / [0.1511256808603689, 0.42327720583850187]
- Within-Smol mean / 95% CI: 4.0127 / [3.2107030504532443, 4.865245463829915]
- Gates: `{"within_recipient_lb_gt_0": true, "full_lb_gt_0": true, "compressed_vs_shuffled_lb_gt_0": true, "retention_lb_gt_0": true, "harm_excluded": true, "unreliable_full_denominator": false}`
- Fragile cluster bits: `{"full_primary": {"donor_region": false, "recipient_region": false, "shared_answer_component": false}, "compressed_vs_shuffled": {"donor_region": false, "recipient_region": false, "shared_answer_component": false}, "retention_surplus": {"donor_region": true, "recipient_region": false, "shared_answer_component": false}, "within_recipient": {"donor_region": false, "recipient_region": false, "shared_answer_component": false}}`

## Raw vs adjusted gains
- Raw mean G_full=2.8147, G_299=2.8015
- Adjusted mean full_primary=0.9286, compressed_primary=1.1219, D=0.2862
- Common-null D mean=0.0797 (descriptive only)

## Interface storage (example eligible row)
- `{"rank": 299, "label": "R_r", "dtype_bytes": 4, "per_message_latent_payload_bytes": 1260, "per_message_note": "k latent coords + transmitted metadata; not model weights", "static_encoder_u_bytes": 1837056, "static_decoder_vt_bytes": 2449408, "static_means_scale_bytes": 14340, "static_factors_total_bytes": 4300804, "dense_baseline_storage_bytes": 12597252, "metadata_bytes_assumed": 64}`
- Flip rates: full=0.053, compressed=0.069

## Limitations
- Positive exploratory gate ≠ confirmatory success.
- Cluster-fragile taxonomy: at least one leave-one-group/cluster sensitivity is fragile.
- Held-out n is far below corrected 90% power planning; do not over-interpret.
- No dataset expansion / 003c in this assignment.

## Audit
- Independent recompute discrepancies: 0; offline audit: **PASS**
- Details: `heldout_independent_audit.json`; per-pair contrasts: `experiments/003b/runs/test_1796139177895605000/paired_contrasts_rank299.jsonl`
