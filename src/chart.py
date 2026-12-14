"""Draw the charts from the tables in the output directory.

Usage: python -I src/chart.py <output_dir> [exposure|usage]

exposure (the default) draws the bar chart and the radar chart from the job-group table.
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
from stamp import whole
from usage import OTHER_ACTIVITIES, percent

TEXT, SECONDARY, GRID = "#191919", "#666666", "#e6e6e6"
OBSERVED, THEORY, WORKERS = "#257de0", "#a8c9f2", "#c9c9c9"
THEORY_EDGE, OBSERVED_EDGE = "#6ea6ea", "#1b5fb0"   # outlines of the radar's two areas
BAR_HEIGHT = 0.62
THEORY_LABEL = "Theoretical exposure: share of tasks AI could speed up"
OBSERVED_LABEL = "Claude-derived proxy: Anthropic's observed exposure score"
TASKS_TITLE = "Scores of the matching US occupations"   # what every percentage on both charts is
ALL_WORKERS = "All workers"
OUTSIDE_FARMING = "Workers outside farming"

# The usage chart gives each provider one colour wherever it appears. The three were checked
# together for colour-blind separation; orange and green are light, so every bar carries its value.
CLAUDE, CHATGPT, GOOGLE = OBSERVED, "#f47230", "#00b894"
USAGE_ACTIVITIES = 15   # work activities shown, largest share on either platform first
USAGE_GROUPS = 6        # Claude occupation groups shown
NOT_MEASURED = "None of them counts how many Indian workers use AI"

# Spokes of the radar chart, clockwise from the top, in ISCO-08 occupational order:
# managers and professionals first, then clerical, service, farm, trade and elementary work.
RADAR_ORDER = [
    "Managers",
    "Business, finance and admin professionals",
    "IT professionals and technicians",
    "Engineers, scientists and technicians",
    "Health workers",
    "Teachers",
    "Legal, social, cultural and media",
    "Clerks and back-office staff",
    "Shop and market sales",
    "Personal services, care and security",
    "Farmers and farm labourers",
    "Building trades",
    "Metal, machinery and electrical trades",
    "Garment, food and handicraft trades",
    "Machine operators and assemblers",
    "Drivers and vehicle operators",
    "Labourers: construction, factory, transport",
    "Cleaners, helpers and street workers",
]


def use_fonts():
    """Use Inter when it is installed, otherwise matplotlib's bundled DejaVu Sans."""
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    if os.environ.get("CHART_FONT", "Inter") != "Inter":
        plt.rcParams["font.family"] = ["DejaVu Sans"]
        return
    for path in fm.findSystemFonts():
        if "Inter" in os.path.basename(path):
            try:
                fm.fontManager.addfont(path)
            except Exception:
                pass
    plt.rcParams["font.family"] = ["Inter", "DejaVu Sans"]
    if not any(font.name == "Inter" for font in fm.fontManager.ttflist):
        print("chart.py: Inter is not installed, so the charts are drawn in DejaVu Sans and will not match "
              "the published images. Install Inter (https://rsms.me/inter/) before committing them.", file=sys.stderr)


def load(out_dir):
    """The job-group table, largest group first, and the headline numbers."""
    groups = pd.read_csv(f"{out_dir}/india_ai_exposure_by_job_group.csv")
    groups = groups.sort_values("workers_millions", ascending=False).reset_index(drop=True)
    with open(f"{out_dir}/headline.json") as f:
        return groups, json.load(f)


def millions_label(millions):
    return f"{millions:.0f}M" if millions >= 10 else f"{millions:.1f}M"


def source_note(year):
    return (
        "Exploratory: US occupation scores applied to India's workforce. They do not measure AI use in India. "
        f"Workers: survey shares scaled to the ILO's modelled total for {year}. Theoretical exposure from Eloundou "
        "et al. (2023): the share of tasks a language model with tools could make at least twice as fast. "
        "Claude-derived proxy from Anthropic's observed exposure: Claude usage only, not a lower bound on AI use in "
        "India. US occupations are matched to Indian job groups by an approximate, unvalidated mapping. Farmers are "
        "scored as half US farm managers, half US farmworkers. Shop and market sales is the least certain row: "
        "scored from US cashiers and retail sales staff, it is likely overstated. Independent analysis, not an "
        "Anthropic chart."
    )


