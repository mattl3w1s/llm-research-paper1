#!/usr/bin/env python3
"""Generate Publication I Track E figures (offline; no model inference)."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "publication-paper1-track-e"
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "publication" / "paper1" / "figures"
ARCH_003C = ROOT / "publication" / "paper1" / "archives" / "003c"
DOCS = ROOT / "publication" / "paper1" / "docs"
ANALYSIS = ROOT / "publication" / "paper1" / "analysis"

# Omit timestamps so regenerated figures are more stable across runs.
META = {"pdf": {"CreationDate": None}, "svg": {"Date": None}, "png": None}

# Colorblind-friendly (Okabe–Ito-ish)
C = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "red": "#D55E00",
    "purple": "#CC79A7",
    "gray": "#666666",
    "black": "#000000",
}


def save(fig, stem: str) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    pdf = OUT / f"{stem}.pdf"
    svg = OUT / f"{stem}.svg"
    png = OUT / f"{stem}.png"
    fig.savefig(pdf, bbox_inches="tight", metadata=META["pdf"])
    fig.savefig(svg, bbox_inches="tight", metadata=META["svg"])
    fig.savefig(png, dpi=160, bbox_inches="tight", metadata=META["png"])
    plt.close(fig)
    return {
        "stem": stem,
        "pdf": str(pdf.relative_to(ROOT)),
        "svg": str(svg.relative_to(ROOT)),
        "png": str(png.relative_to(ROOT)),
    }


def fig_003c_funnel():
    elig = [
        json.loads(l)
        for l in (ARCH_003C / "dev_1796143550046303000/eligibility.jsonl").read_text().splitlines()
        if l.strip()
    ]
    from collections import Counter

    buckets = Counter(r["classification"]["bucket"] for r in elig)
    order = [
        "recipient_known",
        "darkmem_eligible",
        "donor_unknown_recipient_failed",
        "donor_known_recipient_mixed",
        "other",
    ]
    labels = [k for k in order if k in buckets] + [k for k in buckets if k not in order]
    vals = [buckets[k] for k in labels]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    colors = [C["gray"] if k != "darkmem_eligible" else C["blue"] for k in labels]
    ax.barh(labels[::-1], vals[::-1], color=colors[::-1])
    ax.set_xlabel("Count (development facts)")
    ax.set_title("003c eligibility funnel (n=123 screened; 1 eligible)")
    ax.axvline(0, color="k", lw=0.5)
    for y, v in enumerate(vals[::-1]):
        ax.text(v + 0.5, y, str(v), va="center", fontsize=9)
    fig.text(
        0.01,
        0.01,
        "Source: publication/paper1/archives/003c/dev_*/eligibility.jsonl",
        fontsize=8,
        color=C["gray"],
    )
    return save(fig, "fig_003c_eligibility_funnel")


def fig_003c_observation():
    facts = [
        json.loads(l)
        for l in (ARCH_003C / "dev_1796143550046303000/facts.jsonl").read_text().splitlines()
        if l.strip()
    ]
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    if not facts:
        ax.text(0.5, 0.5, "No eligible facts", ha="center")
    else:
        f = facts[0]
        names = ["clean", "aligned", "shuffled\n(min)", "unrelated", "norm_matched", "identity"]
        shuf = min(r["margin"] for r in f["shuffled_seed_results"])
        vals = [
            f["clean_margin"],
            f["aligned_margin"],
            shuf,
            f["per_condition"]["unrelated"]["margin"],
            f["per_condition"]["norm_matched"]["margin"],
            f["per_condition"]["identity"]["margin"],
        ]
        ax.bar(
            names,
            vals,
            color=[C["gray"], C["blue"], C["orange"], C["purple"], C["green"], C["red"]],
        )
        ax.axhline(0, color="k", lw=0.8)
        ax.set_ylabel("Two-choice margin (nats)")
        ax.set_title("003c sole eligible fact margins (n_eligible=1 / 123 screened)")
        ax.tick_params(axis="x", labelsize=8)
    fig.text(
        0.01,
        0.01,
        "Entity wikidata_mx_state:Q2485604; report 0/1 recovery, not a population zero rate",
        fontsize=8,
        color=C["gray"],
    )
    return save(fig, "fig_003c_single_observation")


def fig_003a_effects():
    path = ANALYSIS / "recompute_003a.json"
    if path.is_file():
        d = json.loads(path.read_text())["decision"]
        n_elig = json.loads(path.read_text())["n_eligible"]
        n_scr = json.loads(path.read_text())["n_screened"]
    else:
        d = json.loads(
            (ROOT / "experiments/003a/runs/test_1796097257131362000/decision.json").read_text()
        )
        n_elig = d.get("n_eligible")
        n_scr = d.get("n_pairs_total")
    items = []
    for key, label in [
        ("within_c", "within-C"),
        ("direct_primary", "direct"),
        ("composed_primary", "composed"),
        ("paired_diff", "paired diff"),
    ]:
        block = d.get(key) or {}
        mean = block.get("mean")
        ci = block.get("bootstrap_95")
        if mean is None:
            continue
        lo, hi = (ci[0], ci[1]) if isinstance(ci, (list, tuple)) and len(ci) == 2 else (None, None)
        items.append((label, float(mean), lo, hi))
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    ys = np.arange(len(items))
    ax.axvline(0, color="k", lw=0.8)
    for i, (lab, mean, lo, hi) in enumerate(items):
        if lo is not None:
            ax.errorbar(
                mean, i, xerr=[[mean - lo], [hi - mean]], fmt="o", color=C["blue"], capsize=3
            )
        else:
            ax.plot(mean, i, "o", color=C["blue"])
    ax.set_yticks(ys)
    ax.set_yticklabels([it[0] for it in items])
    ax.set_xlabel("Effect (nats)")
    ax.set_title(
        f"003a sealed primary effects (n_eligible={n_elig} / {n_scr} screened; confirmatory, cluster-fragile)"
    )
    fig.text(
        0.01,
        0.01,
        f"status={d.get('status')}; scientific_transitivity_success={d.get('scientific_transitivity_success')}; "
        f"fragile_cluster={d.get('fragile_cluster_robustness')}",
        fontsize=8,
        color=C["gray"],
    )
    return save(fig, "fig_003a_primary_effects")


def fig_003b_rank_curve():
    """Full development rank–utility curve + held-out frozen rank 299."""
    dev = json.loads(
        (ROOT / "experiments/003b/runs/dev_1796133074363762000/rank_curve_summary.json").read_text()
    )["rank_curve"]
    test = json.loads(
        (ROOT / "experiments/003b/runs/test_1796139177895605000/decision.json").read_text()
    )["rank_curve"]["299"]
    ranks = sorted(int(k) for k in dev)
    xs = list(range(len(ranks)))
    labels = [str(r) if r != 299 else "299\n(=n_cal−1)" for r in ranks]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharex=True)
    panels = [
        ("compressed_vs_shuffled", "Aligned − matched shuffled (nats)"),
        ("retention_surplus", "Retention surplus D = C_k − 0.9·F (nats)"),
    ]
    for ax, (key, title) in zip(axes, panels):
        means, los, his = [], [], []
        for r in ranks:
            block = dev[str(r)][key]
            m, lo, hi = block["mean"], block["bootstrap_95"][0], block["bootstrap_95"][1]
            means.append(m)
            los.append(m - lo)
            his.append(hi - m)
        ax.errorbar(
            xs,
            means,
            yerr=[los, his],
            fmt="o",
            color=C["blue"],
            capsize=3,
            label="development (n≈129 eligible)",
        )
        tm = test[key]["mean"]
        tlo, thi = test[key]["bootstrap_95"]
        ax.errorbar(
            [xs[-1] + 0.25],
            [tm],
            yerr=[[tm - tlo], [thi - tm]],
            fmt="s",
            color=C["red"],
            capsize=3,
            label="held-out rank 299 (n=131 / 173 screened)",
        )
        if key == "retention_surplus":
            cm, clo, chi = [], [], []
            for r in ranks:
                block = dev[str(r)]["common_null_sensitivity"]["retention_surplus_common_null"]
                m, lo, hi = block["mean"], block["bootstrap_95"][0], block["bootstrap_95"][1]
                cm.append(m)
                clo.append(m - lo)
                chi.append(hi - m)
            ax.errorbar(
                [x + 0.12 for x in xs],
                cm,
                yerr=[clo, chi],
                fmt="^",
                color=C["gray"],
                capsize=2,
                label="common-null surplus (dev, descriptive)",
            )
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(title, fontsize=10)
        ax.set_xticks(xs, labels)
        ax.set_xlabel("Interface rank k")
        ax.legend(fontsize=7, loc="best", frameon=False)
    fig.suptitle("003b exploratory rank–utility (dev curve + held-out frozen 299)", fontsize=11)
    fig.text(
        0.01,
        0.01,
        "Bars: 95% percentile paired bootstrap (10k, seed 42). confirmatory_success=false. "
        "Distinguish matched-null vs common-null.",
        fontsize=7,
        color=C["gray"],
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return save(fig, "fig_003b_rank_curve")


def fig_002_causal():
    path = ANALYSIS / "recompute_002.json"
    if path.is_file():
        r = json.loads(path.read_text())
        s = {
            "eligible_primary": r["eligible_primary"],
            "aligned_gain": r["aligned_gain"],
            "within_model": r["within_model"],
        }
        n_scr = r["n_screened"]
        n_elig = r["n_eligible"]
        support = r["acceptance"]["support_narrow_causal_transfer"]
    else:
        m = json.loads(
            (ROOT / "experiments/002/runs/test_1796069899836687000/manifest.json").read_text()
        )
        s = m.get("summary") or {}
        n_scr = s.get("n_pairs")
        n_elig = s.get("n_eligible")
        support = m.get("support_narrow_causal_transfer")
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    labels, means, los, his = [], [], [], []
    for key, lab in [
        ("eligible_primary", "aligned−shuffled"),
        ("aligned_gain", "aligned gain"),
        ("within_model", "within-model"),
    ]:
        block = s.get(key) or {}
        if not isinstance(block, dict) or block.get("mean") is None:
            continue
        mean = float(block["mean"])
        ci = block.get("bootstrap_95")
        labels.append(lab)
        means.append(mean)
        if isinstance(ci, (list, tuple)) and len(ci) == 2:
            los.append(float(ci[0]))
            his.append(float(ci[1]))
        else:
            los.append(float("nan"))
            his.append(float("nan"))
    ys = np.arange(len(labels))
    ax.axvline(0, color="k", lw=0.8)
    ax.axvline(0.5, color=C["orange"], ls=":", label="δ0=0.5")
    for i, (lab, mean, lo, hi) in enumerate(zip(labels, means, los, his)):
        if np.isfinite(lo):
            ax.errorbar(
                mean, i, xerr=[[mean - lo], [hi - mean]], fmt="o", color=C["blue"], capsize=3
            )
        else:
            ax.plot(mean, i, "o", color=C["blue"])
    ax.set_yticks(ys)
    ax.set_yticklabels(labels)
    ax.set_xlabel("Margin contrast (nats)")
    ax.legend(frameon=False)
    ax.set_title(f"002 sealed causal contrasts (n_eligible={n_elig} / {n_scr} screened)")
    fig.text(
        0.01,
        0.01,
        f"support_narrow_causal_transfer={support}; primary estimand conditional on eligible pairs",
        fontsize=8,
        color=C["gray"],
    )
    return save(fig, "fig_002_causal_contrasts")


def fig_001_geometry():
    """Geometry-versus-shuffle from campaign manifests (001 exploratory; 001b confirmatory)."""
    m1 = json.loads((ROOT / "experiments/001/campaign/manifest.json").read_text())
    results = m1.get("results") or []
    m1b = json.loads((ROOT / "experiments/001b/campaign/manifest.json").read_text())
    primary = next(
        (r for r in (m1b.get("results") or []) if r.get("split") == "confirmatory_test"), None
    )
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))

    ax = axes[0]
    if results:
        labels = [f"{r['source_layer']}→{r['target_layer']}" for r in results]
        nmse = [r["nmse"] for r in results]
        shuf = [r["shuffled_nmse"] for r in results]
        x = np.arange(len(labels))
        w = 0.38
        ax.bar(x - w / 2, nmse, w, label="map NMSE", color=C["blue"])
        ax.bar(x + w / 2, shuf, w, label="shuffled NMSE", color=C["orange"])
        ax.axhline(1.0, color=C["gray"], ls="--", lw=1, label="target-mean baseline")
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
        ax.set_ylabel("NMSE (dev n=12)")
        ax.set_title("001 exploratory geometry grid")
        ax.legend(fontsize=7, frameon=False)
    else:
        ax.text(0.5, 0.5, "001 results missing", ha="center", transform=ax.transAxes)

    ax = axes[1]
    if primary:
        ax.bar(
            ["map", "shuffled"],
            [primary["nmse"], primary["shuffled_nmse"]],
            color=[C["blue"], C["orange"]],
        )
        ax.axhline(1.0, color=C["gray"], ls="--", lw=1)
        lo, hi = primary.get("conditional_bootstrap_95") or (None, None)
        gain = primary.get("mse_gain_over_shuffle")
        ax.set_title("001b confirmatory geometry (−9→−9, test n=45)")
        ax.set_ylabel("NMSE")
        note = f"H1 pass; gain-over-shuffle={gain:.3f}"
        if lo is not None:
            note += f" 95% CI [{lo:.3f}, {hi:.3f}]"
        ax.text(0.5, 0.92, note, transform=ax.transAxes, ha="center", fontsize=8)
    else:
        ax.text(0.5, 0.5, "001b confirmatory result missing", ha="center", transform=ax.transAxes)

    fig.text(
        0.01,
        0.01,
        "Sources: experiments/001{,b}/campaign/manifest.json (verified archived). "
        "001b is confirmatory geometry-only, not causal. Activations not in git.",
        fontsize=7,
        color=C["gray"],
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    return save(fig, "fig_001_geometry_nmse")


def main():
    index = []
    index.append(
        {
            **fig_003c_funnel(),
            "caption_ingredients": "003c funnel counts from eligibility.jsonl; darkmem_eligible=1 / 123 screened",
        }
    )
    index.append(
        {
            **fig_003c_observation(),
            "caption_ingredients": "single eligible fact margins; 0/1 recovery; not a population rate",
        }
    )
    index.append(
        {
            **fig_003a_effects(),
            "caption_ingredients": "003a sealed within/direct/composed/paired with CIs; n_eligible/n_screened; confirmatory cluster-fragile",
        }
    )
    index.append(
        {
            **fig_003b_rank_curve(),
            "caption_ingredients": "003b full dev rank curve + held-out 299; matched vs common-null; exploratory",
        }
    )
    index.append(
        {
            **fig_002_causal(),
            "caption_ingredients": "002 sealed contrasts vs δ0; n_eligible=3769 / 4000 screened",
        }
    )
    index.append(
        {
            **fig_001_geometry(),
            "caption_ingredients": "001 exploratory grid + 001b confirmatory −9→−9 NMSE vs shuffle",
        }
    )
    # Keep a short omission note only if needed historically; prefer real figure.
    lines = ["# Figure index (Track E)\n\n", "| Figure | Files | Caption ingredients |\n|---|---|---|\n"]
    for it in index:
        lines.append(
            f"| `{it['stem']}` | pdf/svg/png under `figures/` | {it['caption_ingredients']} |\n"
        )
    lines.append("\nGenerate: `uv run python publication/paper1/analysis/plot_figures.py`\n")
    lines.append("\nDeterminism: SVG hashsalt fixed; PDF CreationDate omitted.\n")
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "FIGURE_INDEX.md").write_text("".join(lines))
    (OUT / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    print(json.dumps({"n_figures": len(index), "out": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
