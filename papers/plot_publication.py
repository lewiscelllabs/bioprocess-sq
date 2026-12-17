"""Publication views of the frozen projection and the merged reuse assessment."""

import csv
import hashlib
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
INK = "#152f43"
MUTED = "#405669"
BLUE = "#42698a"
GREEN = "#107551"
OCHRE = "#aa510e"
PALE = "#dce5ec"
SCENARIOS = {
    "uniform": ("Uniform", INK, "-", 2.4),
    "scientific/2.5": ("Academic", "#008271", (0, (6, 3)), 1.9),
    "commercial/2.5": ("Commercial", "#bf5917", (0, (3, 3)), 1.55),
    "balanced/2.5": ("Balanced", "#7047a0", (0, (1, 2)), 1.4),
}
LABELS = {
    "unit-id": "Experimental unit identifier",
    "measurement-unit": "Unit of measurement",
    "sample-time": "Sample collection time",
    "time-origin": "Time reference point",
    "comparison-group": "Comparison group",
    "method-id": "Measurement method",
    "release-time": "Result release time",
    "clone-id": "Clone identifier",
    "recipe-id": "Recipe identifier",
    "material-lot-id": "Material lot identifier",
    "follow-up-time": "Follow-up time",
    "event-status": "Event status",
    "scale": "Process scale",
    "culture-mode": "Culture mode",
    "condition-id": "Condition identifier",
    "site-id": "Site identifier",
}


def save(fig, output, name):
    fig.savefig(output / f"{name}.png", dpi=300, pil_kwargs={"optimize": True})
    fig.savefig(output / f"{name}.pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def style_axis(ax, grid="y"):
    ax.set_axisbelow(True)
    ax.grid(axis=grid, color=PALE, lw=.7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color("#94a5b3")
    ax.tick_params(length=3, color="#94a5b3", pad=5)


def heading(fig, title, note):
    fig.text(.03, .965, title, va="top", weight="bold", fontsize=14)
    fig.text(.03, .965 - .31 / fig.get_figheight(), note, va="top", color=MUTED, fontsize=10)


def counts(report, output):
    rows = report["question_counts"]
    fig = plt.figure(figsize=(9.6, 4.9))
    heading(fig, "Candidate information requirements by scientific question",
            "Existing records, automated capture or derivation can supply information without manual reporting.")
    ax = fig.add_axes([.09, .15, .865, .66])
    style_axis(ax)
    ranks = range(1, len(rows) + 1)
    low = [r["candidate_min"] for r in rows]
    high = [r["candidate_max_of_instance_mins"] for r in rows]
    ax.fill_between(ranks, low, high, color="#c8d8e5", label="Range across instances")
    ax.plot(ranks, low, color=BLUE, lw=1.7, label="Smallest candidate count")
    flagged = [i for i, r in enumerate(rows) if r["candidate_conditional_sqi"]]
    ax.scatter([i + 1 for i in flagged], [low[i] for i in flagged], color=INK, marker="|",
               linewidths=1.2, zorder=3, s=38, label="Conditional or unresolved applicability")
    ax.set(xlim=(0, len(rows) + 1), xticks=[1, 25, 50, 75, 100, 125, 150, 175, 200, len(rows)],
           yticks=range(4, 21, 2), ylabel="Candidate information roles",
           xlabel=f"Rank among {len(rows)} scientific questions, from largest to smallest count")
    ax.legend(facecolor="white", edgecolor="none", framealpha=1, loc="upper right", fontsize=9.5, labelspacing=.55)
    save(fig, output, "sq-requirement-counts")


def support(report, output):
    rows = report["field_support"]
    shortlist = set(report["candidate_shortlist"]["fields"])
    counts = [len(set(r["candidate_sq"])) for r in rows]
    fig = plt.figure(figsize=(9.6, 6.7))
    heading(fig, "How often each role appears in a candidate pathway",
            "Each question counts once per role across all candidate pathways. Role frequency alone cannot establish answerability.")
    ax = fig.add_axes([.273, .105, .679, .69])
    style_axis(ax, "x")
    bars = ax.barh(range(len(rows)), counts, .64,
                   color=[GREEN if r["field"] in shortlist else BLUE for r in rows])
    ax.bar_label(bars, padding=4, fontsize=9.5)
    labels = [LABELS[r["field"]] + (" *" if r["field"] in shortlist else "") for r in rows]
    ax.set_yticks(range(len(rows)), labels)
    ax.set(ylim=(len(rows) - .4, -.6), xlim=(0, report["catalog_sq"]), xticks=range(0, 201, 25),
           xlabel=f"Distinct scientific questions with this candidate role (out of {report['catalog_sq']})")
    ax.tick_params(axis="y", length=0, pad=9)
    fig.legend(handles=[Patch(color=GREEN, label="Shortlisted for review (green bars with *)"),
                        Patch(color=BLUE, label="Other candidate roles")],
               loc="upper left", bbox_to_anchor=(.03, .862), ncols=2, borderaxespad=0,
               frameon=False, fontsize=10, handlelength=1.35)
    save(fig, output, "annotation-field-support")


def projection(ax, scenarios, knee, unit, xlabel):
    style_axis(ax)
    for key, (label, color, style, width) in SCENARIOS.items():
        curve = scenarios[key]["bundle-heuristic"]
        ax.step([r["budget"] for r in curve], [r["weighted_any"] for r in curve],
                where="post", label=label, color=color, ls=style, lw=width)
    x, y = knee["budget"], knee["weighted_any"]
    ax.vlines(x, 0, y, color=MUTED, linestyle="--", lw=1)
    ax.scatter([x], [y], color=INK, s=48, edgecolor="white", zorder=6)
    ax.annotate(f"Descriptive knee\n{x} {unit} · {y:.1%}", xy=(x, y), xytext=(10, -15),
                textcoords="offset points", va="top", fontsize=9.5, linespacing=1.35,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 2.5})
    end = curve[-1]["budget"]
    ticks = list(range(0, end, 2 if end == 16 else 3)) + [end]
    ax.set(xlabel=xlabel, ylabel="Share of question weight covered", ylim=(0, 1.05),
           xlim=(0, end), xticks=ticks, yticks=[0, .2, .4, .6, .8, 1])
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))


