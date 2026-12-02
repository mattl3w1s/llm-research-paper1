#!/usr/bin/env python3
"""PUB1-E-REVIEW-01: offline post-hoc analyses requested by Track R.

Label: retrospective / post-hoc descriptive. Does not change frozen decisions.
No model inference. Run from repo root:
  mise exec -- uv run python publication/paper1/analysis/review_followup.py
"""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "publication-paper1-review-followup"
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "publication" / "paper1"
ANALYSIS = OUT / "analysis" / "review_followup"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
DOCS = OUT / "docs"

META = {"pdf": {"CreationDate": None}, "svg": {"Date": None}, "png": None}
SEED = 42
N_BOOT = 10_000
C = {"blue": "#0072B2", "orange": "#E69F00", "red": "#D55E00", "gray": "#666666"}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text())


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def write_json(path: Path, data) -> None:
    def sanitize(o):
        if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
            return None
        if isinstance(o, dict):
            return {k: sanitize(v) for k, v in o.items()}
        if isinstance(o, list):
            return [sanitize(v) for v in o]
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        if isinstance(o, np.ndarray):
            return sanitize(o.tolist())
        return o

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sanitize(data), indent=2, allow_nan=False) + "\n")


def boot_mean_ci(values, *, seed=SEED, n=N_BOOT) -> dict:
    x = np.asarray(values, dtype=float)
    if len(x) == 0:
        return {"n": 0, "mean": None, "median": None, "bootstrap_95": None, "frac_gt_0": None}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n, len(x)))
    means = x[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return {
        "n": int(len(x)),
        "mean": float(x.mean()),
        "median": float(np.median(x)),
        "bootstrap_95": [float(lo), float(hi)],
        "frac_gt_0": float((x > 0).mean()),
        "seed": seed,
        "n_resamples": n,
    }


def subject_answer_overlap(entity: dict) -> bool:
    s = str(entity.get("subject", "")).lower()
    a = str(entity.get("answer", "")).lower()
    return bool(a) and bool(s) and (a in s or s in a)


def subject_answer_equal(entity: dict) -> bool:
    return str(entity.get("subject", "")).lower() == str(entity.get("answer", "")).lower()


def entity_class(entity: dict) -> str:
    return str(entity.get("class") or entity.get("region") or "unknown")


def flip_from_clean_gain(clean_margin: float, gain: float | None) -> bool | None:
    if gain is None or (isinstance(gain, float) and not math.isfinite(gain)):
        return None
    return bool((clean_margin + gain) > 0)


def load_002_entities() -> tuple[list[dict], str]:
    """Prefer full private list; fall back to index-aligned redacted release file."""
    candidates = [
        "experiments/002/entities_expanded.jsonl",
        "experiments/002/entities_expanded.release_redacted.jsonl",
    ]
    for rel in candidates:
        path = ROOT / rel
        if path.is_file():
            return load_jsonl(path), rel
    raise FileNotFoundError(
        "missing 002 entities list (entities_expanded.jsonl or "
        "entities_expanded.release_redacted.jsonl)"
    )


def analyze_002() -> dict:
    run = ROOT / "experiments/002/runs/test_1796069899836687000"
    man = load_json(run / "manifest.json")
    ents, ents_path = load_002_entities()
    freeze = load_json(ROOT / "experiments/002/freeze_expanded.json")
    pairs = man["per_pair"]
    elig = [p for p in pairs if p.get("eligible")]

    def A(key):
        return np.array([p[key] for p in elig], dtype=float)

    d = A("primary_contrast")
    cm = A("clean_margin")
    donors = [p["pair"]["donor_index"] for p in elig]
    recips = [p["pair"]["recipient_index"] for p in elig]
    unrelated = [p["pair"]["unrelated_index"] for p in elig]

    donor_ov = np.array([subject_answer_overlap(ents[i]) for i in donors])
    recip_ov = np.array([subject_answer_overlap(ents[i]) for i in recips])
    donor_eq = np.array([subject_answer_equal(ents[i]) for i in donors])
    recip_eq = np.array([subject_answer_equal(ents[i]) for i in recips])
    same_class = np.array(
        [entity_class(ents[a]) == entity_class(ents[b]) for a, b in zip(donors, recips)]
    )
    unrel_same = np.array(
        [entity_class(ents[u]) == entity_class(ents[d]) for u, d in zip(unrelated, donors)]
    )
    donor_cls = np.array([entity_class(ents[i]) for i in donors])

    # Expansion-wide overlap
    expansion = [e for e in ents if e.get("expansion")]
    expansion_ov = float(np.mean([subject_answer_overlap(e) for e in expansion])) if expansion else None

    # Eligibility by overlap among all screened
    elig_by_donor_ov = {
        str(ov): float(
            np.mean(
                [
                    bool(p["eligible"])
                    for p in pairs
                    if subject_answer_overlap(ents[p["pair"]["donor_index"]]) == ov
                ]
            )
        )
        for ov in (True, False)
    }

    # Flip rates (aligned prefers donor archived; controls via clean+gain>0)
    flip = {
        "aligned_prefers_donor": float(np.mean([bool(p["aligned_prefers_donor"]) for p in elig])),
        "within_prefers_donor": float(np.mean([bool(p["within_prefers_donor"]) for p in elig])),
    }
    for key, label in [
        ("aligned_gain", "aligned"),
        ("within_model_gain", "within_model"),
        ("shuffled_gain_mean", "shuffled_approx_from_mean_gain"),
        ("mean_patch_gain", "mean_patch"),
        ("random_norm_gain", "random_norm"),
        ("unrelated_gain", "unrelated"),
    ]:
        g = A(key)
        flip[label] = float(((cm + g) > 0).mean())

    within_minus_aligned = boot_mean_ci(A("within_model_gain") - A("aligned_gain"))
    within_minus_shuffled = boot_mean_ci(A("within_model_gain") - A("shuffled_gain_mean"))
    aligned_minus_unrelated = A("aligned_gain") - A("unrelated_gain")

    # Length confound
    len_diff = np.array(
        [len(p["pair"]["donor_answer"]) - len(p["pair"]["recipient_answer"]) for p in elig],
        dtype=float,
    )
    length = {
        "corr_clean_margin_len_diff": float(np.corrcoef(cm, len_diff)[0, 1]),
        "corr_delta_len_diff": float(np.corrcoef(d, len_diff)[0, 1]),
        "note": "Margins are unnormalised log-prob sums; correlations are descriptive only.",
    }

    strata = {
        "all_eligible": boot_mean_ci(d),
        "cross_class": boot_mean_ci(d[~same_class]),
        "same_class": boot_mean_ci(d[same_class]),
        "same_class_excl_fr_donors": boot_mean_ci(
            d[same_class & (donor_cls != "wikidata_fr_admin")]
        ),
        "same_class_spanish_only": boot_mean_ci(
            d[same_class & (donor_cls == "wikidata_es_admin")]
        ),
        "donor_overlap": boot_mean_ci(d[donor_ov]),
        "donor_no_overlap": boot_mean_ci(d[~donor_ov]),
        "recipient_overlap": boot_mean_ci(d[recip_ov]),
        "recipient_no_overlap": boot_mean_ci(d[~recip_ov]),
        "aligned_minus_unrelated_same_class_unrelated": boot_mean_ci(
            aligned_minus_unrelated[unrel_same]
        ),
        "aligned_minus_unrelated_cross_class_unrelated": boot_mean_ci(
            aligned_minus_unrelated[~unrel_same]
        ),
    }

    per_donor_class = {}
    by = defaultdict(list)
    for cls, val in zip(donor_cls, d):
        by[cls].append(float(val))
    for cls, vals in sorted(by.items(), key=lambda kv: -len(kv[1])):
        per_donor_class[cls] = boot_mean_ci(vals)

    same_by_class = {}
    bys = defaultdict(list)
    for cls, same, val in zip(donor_cls, same_class, d):
        if same:
            bys[cls].append(float(val))
    for cls, vals in sorted(bys.items(), key=lambda kv: -len(kv[1])):
        same_by_class[cls] = boot_mean_ci(vals)

    cal_idx = freeze.get("calibration_indices") or []
    map_diag = man.get("map_diagnostics") or {}

    return {
        "label": "retrospective_posthoc_descriptive",
        "mutates_archive": False,
        "source": {
            "manifest": str(run.relative_to(ROOT) / "manifest.json"),
            "entities": ents_path,
            "freeze": "experiments/002/freeze_expanded.json",
            "manifest_sha256": sha256_file(run / "manifest.json"),
        },
        "n_screened": len(pairs),
        "n_eligible": len(elig),
        "n_calibration": len(cal_idx),
        "map_numerical_rank": map_diag.get("rank"),
        "map_source_dim": map_diag.get("source_dim"),
        "map_target_dim": map_diag.get("target_dim"),
        "overlap": {
            "eligible_donor_substring": float(donor_ov.mean()),
            "eligible_recipient_substring": float(recip_ov.mean()),
            "eligible_donor_exact_equal": float(donor_eq.mean()),
            "eligible_recipient_exact_equal": float(recip_eq.mean()),
            "expansion_entities_substring": expansion_ov,
            "n_expansion_entities": len(expansion),
            "calibration_substring": float(np.mean([subject_answer_overlap(ents[i]) for i in cal_idx]))
            if cal_idx
            else None,
            "eligibility_rate_by_donor_overlap": elig_by_donor_ov,
        },
        "primary_delta": boot_mean_ci(d),
        "strata": strata,
        "per_donor_class_delta": per_donor_class,
        "same_class_by_donor_class": same_by_class,
        "flip_rates_eligible": flip,
        "within_model_vs_aligned": within_minus_aligned,
        "within_model_vs_shuffled": within_minus_shuffled,
        "controls_eligible_means": {
            k: float(A(k).mean())
            for k in (
                "aligned_gain",
                "within_model_gain",
                "shuffled_gain_mean",
                "mean_patch_gain",
                "random_norm_gain",
                "unrelated_gain",
                "identity_gain",
            )
        },
        "length_confound": length,
        "dependence_caveats": [
            "Post-hoc strata are unequal and confounded with name overlap, tokenisation and answer length.",
            "Class is not an experimental factor; do not claim causal mechanisms from these contrasts.",
            "Pair bootstrap assumes pair exchangeability; each entity appears in one pair and one role in 002 (strength).",
            "Shuffled-from-mean-gain flip rate is approximate (uses mean of 3 shuffled gains, not per-seed flips).",
        ],
        "missing_candidate_logprobs": (
            "Per-candidate log-probabilities are not archived for the sealed 002 test "
            "(margins only). Donor-up vs recipient-down decomposition requires new authorized inference."
        ),
    }


def analyze_003a() -> dict:
    run = ROOT / "experiments/003a/runs/test_1796097257131362000"
    ents = load_jsonl(ROOT / "experiments/003a/entities.jsonl")
    rows = load_jsonl(run / "pairs.jsonl")
    elig = [p for p in rows if p.get("eligible") and not p.get("error")]
    decision = load_json(run / "decision.json")

    def A(key):
        return np.array([p[key] for p in elig], dtype=float)

    cm = A("clean_margin")
    donors = [p["pair"]["donor_index"] for p in elig]
    recips = [p["pair"]["recipient_index"] for p in elig]
    same_class = np.array(
        [entity_class(ents[a]) == entity_class(ents[b]) for a, b in zip(donors, recips)]
    )
    donor_ov = np.array([subject_answer_overlap(ents[i]) for i in donors])

    flip = {}
    for key, label in [
        ("direct_gain", "direct"),
        ("composed_gain", "composed"),
        ("within_c_gain", "within_c"),
        ("shuffled_direct_mean", "shuffled_direct_approx"),
        ("shuffled_chain_mean", "shuffled_chain_approx"),
        ("mean_patch_gain", "mean_patch"),
        ("random_norm_gain", "random_norm"),
        ("unrelated_gain", "unrelated"),
        ("identity_gain", "identity"),
    ]:
        vals = []
        for p in elig:
            g = p.get(key)
            f = flip_from_clean_gain(p["clean_margin"], g)
            if f is not None:
                vals.append(f)
        flip[label] = float(np.mean(vals)) if vals else None

    identity = A("identity_gain")
    unrelated_non_null = [p["unrelated_gain"] for p in elig if p.get("unrelated_gain") is not None]

    return {
        "label": "retrospective_posthoc_descriptive",
        "mutates_archive": False,
        "source": {
            "pairs": str(run.relative_to(ROOT) / "pairs.jsonl"),
            "entities": "experiments/003a/entities.jsonl",
            "pairs_sha256": sha256_file(run / "pairs.jsonl"),
        },
        "n_screened": len(rows),
        "n_eligible": len(elig),
        "overlap": {
            "all_entities_substring": float(np.mean([subject_answer_overlap(e) for e in ents])),
            "eligible_donor_substring": float(donor_ov.mean()),
        },
        "primaries": {
            "direct": boot_mean_ci(A("primary_direct")),
            "composed": boot_mean_ci(A("primary_composed")),
            "direct_same_class": boot_mean_ci(A("primary_direct")[same_class]),
            "direct_cross_class": boot_mean_ci(A("primary_direct")[~same_class]),
            "composed_same_class": boot_mean_ci(A("primary_composed")[same_class]),
            "composed_cross_class": boot_mean_ci(A("primary_composed")[~same_class]),
        },
        "n_same_class": int(same_class.sum()),
        "flip_rates_eligible": flip,
        "archived_rates": {
            "direct_prefers_donor": float(np.mean([p["direct_prefers_donor"] for p in elig])),
            "composed_prefers_donor": float(np.mean([p["composed_prefers_donor"] for p in elig])),
            "n_discordant": int(
                sum(bool(p["direct_prefers_donor"]) != bool(p["composed_prefers_donor"]) for p in elig)
            ),
        },
        "identity_gain": {
            "mean": float(identity.mean()),
            "std": float(identity.std()),
            "max_abs": float(np.max(np.abs(identity))),
            "nonzero_frac": float((identity != 0).mean()),
        },
        "unrelated_gain_mean_non_null": float(np.mean(unrelated_non_null)) if unrelated_non_null else None,
        "n_unrelated_null": int(sum(p.get("unrelated_gain") is None for p in elig)),
        "frozen_decision_status": decision.get("status"),
        "frozen_scientific_success": decision.get("scientific_transitivity_success"),
        "dependence_caveats": [
            "Same-class n is small (see n_same_class); treat as uninformative for entity-level specificity.",
            "Flip rates from mean shuffled gains are approximate.",
            "Post-hoc; does not alter frozen NI / causal gates.",
        ],
        "missing_candidate_logprobs": (
            "Per-candidate log-probabilities are not archived for sealed 003a (margins only)."
        ),
    }


def analyze_003b() -> dict:
    heldout = ROOT / "experiments/003b/runs/test_1796139177895605000"
    dev = ROOT / "experiments/003b/runs/dev_1796133074363762000"
    ents = load_jsonl(ROOT / "experiments/003b/entities.jsonl")
    pc = load_jsonl(heldout / "paired_contrasts_rank299.jsonl")
    pairs = load_jsonl(heldout / "pairs.jsonl")
    elig_pairs = [p for p in pairs if p.get("eligible")]
    # Join contrasts to pair geo via order: paired contrasts are eligible-only in index order?
    # Prefer join on donor/recipient indices from eligibility/pairs.
    by_idx = {
        (p["pair"]["donor_index"], p["pair"]["recipient_index"]): p for p in elig_pairs
    }
    joined = []
    for r in pc:
        e = by_idx.get((r["donor_index"], r["recipient_index"]))
        if e:
            joined.append({**e, **r})

    same = np.array(
        [
            entity_class(ents[r["pair"]["donor_index"]])
            == entity_class(ents[r["pair"]["recipient_index"]])
            for r in joined
        ]
    )
    F = np.array([r["primary_full"] for r in joined], float)
    C = np.array([r["primary_compressed"] for r in joined], float)
    Gk = np.array([r["G_299"] for r in joined], float)
    Gf = np.array([r["G_full"] for r in joined], float)
    Sk = np.array([r["S_299"] for r in joined], float)
    Sf = np.array([r["S_full"] for r in joined], float)

    # Dev rank-utility sensitivity from pairs.jsonl
    dev_pairs = load_jsonl(dev / "pairs.jsonl")
    ranks = sorted({int(r["rank"]) for r in dev_pairs})
    rank_curve = {}
    for k in ranks:
        rr = [r for r in dev_pairs if int(r["rank"]) == k and r.get("eligible")]
        if not rr:
            continue
        Ck = np.array([r["compressed_primary"] for r in rr], float)
        Fk = np.array([r["full_primary"] for r in rr], float)
        G = np.array([r["compressed_gain"] for r in rr], float)
        Gfull = np.array([r["full_gain"] for r in rr], float)
        Sfull = np.array([r["full_shuffle_mean"] for r in rr], float)
        dcn = (G - Sfull) - 0.9 * (Gfull - Sfull)
        rank_curve[str(k)] = {
            "n": len(rr),
            "compressed_primary": boot_mean_ci(Ck),
            "full_primary": boot_mean_ci(Fk),
            "retention_surplus_matched": boot_mean_ci(Ck - 0.9 * Fk),
            "compressed_minus_full_matched": boot_mean_ci(Ck - Fk),
            "raw_gain_minus_full": boot_mean_ci(G - Gfull),
            "common_null_surplus": boot_mean_ci(dcn),
            "raw_compressed_gain_mean": float(G.mean()),
            "raw_full_gain_mean": float(Gfull.mean()),
        }

    # Audit discrepancy documentation
    archive_md = (ROOT / "experiments/003b/ARCHIVE.md").read_text()
    irc = load_json(ROOT / "experiments/003b/independent_recompute.json")
    audit_json = load_json(dev / "audit.json") if (dev / "audit.json").is_file() else {}

    return {
        "label": "retrospective_posthoc_descriptive",
        "mutates_archive": False,
        "source": {
            "heldout_contrasts": str(heldout.relative_to(ROOT) / "paired_contrasts_rank299.jsonl"),
            "dev_pairs": str(dev.relative_to(ROOT) / "pairs.jsonl"),
            "entities": "experiments/003b/entities.jsonl",
        },
        "overlap_all_entities_substring": float(np.mean([subject_answer_overlap(e) for e in ents])),
        "n_heldout_eligible_joined": len(joined),
        "n_same_class_heldout": int(same.sum()),
        "heldout": {
            "full_primary": boot_mean_ci(F),
            "compressed_primary": boot_mean_ci(C),
            "retention_surplus": boot_mean_ci(C - 0.9 * F),
            "common_null_surplus": boot_mean_ci((Gk - Sf) - 0.9 * (Gf - Sf)),
            "raw_gain_compressed_minus_full": boot_mean_ci(Gk - Gf),
            "matched_shuffle_compressed_minus_full": boot_mean_ci(Sk - Sf),
            "compressed_minus_full_matched_null": boot_mean_ci(C - F),
            "full_primary_same_class": boot_mean_ci(F[same]),
            "full_primary_cross_class": boot_mean_ci(F[~same]),
        },
        "dev_rank_curve_sensitivity": rank_curve,
        "calibration_supported_note": (
            "Frozen held-out candidate rank 299 equals n_cal−1 on the 003b calibration; "
            "lower grid ranks lose raw gain vs full on development (see raw_gain_minus_full)."
        ),
        "audit_discrepancy": {
            "ARCHIVE_md_line": "Offline audit verdict: **FAIL**" if "FAIL" in archive_md else None,
            "independent_recompute_ok": irc.get("ok"),
            "independent_recompute_audit_verdict": irc.get("audit_verdict"),
            "dev_audit_json_verdict": audit_json.get("verdict") or audit_json.get("status"),
            "append_only_erratum_present": (
                "Correction (2026-12-01)" in archive_md
                and "Authoritative offline audit status for readers:** PASS" in archive_md
            ),
            "assessment": (
                "Historical ARCHIVE.md FAIL line was stale relative to independent_recompute.json "
                "and runs/*/audit.json (both PASS / ok). Append-only erratum (2026-12-01, "
                "PUB1-E-ARCHIVE-ERRATUM-01) retains the original FAIL wording for provenance and "
                "records authoritative offline audit PASS; checksummed archives unchanged."
            ),
        },
        "missing_candidate_logprobs": (
            "Per-candidate log-probabilities are not archived for 003b test/dev (margins/gains only)."
        ),
        "dependence_caveats": [
            "Held-out same-class n is tiny; report as descriptive only.",
            "Matched-null vs common-null must stay distinct; matched-null retention>100% is not superiority.",
        ],
    }


def analyze_overlap_all_studies() -> dict:
    out = {}
    _ents_002, ents_002_rel = load_002_entities()
    specs = [
        ("002_expansion", ROOT / ents_002_rel, True),
        ("003a", ROOT / "experiments/003a/entities.jsonl", False),
        ("003b", ROOT / "experiments/003b/entities.jsonl", False),
        ("003c", ROOT / "experiments/003c/entities.jsonl", False),
    ]
    for name, path, expansion_only in specs:
        ents = load_jsonl(path)
        if expansion_only:
            ents = [e for e in ents if e.get("expansion")] or ents
        out[name] = {
            "n": len(ents),
            "substring_overlap_rate": float(np.mean([subject_answer_overlap(e) for e in ents])),
            "exact_equal_rate": float(np.mean([subject_answer_equal(e) for e in ents])),
        }
    return out


def plot_002_strata(r002: dict) -> dict:
    FIGURES.mkdir(parents=True, exist_ok=True)
    keys = [
        ("all_eligible", "all eligible"),
        ("cross_class", "cross-class"),
        ("same_class", "same-class"),
        ("same_class_excl_fr_donors", "same-class excl FR"),
        ("donor_overlap", "donor overlap"),
        ("donor_no_overlap", "donor no-overlap"),
    ]
    labels, means, los, his, ns = [], [], [], [], []
    for key, lab in keys:
        block = r002["strata"][key]
        if not block["n"]:
            continue
        labels.append(f"{lab}\n(n={block['n']})")
        means.append(block["mean"])
        lo, hi = block["bootstrap_95"]
        los.append(block["mean"] - lo)
        his.append(hi - block["mean"])
        ns.append(block["n"])
    fig, ax = plt.subplots(figsize=(8.0, 4.4))
    ys = np.arange(len(labels))
    ax.axvline(0, color="k", lw=0.8)
    ax.errorbar(means, ys, xerr=[los, his], fmt="o", color=C["blue"], capsize=3)
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlabel("Primary Δ (aligned−shuffled), nats")
    ax.set_title("002 post-hoc strata (eligible pairs; retrospective)")
    fig.text(
        0.01,
        0.01,
        "Unequal strata; confounded with overlap/length. Not a causal claim. Seed 42, 10k pair bootstrap.",
        fontsize=7,
        color=C["gray"],
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    stem = "fig_002_posthoc_strata"
    for ext in ("pdf", "svg", "png"):
        fig.savefig(FIGURES / f"{stem}.{ext}", dpi=160, bbox_inches="tight", metadata=META[ext])
    plt.close(fig)
    return {"stem": stem}


def plot_002_class_deltas(r002: dict) -> dict:
    items = sorted(
        r002["per_donor_class_delta"].items(), key=lambda kv: -kv[1]["n"]
    )
    labels = [f"{k.split('_')[1] if '_' in k else k}\n(n={v['n']})" for k, v in items]
    means = [v["mean"] for _, v in items]
    los = [v["mean"] - v["bootstrap_95"][0] for _, v in items]
    his = [v["bootstrap_95"][1] - v["mean"] for _, v in items]
    fig, ax = plt.subplots(figsize=(8.0, 4.4))
    ys = np.arange(len(labels))
    ax.axvline(0, color="k", lw=0.8)
    ax.errorbar(means, ys, xerr=[los, his], fmt="o", color=C["orange"], capsize=3)
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlabel("Primary Δ by donor class (nats)")
    ax.set_title("002 per-donor-class Δ (post-hoc; sign varies)")
    fig.text(
        0.01,
        0.01,
        "Descriptive only. France dominates positive within-class signal elsewhere near zero/negative.",
        fontsize=7,
        color=C["gray"],
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    stem = "fig_002_posthoc_class_delta"
    for ext in ("pdf", "svg", "png"):
        fig.savefig(FIGURES / f"{stem}.{ext}", dpi=160, bbox_inches="tight", metadata=META[ext])
    plt.close(fig)
    return {"stem": stem}


def plot_003b_raw_sensitivity(r003b: dict) -> dict:
    curve = r003b["dev_rank_curve_sensitivity"]
    ranks = sorted(int(k) for k in curve)
    xs = list(range(len(ranks)))
    raw = [curve[str(r)]["raw_gain_minus_full"] for r in ranks]
    means = [b["mean"] for b in raw]
    los = [b["mean"] - b["bootstrap_95"][0] for b in raw]
    his = [b["bootstrap_95"][1] - b["mean"] for b in raw]
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ax.axhline(0, color="k", lw=0.8)
    ax.errorbar(xs, means, yerr=[los, his], fmt="o-", color=C["red"], capsize=3)
    ax.set_xticks(xs, [str(r) for r in ranks])
    ax.set_xlabel("Interface rank k (development)")
    ax.set_ylabel("Raw gain k − full (nats)")
    ax.set_title("003b dev: raw-gain loss vs full map (post-hoc sensitivity)")
    fig.text(
        0.01,
        0.01,
        "Matched-null C−F can include 0 while raw gains lose effect. Exploratory; seed 42.",
        fontsize=7,
        color=C["gray"],
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    stem = "fig_003b_raw_gain_sensitivity"
    for ext in ("pdf", "svg", "png"):
        fig.savefig(FIGURES / f"{stem}.{ext}", dpi=160, bbox_inches="tight", metadata=META[ext])
    plt.close(fig)
    return {"stem": stem}


def write_tables(report: dict) -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    r2 = report["002"]
    r3a = report["003a"]
    r3b = report["003b"]
    lines = []
    lines.append("# Review follow-up tables (Track E / PUB1-E-REVIEW-01)\n\n")
    lines.append(
        "Label: **retrospective / post-hoc descriptive**. Frozen decisions unchanged. "
        "No inference. Evidence revision: `track-e-review-followup-01`.\n\n"
    )
    lines.append("## Subject–answer overlap rates\n\n")
    lines.append("| Study | n entities | substring overlap | exact equal |\n|---|---:|---:|---:|\n")
    for k, v in report["overlap_all_studies"].items():
        lines.append(
            f"| {k} | {v['n']} | {v['substring_overlap_rate']:.3f} | {v['exact_equal_rate']:.3f} |\n"
        )
    lines.append(
        f"\n002 eligible donors/recipients: "
        f"{r2['overlap']['eligible_donor_substring']:.3f} / "
        f"{r2['overlap']['eligible_recipient_substring']:.3f}; "
        f"exact equal {r2['overlap']['eligible_donor_exact_equal']:.3f} / "
        f"{r2['overlap']['eligible_recipient_exact_equal']:.3f}.\n"
    )
    lines.append("\n## 002 primary Δ strata (nats; pair bootstrap 10k seed 42)\n\n")
    lines.append("| Stratum | n | mean | 95% CI | frac>0 |\n|---|---:|---:|---|---:|\n")
    for key, block in r2["strata"].items():
        if not block["n"]:
            continue
        ci = block["bootstrap_95"]
        lines.append(
            f"| {key} | {block['n']} | {block['mean']:.4f} | [{ci[0]:.4f}, {ci[1]:.4f}] | {block['frac_gt_0']:.3f} |\n"
        )
    lines.append("\n### Per donor-class Δ\n\n| Class | n | mean | 95% CI |\n|---|---:|---:|---|\n")
    for cls, block in r2["per_donor_class_delta"].items():
        ci = block["bootstrap_95"]
        lines.append(f"| {cls} | {block['n']} | {block['mean']:.4f} | [{ci[0]:.4f}, {ci[1]:.4f}] |\n")

    lines.append("\n## 002 / 003a flip rates on eligible pairs\n\n")
    lines.append("| Condition | 002 | 003a |\n|---|---:|---:|\n")
    map002 = {
        "aligned": r2["flip_rates_eligible"]["aligned"],
        "within_model": r2["flip_rates_eligible"]["within_model"],
        "shuffled_approx": r2["flip_rates_eligible"]["shuffled_approx_from_mean_gain"],
        "mean_patch": r2["flip_rates_eligible"]["mean_patch"],
        "random_norm": r2["flip_rates_eligible"]["random_norm"],
        "unrelated": r2["flip_rates_eligible"]["unrelated"],
    }
    map3a = {
        "aligned": r3a["flip_rates_eligible"]["direct"],
        "within_model": r3a["flip_rates_eligible"]["within_c"],
        "shuffled_approx": r3a["flip_rates_eligible"]["shuffled_direct_approx"],
        "mean_patch": r3a["flip_rates_eligible"]["mean_patch"],
        "random_norm": r3a["flip_rates_eligible"]["random_norm"],
        "unrelated": r3a["flip_rates_eligible"]["unrelated"],
    }
    for k in map002:
        a = map3a.get(k)
        lines.append(
            f"| {k} | {map002[k]:.4f} | {a if a is None else f'{a:.4f}'} |\n"
        )
    lines.append(
        f"\n003a composed flip {r3a['flip_rates_eligible']['composed']:.4f}; "
        f"discordant pairs {r3a['archived_rates']['n_discordant']}.\n"
    )
    lines.append(
        f"\n002 within−aligned mean {r2['within_model_vs_aligned']['mean']:.4f} "
        f"CI {r2['within_model_vs_aligned']['bootstrap_95']}.\n"
    )

    lines.append("\n## Map calibration / rank disclosure\n\n")
    lines.append(
        f"- 002: n_cal={r2['n_calibration']}, numerical rank={r2['map_numerical_rank']} "
        f"(dims {r2['map_source_dim']}→{r2['map_target_dim']}).\n"
    )
    lines.append(
        "- 003b: frozen rank 299 = n_cal−1; see `dev_rank_curve_sensitivity` for raw-gain loss at grid ranks.\n"
    )

    lines.append("\n## 003b held-out class split + raw-gain sensitivity\n\n")
    h = r3b["heldout"]
    lines.append(
        f"Same-class n={r3b['n_same_class_heldout']}: F mean={h['full_primary_same_class']['mean']}; "
        f"cross-class F mean={h['full_primary_cross_class']['mean']}.\n\n"
    )
    lines.append("| Rank | n | raw G_k−G_full mean | 95% CI | common-null surplus mean |\n|---|---:|---:|---|---:|\n")
    for k, block in sorted(r3b["dev_rank_curve_sensitivity"].items(), key=lambda kv: int(kv[0])):
        raw = block["raw_gain_minus_full"]
        dcn = block["common_null_surplus"]
        lines.append(
            f"| {k} | {block['n']} | {raw['mean']:.4f} | [{raw['bootstrap_95'][0]:.4f}, {raw['bootstrap_95'][1]:.4f}] | {dcn['mean']:.4f} |\n"
        )

    lines.append("\n## Documented gaps\n\n")
    lines.append(f"- {r2['missing_candidate_logprobs']}\n")
    lines.append(f"- {r3a['missing_candidate_logprobs']}\n")
    lines.append(f"- {r3b['missing_candidate_logprobs']}\n")
    lines.append(f"- 003b audit note: {r3b['audit_discrepancy']['assessment']}\n")
    lines.append(
        "\n## Caveats\n\n"
        "- Do not claim causal mechanisms from overlap/class/length strata.\n"
        "- Correspondence-specific (vs shuffled) ≠ proven entity-level answer specificity.\n"
        "- Checksum verification ≠ independent numerical reproduction; these tables are the latter for listed estimands.\n"
    )
    (TABLES / "review_followup_TABLES.md").write_text("".join(lines))


def update_docs(report: dict) -> None:
    # Append discrepancy entries if missing; rewrite a short evidence note.
    disc = DOCS / "DISCREPANCIES.md"
    text = disc.read_text() if disc.is_file() else "# Discrepancy ledger (Track E)\n\n"
    additions = []
    if "pub1-e-review-01-posthoc" not in text:
        additions.append(
            "## pub1-e-review-01-posthoc\n"
            "- severity: **material**\n"
            "- status: documented\n"
            "- finding: Track R requested offline strata (overlap, same-class, flip-rate controls, "
            "rank raw-gain sensitivity, map rank disclosure). Delivered as retrospective analyses "
            "under `publication/paper1/analysis/review_followup/` without changing frozen decisions.\n"
            "- action: Writers must label these post-hoc and narrow claims accordingly.\n"
            "- source: PUB1-E-REVIEW-01 / reviewer_report.md M1–M6\n\n"
        )
    if "003b-archive-md-audit-resolution-note" not in text:
        ad = report["003b"]["audit_discrepancy"]
        additions.append(
            "## 003b-archive-md-audit-resolution-note\n"
            "- severity: **note**\n"
            "- status: corrected\n"
            "- finding: Historical `ARCHIVE.md` FAIL line retained; "
            f"`independent_recompute.json` ok={ad['independent_recompute_ok']} "
            f"verdict={ad['independent_recompute_audit_verdict']} "
            f"and dev audit.json={ad['dev_audit_json_verdict']}. "
            f"Append-only erratum present={ad.get('append_only_erratum_present')}.\n"
            "- action: Cite erratum + audit sidecars as authoritative; historical FAIL is provenance only.\n\n"
        )
    if additions:
        disc.write_text(text.rstrip() + "\n\n" + "".join(additions))

    note = OUT / "HANDOFF.md"
    handoff = note.read_text() if note.is_file() else ""
    marker = "## PUB1-E-REVIEW-01 addendum"
    block = f"""{marker}
**Evidence revision:** `track-e-review-followup-01`  
**Task:** PUB1-E-REVIEW-01 (worker <agent-session-redacted>)  
**Label:** retrospective / post-hoc descriptive; frozen protocols and sealed decisions unchanged.

### Deliverables
| Artifact | Path |
|---|---|
| Machine report | `publication/paper1/analysis/review_followup/report.json` |
| Tables | `publication/paper1/tables/review_followup_TABLES.md` |
| Figures | `fig_002_posthoc_strata`, `fig_002_posthoc_class_delta`, `fig_003b_raw_gain_sensitivity` |
| Script | `publication/paper1/analysis/review_followup.py` |
| Tests | `tests/test_review_followup.py` |

### Headline offline findings (do not overclaim)
- 002 subject–answer substring overlap ≈ {report['002']['overlap']['eligible_donor_substring']:.2f} donors / {report['002']['overlap']['eligible_recipient_substring']:.2f} recipients among eligible pairs; expansion-wide ≈ {report['overlap_all_studies']['002_expansion']['substring_overlap_rate']:.2f}.
- 002 same-class Δ ≈ {report['002']['strata']['same_class']['mean']:.3f} nats vs cross-class ≈ {report['002']['strata']['cross_class']['mean']:.3f}; same-class excluding FR ≈ {report['002']['strata']['same_class_excl_fr_donors']['mean']:.3f}.
- 002 control flip rates are non-trivial (shuffled/mean-patch/unrelated ≈ {report['002']['flip_rates_eligible']['shuffled_approx_from_mean_gain']:.3f}/{report['002']['flip_rates_eligible']['mean_patch']:.3f}/{report['002']['flip_rates_eligible']['unrelated']:.3f} vs aligned {report['002']['flip_rates_eligible']['aligned']:.3f}).
- 002 map: n_cal={report['002']['n_calibration']}, numerical rank={report['002']['map_numerical_rank']}.
- 003b ARCHIVE.md FAIL line is stale vs PASS independent_recompute/audit; candidate logprobs remain unavailable without new inference.

Track W must treat these as **post-hoc** and keep correspondence-specific language distinct from entity-level factual proof.
"""
    if marker in handoff:
        pre, _, rest = handoff.partition(marker)
        # replace through end or next ## at top level after marker — simplest: append after stripping old addendum from marker
        handoff = pre.rstrip() + "\n\n" + block
    else:
        handoff = handoff.rstrip() + "\n\n" + block
    note.write_text(handoff)


def main() -> int:
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    print("analyze 002…", flush=True)
    r002 = analyze_002()
    print("analyze 003a…", flush=True)
    r003a = analyze_003a()
    print("analyze 003b…", flush=True)
    r003b = analyze_003b()
    overlap = analyze_overlap_all_studies()
    report = {
        "task_id": "PUB1-E-REVIEW-01",
        "evidence_revision": "track-e-review-followup-01",
        "label": "retrospective_posthoc_descriptive",
        "approval": "offline only",
        "mutates_archives": False,
        "overlap_all_studies": overlap,
        "002": r002,
        "003a": r003a,
        "003b": r003b,
    }
    write_json(ANALYSIS / "report.json", report)
    write_tables(report)
    figs = [
        plot_002_strata(r002),
        plot_002_class_deltas(r002),
        plot_003b_raw_sensitivity(r003b),
    ]
    write_json(ANALYSIS / "figures_index.json", figs)
    update_docs(report)
    # lightweight meta
    write_json(
        ANALYSIS / "meta.json",
        {
            "ok": True,
            "task_id": "PUB1-E-REVIEW-01",
            "evidence_revision": "track-e-review-followup-01",
            "n_figures": len(figs),
            "report": str((ANALYSIS / "report.json").relative_to(ROOT)),
        },
    )
    print(json.dumps({"ok": True, "report": str(ANALYSIS / "report.json")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
