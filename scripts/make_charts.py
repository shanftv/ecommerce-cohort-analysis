"""Render the README charts from the exported dashboard CSVs.

Reads dashboard/*.csv (run export_for_dashboard.py first) and writes PNGs to images/.
"""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

ROOT = os.path.join(os.path.dirname(__file__), "..")
DASHBOARD = os.path.join(ROOT, "dashboard")
IMAGES = os.path.join(ROOT, "images")

SURFACE = "#ffffff"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
SERIES = ["#257de0", "#f47230", "#00b894"]  # categorical slots 1-3
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
NO_DATA = "#efefef"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "text.color": TEXT,
    "axes.labelcolor": TEXT_2,
    "axes.edgecolor": GRID,
    "xtick.color": TEXT_2,
    "ytick.color": TEXT_2,
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
})


def style_axes(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)


def title(fig, main, sub):
    fig.text(0.02, 0.97, main, fontsize=13, fontweight="bold", va="top")
    fig.text(0.02, 0.915, sub, fontsize=10, color=TEXT_2, va="top")


def cohort_heatmap(cohorts):
    data = cohorts[cohorts["cohort_index"].between(1, 12)].copy()
    data["cohort"] = pd.to_datetime(data["cohort_month"]).dt.strftime("%b %Y")
    order = pd.to_datetime(cohorts["cohort_month"]).drop_duplicates().sort_values()
    labels = [d.strftime("%b %Y") for d in order]
    rate = data.pivot(index="cohort", columns="cohort_index", values="retention_rate").reindex(labels)
    partial = data.pivot(index="cohort", columns="cohort_index", values="is_partial_month").reindex(labels)
    rate = rate.reindex(columns=range(1, 13))
    partial = partial.reindex(columns=range(1, 13))
    shown = rate.where(~partial.fillna(False).astype(bool))
    shown = shown.dropna(how="all")  # cohorts too recent to have any complete month
    labels = list(shown.index)

    fig, ax = plt.subplots(figsize=(10, 8.6))
    fig.subplots_adjust(left=0.13, right=0.9, top=0.8, bottom=0.04)
    cmap = LinearSegmentedColormap.from_list("blue", BLUE_RAMP)
    cmap.set_bad(NO_DATA)
    im = ax.imshow(np.ma.masked_invalid(shown.values.astype(float)), cmap=cmap,
                   vmin=0, vmax=50, aspect="auto")

    # 2px surface gap between cells
    for x in range(13):
        ax.axvline(x - 0.5, color=SURFACE, lw=2)
    for y in range(len(labels) + 1):
        ax.axhline(y - 0.5, color=SURFACE, lw=2)

    for i in range(shown.shape[0]):
        for j in range(shown.shape[1]):
            v = shown.iat[i, j]
            if pd.isna(v):
                continue
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8,
                    color="#ffffff" if v >= 25 else TEXT)

    # outline the pre-existing-customer cohort
    ax.add_patch(Rectangle((-0.5, -0.5), 12, 1, fill=False, ec=TEXT, lw=1.5))
    ax.text(11.6, 0, "  pre-existing\n  customers", ha="left", va="center",
            fontsize=8, color=TEXT_2, clip_on=False)

    ax.set_xticks(range(12), [str(i) for i in range(1, 13)])
    ax.set_yticks(range(len(labels)), labels, fontsize=8.5)
    ax.set_xlabel("Months since first purchase")
    ax.xaxis.set_label_position("top")
    ax.xaxis.tick_top()
    style_axes(ax)
    ax.spines["bottom"].set_visible(False)

    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.1)
    cb.set_label("% of cohort active", color=TEXT_2)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, colors=TEXT_2)

    title(fig, "Most new customers never come back",
          "Share of each monthly cohort that purchased again, by months since first purchase "
          "(grey = no data yet or incomplete month)")
    fig.savefig(os.path.join(IMAGES, "cohort_heatmap.png"), dpi=200)
    plt.close(fig)


