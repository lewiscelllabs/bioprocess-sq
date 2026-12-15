"""Render the provisional #98 analysis with the repository's Matplotlib dependency."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter

CANDIDATE = "#657b91"
VERIFIED = "#a0441f"
SCENARIOS = {"uniform": ("Uniform", "#283848"),
             "scientific/2.5": ("Academic", "#27656c"),
             "commercial/2.5": ("Commercial", "#a0441f"),
             "balanced/2.5": ("Balanced", "#66539a")}


def save(fig, path):
    fig.text(.99, .01, "Provisional • #257 acceptance pending", ha="right", fontsize=8)
    fig.savefig(path, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def plot_counts(report, output):
    rows = report["question_counts"]
    fig, ax = plt.subplots(figsize=(10, 4.4), layout="constrained")
    ranks = range(1, len(rows) + 1)
    low = [row["candidate_min"] for row in rows]
    high = [row["candidate_max_of_instance_mins"] for row in rows]
    ax.fill_between(ranks, low, high, color=CANDIDATE, alpha=.2, label="Across-instance range")
    ax.plot(ranks, low, color=CANDIDATE, label="Fewest candidate roles across instances")
    conditional = [i for i, row in enumerate(rows) if row["candidate_conditional_sqi"]]
    if conditional:
        ax.scatter([i + 1 for i in conditional], [low[i] for i in conditional],
                   marker="|", color="#353e48", s=18, label="Conditional route or unresolved applicability")
    for proven, marker, label in [(False, "o", "Scoped tested-set count"),
                                  (True, "D", "Scoped exhaustive minimum")]:
        points = [(i + 1, item["semantic_count"]) for i, row in enumerate(rows)
                  for counts in row["verified_scope_counts"].values() for item in counts
                  if bool(item["exhaustive_minimum"]) == proven]
        if points:
            x, y = zip(*points)
            ax.scatter(x, y, marker=marker, color=VERIFIED, s=20, label=label)
    unknown = sum(len(row["verified_unknown_sqi"]) for row in rows)
    ax.set(title=f"Information requirements by canonical SQ · {unknown}/{report['catalog_sqi']} SQIs without a scoped tested count",
           xlabel="Canonical SQ rank", ylabel="Information-element count")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend(frameon=False, fontsize=8)
    save(fig, output / "sq-requirement-counts.pdf")


def plot_support(report, output):
    rows = report["field_support"]
    fig, ax = plt.subplots(figsize=(8, max(4.5, .30 * len(rows) + 1.4)), layout="constrained")
    ranks = list(range(len(rows)))
    ax.barh([x - .17 for x in ranks], [len(row["candidate_sq"]) for row in rows],
            .32, color=CANDIDATE, label="Candidate participation")
    if report["verified_sqis"]:
        ax.barh([x + .17 for x in ranks], [len(row["verified_sq"]) for row in rows],
                .32, color=VERIFIED, label="Scoped verified-set participation")
    ax.set_yticks(ranks, [row["field"] for row in rows])
    ax.invert_yaxis()
    ax.set(xlabel="Distinct canonical SQs", title=f"Annotation-field support · {report['catalog_sq']} catalog SQs")
    if not report["verified_sqis"]:
        ax.text(.99, .03, "Verified field support unavailable", transform=ax.transAxes,
                ha="right", fontsize=8, color=VERIFIED)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend(frameon=False)
    save(fig, output / "annotation-field-support.pdf")


def plot_coverage(report, output):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharey=True, layout="constrained")
    for i, (tier, title) in enumerate([("candidate-projection", "Conditional candidate projection"),
                                      ("verified-only", "Verified routes only")]):
        for j, (metric, xlabel) in enumerate([("field-count", "Field budget"),
                                             ("reporting-burden", "Illustrative reporting burden")]):
            ax = axes[i, j]
            scenarios = report["curves"][tier][metric]
            ax.set(title=title, xlabel=xlabel, ylim=(0, 1.04))
            ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))
            if j == 0:
                ax.set_ylabel("Scenario-weighted SQ coverage")
            for scenario, (label, color) in SCENARIOS.items():
                methods = scenarios.get(scenario, {})
                for strategy in ("exact", "bundle-heuristic"):
                    if strategy not in methods:
                        continue
                    points = methods[strategy]
                    ax.step([p["budget"] for p in points], [p["weighted_any"] for p in points],
                            where="post", label=label, color=color)
            if scenarios["uniform"]:
                ax.legend(frameon=False, fontsize=8)
            else:
                ax.text(.5, .5, "No admissible verified routes supplied", transform=ax.transAxes,
                        ha="center", va="center", fontsize=9)
    save(fig, output / "coverage-versus-burden.pdf")


def plot(report, output):
    plot_counts(report, output)
    plot_support(report, output)
    plot_coverage(report, output)
