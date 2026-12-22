"""Render the aggregate held-out accuracy and paired comparison."""

import json
from pathlib import Path

import matplotlib

from evaluate_held_out import REPORT

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "infergate-held-out"

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def plot(report):
    fig, (accuracy, intervals) = plt.subplots(
        1,
        2,
        figsize=(11, 4.4),
        layout="constrained",
        gridspec_kw={"width_ratios": [1.2, 1]},
    )
    colors = {"learned_ranking": "#3660a8", "longest": "#168477", "oracle": "#818793"}
    curve = report["retrospective"]
    for key, name in (
        ("learned_ranking", "Learned ranking"),
        ("longest", "Longest-first"),
        ("oracle", "Hindsight oracle"),
    ):
        accuracy.plot(
            [r["share"] for r in curve],
            [r[key] for r in curve],
            marker="o",
            ms=4,
            color=colors[key],
            label=name,
        )
    accuracy.scatter(
        report["large_share"],
        report["accuracy"]["frozen"],
        marker="D",
        s=44,
        facecolor="#f1a649",
        edgecolor="#242a33",
        zorder=5,
        label="Frozen threshold",
    )
    accuracy.xaxis.set_major_formatter(PercentFormatter(1))
    accuracy.yaxis.set_major_formatter(PercentFormatter(1))
    accuracy.set(
        xlabel="Large-model call share",
        ylabel="Exact-match accuracy",
        title=f"Held-out ARC ({report['pairs']:,} questions)",
    )
    accuracy.legend(loc="lower right", fontsize=8, frameon=False)
    accuracy.grid(alpha=0.2)

    for position, key in enumerate(("loss_vs_always_large", "gain_vs_longest")):
        paired = report["paired"][key]
        point = paired["difference"] * 100
        low, high = [v * 100 for v in paired["ci95"]]
        intervals.errorbar(
            point,
            position,
            xerr=[[point - low], [high - point]],
            fmt="o",
            color="#3660a8",
            capsize=5,
        )
    intervals.set_yticks([0, 1], ["Loss vs always-large", "Gain vs longest-first"])
    intervals.set(
        xlabel="Accuracy difference (percentage points)",
        title="Paired 95% intervals",
        ylim=(-0.6, 1.6),
    )
    intervals.axvline(0, color="#818793", linewidth=1)
    intervals.grid(axis="x", alpha=0.2)
    out = Path(__file__).with_name("benchmarks") / "held-out-accuracy.svg"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, metadata={"Date": None}, transparent=False)
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    plot(json.loads(REPORT.read_text(encoding="utf-8")))
