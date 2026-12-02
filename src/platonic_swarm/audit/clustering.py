"""Retrospective geographic / shared-endpoint dependence diagnostics."""
from __future__ import annotations

from collections import Counter, defaultdict

from platonic_swarm.audit.bootstrap import (
    cluster_mean_bootstrap,
    connected_components,
    effective_cluster_count,
    leave_one_cluster_out,
    paired_mean_bootstrap,
)
from platonic_swarm.audit.provenance import geographic_region


def _pair_region_labels(row: dict) -> tuple[str, str]:
    p = row["pair"]
    return geographic_region(p["donor_id"]), geographic_region(p["recipient_id"])


def dependence_inventory(eligible_rows: list[dict], entities_by_id: dict | None = None) -> dict:
    """Quantify repeated capitals, regions, shared entities and cluster sizes."""
    entities_by_id = entities_by_id or {}
    endpoint_counts = Counter()
    answer_counts = Counter()
    donor_regions = Counter()
    recipient_regions = Counter()
    region_pair = Counter()
    missing_meta = 0

    for row in eligible_rows:
        p = row["pair"]
        endpoint_counts[p["donor_id"]] += 1
        endpoint_counts[p["recipient_id"]] += 1
        answer_counts[p["donor_answer"].casefold()] += 1
        answer_counts[p["recipient_answer"].casefold()] += 1
        dr, rr = _pair_region_labels(row)
        donor_regions[dr] += 1
        recipient_regions[rr] += 1
        region_pair[(dr, rr)] += 1
        for eid in (p["donor_id"], p["recipient_id"]):
            ent = entities_by_id.get(eid)
            if ent is None or not ent.get("source_url"):
                missing_meta += 1

    shared_endpoints = sum(1 for c in endpoint_counts.values() if c > 1)

    # Shared-endpoint pair graph
    entity_to_pairs = defaultdict(list)
    for i, row in enumerate(eligible_rows):
        entity_to_pairs[row["pair"]["donor_id"]].append(i)
        entity_to_pairs[row["pair"]["recipient_id"]].append(i)
    endpoint_comps = connected_components(entity_to_pairs)
    endpoint_sizes = sorted((len(v) for v in endpoint_comps.values()), reverse=True)

    # Shared-answer pair graph
    answer_to_pairs = defaultdict(list)
    for i, row in enumerate(eligible_rows):
        answer_to_pairs[row["pair"]["donor_answer"].casefold()].append(i)
        answer_to_pairs[row["pair"]["recipient_answer"].casefold()].append(i)
    answer_comps = connected_components(answer_to_pairs)
    answer_sizes = sorted((len(v) for v in answer_comps.values()), reverse=True)

    # Region either-endpoint connectivity (often giant when pairs are cross-country)
    region_to_pairs = defaultdict(list)
    for i, row in enumerate(eligible_rows):
        dr, rr = _pair_region_labels(row)
        region_to_pairs[dr].append(i)
        region_to_pairs[rr].append(i)
    region_comps = connected_components(region_to_pairs)
    region_sizes = sorted((len(v) for v in region_comps.values()), reverse=True)

    return {
        "n_eligible": len(eligible_rows),
        "unique_endpoints": len(endpoint_counts),
        "endpoints_used_more_than_once": shared_endpoints,
        "endpoint_component_sizes_top": endpoint_sizes[:20],
        "n_endpoint_components": len(endpoint_comps),
        "unique_answers_casefold": len(answer_counts),
        "top_repeated_answers": answer_counts.most_common(15),
        "answer_component_sizes_top": answer_sizes[:20],
        "n_answer_components": len(answer_comps),
        "answer_giant_fraction": (answer_sizes[0] / len(eligible_rows)) if answer_sizes else None,
        "donor_region_counts": dict(donor_regions),
        "recipient_region_counts": dict(recipient_regions),
        "cross_region_pair_counts_top": [
            {"donor_region": a, "recipient_region": b, "n": n}
            for (a, b), n in region_pair.most_common(20)
        ],
        "region_either_endpoint_component_sizes": region_sizes,
        "region_either_endpoint_giant": len(region_sizes) == 1,
        "missing_entity_metadata_endpoint_mentions": missing_meta,
        "notes": [
            "Entity endpoints are unique across the 4000-pair eval (no shared-endpoint edges).",
            ("Region either-endpoint connectivity links cross-country pairs into a giant component; "
            "cluster bootstrap uses one-way donor/recipient regions and answer components instead."),
            ("Region labels derive from frozen entity id prefixes (wikidata_*_admin / us_county); "
            "no external geo hierarchy was fetched."),
        ],
    }