def retention_curve(curve, cohorts):
    curve = curve[curve["cohort_index"].between(0, 12)]
    pre = cohorts[cohorts["is_pre_existing_cohort"] & cohorts["cohort_index"].between(0, 12)
                  & ~cohorts["is_partial_month"]]

    fig, ax = plt.subplots(figsize=(10, 5))
    fig.subplots_adjust(left=0.07, right=0.82, top=0.8, bottom=0.12)
    ax.plot(curve["cohort_index"], curve["retention_rate"], color=SERIES[0], lw=2,
            marker="o", ms=5, mec=SURFACE, mew=2, zorder=3)
    ax.plot(pre["cohort_index"], pre["retention_rate"], color=SERIES[1], lw=2,
            marker="o", ms=5, mec=SURFACE, mew=2, zorder=3)

    last = curve.iloc[-1]
    ax.text(12.3, last["retention_rate"], "New-customer cohorts\n(weighted average)",
            va="center", fontsize=9, color=TEXT)
    ax.text(12.3, pre["retention_rate"].iloc[-1], "Dec 2009 cohort\n(pre-existing customers)",
            va="center", fontsize=9, color=TEXT)
    m1 = curve[curve["cohort_index"] == 1].iloc[0]["retention_rate"]
    ax.annotate(f"{m1:.0f}% return in month 1", xy=(1, m1), xytext=(1.6, 6),
                fontsize=9, color=TEXT, arrowprops=dict(arrowstyle="-", color=TEXT_2, lw=1))

    ax.set_xlim(-0.3, 12.2)
    ax.set_ylim(0, 105)
    ax.set_xticks(range(13))
    ax.set_yticks(range(0, 101, 25), [f"{v}%" for v in range(0, 101, 25)])
    ax.set_xlabel("Months since first purchase")
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_axisbelow(True)
    style_axes(ax)

    title(fig, "Retention falls to about 21% after the first month, then holds",
          "Share of customers who purchased again; the month-12 rise is the next pre-Christmas season")
    fig.savefig(os.path.join(IMAGES, "retention_curve.png"), dpi=200)
    plt.close(fig)


def segment_shares(rfm, clv):
    order = ["Champions", "Loyal Customers", "At Risk", "Lost"]
    customers = rfm["rfm_segment"].value_counts(normalize=True)
    revenue = rfm.groupby("rfm_segment")["monetary"].sum()
    revenue = revenue / revenue.sum()
    future = clv.groupby("rfm_segment")["predicted_clv_12m"].sum()
    future = future / future.sum()
    series = [("Customers", customers), ("Revenue to date", revenue),
              ("Predicted 12-month revenue", future)]

    fig, ax = plt.subplots(figsize=(10, 5.2))
    fig.subplots_adjust(left=0.16, right=0.97, top=0.76, bottom=0.08)
    h = 0.24
    for k, (name, s) in enumerate(series):
        y = np.arange(len(order)) + (k - 1) * (h + 0.02)
        vals = [s.get(seg, 0) * 100 for seg in order]
        ax.barh(y, vals, height=h, color=SERIES[k], label=name)
        for yy, v in zip(y, vals):
            ax.text(v + 0.8, yy, f"{v:.0f}%", va="center", fontsize=8.5, color=TEXT)

    ax.set_yticks(range(len(order)), order)
    ax.invert_yaxis()
    ax.set_xlim(0, 80)
    ax.set_xticks([])
    style_axes(ax)
    ax.spines["bottom"].set_visible(False)
    ax.legend(loc="upper left", bbox_to_anchor=(-0.01, 1.13), ncol=3, frameon=False,
              fontsize=9, handlelength=1, handleheight=1)

    title(fig, "Champions are a fifth of customers but most of the value",
          "Share of customers, revenue to date, and predicted 12-month revenue by RFM segment")
    fig.savefig(os.path.join(IMAGES, "segment_value.png"), dpi=200)
    plt.close(fig)


def main():
    os.makedirs(IMAGES, exist_ok=True)
    cohorts = pd.read_csv(os.path.join(DASHBOARD, "cohort_retention.csv"))
    curve = pd.read_csv(os.path.join(DASHBOARD, "retention_curve.csv"))
    rfm = pd.read_csv(os.path.join(DASHBOARD, "rfm_segments.csv"))
    clv = pd.read_csv(os.path.join(DASHBOARD, "clv_estimates.csv"))

    cohort_heatmap(cohorts)
    retention_curve(curve, cohorts)
    segment_shares(rfm, clv)
    print("Wrote charts to images/")


if __name__ == "__main__":
    main()
