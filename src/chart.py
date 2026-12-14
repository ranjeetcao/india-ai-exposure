"""Draw the charts from the tables in the output directory.

Usage: python -I src/chart.py <output_dir> [exposure|usage]

exposure (the default) draws the bar chart from the job-group table.
usage draws the chart of measured usage in India from the provider tables.
"""
import json, logging, os, sys, textwrap
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # so the import below works under python -I
from stamp import rounded
from usage import OTHER_ACTIVITIES, percent

TEXT, SECONDARY, GRID = "#191919", "#666666", "#e6e6e6"
OBSERVED, THEORY, WORKERS = "#257de0", "#a8c9f2", "#c9c9c9"
BAR_HEIGHT = 0.62
THEORY_LABEL = "Theoretical exposure: share of tasks AI could speed up"
OBSERVED_LABEL = "Claude-derived proxy: Anthropic's observed exposure score"
TASKS_TITLE = "Scores of the matching US occupations"   # what every percentage on the chart is
CREDIT = "github.com/ranjeetcao/india-ai-exposure"       # so a chart shared on its own can be traced
ALL_WORKERS = "All workers"
OUTSIDE_FARMING = "Workers outside farming"

# The usage chart gives each provider one colour. The two were checked together for colour-blind
# separation; orange is light, so every bar carries its value.
CLAUDE, CHATGPT = OBSERVED, "#f47230"
USAGE_ACTIVITIES = 10   # work activities shown for each platform, its largest first
NOT_MEASURED = "Neither counts how many Indian workers use AI"

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts")


def use_fonts():
    """Draw in Inter, which ships with this repository, so the charts look the same on every machine."""
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    for weight in ("Regular", "Bold"):
        fm.fontManager.addfont(os.path.join(FONT_DIR, f"Inter-{weight}.otf"))
    plt.rcParams["font.family"] = ["Inter", "DejaVu Sans"]


def load(out_dir):
    """The job-group table, largest group first, and the headline numbers."""
    groups = pd.read_csv(f"{out_dir}/india_ai_exposure_by_job_group.csv")
    groups = groups.sort_values("workers_millions", ascending=False).reset_index(drop=True)
    with open(f"{out_dir}/headline.json") as f:
        return groups, json.load(f)


def footnote(fig, note):
    """The small print at the foot of a chart, ending with where the chart comes from."""
    fig.text(0.03, 0.022, textwrap.fill(note, 150, break_on_hyphens=False) + "\n" + CREDIT, fontsize=8,
             color=SECONDARY, ha="left", va="bottom", linespacing=1.45)


def millions_label(millions):
    return f"{millions:.0f}M" if millions >= 10 else f"{millions:.1f}M"


def source_note():
    return (
        "Theoretical exposure: Eloundou et al. (2023), the share of tasks a language model with tools could make at "
        "least twice as fast. Claude-derived proxy: Anthropic's observed exposure score, from Claude usage that is "
        "not specific to India. The farming rows rest on an assumption about US farm occupations, and shop and "
        "market sales is likely overstated. Worker counts: survey shares scaled to the ILO's modelled total. "
        "Independent analysis, not an Anthropic chart."
    )


