"""
Chart generation: Sankey energy flow, waterfall GHG reduction, benchmark gauge.
All functions return PNG bytes for embedding in the PDF report.
"""

import io
import math
from typing import Dict, Any, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrow
import numpy as np

# ── Brand palette ─────────────────────────────────────────────────────────────
GREEN_DARK   = "#1B5E20"
GREEN_MID    = "#388E3C"
GREEN_LIGHT  = "#81C784"
BLUE_DARK    = "#0D47A1"
BLUE_MID     = "#1976D2"
BLUE_LIGHT   = "#64B5F6"
AMBER        = "#F9A825"
RED          = "#C62828"
GREY_DARK    = "#37474F"
GREY_LIGHT   = "#ECEFF1"
BG_WHITE     = "#FFFFFF"


def _buf() -> io.BytesIO:
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight",
                facecolor=BG_WHITE, edgecolor="none")
    plt.close("all")
    buf.seek(0)
    return buf


# ── 1. Sankey Energy-Flow Diagram ─────────────────────────────────────────────

def sankey_chart(results: Dict[str, Any], inp: Dict[str, Any]) -> io.BytesIO:
    end_uses = results["end_uses_kWh_m2"]
    area = inp["floor_area_m2"]
    annual = {k: v * area / 1000 for k, v in end_uses.items()}  # MWh/yr
    total = sum(annual.values())

    colours = {
        "Heating":            "#E57373",
        "Cooling":            "#64B5F6",
        "Lighting":           AMBER,
        "Plug Loads":         "#BA68C8",
        "Domestic Hot Water": "#FF8A65",
        "Miscellaneous":      "#90A4AE",
    }

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")
    fig.patch.set_facecolor(BG_WHITE)
    ax.set_facecolor(BG_WHITE)

    ax.set_title("Annual Energy Flow  (MWh/yr)", fontsize=13,
                 fontweight="bold", color=GREY_DARK, pad=12)

    # ── Source node (left) ────────────────────────────────────────────────────
    src_x, src_y, src_w, src_h = 0.4, 1.0, 1.2, 8.0
    ax.add_patch(mpatches.FancyBboxPatch(
        (src_x, src_y), src_w, src_h,
        boxstyle="round,pad=0.05",
        facecolor=BLUE_MID, alpha=0.85, zorder=2,
    ))
    ax.text(src_x + src_w / 2, src_y + src_h / 2, f"Building\nEnergy\nInput\n{total:.0f} MWh",
            ha="center", va="center", fontsize=9, fontweight="bold",
            color="white", zorder=3)

    # ── End-use nodes (right) ─────────────────────────────────────────────────
    n = len(annual)
    margin = 0.3
    node_h = (src_h - margin * (n - 1)) / n
    node_x = 8.2
    node_w = 1.4

    sorted_uses = sorted(annual.items(), key=lambda x: -x[1])
    y_cursor = src_y

    for label, mwh in sorted_uses:
        frac = mwh / total
        band_h = frac * src_h
        band_y = y_cursor

        # Bezier-like trapezoid arrow
        band_y_mid = band_y + band_h / 2
        node_y = src_y + src_h - y_cursor - band_h / 2   # align vertically
        # simple horizontal arrow
        ax.annotate(
            "",
            xy=(node_x, band_y_mid),
            xytext=(src_x + src_w, band_y_mid),
            arrowprops=dict(
                arrowstyle=f"->,head_width={max(band_h * 0.4, 0.1)},head_length=0.15",
                color=colours.get(label, GREY_DARK),
                lw=max(band_h * 3, 0.5),
                alpha=0.55,
            ),
        )

        # End-use box
        box_y = band_y_mid - node_h * 0.4
        ax.add_patch(mpatches.FancyBboxPatch(
            (node_x, box_y), node_w, node_h * 0.8,
            boxstyle="round,pad=0.04",
            facecolor=colours.get(label, GREY_DARK), alpha=0.85, zorder=2,
        ))
        ax.text(node_x + node_w / 2, box_y + node_h * 0.4,
                f"{label}\n{mwh:.0f} MWh\n({frac:.0%})",
                ha="center", va="center", fontsize=7.5, color="white",
                fontweight="bold", zorder=3)

        y_cursor += band_h

    plt.tight_layout()
    return _buf()


# ── 2. Waterfall Chart – GHG Reduction by ERM ────────────────────────────────

