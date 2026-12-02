#!/usr/bin/env python3
"""Publication-quality conceptual methods diagrams (schematic; no empirical claims).

Offline only. Does not read sealed results or change numerical claims.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "publication-paper1-methods-schematic"
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "publication" / "paper1" / "figures"
META = {"pdf": {"CreationDate": None}, "svg": {"Date": None}, "png": None}

# Quiet print palette (not purple-on-white AI default)
INK = "#1a1a1a"
MUTED = "#5a5a5a"
FILL_A = "#d9e6f2"  # donor
FILL_B = "#e8e0d4"  # recipient
FILL_MAP = "#f2e6d9"
FILL_CTRL = "#e6e6e6"
ACCENT = "#0b5f6b"


def _box(ax, xy, w, h, text, fc, ec=INK, fontsize=8.5, weight="normal"):
    x, y = xy
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.012,rounding_size=0.02",
        linewidth=1.0,
        edgecolor=ec,
        facecolor=fc,
    )
    ax.add_patch(patch)
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        color=INK,
        fontweight=weight,
        wrap=True,
    )


def _arrow(ax, start, end, text=None, text_offset=(0, 0.04)):
    arr = FancyArrowPatch(
        start,
        end,
        arrowstyle="-|>",
        mutation_scale=10,
        linewidth=1.1,
        color=INK,
        shrinkA=2,
        shrinkB=2,
    )
    ax.add_patch(arr)
    if text:
        mx = (start[0] + end[0]) / 2 + text_offset[0]
        my = (start[1] + end[1]) / 2 + text_offset[1]
        ax.text(mx, my, text, ha="center", va="bottom", fontsize=7.5, color=MUTED)


def save(fig, stem: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    pdf = OUT / f"{stem}.pdf"
    svg = OUT / f"{stem}.svg"
    png = OUT / f"{stem}.png"
    fig.savefig(pdf, bbox_inches="tight", metadata=META["pdf"])
    fig.savefig(svg, bbox_inches="tight", metadata=META["svg"])
    fig.savefig(png, dpi=180, bbox_inches="tight", metadata=META["png"])
    plt.close(fig)
    return pdf


def fig_methods_pipeline() -> Path:
    fig, ax = plt.subplots(figsize=(10.2, 5.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_title(
        "Schematic methods pipeline (conceptual; not empirical results)",
        fontsize=11,
        color=INK,
        pad=8,
        loc="left",
    )

    # Stage labels
    ax.text(0.08, 0.93, "1. Models & prompt", fontsize=8, color=ACCENT, fontweight="bold")
    ax.text(0.36, 0.93, "2. Calibration map", fontsize=8, color=ACCENT, fontweight="bold")
    ax.text(0.64, 0.93, "3. Held-out intervention", fontsize=8, color=ACCENT, fontweight="bold")
    ax.text(0.86, 0.93, "4. Scoring", fontsize=8, color=ACCENT, fontweight="bold")

    # Models
    _box(ax, (0.02, 0.62), 0.18, 0.22, "Donor model A\n(e.g. Qwen)\nhidden state h_A", FILL_A, weight="bold")
    _box(ax, (0.02, 0.28), 0.18, 0.22, "Recipient model B\n(e.g. SmolLM2)\nprompt subject token", FILL_B, weight="bold")
    ax.text(0.11, 0.18, "Template:\n“The capital of {subject} is”", ha="center", fontsize=7.5, color=MUTED)

    # Map calibration
    _box(
        ax,
        (0.28, 0.48),
        0.26,
        0.34,
        "Centered Procrustes map\n"
        "fit on n_cal facts only\n"
        "s · R · (x − μ_A) + μ_B\n"
        "shuffled maps: permute\n"
        "correspondences",
        FILL_MAP,
        weight="bold",
        fontsize=8,
    )
    _arrow(ax, (0.20, 0.73), (0.28, 0.70), "cal. states")
    _arrow(ax, (0.20, 0.40), (0.28, 0.55), "cal. states")

    # Intervention
    _box(
        ax,
        (0.60, 0.55),
        0.20,
        0.28,
        "Overwrite B’s\nsubject-token state\nwith f(h_A(d))\non held-out pairs",
        FILL_B,
        fontsize=8,
        weight="bold",
    )
    _box(ax, (0.60, 0.28), 0.20, 0.18, "Controls on same pairs:\nunrelated / mean /\nnorm-matched / identity", FILL_CTRL, fontsize=7.5)
    _arrow(ax, (0.54, 0.65), (0.60, 0.70), "aligned f")
    _arrow(ax, (0.54, 0.55), (0.60, 0.38), "controls", text_offset=(0, -0.05))

    # Scoring
    _box(
        ax,
        (0.84, 0.42),
        0.14,
        0.34,
        "Two-answer\nmargin\n"
        "m = log P(a_d)\n"
        "    − log P(a_r)\n"
        "Δ vs shuffled",
        "#f7f3ea",
        fontsize=8,
        weight="bold",
    )
    _arrow(ax, (0.80, 0.68), (0.84, 0.62))

    ax.text(
        0.02,
        0.06,
        "Schematic only: does not depict entity-level knowledge transfer; Δ is correspondence-specific vs shuffled maps.",
        fontsize=7.5,
        color=MUTED,
    )
    return save(fig, "fig_methods_pipeline")


def fig_methods_composition_rank() -> Path:
    fig, ax = plt.subplots(figsize=(10.2, 4.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_title(
        "Schematic: composition (003a) and rank-k interface (003b)",
        fontsize=11,
        color=INK,
        pad=8,
        loc="left",
    )

    # Left: composition
    ax.text(0.02, 0.90, "Direct vs composed maps", fontsize=9, color=ACCENT, fontweight="bold")
    _box(ax, (0.02, 0.55), 0.12, 0.22, "A", FILL_A, weight="bold", fontsize=10)
    _box(ax, (0.20, 0.55), 0.12, 0.22, "B", FILL_B, weight="bold", fontsize=10)
    _box(ax, (0.38, 0.55), 0.12, 0.22, "C", "#dde8dd", weight="bold", fontsize=10)
    _arrow(ax, (0.14, 0.66), (0.20, 0.66), "f_AB")
    _arrow(ax, (0.32, 0.66), (0.38, 0.66), "f_BC")
    # composed arc
    ax.annotate(
        "",
        xy=(0.44, 0.55),
        xytext=(0.08, 0.55),
        arrowprops=dict(arrowstyle="-|>", color=ACCENT, connectionstyle="arc3,rad=0.35", lw=1.2),
    )
    ax.text(0.26, 0.42, "composed = f_BC ∘ f_AB\n(algebraic; no forward pass through B)", ha="center", fontsize=7.5, color=MUTED)
    ax.annotate(
        "",
        xy=(0.44, 0.78),
        xytext=(0.08, 0.78),
        arrowprops=dict(arrowstyle="-|>", color=INK, connectionstyle="arc3,rad=-0.25", lw=1.0),
    )
    ax.text(0.26, 0.82, "direct f_AC", ha="center", fontsize=7.5, color=MUTED)

    # Divider
    ax.add_patch(Rectangle((0.55, 0.12), 0.002, 0.78, color="#cccccc"))

    # Right: rank-k
    ax.text(0.58, 0.90, "Rank-k encoder / decoder", fontsize=9, color=ACCENT, fontweight="bold")
    _box(ax, (0.58, 0.55), 0.12, 0.22, "x − μ_A\n(d_A)", FILL_A, fontsize=8)
    _box(ax, (0.74, 0.55), 0.10, 0.22, "z ∈ ℝ^k\nV_kᵀ(·)", FILL_MAP, fontsize=8, weight="bold")
    _box(ax, (0.88, 0.55), 0.10, 0.22, "ŷ\nμ_B+s U_k z", FILL_B, fontsize=8)
    _arrow(ax, (0.70, 0.66), (0.74, 0.66), "encode")
    _arrow(ax, (0.84, 0.66), (0.88, 0.66), "decode")
    ax.text(
        0.78,
        0.35,
        "k ≤ n_cal − 1 data-identified directions;\n"
        "full map also includes unidentified completion.\n"
        "Compare under matched and common nulls.",
        ha="center",
        fontsize=7.5,
        color=MUTED,
    )
    ax.text(
        0.02,
        0.06,
        "Schematic only: composition agreement and rank retention are evaluated empirically elsewhere; no magnitudes shown here.",
        fontsize=7.5,
        color=MUTED,
    )
    return save(fig, "fig_methods_composition_rank")


def main() -> None:
    p1 = fig_methods_pipeline()
    p2 = fig_methods_composition_rank()
    print(p1)
    print(p2)


if __name__ == "__main__":
    main()
