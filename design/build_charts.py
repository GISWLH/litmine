"""Generate publication-quality charts for litmine README (2-stage triage & prefix-cache benchmark)."""
from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]


def setup_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": "#ffffff",
        "axes.facecolor": "#ffffff",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "axes.edgecolor": "#cbd5e1",
        "axes.linewidth": 0.9,
    })


def build_pipeline_funnel() -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.1), dpi=220, gridspec_kw={"width_ratios": [1.15, 1.0]})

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


def build_cache_cost_comparison() -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 4.2), dpi=220)

    arch = ["Resident Parent\n+ Shared Prefix\n(344 sub-sessions)", "Cold-Start Loop\n(-p --no-session\nper-paper CLI)"]
    cache_hit = [93.7, 0.0]
    fresh_pct = [6.3, 100.0]

    ax1.bar(arch, cache_hit, width=0.56, color="#10b981", edgecolor="#0f172a", linewidth=0.6, label="cache_read (1/50 price)")
    ax1.bar(arch, fresh_pct, width=0.56, bottom=cache_hit, color="#ef4444", alpha=0.82, edgecolor="#0f172a", linewidth=0.6, label="fresh input (full price)")
    ax1.text(0, 46, "310M cache_read\n93.7% hit", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#ffffff", parse_math=False)
    ax1.text(1, 50, "0% prefix reuse\n(100% fresh\ninput)", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#ffffff", parse_math=False)
    ax1.set_ylim(0, 128)
    ax1.set_ylabel("Input Token Share (%)", fontsize=9.5, color="#334155")
    ax1.set_title("Prompt Cache Hit Rate (Measured Benchmark)", fontsize=10.8, fontweight="bold", color="#0f172a", pad=10)
    ax1.legend(loc="upper right", fontsize=8, frameon=True, facecolor="#f8fafc", edgecolor="#cbd5e1")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="y", linestyle="--", alpha=0.35, color="#94a3b8")
    ax1.set_axisbelow(True)

    tiers = ["Pass 1\nTriage", "P2\nTable/Text", "P1\nOpen SI", "P3\nPlotback", "Legacy\nBlanket Cap"]
    caps = [8, 25, 30, 60, 120]
    cols = ["#10b981", "#2563eb", "#0ea5e9", "#6366f1", "#ef4444"]
    bars = ax2.bar(tiers, caps, width=0.52, color=cols, edgecolor="#0f172a", linewidth=0.6)
    for b, c in zip(bars, caps):
        ax2.text(b.get_x() + b.get_width() / 2, c + 3, f"<= {c}" if c < 120 else "120\n($50+/day)", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#0f172a", parse_math=False)
    ax2.set_ylim(0, 148)
    ax2.set_ylabel("Max Turns per PDF", fontsize=9.5, color="#334155")
    ax2.set_title("Tiered Turn Caps (~$0.007/paper vs $50+/day Burn)", fontsize=10.5, fontweight="bold", color="#0f172a", pad=10, parse_math=False)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="y", linestyle="--", alpha=0.35, color="#94a3b8")
    ax2.set_axisbelow(True)

    plt.tight_layout()
    out = ROOT / "assets" / "readme" / "cache_cost_comparison.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=220, facecolor="#ffffff", bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)
    print(f"wrote {out}")


def main() -> None:
    setup_style()
    build_pipeline_funnel()
    build_cache_cost_comparison()


if __name__ == "__main__":
    main()