def panel_title(fig, x, y, letter, label):
    fig.text(x, y, letter, weight="bold", fontsize=13, va="baseline", color=BLUE)
    fig.text(x + .032, y, label, weight="bold", fontsize=11.5, va="baseline")


def outcomes(ax, summary):
    catalog = summary["sqi"]
    selected, matched = summary["attempted"], summary["matched"]
    abstained = summary["abstained"]
    for y, title, fraction, colors, left, right, right_color in [
        (.74, f"All {catalog} catalog instances", selected / catalog, (BLUE, PALE),
         f"{selected} selected", f"{summary['untested']} untested", MUTED),
        (.36, f"{selected} selected instances", matched / selected, (GREEN, OCHRE),
         f"{matched} recovered ({matched / selected:.0%})",
         f"{abstained} justified abstentions ({abstained / selected:.0%})", OCHRE),
    ]:
        ax.text(0, y + .15, title, weight="bold")
        ax.add_patch(Rectangle((0, y), fraction, .095, color=colors[0], lw=0))
        ax.add_patch(Rectangle((fraction, y), 1 - fraction, .095, color=colors[1], lw=0))
        ax.text(0, y - .043, left, va="top", color=colors[0])
        ax.text(1, y - .043, right, ha="right", va="top", color=right_color)
    ax.text(0, .015, "Abstentions reflect missing source evidence.\nUntested instances have no result on this pathway.",
            va="bottom", linespacing=1.35, fontsize=9.5, color=MUTED)


def concordance(ax, elbow, matched):
    for y, label, count, color in [
        (.74, "Recovered instance in the projection", elbow["projected_and_matched"], BLUE),
        (.36, "All satisfied roles fit within the set", elbow["matched_with_observed_used_roles_contained"], GREEN),
    ]:
        ax.text(0, y + .15, label, weight="bold")
        ax.text(1, y + .15, f"{count}/{matched}", weight="bold", ha="right", color=color)
        for i in range(matched):
            ax.add_patch(Rectangle((i / matched + .004, y), 1 / matched - .008, .095,
                                   facecolor=color if i < count else "white",
                                   edgecolor=color, lw=.85))
    ax.text(0, .015, "Each block represents one recovered instance.\nNeither comparison tested a smaller reporting set.",
            va="bottom", linespacing=1.35, fontsize=9.5, color=MUTED)


