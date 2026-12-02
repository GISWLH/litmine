"""Generate publication-quality 2-stage triage & OCR funnel chart for litmine README."""
from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    plt.rcParams.update({
        "figure.facecolor": "#ffffff",
        "axes.facecolor": "#ffffff",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "axes.edgecolor": "#cbd5e1",
        "axes.linewidth": 0.9,
    })

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.1), dpi=220, gridspec_kw={"width_ratios": [1.15, 1.0]})

    # Left panel: Screening funnel (1,000-paper DO benchmark)
    cat1 = [
        "Total Stage-0\nCandidates",
        "Models / Remote\nSensing / Lab (no)",
        "Public Network\nReuse (existing)",
        "Independent\nIn-Situ (yes)",
    ]
    val1 = [1000, 390, 125, 485]
    col1 = ["#334155", "#94a3b8", "#f59e0b", "#10b981"]
    bars1 = ax1.bar(range(len(cat1)), val1, width=0.56, color=col1, edgecolor="#0f172a", linewidth=0.6)
    for b, v in zip(bars1, val1):
        ax1.text(b.get_x() + b.get_width() / 2, v + 22, f"{v}", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#0f172a")
    ax1.set_xticks(range(len(cat1)))
    ax1.set_xticklabels(cat1, fontsize=8.5, color="#1e293b")
    ax1.set_ylim(0, 1180)
    ax1.set_ylabel("Papers (n = 1,000 Benchmark)", fontsize=9, color="#334155")
    ax1.set_title("Stage 0/1 Early-Stop Filter (51.5% Filtered Cheap)", fontsize=10.5, fontweight="bold", color="#0f172a", pad=10)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="y", linestyle="--", alpha=0.35, color="#94a3b8")
    ax1.set_axisbelow(True)

    # Right panel: Stage 2 Carrier Routing for the 485 valid papers
    cat2 = ["P1 Open SI\n(Direct Fetch)", "P2 Tables/Text\n(<=25 turns)", "P3 1D Curves\n(Plotback)", "P4 Unextractable\n(Fast Exit)"]
    val2 = [45, 225, 165, 50]
    col2 = ["#0284c7", "#6366f1", "#ec4899", "#cbd5e1"]
    bars2 = ax2.barh(range(len(cat2))[::-1], val2, height=0.56, color=col2, edgecolor="#0f172a", linewidth=0.6)
    for b, v in zip(bars2, val2):
        ax2.text(b.get_width() + 5, b.get_y() + b.get_height() / 2, f"{v}", va="center", ha="left", fontsize=9.5, fontweight="bold", color="#0f172a")
    ax2.set_yticks(range(len(cat2))[::-1])
    ax2.set_yticklabels(cat2, fontsize=8.5, color="#1e293b")
    ax2.set_xlim(0, 275)
    ax2.set_xlabel("Targeted Papers in Stage 2", fontsize=9, color="#334155")
    ax2.set_title("Carrier Triage + Plotback Visual Loop (>80% Cost Cut)", fontsize=10.5, fontweight="bold", color="#0f172a", pad=10)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="x", linestyle="--", alpha=0.35, color="#94a3b8")
    ax2.set_axisbelow(True)

    plt.tight_layout()
    out = ROOT / "assets" / "readme" / "pipeline_funnel.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=220, facecolor="#ffffff", bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
