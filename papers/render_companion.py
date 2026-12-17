"""Reproduce historical images and render the publication figures in PNG and PDF."""

import argparse
import json
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import plot_companion_figures as plots  # noqa: E402
from plot_publication import render_publication  # noqa: E402


def plot_incidence(report, output):
    """Display the recorded counts and associations without reselecting any route."""
    import numpy as np
    from matplotlib.colors import ListedColormap
    from matplotlib.ticker import MaxNLocator, PercentFormatter

    rows = report["question_counts"]
    roles = report["field_support"]
    counts = sorted(r["candidate_min"] for r in rows)
    parents = [r["sq"] for r in rows]
    instances = [i for r in rows for i in r["sqis"]]
    fig = plots.plt.figure(figsize=(10, 7.4), layout="constrained")
    grid = fig.add_gridspec(2, 2, height_ratios=[1, 2])
    ax = fig.add_subplot(grid[0, :])
    ax.step(counts, np.arange(1, len(rows) + 1) / len(rows), where="post", color="#246c60")
    ax.set(xlabel="Smallest candidate count per question", ylabel="Cumulative share",
           title="A   Distribution of requirements", ylim=(0, 1.05))
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", alpha=.17)
    for j, (name, key, ids) in enumerate([
        ("B   Canonical questions", "candidate_sq", parents),
        ("C   Instances grouped by parent", "candidate_sqi", instances),
    ]):
        ax = fig.add_subplot(grid[1, j])
        values = [[i in role[key] for role in roles] for i in ids]
        ax.imshow(values, aspect="auto", interpolation="nearest",
                  cmap=ListedColormap(["#eef2f5", "#246c60"]))
        labels = [r["field"].replace("-", " ") for r in roles]
        ax.set_xticks(range(len(roles)), labels, rotation=62, ha="right", fontsize=8)
        ticks = [1, *range(50, len(ids), 50), len(ids)]
        ax.set_yticks([t - 1 for t in ticks], ticks)
        ax.set(title=name, ylabel="Row in ranked order")
    fig.savefig(output / "candidate-incidence.png", dpi=180, bbox_inches="tight", pad_inches=.12)
    plots.plt.close(fig)


def render(report, output):
    source = ROOT / "review/miaybe-proposal/methodology-assessment.json"
    knees = json.loads(source.read_text())["descriptive_knees_on_accepted_curves"]
    output.mkdir(exist_ok=True, parents=True)

    def save(fig, path, caption, caption_fraction):
        # Place the full journal captions in the manuscript, outside each image.
        fig.set_figheight(fig.get_figheight() * (1 - caption_fraction))
        if path.stem == "coverage-versus-burden":
            for ax, metric in zip(fig.axes[:2], ("field-count", "reporting-burden")):
                point, = knees[metric]["uniform"]["any_instance"]["candidate_points"]
                curve = report["curves"]["candidate-projection"][metric]["uniform"]["bundle-heuristic"]
                x = point["budget"]
                row, = [r for r in curve if r["budget"] == x]
                if row["fields"] != point["fields"] or row["any_sq"] != point["any_sq"]:
                    raise ValueError("Knee and historical portfolio do not agree")
                y = row["weighted_any"]
                ax.vlines(x, 0, y, colors="#273848", linestyles="dashed", linewidth=1)
                ax.scatter([x], [y], color="#273848", edgecolor="white", zorder=5)
                ax.annotate(f"Knee at {x}", xy=(x, y), xytext=(9, -28),
                            textcoords="offset points", color="#273848", fontsize=9)
            for ax in fig.axes[2:]:
                ax.set_title("Historical verified routes")
        fig.savefig(path.with_suffix(".png"), dpi=180, bbox_inches="tight", pad_inches=.12)
        plots.plt.close(fig)

    with patch.object(plots, "save", save):
        plots.plot(report, output)
    plot_incidence(report, output)
    render_publication(report, knees, output / "publication")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(json.loads(args.report.read_text()), args.output)
