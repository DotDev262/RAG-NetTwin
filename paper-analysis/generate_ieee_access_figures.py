"""
Generate 7 IEEE Access publication-quality figures (300 DPI PNG + vector PDF)
in paper-analysis/figures_ieee_access/.
No Flat RAG bars, columns, or placeholders.
"""

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches

OUT_DIR = Path("paper-analysis/figures_ieee_access")
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial"],
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "figure.dpi": 300,
    "savefig.dpi": 300,
})

# Okabe-Ito colorblind-safe palette
C_BLUE = "#0072B2"
C_ORANGE = "#E69F00"
C_GREEN = "#009E73"
C_VERMILION = "#D55E00"
C_PURPLE = "#CC79A7"
C_SKY = "#56B4E9"
C_GREY = "#7F7F7F"


def save_fig(fig, name: str):
    fig.savefig(OUT_DIR / f"{name}.png", dpi=300, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


def draw_box(ax, x, y, w, h, text, fc="#F4F6F9", ec="#2C3E50", lw=1.2, fontsize=8):
    box = patches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02",
        facecolor=fc, edgecolor=ec, linewidth=lw
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize, color="#1A1A1A")


def draw_arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="->", color="#2C3E50", lw=1.3))


def draw_icon_box(ax, x, y, w, h, title, sub, icon_char, fc="#F4F6F9", ec="#2C3E50"):
    box = patches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.04",
        facecolor=fc, edgecolor=ec, linewidth=1.2
    )
    ax.add_patch(box)
    badge = patches.Circle((x + 0.28, y + h - 0.28), 0.18, facecolor=ec, edgecolor="none")
    ax.add_patch(badge)
    ax.text(x + 0.28, y + h - 0.28, icon_char, ha="center", va="center", fontsize=8, fontweight="bold", color="white")
    ax.text(x + w / 2 + 0.1, y + h - 0.28, title, ha="center", va="center", fontsize=8, fontweight="bold", color="#1A1A1A")
    ax.text(x + w / 2, y + h * 0.34, sub, ha="center", va="center", fontsize=7, color="#333333")


def fig1_architecture_pipeline():
    fig, ax = plt.subplots(figsize=(7.16, 2.8))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.2)
    ax.axis("off")

    draw_icon_box(ax, 0.15, 1.65, 2.1, 1.25, "GraphRAG", "1,686 nodes | k>=15\n162 Leiden comm.", "G", fc="#EBF5FB", ec=C_BLUE)
    draw_icon_box(ax, 2.6, 1.65, 2.1, 1.25, "SIGC", "Invariant inject\nSingle-turn repair", "S", fc="#FEF9E7", ec=C_ORANGE)
    draw_icon_box(ax, 5.05, 1.65, 2.1, 1.25, "Normalizer", "5 CLI stages\n4-rule registry", "N", fc="#EAFAF1", ec=C_GREEN)
    draw_icon_box(ax, 7.5, 1.65, 2.3, 1.25, "Multi-Tier", "T1 Batfish | T1.5 Topo\nT2 Hal | T3 GNS3", "V", fc="#FDEDEC", ec=C_VERMILION)
    draw_icon_box(ax, 3.1, 0.2, 3.8, 0.95, "Verified Artifacts & Telemetry", "Configs | CAR/ISR | Latency | Tokens | SIGC Turns", "✓", fc="#F4ECF7", ec=C_PURPLE)

    draw_arrow(ax, 2.25, 2.27, 2.6, 2.27)
    draw_arrow(ax, 4.7, 2.27, 5.05, 2.27)
    draw_arrow(ax, 7.15, 2.27, 7.5, 2.27)
    draw_arrow(ax, 8.65, 1.65, 5.0, 1.15)

    save_fig(fig, "fig1_architecture_pipeline")


