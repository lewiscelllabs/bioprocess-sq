"""Render the #98 figures and self-contained scientific captions."""

from textwrap import fill

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter

CANDIDATE = "#657b91"
VERIFIED = "#a0441f"
SHORTLIST = "#246c60"
SCENARIOS = {"uniform": ("Uniform", "#283848"),
             "scientific/2.5": ("Academic", "#27656c"),
             "commercial/2.5": ("Commercial", "#a0441f"),
             "balanced/2.5": ("Balanced", "#66539a")}


def save(fig, path, caption, caption_fraction):
    fig.get_layout_engine().set(rect=(.025, caption_fraction, .95, .98 - caption_fraction))
    fig.text(.045, .025, fill(caption, width=int(fig.get_figwidth() * 12)), fontsize=9,
             ha="left", va="bottom", linespacing=1.35)
    fig.savefig(path, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def plot_counts(report, output):
    rows = report["question_counts"]
    fig, ax = plt.subplots(figsize=(10, 5.6), layout="constrained")
    ranks = range(1, len(rows) + 1)
    low = [row["candidate_min"] for row in rows]
    high = [row["candidate_max_of_instance_mins"] for row in rows]
    ax.fill_between(ranks, low, high, color=CANDIDATE, alpha=.2, label="Range across instances")
    ax.plot(ranks, low, color=CANDIDATE, label="Smallest candidate-role count")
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
    ax.set(title="Candidate information requirements across scientific questions",
           xlabel="Scientific question rank (largest candidate counts first)",
           ylabel="Number of candidate roles")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend(frameon=False, fontsize=8)
    caption = (
        f"Figure 1. Candidate information requirements for {report['catalog_sq']} canonical scientific "
        f"questions with {report['catalog_sqi']} question instances. Each instance contributes the "
        "smallest count among its declared candidate routes, including dependencies and indicated "
        "conditions. The line ranks questions by the smallest such count across their instances. "
        "Shading spans the instance counts within a question and describes instance variation. "
        "Tick marks flag conditional routes or unresolved applicability. These analytically derived "
        f"role counts describe candidate sets. Scoped tested counts are unavailable for {unknown}/"
        f"{report['catalog_sqi']} instances. The range carries no statistical uncertainty or proven bounds."
    )
    save(fig, output / "sq-requirement-counts.pdf", caption, .29)


def plot_support(report, output):
    rows = report["field_support"]
    fig, ax = plt.subplots(figsize=(10, 7.4), layout="constrained")
    ranks = list(range(len(rows)))
    shortlisted = set(report["candidate_shortlist"]["fields"])
    counts = [len(row["candidate_sq"]) for row in rows]
    bars = ax.barh(ranks, counts, .62,
                   color=[SHORTLIST if row["field"] in shortlisted else CANDIDATE for row in rows])
    ax.bar_label(bars, padding=4, fontsize=8)
    if report["verified_sqis"]:
        ax.barh([x + .17 for x in ranks], [len(row["verified_sq"]) for row in rows],
                .32, color=VERIFIED, label="Scoped verified-set participation")
        ax.legend(frameon=False)
    labels = [row["field"].replace("-", " ") + (" *" if row["field"] in shortlisted else "")
              for row in rows]
    ax.set_yticks(ranks, labels)
    ax.invert_yaxis()
    ax.set(xlabel=f"Distinct scientific questions (of {report['catalog_sq']})",
           title="Candidate annotation-role support",
           xlim=(0, report["catalog_sq"] * 1.08))
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    leaders = ", ".join(f"{row['field'].replace('-', ' ')} ({len(row['candidate_sq'])})"
                        for row in rows[:4])
    caption = (
        f"Figure 2. Incidence for {len(rows)} field-scale candidate role proxies across "
        f"{report['catalog_sq']} canonical scientific questions and {report['catalog_sqi']} instances. "
        "Each bar counts a question once if the role occurs in any of its instances, including candidate "
        "alternatives. The roles are analytical proxies. Concrete MIAYBE field mappings are a separate review. Occurrence measures "
        f"participation in candidate requirements. The leading roles are {leaders}. "
        "Asterisks and green bars identify the five roles shortlisted for specification review. "
        "Complete-route evidence is required to demonstrate answerability."
    )
    save(fig, output / "annotation-field-support.pdf", caption, .23)


def plot_coverage(report, output):
    fig, axes = plt.subplots(2, 2, figsize=(11, 9), sharey=True, layout="constrained")
    for i, (tier, title) in enumerate([("candidate-projection", "Conditional candidate projection"),
                                      ("verified-only", "Demonstrated answerability")]):
        for j, (metric, xlabel) in enumerate([("field-count", "Budget (number of plotted roles)"),
                                             ("reporting-burden", "Budget (illustrative cost units)")]):
            ax = axes[i, j]
            scenarios = report["curves"][tier][metric]
            ax.set(title=title, xlabel=xlabel, ylim=(0, 1.04))
            ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))
            if j == 0:
                ax.set_ylabel("Weighted share of questions")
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
                ax.tick_params(axis="both", which="both", bottom=False, left=False,
                               labelbottom=False, labelleft=False)
                ax.text(.5, .5, "No admitted complete tested reporting route\nAnswerability could not be estimated",
                        transform=ax.transAxes, ha="center", va="center", fontsize=10)
    uniform = report["curves"]["candidate-projection"]["field-count"]["uniform"]["bundle-heuristic"]
    five = report["candidate_shortlist"]
    roles = ", ".join(field.replace("-", " ") for field in five["fields"])
    denominator = report["catalog_sq"]
    scenario_note = ("The same five roles were selected across all stakeholder weights and missing-score "
                     "settings at the matched role-count budget. Illustrative costs change some selections. "
                     if len(five["by_scenario"]) > 1 else "")
    caption = (
        f"Figure 3. Projected coverage of {denominator} canonical questions with "
        f"{report['catalog_sqi']} instances. The y-axis shows the weighted share of questions with at least "
        "one complete instance route. Uniform weights count questions equally. Academic, commercial and "
        "balanced curves use midpoint fills for missing priority scores where supplied. The left budget counts "
        "roles. The right assigns one illustrative unit per role and two to linkage roles by default. "
        "The heuristic assumes all non-plotted roles are available, including data, design, context and linkage. "
        "It omits unresolved conditions and assumes declared alternative routes are feasible. "
        f"At zero plotted roles, {uniform[0]['any_sq']} questions have a route using only the assumed baseline. "
        f"At the full budget, {uniform[-1]['any_sq']}/{denominator} project for any instance and "
        f"{uniform[-1]['all_catalog_sq']}/{denominator} for every catalog instance under the selected portfolio. "
        f"The five-role shortlist ({roles}) projects {uniform[5]['any_sq']}/{denominator} for any instance "
        f"and {uniform[5]['all_catalog_sq']}/{denominator} for every instance. Eight roles project "
        f"{uniform[8]['any_sq']}/{denominator} for any instance. {scenario_note}"
        "The shortlist is a candidate for specification review. Empty lower panels indicate unavailable "
        "complete tested reporting routes. Fixture verification and method-specific corpus results supply no "
        "demonstrated portfolio coverage or evidence-based minimum threshold."
    )
    save(fig, output / "coverage-versus-burden.pdf", caption, .34)


def plot(report, output):
    plot_counts(report, output)
    plot_support(report, output)
    plot_coverage(report, output)