def draw_bars(out_dir):
    groups, headline = load(out_dir)
    year = headline["employment_year"]

    fig = plt.figure(figsize=(12, 9.6), dpi=200, facecolor="white")
    grid = fig.add_gridspec(1, 2, width_ratios=[1.0, 3.2], left=0.30, right=0.965, top=0.80, bottom=0.165, wspace=0.10)
    workers_ax = fig.add_subplot(grid[0])
    tasks_ax = fig.add_subplot(grid[1], sharey=workers_ax)
    group_rows = np.arange(len(groups))   # one row per job group
    summary_rows = [len(groups) + 0.7, len(groups) + 1.7]   # two summary rows, set apart from the groups
    summaries = [(ALL_WORKERS, headline["workers_millions"], headline["india_theoretical_pct"],
                  headline["india_observed_pct"]),
                 (OUTSIDE_FARMING, headline["outside_farming_workers_millions"],
                  headline["outside_farming_theoretical_pct"], headline["outside_farming_observed_pct"])]
    rows = list(group_rows) + summary_rows

    # Left panel: number of workers
    workers_ax.barh(group_rows, groups.workers_millions, height=BAR_HEIGHT, color=WORKERS, zorder=2)
    gap = groups.workers_millions.max() * 0.02
    for row, millions in zip(group_rows, groups.workers_millions):
        workers_ax.text(millions + gap, row, millions_label(millions), va="center", ha="left", fontsize=9.5, color=TEXT)
    for row, (_, millions, _, _) in zip(summary_rows, summaries):
        workers_ax.text(gap, row, f"{millions:.0f}M", va="center", ha="left", fontsize=9.5, color=TEXT,
                        fontweight="bold")
    workers_ax.set_xlim(0, groups.workers_millions.max() * 1.32)   # room for the count beside the longest bar
    workers_ax.set_xticks([])
    workers_ax.set_title("Workers (millions)", fontsize=10.5, color=SECONDARY, loc="left", pad=8)

    # Right panel: theoretical capability (light) with observed exposure (dark) on top
    theory = list(groups.theoretical_capability_pct) + [could for _, _, could, _ in summaries]
    observed = list(groups.observed_exposure_pct) + [used for _, _, _, used in summaries]
    tasks_ax.barh(rows, theory, height=BAR_HEIGHT, color=THEORY, zorder=2, label=THEORY_LABEL)
    tasks_ax.barh(rows, observed, height=BAR_HEIGHT, color=OBSERVED, zorder=3, label=OBSERVED_LABEL)
    for row, could, used in zip(rows, theory, observed):
        weight = "bold" if row in summary_rows else "normal"
        tasks_ax.text(could + 1.0, row, f"{rounded(could)}%", va="center", ha="left", fontsize=9.5,
                      color=SECONDARY, fontweight=weight)
        label = f"{rounded(used)}%" if used >= 0.95 else "<1%"
        if could - used > 9:  # room for the label inside the light bar
            tasks_ax.text(used + 1.0, row, label, va="center", ha="left", fontsize=9.5, color=TEXT, fontweight=weight)
        else:
            tasks_ax.text(could + 6.5, row, f"({label} proxy)", va="center", ha="left", fontsize=9.5, color=TEXT)
    tasks_ax.set_xlim(0, 100)
    tasks_ax.set_xticks([0, 25, 50, 75, 100])
    tasks_ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=9.5, color=SECONDARY)
    tasks_ax.xaxis.grid(True, color=GRID, lw=0.8, zorder=0)
    tasks_ax.set_axisbelow(True)
    tasks_ax.set_title(TASKS_TITLE, fontsize=10.5, color=SECONDARY, loc="left", pad=8)

    workers_ax.set_yticks(rows)
    workers_ax.set_yticklabels(list(groups.job_group) + [name for name, _, _, _ in summaries], fontsize=10.5,
                               color=TEXT)
    for label in workers_ax.get_yticklabels()[-len(summaries):]:
        label.set_fontweight("bold")
    workers_ax.set_ylim(summary_rows[-1] + 0.6, -0.6)
    for ax in (workers_ax, tasks_ax):
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(length=0)
        ax.axhline(len(groups) - 0.15, color="#bdbdbd", lw=0.8, xmin=0, xmax=1)
    plt.setp(tasks_ax.get_yticklabels(), visible=False)

    fig.text(0.03, 0.955, "India: the jobs most exposed to AI employ few workers",
             fontsize=17, fontweight="bold", color=TEXT, ha="left")
    fig.text(0.03, 0.918, f"US occupation scores applied to India's {year} workforce. Job groups are sorted by number "
             "of workers. AI use in India is not measured.", fontsize=10, color=SECONDARY, ha="left")
    handles, labels = tasks_ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.025, 0.895), ncol=2, frameon=False, fontsize=10,
               handlelength=1.2, handleheight=0.9, columnspacing=2.0, labelcolor=TEXT)
    footnote(fig, source_note())
    path = f"{out_dir}/india_ai_exposure_chart.png"
    fig.savefig(path, facecolor="white", metadata={"Software": None})
    plt.close(fig)
    return path


def usage_note(summary):
    names = summary["datasets"]
    return (
        "Each panel shows shares of that platform's own usage in India, as the company publishes them. The two are "
        "not on a common scale: Claude's are of all usage and ChatGPT's of work-related consumer messages only, so "
        f"compare the order, not the percentages. {NOT_MEASURED}. Each company classifies its own usage with its own "
        f"model. Sources: {names['anthropic']['dataset']}; {names['openai']['dataset']}; {names['google']['dataset']}; "
        f"activity names from the {names['onet']['dataset'].split(',')[0]}. Independent analysis, not endorsed by any "
        "of them."
    )