def _answer_component_ids(eligible_rows: list[dict]) -> list[str]:
    answer_to_pairs = defaultdict(list)
    for i, row in enumerate(eligible_rows):
        answer_to_pairs[row["pair"]["donor_answer"].casefold()].append(i)
        answer_to_pairs[row["pair"]["recipient_answer"].casefold()].append(i)
    comps = connected_components(answer_to_pairs)
    node_to_comp = {}
    for cid, members in comps.items():
        label = f"anscomp:{cid}"
        for m in members:
            node_to_comp[m] = label
    return [node_to_comp[i] for i in range(len(eligible_rows))]


def cluster_sensitivity(
    eligible_rows: list[dict],
    *,
    seed: int = 42,
    n_resamples: int = 10_000,
    entities_by_id: dict | None = None,
) -> dict:
    inventory = dependence_inventory(eligible_rows, entities_by_id)
    primary = [r["primary_contrast"] for r in eligible_rows]
    ordinary = paired_mean_bootstrap(primary, seed=seed, n_resamples=n_resamples)

    donor_clusters = [geographic_region(r["pair"]["donor_id"]) for r in eligible_rows]
    recip_clusters = [geographic_region(r["pair"]["recipient_id"]) for r in eligible_rows]
    # Interaction region pair as a finer multiway proxy without assuming one-way sufficiency.
    interaction = [
        f"{geographic_region(r['pair']['donor_id'])}->{geographic_region(r['pair']['recipient_id'])}"
        for r in eligible_rows
    ]
    answer_clusters = _answer_component_ids(eligible_rows)

    schemes = {
        "ordinary_pair": ordinary,
        "donor_region": cluster_mean_bootstrap(primary, donor_clusters, seed=seed, n_resamples=n_resamples),
        "recipient_region": cluster_mean_bootstrap(primary, recip_clusters, seed=seed, n_resamples=n_resamples),
        "donor_recipient_region_interaction": cluster_mean_bootstrap(
            primary, interaction, seed=seed, n_resamples=n_resamples
        ),
        "shared_answer_component": cluster_mean_bootstrap(
            primary, answer_clusters, seed=seed, n_resamples=n_resamples
        ),
    }

    def sizes(ids):
        c = Counter(ids)
        return list(c.values())

    effective = {
        "donor_region": effective_cluster_count(sizes(donor_clusters)),
        "recipient_region": effective_cluster_count(sizes(recip_clusters)),
        "donor_recipient_region_interaction": effective_cluster_count(sizes(interaction)),
        "shared_answer_component": effective_cluster_count(sizes(answer_clusters)),
    }

    loo_donor = leave_one_cluster_out(primary, donor_clusters)
    loo_recip = leave_one_cluster_out(primary, recip_clusters)

    def loo_summary(rows):
        if not rows:
            return None
        means = [r["mean"] for r in rows]
        worst = min(rows, key=lambda r: r["mean"])
        return {
            "n_clusters": len(rows),
            "min_mean": min(means),
            "max_mean": max(means),
            "worst_omission": worst,
            "all_means_gt_0": all(m > 0 for m in means),
            "all_means_gt_0_5": all(m > 0.5 for m in means),
        }

    def lb_flags(stat):
        lo = stat["bootstrap_95"][0]
        return {
            "lb": lo,
            "lb_gt_0": lo > 0,
            "lb_gt_delta0_0_5": lo > 0.5,
        }

    return {
        "retrospective": True,
        "not_preregistered": True,
        "inventory": inventory,
        "ordinary_pair_bootstrap": ordinary,
        "cluster_bootstraps": {k: {**v, **lb_flags(v)} for k, v in schemes.items() if k != "ordinary_pair"},
        "ordinary_flags": lb_flags(ordinary),
        "effective_cluster_counts": effective,
        "leave_one_donor_region_out": loo_summary(loo_donor),
        "leave_one_recipient_region_out": loo_summary(loo_recip),
        "leave_one_donor_region_out_detail": loo_donor,
        "leave_one_recipient_region_out_detail": loo_recip,
        "verdict_hints": {
            "ordinary_lb_gt_0": ordinary["bootstrap_95"][0] > 0,
            "ordinary_lb_gt_0_5": ordinary["bootstrap_95"][0] > 0.5,
            "all_cluster_schemes_lb_gt_0": all(
                schemes[k]["bootstrap_95"][0] > 0 for k in schemes if k != "ordinary_pair"
            ),
            "all_cluster_schemes_lb_gt_0_5": all(
                schemes[k]["bootstrap_95"][0] > 0.5 for k in schemes if k != "ordinary_pair"
            ),
        },
    }