def coverage(report, knees, reuse, output):
    fig = plt.figure(figsize=(10.4, 7.9))
    top = report["curves"]["candidate-projection"]
    summary = reuse["summary"]
    elbow, = [r for r in reuse["portfolios"] if r["role_count"] == 7]
    panel_title(fig, .028, .953, "A", "Conditional projection by role count")
    panel_title(fig, .534, .953, "B", "Conditional projection by reporting burden")
    fig.text(.5, .907, "Coverage counts a question when at least one instance has a complete candidate pathway (221 questions).",
             ha="center", color=MUTED, fontsize=10)
    for x, metric, unit, xlabel in [
        (.099, "field-count", "roles", "Number of reporting roles"),
        (.599, "reporting-burden", "units", "Illustrative burden units"),
    ]:
        ax = fig.add_axes([x, .56, .363, .267])
        point, = knees[metric]["uniform"]["any_instance"]["candidate_points"]
        curve = top[metric]["uniform"]["bundle-heuristic"]
        row, = [r for r in curve if r["budget"] == point["budget"]]
        expected = elbow["role_count" if metric == "field-count" else "burden"]
        if (row["budget"] != expected or row["fields"] != point["fields"]
                or row["any_sq"] != elbow["projection"]["any_sq"]
                or row["sqis"] != elbow["projection"]["sqis"]):
            raise ValueError("Knee and frozen evidence disagree")
        projection(ax, top[metric], point, unit, xlabel)
    fig.legend(*fig.axes[0].get_legend_handles_labels(), ncols=4, loc="center",
               bbox_to_anchor=(.5, .868), frameon=False, fontsize=9.5, handlelength=3.1)
    fig.text(.5, .447, "Score compression and midpoint imputation of missing ratings can explain the near overlap of the curves.\n"
             "Knees use uniform weights. Assumed costs are two units per linkage role and one per other role.",
             ha="center", va="center", color=MUTED, linespacing=1.45, fontsize=9.5)
    fig.add_artist(plt.Line2D([.028, .972], [.396, .396], color="#bfcdd6", lw=1))
    panel_title(fig, .028, .352, "C", "Demonstrated synthetic answerability")
    panel_title(fig, .534, .352, "D", "Seven-role elbow among 14 recoveries")
    c = fig.add_axes([.03, .028, .428, .28])
    d = fig.add_axes([.535, .028, .428, .28])
    c.set_axis_off()
    d.set_axis_off()
    outcomes(c, summary)
    concordance(d, elbow, summary["matched"])
    save(fig, output, "coverage-versus-burden")


def render_publication(report, knees, output):
    path = "review/terroir/reuse-assessment.json"
    with (ROOT / "papers/companion-evidence.tsv").open() as stream:
        pin, = [r for r in csv.DictReader(stream, delimiter="\t") if r["path"] == path]
    raw = (ROOT / path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin["sha256"]:
        raise ValueError("Reuse assessment differs from the pinned scientific handoff")
    reuse = json.loads(raw)
    s = reuse["summary"]
    if (s["sqi"] != report["catalog_sqi"] or s["sq"] != report["catalog_sq"]
            or s["attempted"] + s["untested"] != s["sqi"]
            or s["matched"] + s["abstained"] != s["attempted"]):
        raise ValueError("Catalog and selected denominators disagree")
    rows = report["question_counts"]
    if len(rows) != s["sq"] or sum(len(r["sqis"]) for r in rows) != s["sqi"]:
        raise ValueError("Figure 1 must include every question and instance")
    ranked = [(r["field"], len(set(r["candidate_sq"]))) for r in report["field_support"]]
    with (ROOT / "review/requirements/candidate-field-support.tsv").open() as stream:
        reference = [(r["element_id"], int(r["distinct_sq"])) for r in csv.DictReader(stream, delimiter="\t")]
    if ranked != reference or set(report["candidate_shortlist"]["fields"]) != {k for k, _ in ranked[:5]}:
        raise ValueError("Figure 2 incidence ranking or shortlist changed")
    output.mkdir(parents=True, exist_ok=True)
    with plt.rc_context({"font.size": 10, "font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "text.color": INK, "axes.labelcolor": INK, "axes.labelpad": 7,
                         "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelsize": 9.5,
                         "axes.unicode_minus": False}):
        counts(report, output)
        support(report, output)
        coverage(report, knees, reuse, output)