def draw_bars(out_dir):
    groups, headline = load(out_dir)
    year = headline["employment_year"]

    fig = plt.figure(figsize=(12, 9.6), dpi=200, facecolor="white")
    grid = fig.add_gridspec(1, 2, width_ratios=[1.0, 3.2], left=0.30, right=0.965, top=0.80, bottom=0.15, wspace=0.10)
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
        tasks_ax.text(could + 1.0, row, f"{whole(could)}%", va="center", ha="left", fontsize=9.5,
                      color=SECONDARY, fontweight=weight)
        label = f"{whole(used)}%" if used >= 0.95 else "<1%"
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

    fig.text(0.03, 0.955, "India: theoretical and Claude-derived exposure scores",
             fontsize=17, fontweight="bold", color=TEXT, ha="left")
    fig.text(0.03, 0.918, f"Job groups sorted by number of workers, {year}. US occupation scores applied to India's "
             "workforce; AI use in India is not measured.", fontsize=10, color=SECONDARY, ha="left")
    handles, labels = tasks_ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.025, 0.895), ncol=2, frameon=False, fontsize=10,
               handlelength=1.2, handleheight=0.9, columnspacing=2.0, labelcolor=TEXT)
    fig.text(0.03, 0.018, textwrap.fill(source_note(year), 150), fontsize=8, color=SECONDARY, ha="left", va="bottom", linespacing=1.45)
    path = f"{out_dir}/india_ai_exposure_chart.png"
    fig.savefig(path, facecolor="white", metadata={"Software": None})
    plt.close(fig)
    return path


def draw_radar(out_dir):
    """The same figures as a radar chart: one spoke per job group, whatever its size."""
    groups, headline = load(out_dir)
    if set(groups.job_group) != set(RADAR_ORDER):
        raise ValueError(f"radar order and job groups differ: {sorted(set(groups.job_group) ^ set(RADAR_ORDER))}")
    groups = groups.set_index("job_group").loc[RADAR_ORDER]
    year = headline["employment_year"]
    angles = np.linspace(0, 2 * np.pi, len(groups), endpoint=False)

    fig = plt.figure(figsize=(12, 11.6), dpi=200, facecolor="white")
    width = 0.60
    ax = fig.add_axes([(1 - width) / 2, 0.155, width, width * 12 / 11.6], projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)

    def area(values, fill, edge, alpha, zorder):
        ax.fill(angles, values, color=fill, alpha=alpha, lw=0, zorder=zorder)
        ax.plot(np.append(angles, angles[0]), np.append(values, values[0]), color=edge, lw=1.3,
                marker="o", markersize=4.5, markerfacecolor=edge, markeredgecolor="white", markeredgewidth=0.7,
                zorder=zorder + 1, clip_on=False)

    theory = groups.theoretical_capability_pct.values
    area(theory, THEORY, THEORY_EDGE, 0.75, 2)
    area(groups.observed_exposure_pct.values, OBSERVED, OBSERVED_EDGE, 0.9, 4)

    ax.set_ylim(0, 100)
    rings = [25, 50, 75, 100]
    ax.set_yticks(rings)
    ax.set_yticklabels([])
    # Label the rings in the gap between the two neighbouring spokes with the least drawn in it.
    emptiest = np.argmin(np.maximum(theory, np.roll(theory, -1)))
    for ring in rings:
        ax.text(angles[emptiest] + np.pi / len(groups), ring, f"{ring}%", ha="center", va="center", fontsize=8.5,
                color=SECONDARY, zorder=6, bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
    ax.set_xticks(angles)
    ax.set_xticklabels([])
    ax.grid(color=GRID, lw=0.8)
    ax.spines["polar"].set_color("#bdbdbd")
    ax.set_axisbelow(True)

    for angle, (name, group) in zip(angles, groups.iterrows()):
        across, up = np.sin(angle), np.cos(angle)   # where the spoke points on the page
        # The no-break space keeps the worker count on the same line as the word before it.
        label = textwrap.fill(f"{name}\u00a0({millions_label(group.workers_millions)})", 26)
        ax.text(angle, 106, label, fontsize=10, color=TEXT, linespacing=1.3,
                ha="center" if abs(across) < 0.2 else ("left" if across > 0 else "right"),
                va="bottom" if up > 0.9 else ("top" if up < -0.9 else "center"))

    fig.text(0.03, 0.962, "India: theoretical and Claude-derived exposure scores",
             fontsize=17, fontweight="bold", color=TEXT, ha="left")
    fig.text(0.03, 0.918,
             f"{TASKS_TITLE}, with millions of workers ({year}) in brackets. Every spoke is one job group, "
             "whatever its size.\n"
             f"{ALL_WORKERS}: theoretical exposure {whole(headline['india_theoretical_pct'])}%, "
             f"Claude-derived proxy {whole(headline['india_observed_pct'])}%. AI use in India is not measured.",
             fontsize=10, color=SECONDARY, ha="left", va="center", linespacing=1.5)
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=THEORY), plt.Rectangle((0, 0), 1, 1, color=OBSERVED)],
               [THEORY_LABEL, OBSERVED_LABEL], loc="upper left", bbox_to_anchor=(0.025, 0.89), ncol=2, frameon=False,
               fontsize=10, handlelength=1.2, handleheight=0.9, columnspacing=2.0, labelcolor=TEXT)
    fig.text(0.03, 0.015, textwrap.fill(source_note(year), 150), fontsize=8, color=SECONDARY, ha="left", va="bottom",
             linespacing=1.45)
    path = f"{out_dir}/india_ai_exposure_radar.png"
    fig.savefig(path, facecolor="white", metadata={"Software": None})
    plt.close(fig)
    return path