def listed(items):
    """'A 12.3%, B 4.5% and C 0.7%'"""
    parts = [f"{item['name']} {percent(item['pct'])}" for item in items]
    return ", ".join(parts[:-1]) + " and " + parts[-1] if len(parts) > 1 else parts[0]


def draw_usage(out_dir):
    """Measured usage in India: each platform's largest work activities, in its own panel on its own scale."""
    activities = pd.read_csv(f"{out_dir}/india_usage_by_work_activity.csv")
    with open(f"{out_dir}/usage_summary.json") as f:
        summary = json.load(f)
    claude, chatgpt, google = summary["claude"], summary["chatgpt"], summary["google"]
    activities = activities[activities.activity_id != OTHER_ACTIVITIES]

    fig = plt.figure(figsize=(12, 8.6), dpi=200, facecolor="white")
    panels = [
        (fig.add_axes([0.235, 0.385, 0.215, 0.395]), "claude_pct", CLAUDE,
         f"Claude, {claude['period']}\nshare of all its usage in India"),
        (fig.add_axes([0.705, 0.385, 0.215, 0.395]), "chatgpt_pct", CHATGPT,
         f"ChatGPT, {chatgpt['period']}\nshare of its work-related consumer messages"),
    ]
    for ax, column, colour, title in panels:
        top = activities.dropna(subset=[column]).sort_values(column, ascending=False).head(USAGE_ACTIVITIES)
        rows, values = np.arange(len(top)), top[column].to_numpy()
        limit = 5 * np.ceil(values.max() * 1.12 / 5)
        ax.barh(rows, values, height=BAR_HEIGHT, color=colour, zorder=2)
        for row, value in zip(rows, values):
            ax.text(value + limit * 0.015, row, percent(value), va="center", ha="left", fontsize=9, color=TEXT)
        ax.set_yticks(rows)
        ax.set_yticklabels([textwrap.fill(name, 32) for name in top.work_activity], fontsize=9.5, color=TEXT,
                           linespacing=1.1)
        ax.set_ylim(len(top) - 0.4, -0.6)
        ax.set_xlim(0, limit)
        ticks = list(range(0, int(limit) + 1, 5))
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{tick}%" for tick in ticks], fontsize=9.5, color=SECONDARY)
        ax.xaxis.grid(True, color=GRID, lw=0.8, zorder=0)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title(title, fontsize=10.5, color=SECONDARY, loc="left", pad=8, linespacing=1.35)

    fig.text(0.03, 0.945, "India: what Claude and ChatGPT are used for",
             fontsize=17, fontweight="bold", color=TEXT, ha="left")
    fig.text(0.03, 0.895, f"The {USAGE_ACTIVITIES} largest work activities on each platform, from the usage data each "
             f"company publishes. The two panels have different bases.\n{NOT_MEASURED}.",
             fontsize=10, color=SECONDARY, ha="left", va="center", linespacing=1.5)
    groups = (
        f"By occupation group, Claude's India usage is led by {listed(claude['top_occupation_groups'])}. About "
        f"{claude['work_pct']:.0f}% of it is for work. Google ({google['period']}, Gemini app and AI Mode) publishes "
        f"only India's top {len(google['top_occupation_groups'])} groups, which are narrower than Claude's: "
        f"{listed(google['top_occupation_groups'])}."
    )
    fig.text(0.03, 0.295, textwrap.fill(groups, 125), fontsize=10, color=TEXT, ha="left", va="top", linespacing=1.5)
    footnote(fig, usage_note(summary))
    path = f"{out_dir}/india_ai_usage_chart.png"
    fig.savefig(path, facecolor="white", metadata={"Software": None})
    plt.close(fig)
    return path


if __name__ == "__main__":
    use_fonts()
    what = sys.argv[2] if len(sys.argv) > 2 else "exposure"
    if what not in ("exposure", "usage"):
        sys.exit(f"chart.py: unknown chart set {what!r}; use exposure or usage")
    for draw in ([draw_bars] if what == "exposure" else [draw_usage]):
        print("saved", draw(sys.argv[1]))