def waterfall_chart(results: Dict[str, Any]) -> io.BytesIO:
    baseline = results["total_ghg_tco2e"]
    erms = results["erms"]

    labels = ["Baseline"] + [e["name"] for e in erms] + ["Post-ERM\nTarget"]
    reductions = [e["ghg_reduction_tco2e_yr"] for e in erms]
    post_erm = max(baseline - sum(reductions), 0)

    running = baseline
    bottoms, heights, bar_colours = [], [], []

    # Baseline bar
    bottoms.append(0)
    heights.append(baseline)
    bar_colours.append(RED)

    for red in reductions:
        new_running = max(running - red, 0)
        bottoms.append(new_running)
        heights.append(running - new_running)
        bar_colours.append(GREEN_MID)
        running = new_running

    bottoms.append(0)
    heights.append(post_erm)
    bar_colours.append(BLUE_MID)

    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor(BG_WHITE)
    ax.set_facecolor(GREY_LIGHT)
    ax.grid(axis="y", color="white", linewidth=0.8)

    x = np.arange(len(labels))
    bars = ax.bar(x, heights, bottom=bottoms, color=bar_colours,
                  edgecolor="white", linewidth=0.6, width=0.6, zorder=3)

    # Connector lines
    prev_top = baseline
    for i, red in enumerate(reductions, start=1):
        new_top = max(prev_top - red, 0)
        ax.plot([i - 0.7, i + 0.3], [prev_top, prev_top],
                color=GREY_DARK, linewidth=0.8, linestyle="--", zorder=4)
        prev_top = new_top

    # Value labels
    for i, (bar, bottom, height) in enumerate(zip(bars, bottoms, heights)):
        total_val = bottom + height
        ax.text(bar.get_x() + bar.get_width() / 2, total_val + baseline * 0.015,
                f"{total_val:.1f}", ha="center", va="bottom",
                fontsize=8, fontweight="bold", color=GREY_DARK)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8, rotation=15, ha="right")
    ax.set_ylabel("GHG Emissions (tCO₂e/yr)", fontsize=10, color=GREY_DARK)
    ax.set_title("GHG Emission Reduction Waterfall – Cumulative ERM Impact",
                 fontsize=12, fontweight="bold", color=GREY_DARK)
    ax.set_ylim(0, baseline * 1.15)
    ax.spines[["top", "right"]].set_visible(False)

    legend_patches = [
        mpatches.Patch(color=RED, label="Baseline Emissions"),
        mpatches.Patch(color=GREEN_MID, label="ERM Reduction"),
        mpatches.Patch(color=BLUE_MID, label="Post-ERM Target"),
    ]
    ax.legend(handles=legend_patches, fontsize=8, loc="upper right")

    plt.tight_layout()
    return _buf()


# ── 3. Montréal AAA–F Benchmark Gauge ─────────────────────────────────────────

def benchmark_gauge(eui: float, rating: str) -> io.BytesIO:
    grades   = ["AAA", "AA", "A", "B", "C", "D", "E", "F"]
    thresholds = [0, 100, 140, 180, 230, 290, 360, 450, 600]
    grade_colours = [
        "#1B5E20", "#388E3C", "#66BB6A",
        "#CDDC39", "#FDD835", "#FB8C00", "#E53935", "#880E4F",
    ]

    fig, ax = plt.subplots(figsize=(8, 3.5))
    fig.patch.set_facecolor(BG_WHITE)
    ax.set_facecolor(BG_WHITE)
    ax.axis("off")
    ax.set_xlim(0, 600)
    ax.set_ylim(0, 4)
    ax.set_title(f"Montréal Energy Performance Rating  |  Site EUI: {eui:.0f} kWh/m²·yr",
                 fontsize=11, fontweight="bold", color=GREY_DARK)

    bar_y, bar_h = 1.5, 0.8
    for i, grade in enumerate(grades):
        lo, hi = thresholds[i], min(thresholds[i + 1], 600)
        colour = grade_colours[i]
        ax.add_patch(mpatches.Rectangle(
            (lo, bar_y), hi - lo, bar_h,
            facecolor=colour, edgecolor="white", linewidth=1,
        ))
        ax.text((lo + hi) / 2, bar_y + bar_h / 2, grade,
                ha="center", va="center", fontsize=9,
                fontweight="bold", color="white")
        ax.text((lo + hi) / 2, bar_y - 0.3, f"{lo}",
                ha="center", va="top", fontsize=7, color=GREY_DARK)

    # EUI marker
    marker_x = min(eui, 595)
    ax.annotate(
        f"  ← {eui:.0f}\n  ({rating})",
        xy=(marker_x, bar_y + bar_h),
        xytext=(marker_x, bar_y + bar_h + 0.8),
        arrowprops=dict(arrowstyle="->", color=GREY_DARK, lw=1.5),
        fontsize=10, fontweight="bold", color=GREY_DARK, ha="center",
    )

    plt.tight_layout()
    return _buf()


# ── 4. End-Use Pie Chart ──────────────────────────────────────────────────────

def enduse_pie(end_uses: Dict[str, float]) -> io.BytesIO:
    labels = list(end_uses.keys())
    values = list(end_uses.values())
    colours = ["#E57373", "#64B5F6", AMBER, "#BA68C8", "#FF8A65", "#90A4AE"]

    fig, ax = plt.subplots(figsize=(6, 4))
    fig.patch.set_facecolor(BG_WHITE)
    wedges, texts, autotexts = ax.pie(
        values, labels=None, colors=colours[:len(values)],
        autopct="%1.1f%%", startangle=140,
        pctdistance=0.78, wedgeprops=dict(edgecolor="white", linewidth=1.2),
    )
    for at in autotexts:
        at.set_fontsize(8)
        at.set_color("white")
        at.set_fontweight("bold")

    ax.legend(
        wedges,
        [f"{l}  ({v:.1f} kWh/m²)" for l, v in zip(labels, values)],
        loc="center left", bbox_to_anchor=(0.85, 0.5),
        fontsize=8, frameon=False,
    )
    ax.set_title("Site Energy End-Use Breakdown (kWh/m²·yr)",
                 fontsize=11, fontweight="bold", color=GREY_DARK)
    plt.tight_layout()
    return _buf()