def usage_note(summary):
    names = summary["datasets"]
    return (
        "Shares of each platform's own usage in India, as each company publishes them. They have different bases and "
        "are not on a common scale: Claude is all usage (work, personal and coursework), ChatGPT is work-related "
        "consumer messages, and Google publishes only its top occupation groups, which are narrower than Claude's. "
        f"{NOT_MEASURED}. An activity or group a company does not publish is missing, not zero. Each company "
        f"classifies its own usage with its own model. Sources: {names['anthropic']['dataset']}; "
        f"{names['openai']['dataset']}; {names['google']['dataset']}; activity names from the "
        f"{names['onet']['dataset'].split(',')[0]}. An independent analysis, not endorsed by any of them."
    )


def draw_usage(out_dir):
    """Measured usage in India: Claude and ChatGPT by work activity, Claude and Google by occupation group."""
    activities = pd.read_csv(f"{out_dir}/india_usage_by_work_activity.csv")
    groups = pd.read_csv(f"{out_dir}/india_usage_by_occupation_group.csv")
    with open(f"{out_dir}/usage_summary.json") as f:
        summary = json.load(f)
    claude, chatgpt, google = summary["claude"], summary["chatgpt"], summary["google"]
    activities = activities[activities.activity_id != OTHER_ACTIVITIES]
    activities = activities.head(USAGE_ACTIVITIES).reset_index(drop=True)
    claude_groups = groups[groups.provider == "anthropic"].head(USAGE_GROUPS).reset_index(drop=True)
    google_groups = groups[groups.provider == "google"].reset_index(drop=True)

    fig = plt.figure(figsize=(12, 12.8), dpi=200, facecolor="white")
    activity_ax = fig.add_axes([0.40, 0.375, 0.545, 0.455])
    # The two lower panels give every row the same height, so the shorter Google panel ends higher up.
    lower_top, row_height = 0.295, 0.0285
    claude_height = row_height * (len(claude_groups) + 0.2)
    google_height = row_height * (len(google_groups) + 0.2)
    claude_ax = fig.add_axes([0.27, lower_top - claude_height, 0.27, claude_height])
    google_ax = fig.add_axes([0.715, lower_top - google_height, 0.23, google_height])

    def bars(ax, rows, values, colour, height, limit):
        """Horizontal bars with the value at the end of each; a missing value is said in words."""
        shown = [0 if pd.isna(v) else v for v in values]
        ax.barh(rows, shown, height=height, color=colour, zorder=2)
        for row, value in zip(rows, values):
            if pd.isna(value):
                ax.text(limit * 0.012, row, "not published", va="center", ha="left", fontsize=8.5, color=SECONDARY)
            else:
                ax.text(value + limit * 0.012, row, percent(value), va="center", ha="left", fontsize=9, color=TEXT)

    def finish(ax, labels, limit, step, wrap, title):
        ax.set_yticks(range(len(labels)))
        ax.set_yticklabels([textwrap.fill(label, wrap) for label in labels], fontsize=10, color=TEXT, linespacing=1.15)
        ax.set_ylim(len(labels) - 0.4, -0.6)
        ax.set_xlim(0, limit)
        ticks = list(range(0, int(limit) + 1, step))
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{tick}%" for tick in ticks], fontsize=9.5, color=SECONDARY)
        ax.xaxis.grid(True, color=GRID, lw=0.8, zorder=0)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title(title, fontsize=10.5, color=SECONDARY, loc="left", pad=8, linespacing=1.35)

    # Top panel: two bars per work activity, Claude above ChatGPT.
    rows = np.arange(len(activities))
    limit = 5 * np.ceil(np.nanmax(activities[["claude_pct", "chatgpt_pct"]].values) / 5)
    bars(activity_ax, rows - 0.185, activities.claude_pct, CLAUDE, 0.33, limit)
    bars(activity_ax, rows + 0.185, activities.chatgpt_pct, CHATGPT, 0.33, limit)
    finish(activity_ax, activities.work_activity, limit, 5, 56,
           "Work activities: share of each platform's own usage in India")

    # Bottom panels: each provider's occupation groups on its own scale.
    limit = 10 * np.ceil(claude_groups.pct.max() / 10)
    bars(claude_ax, np.arange(len(claude_groups)), claude_groups.pct, CLAUDE, BAR_HEIGHT, limit)
    finish(claude_ax, claude_groups.occupation_group, limit, 10, 30,
           "Claude: largest occupation groups\n(share of all Claude usage in India)")
    limit = 5 * np.ceil(google_groups.pct.max() / 5)
    bars(google_ax, np.arange(len(google_groups)), google_groups.pct, GOOGLE, BAR_HEIGHT, limit)
    finish(google_ax, google_groups.occupation_group, limit, 5, 24,
           f"Google: its top {len(google_groups)} occupation groups\n(narrower groups, Google's own measure)")

    fig.text(0.03, 0.965, "India: what Claude, ChatGPT and Google's AI are used for",
             fontsize=17, fontweight="bold", color=TEXT, ha="left")
    fig.text(0.03, 0.934, "Usage in India as published by each company. Each platform's shares are of its own usage, "
             "on its own basis.\n"
             f"{NOT_MEASURED}.", fontsize=10, color=SECONDARY, ha="left", va="center", linespacing=1.5)
    labels = [f"Claude, {claude['period']}: share of all usage (work, personal and coursework)",
              f"ChatGPT, {chatgpt['period']}: share of work-related consumer messages",
              f"Google (Gemini app and AI Mode), {google['period']}: top occupation groups only"]
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=colour) for colour in (CLAUDE, CHATGPT, GOOGLE)], labels,
               loc="upper left", bbox_to_anchor=(0.025, 0.912), ncol=1, frameon=False, fontsize=10,
               handlelength=1.2, handleheight=0.9, labelspacing=0.45, labelcolor=TEXT)
    fig.text(0.03, 0.015, textwrap.fill(usage_note(summary), 150), fontsize=8, color=SECONDARY, ha="left",
             va="bottom", linespacing=1.45)
    path = f"{out_dir}/india_ai_usage_chart.png"
    fig.savefig(path, facecolor="white", metadata={"Software": None})
    plt.close(fig)
    return path


if __name__ == "__main__":
    use_fonts()
    what = sys.argv[2] if len(sys.argv) > 2 else "exposure"
    if what not in ("exposure", "usage"):
        sys.exit(f"chart.py: unknown chart set {what!r}; use exposure or usage")
    for draw in ([draw_bars, draw_radar] if what == "exposure" else [draw_usage]):
        print("saved", draw(sys.argv[1]))