def fig2_sigc_tier15_flow():
    fig, ax = plt.subplots(figsize=(7.16, 2.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.0)
    ax.axis("off")

    draw_icon_box(ax, 0.2, 1.5, 2.8, 1.2, "Edge Tuple e=(u,v)", "Net(e), MTU, Area,\nTimers, Auth, ASNs", "E", fc="#EBF5FB", ec=C_BLUE)
    draw_icon_box(ax, 3.5, 1.5, 2.8, 1.2, "SIGC Loop", "Upfront inject +\nintercept_and_validate()", "S", fc="#FEF9E7", ec=C_ORANGE)
    draw_icon_box(ax, 6.8, 1.5, 3.0, 1.2, "Tier 1.5 (Alg. 1)", "Subnet, MTU, OSPF,\nBGP, ACL Direction", "T", fc="#EAFAF1", ec=C_GREEN)
    draw_icon_box(ax, 2.7, 0.2, 4.6, 0.85, "Tier 2 & Tier 3 Gate", "HalDet / CFR -> GNS3 Emulation", "G", fc="#F4F6F9", ec="#2C3E50")

    draw_arrow(ax, 3.0, 2.1, 3.5, 2.1)
    draw_arrow(ax, 6.3, 2.1, 6.8, 2.1)
    draw_arrow(ax, 8.3, 1.5, 5.0, 1.05)

    save_fig(fig, "fig2_sigc_tier15_flow")


def fig3_trivendor_gns3_quarantine():
    fig, ax = plt.subplots(figsize=(7.16, 2.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.0)
    ax.axis("off")

    draw_icon_box(ax, 0.3, 1.55, 2.6, 1.15, "Cisco IOS-XE", "IOU | Pass 1-4\nAsyncTelnet", "C", fc="#EBF5FB", ec=C_BLUE)
    draw_icon_box(ax, 3.7, 1.55, 2.6, 1.15, "FRRouting v10.6", "Alpine QEMU\nvtysh Transit", "F", fc="#EAFAF1", ec=C_GREEN)
    draw_icon_box(ax, 7.1, 1.55, 2.6, 1.15, "Juniper JunOS", "vSRX | Pass 1-4\nAsyncTelnet", "J", fc="#FEF9E7", ec=C_ORANGE)
    draw_icon_box(ax, 1.2, 0.2, 7.6, 0.9, "Tri-Vendor Outcomes (N=4)", "#70 OSPF: PASS (CAR=1.0) | #71, #72, #74: SKIPPED_FAIL (Batfish)", "4", fc="#FDEDEC", ec=C_VERMILION)

    draw_arrow(ax, 2.9, 2.12, 3.7, 2.12)
    draw_arrow(ax, 6.3, 2.12, 7.1, 2.12)
    draw_arrow(ax, 5.0, 1.55, 5.0, 1.1)

    save_fig(fig, "fig3_trivendor_gns3_quarantine")


def fig4_baseline_comparison_n75():
    metrics = ["Strict SV", "PEA (CFR)", "Functional\nPASS", "Hallucination-\nFree", "Hallucination\nRate", "GNS3 CAR\n(All 75)", "GNS3 ISR\n(11/14)"]
    vanilla = [94.67, 97.33, 0.00, 74.67, 25.33, np.nan, np.nan]
    proposed = [92.00, 97.33, 64.00, 89.33, 10.67, 90.54, 78.57]

    x = np.arange(len(metrics))
    w = 0.36
    fig, ax = plt.subplots(figsize=(7.16, 3.5))

    b1 = ax.bar(x[:5] - w/2, vanilla[:5], w, label="Vanilla LLM (N=75)", color=C_ORANGE, edgecolor="#2C3E50", lw=0.7)
    b2 = ax.bar(x[:5] + w/2, proposed[:5], w, label="Proposed RAG-NetTwin (N=75)", color=C_BLUE, edgecolor="#2C3E50", lw=0.7)
    b3 = ax.bar(x[5:], proposed[5:], w, color=C_BLUE, edgecolor="#2C3E50", lw=0.7)

    for rect in list(b1) + list(b2) + list(b3):
        h = rect.get_height()
        offset = 3.5 if (rect in b2 and abs(h - 97.33) < 0.1) else 1.5
        x_shift = -0.03 if (rect in b1 and abs(h - 97.33) < 0.1) else (0.03 if (rect in b2 and abs(h - 97.33) < 0.1) else 0.0)
        ax.text(rect.get_x() + rect.get_width()/2 + x_shift, h + offset, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.5)

    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.set_ylim(0, 114)
    ax.set_ylabel("Percentage (%)")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper right", frameon=True)
    save_fig(fig, "fig4_baseline_comparison_n75")


def fig5_functional_outcomes_breakdown():
    cats = ["PASS", "SKIPPED", "SKIPPED_FAIL", "FAIL", "ERROR"]
    proposed = [48, 12, 6, 9, 0]
    vanilla = [0, 2, 3, 37, 33]

    x = np.arange(len(cats))
    w = 0.36
    fig, ax = plt.subplots(figsize=(7.16, 3.3))

    b1 = ax.bar(x - w/2, vanilla, w, label="Vanilla LLM (N=75)", color=C_VERMILION, edgecolor="#2C3E50", lw=0.7)
    b2 = ax.bar(x + w/2, proposed, w, label="Proposed RAG-NetTwin (N=75)", color=C_GREEN, edgecolor="#2C3E50", lw=0.7)

    for rect in list(b1) + list(b2):
        h = rect.get_height()
        ax.text(rect.get_x() + rect.get_width()/2, h + 0.8, f"{int(h)}", ha="center", va="bottom", fontsize=8)

    ax.set_xticks(x)
    ax.set_xticklabels(cats)
    ax.set_ylim(0, 56)
    ax.set_ylabel("Intent Count (N = 75)")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper right", frameon=True)
    save_fig(fig, "fig5_functional_outcomes_breakdown")


def fig6_latency_distribution_n75():
    stats = ["Min", "Median (p50)", "Mean", "p95", "Max (#70)"]
    vals = [0.49, 16.18, 38.81, 155.23, 419.82]

    fig, ax = plt.subplots(figsize=(3.5, 3.0))
    bars = ax.bar(stats, vals, color=[C_SKY, C_BLUE, C_GREEN, C_ORANGE, C_VERMILION], edgecolor="#2C3E50", lw=0.7)
    ax.set_yscale("log")
    ax.set_ylim(0.2, 900)
    ax.set_ylabel("Latency (seconds, log scale)")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.xticks(rotation=20, ha="right")

    for rect, v in zip(bars, vals):
        ax.text(rect.get_x() + rect.get_width()/2, v * 1.15, f"{v:.2f}s", ha="center", va="bottom", fontsize=7.5)

    ax.axhline(16.18, color=C_BLUE, linestyle=":", linewidth=1.0, alpha=0.7)
    ax.axhline(155.23, color=C_ORANGE, linestyle=":", linewidth=1.0, alpha=0.7)
    ax.set_title("")
    save_fig(fig, "fig6_latency_distribution_n75")


def fig7_telemetry_n20():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.8))

    tok_labels = ["Prompt\nTokens", "Completion\nTokens", "Total\n(n=20)"]
    tok_vals = [92203, 19672, 111875]
    b1 = ax1.bar(tok_labels, tok_vals, color=[C_BLUE, C_SKY, C_GREEN], edgecolor="#2C3E50", lw=0.7)
    for rect, v in zip(b1, tok_vals):
        ax1.text(rect.get_x() + rect.get_width()/2, v + 2500, f"{v:,}", ha="center", va="bottom", fontsize=7.5)
    ax1.set_ylim(0, 132000)
    ax1.set_ylabel("Token Count")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.set_title("Token Usage (n=20 newly run; 55 cached)", fontsize=9, fontweight="bold")

    sigc_labels = ["Intent #70", "Intent #71", "Intent #74"]
    sigc_vals = [1, 3, 1]
    b2 = ax2.bar(sigc_labels, sigc_vals, color=C_ORANGE, edgecolor="#2C3E50", lw=0.7)
    for rect, v in zip(b2, sigc_vals):
        ax2.text(rect.get_x() + rect.get_width()/2, v + 0.1, f"{v}", ha="center", va="bottom", fontsize=8)
    ax2.set_ylim(0, 4)
    ax2.set_ylabel("SIGC Remediation Turns")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.set_title("Non-Zero SIGC Turns (3/20 intents)", fontsize=9, fontweight="bold")

    save_fig(fig, "fig7_telemetry_n20")


if __name__ == "__main__":
    fig4_baseline_comparison_n75()
    fig5_functional_outcomes_breakdown()
    fig6_latency_distribution_n75()
    fig7_telemetry_n20()
    print("Generated fig4-fig7 PNGs in", OUT_DIR)
