"""Draw the chart from the job-group table.

Usage: python -I src/chart.py <output_dir>
"""
import json, logging, os, sys, textwrap
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

TEXT, SECONDARY, GRID = "#191919", "#666666", "#e6e6e6"
OBSERVED, THEORY, WORKERS = "#257de0", "#a8c9f2", "#c9c9c9"
BAR_HEIGHT = 0.62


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


def draw(out_dir):
    groups = pd.read_csv(f"{out_dir}/india_ai_exposure_by_job_group.csv")
    groups = groups.sort_values("workers_millions", ascending=False).reset_index(drop=True)
    with open(f"{out_dir}/headline.json") as f:
        headline = json.load(f)
    year = headline["employment_year"]

    fig = plt.figure(figsize=(12, 9.6), dpi=200, facecolor="white")
    grid = fig.add_gridspec(1, 2, width_ratios=[1.0, 3.2], left=0.30, right=0.965, top=0.80, bottom=0.15, wspace=0.10)
    workers_ax = fig.add_subplot(grid[0])
    tasks_ax = fig.add_subplot(grid[1], sharey=workers_ax)
    group_rows = np.arange(len(groups))   # one row per job group
    total_row = len(groups) + 0.7         # summary row, set apart from the groups
    rows = list(group_rows) + [total_row]

    # Left panel: number of workers
    workers_ax.barh(group_rows, groups.workers_millions, height=BAR_HEIGHT, color=WORKERS, zorder=2)
    for row, millions in zip(group_rows, groups.workers_millions):
        label = f"{millions:.0f}M" if millions >= 10 else f"{millions:.1f}M"
        workers_ax.text(millions + 4, row, label, va="center", ha="left", fontsize=9.5, color=TEXT)
    workers_ax.text(4, total_row, f"{headline['workers_millions']:.0f}M", va="center", ha="left",
                    fontsize=9.5, color=TEXT, fontweight="bold")
    workers_ax.set_xlim(0, 260)
    workers_ax.set_xticks([])
    workers_ax.set_title("Workers (millions)", fontsize=10.5, color=SECONDARY, loc="left", pad=8)

    # Right panel: theoretical capability (light) with observed exposure (dark) on top
    theory = list(groups.theoretical_capability_pct) + [headline["india_theoretical_pct"]]
    observed = list(groups.observed_exposure_pct) + [headline["india_observed_pct"]]
    tasks_ax.barh(rows, theory, height=BAR_HEIGHT, color=THEORY, zorder=2,
                  label="What AI could speed up (theoretical capability)")
    tasks_ax.barh(rows, observed, height=BAR_HEIGHT, color=OBSERVED, zorder=3,
                  label="What AI is already being used for (observed exposure)")
    for row, could, used in zip(rows, theory, observed):
        weight = "bold" if row == total_row else "normal"
        tasks_ax.text(could + 1.0, row, f"{could:.0f}%", va="center", ha="left", fontsize=9.5,
                      color=SECONDARY, fontweight=weight)
        label = f"{used:.0f}%" if used >= 0.95 else "<1%"
        if could - used > 9:  # room for the label inside the light bar
            tasks_ax.text(used + 1.0, row, label, va="center", ha="left", fontsize=9.5, color=TEXT, fontweight=weight)
        else:
            tasks_ax.text(could + 6.5, row, f"({label} used)", va="center", ha="left", fontsize=9.5, color=TEXT)
    tasks_ax.set_xlim(0, 100)
    tasks_ax.set_xticks([0, 25, 50, 75, 100])
    tasks_ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=9.5, color=SECONDARY)
    tasks_ax.xaxis.grid(True, color=GRID, lw=0.8, zorder=0)
    tasks_ax.set_axisbelow(True)
    tasks_ax.set_title("Share of the job's tasks", fontsize=10.5, color=SECONDARY, loc="left", pad=8)

    workers_ax.set_yticks(rows)
    workers_ax.set_yticklabels(list(groups.job_group) + ["All Indian workers"], fontsize=10.5, color=TEXT)
    workers_ax.get_yticklabels()[-1].set_fontweight("bold")
    workers_ax.set_ylim(total_row + 0.6, -0.6)
    for ax in (workers_ax, tasks_ax):
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(length=0)
        ax.axhline(len(groups) - 0.15, color="#bdbdbd", lw=0.8, xmin=0, xmax=1)
    plt.setp(tasks_ax.get_yticklabels(), visible=False)

    fig.text(0.03, 0.955, "India: what AI could do versus what it is used for, by type of job",
             fontsize=17, fontweight="bold", color=TEXT, ha="left")
    fig.text(0.03, 0.918, f"Job groups sorted by number of workers, {year}. An estimate: US task definitions and global "
             "Claude usage, mapped onto India's workforce.", fontsize=10, color=SECONDARY, ha="left")
    handles, labels = tasks_ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.025, 0.895), ncol=2, frameon=False, fontsize=10,
               handlelength=1.2, handleheight=0.9, columnspacing=2.0, labelcolor=TEXT)
    note = (
        f"Sources: workers from ILOSTAT (India labour force survey, ISCO-08 two-digit job groups, {year}). "
        "Theoretical capability from Eloundou et al. (2023): the share of tasks a language model, with tools, could "
        "make at least twice as fast. Observed exposure from Anthropic's Economic Index (labor market impacts data, "
        "based on Claude usage). US occupations are mapped to Indian job groups with an approximate hand-built "
        "mapping. Indian farmers are treated as half US farm managers and half US farmworkers. Shop and market sales "
        "is the least certain row: it is scored from US cashiers and retail salespeople. Claude usage only, so real "
        "AI use is higher. An independent estimate, not an official Anthropic chart."
    )
    fig.text(0.03, 0.018, textwrap.fill(note, 150), fontsize=8, color=SECONDARY, ha="left", va="bottom", linespacing=1.45)
    path = f"{out_dir}/india_ai_exposure_chart.png"
    fig.savefig(path, facecolor="white", metadata={"Software": None})
    plt.close(fig)
    return path


if __name__ == "__main__":
    use_fonts()
    print("saved", draw(sys.argv[1]))
