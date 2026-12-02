"""Reconcile manuscript numbers with the evidence package (Track W).

For each quantitative claim in paper.md, load the value from its evidence
source, format it the way the manuscript prints it, and check that the string
appears in paper.md. Sources, in order of preference:
  1. Track E offline recomputes   publication/paper1/analysis/recompute_*.json
  2. Frozen offline audits         experiments/*/audits/*, 003b run decision.json
     (cluster intervals and leave-one-out values, which Track E does not
     re-tabulate)
  3. Track W post-hoc analysis     manuscript/analysis/posthoc_003a.json

Writes reconcile_numbers.json and exits non-zero on any mismatch. No inference.

Run from repo root:
    mise exec -- uv run python publication/paper1/manuscript/analysis/reconcile_numbers.py
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MS = ROOT / "publication/paper1/manuscript"
AN = ROOT / "publication/paper1/analysis"
PAPER = (MS / "paper.md").read_text()


def load(p: str | Path):
    return json.loads((ROOT / p).read_text() if not Path(p).is_absolute() else Path(p).read_text())


def one(pattern: str):
    hits = sorted(glob.glob(str(ROOT / pattern)))
    if len(hits) != 1:
        raise SystemExit(f"expected one match for {pattern}, got {hits}")
    return json.loads(Path(hits[0]).read_text())


def f(x: float, d: int = 3) -> str:
    s = f"{x:.{d}f}"
    return s.replace("-", "−")  # manuscript uses Unicode minus


def ci(b, d: int = 3) -> str:
    lo, hi = b["bootstrap_95"]
    return f"[{f(lo, d)}, {f(hi, d)}]"


checks: list[dict] = []


def check(label: str, text: str, source: str, status: str) -> None:
    checks.append({"label": label, "expected_text": text, "found": text in PAPER, "source": source, "evidence_status": status})


RE = "independently_recomputed_from_raw_observations"
AR = "verified_archived_result"
PH = "post_hoc_track_w"

# ---- 001 / 001b -----------------------------------------------------------
g = load(AN / "recompute_001_geometry.json")
best = next(r for r in g["001"]["results"] if r["source_layer"] == -9 and r["target_layer"] == -9)
check("001 best NMSE", f(best["nmse"]), "recompute_001_geometry.json", "verified_archived_campaign_result")
check("001 best shuffled", f(best["shuffled_nmse"]), "recompute_001_geometry.json", "verified_archived_campaign_result")
p = g["001b"]["primary"]
check("001b NMSE", f(p["nmse"], 4), "recompute_001_geometry.json", "verified_archived_campaign_result")
check("001b shuffled", f(p["shuffled_nmse"], 4), "recompute_001_geometry.json", "verified_archived_campaign_result")
check("001b gain CI", f"{f(p['mse_gain_over_shuffle'])} (conditional bootstrap 95% [{f(p['conditional_bootstrap_95'][0])}, {f(p['conditional_bootstrap_95'][1])}])", "recompute_001_geometry.json", "verified_archived_campaign_result")
check("001b split", f"{g['001b']['n_calibration']} / {g['001b']['n_development']} / {g['001b']['n_test']}", "recompute_001_geometry.json", "verified_archived_campaign_result")

# ---- 002 ------------------------------------------------------------------
r2 = load(AN / "recompute_002.json")
check("002 eligible/screened", f"{r2['n_eligible']:,} / {r2['n_screened']:,}", "recompute_002.json", RE)
check("002 Δ", f"{f(r2['eligible_primary']['mean'])} nats {ci(r2['eligible_primary'])}", "recompute_002.json", RE)
check("002 within", f"{f(r2['within_model']['mean'])} | {ci(r2['within_model'])}", "recompute_002.json", RE)
check("002 aligned", f"{f(r2['aligned_gain']['mean'])} | {ci(r2['aligned_gain'])}", "recompute_002.json", RE)
c = r2["controls_eligible_means"]
for k, lab in [("shuffled", "Shuffled maps (mean of 3)"), ("mean_patch", "Target mean patch"), ("random_norm", "Norm-matched random"), ("unrelated", "Unrelated subject")]:
    ratio = c[k] / r2["aligned_gain"]["mean"]
    check(f"002 {k} mean+ratio", f"{lab} | {f(c[k])} | --- | {ratio:.2f}", "recompute_002.json", RE)
check("002 flip rate", f"{r2['two_choice_transfer_rate_eligible']:.3f}", "recompute_002.json", RE)
a2 = one("experiments/002/audits/*/audit_results.json")["cluster_sensitivity"]
cb = a2["cluster_bootstraps"]
check("002 donor-region CI", ci(cb["donor_region"]), "002 audit_results.json", AR)
check("002 recipient-region CI", ci(cb["recipient_region"]), "002 audit_results.json", AR)
check("002 answer-component CI", ci(cb["shared_answer_component"]), "002 audit_results.json", AR)
check("002 donor eff. clusters", f"{a2['effective_cluster_counts']['donor_region']:.1f}", "002 audit_results.json", AR)
detail = a2["leave_one_donor_region_out_detail"]
items = detail if isinstance(detail, list) else detail.get("per_cluster", detail.get("clusters", []))
loo = {x["omitted_cluster"]: x["mean"] for x in items}
check("002 drop FR", f(loo["fr"]), "002 audit_results.json", AR)
check("002 drop ES", f(loo["es"]), "002 audit_results.json", AR)

# ---- 003a -----------------------------------------------------------------
r3 = load(AN / "recompute_003a.json")
d = r3["decision"]
check("003a eligible/screened", f"{r3['n_eligible']:,} / {r3['n_screened']:,}", "recompute_003a.json", RE)
for k, lab in [("within_c", "Within-C positive control"), ("direct_primary", "Direct primary (vs shuffled direct)"), ("composed_primary", "Composed primary (vs shuffled chain)"), ("paired_diff", "Raw gain difference, composed − direct")]:
    check(f"003a {k}", f"{lab} | {f(d[k]['mean'])} | {ci(d[k])}", "recompute_003a.json", RE)
rd = d["rate_difference"]
check("003a rate diff", f"{f(rd['rate_difference'], 4)} | {ci(rd, 4)}; one-sided LB {f(rd['one_sided_95_lb'], 4)}", "recompute_003a.json", RE)
check("003a rates", f"{rd['direct_rate']:.3f} / {rd['composed_rate']:.3f}", "recompute_003a.json", RE)
check("003a discordant", f"{rd['n_discordant']} of {rd['n']:,} pairs", "recompute_003a.json", RE)
a3 = one("experiments/003a/audits/*/audit.json")["cluster_sensitivity"]
for est in ("within_c", "direct_primary", "composed_primary", "paired_diff"):
    for sch in ("donor_region", "recipient_region"):
        check(f"003a {est} {sch} CI", ci(a3[est]["cluster_bootstraps"][sch]), "003a audit.json", AR)
for sch in ("donor_region", "recipient_region"):
    check(f"003a rate {sch} CI", ci(a3["rate_difference"]["cluster_bootstraps"][sch], 4), "003a audit.json", AR)
ph = load(MS / "analysis/posthoc_003a.json")
cf = ph["rate_ni_counterfactual_all_composed_zero"]
check("003a counterfactual diff", f(cf["rate_difference"]), "posthoc_003a.json", PH)
check("003a counterfactual LB", f(cf["one_sided_95_lb"]), "posthoc_003a.json", PH)
check("003a adjusted diff", f"{f(ph['margin_diff_of_control_adjusted_primaries']['mean'])} | {ci(ph['margin_diff_of_control_adjusted_primaries'])}", "posthoc_003a.json", PH)

# ---- 003b -----------------------------------------------------------------
r4 = load(AN / "recompute_003b.json")
h = r4["heldout_decision"]
check("003b eligible/screened", f"{r4['n_eligible']} / {r4['n_screened']}", "recompute_003b.json", RE)
check("003b held-out F", f"{f(h['full_primary']['mean'])} {ci(h['full_primary'])}", "recompute_003b.json", RE)
check("003b held-out C", f"{f(h['compressed_vs_shuffled']['mean'])} | {ci(h['compressed_vs_shuffled'])}", "recompute_003b.json", RE)
check("003b held-out D", f"**{f(h['retention_surplus']['mean'])}** | **{ci(h['retention_surplus'])}**", "recompute_003b.json", RE)
check("003b held-out common-null", f"{f(h['common_null_sensitivity']['retention_surplus_common_null']['mean'])} | {ci(h['common_null_sensitivity']['retention_surplus_common_null'])}", "recompute_003b.json", RE)
dev = load("experiments/003b/runs/dev_1796133074363762000/rank_curve_summary.json")["rank_curve"]
check("003b dev F", f"{f(dev['8']['full_primary']['mean'])} {ci(dev['8']['full_primary'])}", "003b dev rank_curve_summary.json", RE)
for k in ("8", "16", "32", "64", "128", "299"):
    v = dev[k]
    row = f"{f(v['compressed_vs_shuffled']['mean'])} {ci(v['compressed_vs_shuffled'])} | {f(v['retention_surplus']['mean'])} {ci(v['retention_surplus'])} | {f(v['common_null_sensitivity']['retention_surplus_common_null']['mean'])} {ci(v['common_null_sensitivity']['retention_surplus_common_null'])}"
    check(f"003b dev rank {k}", row, "003b dev rank_curve_summary.json", RE)
t = load("experiments/003b/runs/test_1796139177895605000/decision.json")
st = t["rank_curve"]["299"]["cluster_sensitivity"]["retention_surplus"]["donor_region"]
check("003b donor-region LB", f(st["bootstrap_95"][0]), "003b test decision.json", AR)
rows = [json.loads(x) for x in (ROOT / "experiments/003b/runs/test_1796139177895605000/pairs.jsonl").read_text().splitlines() if x.strip()]
el = [x for x in rows if x.get("eligible")]
g_full = sum(x["full_gain"] for x in el) / len(el)
g_299 = sum(x["compressed_gain"] for x in el) / len(el)
check("003b raw gains", f"{f(g_299)} vs {f(g_full)} nats", "003b test pairs.jsonl", RE)
s_full = g_full - h["full_primary"]["mean"]
s_299 = g_299 - h["compressed_vs_shuffled"]["mean"]
check("003b shuffled gains", f"({s_299:.2f}) than full-rank shuffled maps ({s_full:.2f})", "derived from pairs.jsonl and recompute_003b.json", RE)
store = el[0]["interface_storage"]
check("003b payload bytes", f"{store['per_message_latent_payload_bytes']:,} bytes", "003b interface_storage", AR)
check("003b energy rank 8", f"{100 * t['retained_crosscov_energy']['8']:.1f}%", "003b test decision.json", AR)

# ---- 003c -----------------------------------------------------------------
r5 = load(AN / "recompute_003c.json")["dev"]
b = r5["eligibility_buckets"]
check("003c recipient-known", f"{b['recipient_known']} of the {r5['n_eligibility']} development facts", "recompute_003c.json", "independently_recomputed_from_raw_margins")
check("003c recoveries", r5["aligned_recoveries"], "recompute_003c.json", "independently_recomputed_from_raw_margins")

# ---- review follow-up (track-e-review-followup-01) -------------------------
PH_E = "post_hoc_e_review_followup"
rf = load(AN / "review_followup/report.json")
r2f = rf["002"]
ov = r2f["overlap"]
check("002 donor overlap", f"{100 * ov['eligible_donor_substring']:.1f}%", "review_followup/report.json", PH_E)
check("002 recipient overlap", f"{100 * ov['eligible_recipient_substring']:.1f}%", "review_followup/report.json", PH_E)
st = r2f["strata"]
check("002 cross-class Δ", f"{f(st['cross_class']['mean'])} {ci(st['cross_class'])}", "review_followup/report.json", PH_E)
check("002 same-class Δ", f"{f(st['same_class']['mean'])} {ci(st['same_class'])}", "review_followup/report.json", PH_E)
check("002 same-class excl FR", f"{f(st['same_class_excl_fr_donors']['mean'])} {ci(st['same_class_excl_fr_donors'])}", "review_followup/report.json", PH_E)
fr = r2f["flip_rates_eligible"]
check("002 control flips row", f"{fr['within_model']:.3f} / {fr['shuffled_approx_from_mean_gain']:.3f} / {fr['mean_patch']:.3f} / {fr['random_norm']:.3f} / {fr['unrelated']:.3f}", "review_followup/report.json", PH_E)
check("002 n_cal/rank", f"{r2f['n_calibration']} / {r2f['map_numerical_rank']}", "review_followup/report.json", PH_E)
check("002 Δ median", f(r2f["primary_delta"]["median"]), "review_followup/report.json", PH_E)
wva = r2f["within_model_vs_aligned"]
check("002 within−aligned", f"{f(wva['mean'])} {ci(wva)}", "review_followup/report.json", PH_E)
# 003a flips / identity
afr = rf["003a"]["flip_rates_eligible"]
check("003a control flips", f"{afr['within_c']:.3f} / {afr['shuffled_direct_approx']:.3f} / {afr['mean_patch']:.3f} / {afr['random_norm']:.3f} / {afr['unrelated']:.3f}", "review_followup/report.json", PH_E)
ig = rf["003a"]["identity_gain"]
check("003a identity nonzero frac", f"{ig['nonzero_frac']:.0%}".replace("%", "%"), "review_followup/report.json", PH_E)
# 003b raw-gain sensitivity (dev rank 8) + held-out raw intervals
sens = rf["003b"]["dev_rank_curve_sensitivity"]["8"]["raw_gain_minus_full"]
check("003b raw gain k=8", f"{f(sens['mean'])} {ci(sens)}", "review_followup/report.json", PH_E)
ho = rf["003b"]["heldout"]["raw_gain_compressed_minus_full"]
check("003b held-out raw diff", f"{f(ho['mean'])} {ci(ho)}", "review_followup/report.json", PH_E)
ms = rf["003b"]["heldout"]["matched_shuffle_compressed_minus_full"]
check("003b matched shuffle diff", f"{f(ms['mean'])} | {ci(ms)}", "review_followup/report.json", PH_E)
# prose reports the magnitude of the matched-shuffle weakening
check(
    "003b matched shuffle magnitude",
    f"{f(abs(ms['mean']))} [{f(abs(ms['bootstrap_95'][1]))}, {f(abs(ms['bootstrap_95'][0]))}]",
    "review_followup/report.json",
    PH_E,
)

missing = [c for c in checks if not c["found"]]
out = {"paper": "publication/paper1/manuscript/paper.md", "n_checks": len(checks), "n_missing": len(missing), "checks": checks}
(Path(__file__).resolve().parent / "reconcile_numbers.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
for c in missing:
    print("MISSING:", c["label"], "->", repr(c["expected_text"]))
print(f"{len(checks) - len(missing)}/{len(checks)} manuscript numbers matched evidence")
sys.exit(1 if missing else 0)
