"""Put the providers' India usage data side by side. Each keeps its own unit: nothing is summed.

Reads the extracts in <output_dir>/providers/ and writes
  india_usage_by_work_activity.csv     Claude and ChatGPT shares by O*NET work activity
  india_usage_by_occupation_group.csv  Claude's occupation groups and the groups Google publishes
  usage_summary.json                   periods, definitions and the figures quoted in the README
then updates the USAGE block in the README.

Usage: python -I src/usage.py <output_dir> <readme_path>
"""
import json, os, re, sys
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # so the import below works under python -I
from stamp import replace_block

OTHER_ACTIVITIES = "Other IWA"   # OpenAI's grouped category for activities too small to publish
OTHER_ACTIVITIES_NAME = "Other activities (grouped by OpenAI for privacy)"
CLAUDE_BASIS = "share of all Claude usage in India, including personal and coursework use"
CHATGPT_BASIS = "share of work-related consumer ChatGPT messages in India"
GOOGLE_BASIS = ("Google's published percentage share for the occupation group in India; top three groups only, "
                "at a finer level of the US classification than Claude's groups")
GOOGLE_TOP = (1, 2, 3)   # Google publishes a country's first, second and third occupation group
TOP = 3   # how many leading activities and groups the README names


def load(out_dir):
    """The four extracts, as text so that published values are never re-rounded by accident."""
    def read(provider, name="india_usage.csv"):
        return pd.read_csv(f"{out_dir}/providers/{provider}/{name}", dtype=str, keep_default_na=False)
    manifests = {}
    for provider in ("anthropic", "openai", "google", "onet"):
        with open(f"{out_dir}/providers/{provider}/manifest.json") as f:
            manifests[provider] = json.load(f)
    return {"claude": read("anthropic"), "chatgpt": read("openai"), "google": read("google"),
            "activities": read("onet", "iwa_reference.csv"), "manifests": manifests}


def claude_month(claude):
    """The latest month Anthropic publishes for India: (start, end) as ISO dates, end exclusive."""
    rows = claude[(claude.category_name == "onet") & (claude.metric_id == "pct")]
    if rows.empty:
        raise ValueError("the Claude extract has no work-activity rows")
    start = rows.date_start.max()
    return start, rows.loc[rows.date_start == start, "date_end"].iloc[0]


def chatgpt_quarter(chatgpt, month_start):
    """The quarter that contains Claude's month, or the latest quarter if OpenAI has not published it."""
    month = date.fromisoformat(month_start)
    containing = date(month.year, month.month - (month.month - 1) % 3, 1).isoformat()
    quarters = set(chatgpt.quarter)
    return containing if containing in quarters else max(quarters)


def work_activities(sources):
    """One row per work activity either provider publishes for India, largest share first."""
    claude, chatgpt = sources["claude"], sources["chatgpt"]
    month_start, _ = claude_month(claude)
    quarter = chatgpt_quarter(chatgpt, month_start)

    names = sources["activities"].rename(columns={"IWA ID": "activity_id", "IWA Title": "work_activity"})
    names = names[["activity_id", "work_activity"]]
    names.loc[len(names)] = [OTHER_ACTIVITIES, OTHER_ACTIVITIES_NAME]

    ours = claude[(claude.category_name == "onet") & (claude.hierarchy_level == "2") & (claude.metric_id == "pct")
                  & (claude.date_start == month_start)]
    ours = pd.DataFrame({"activity_id": ours.node_external_id, "claude_pct": pd.to_numeric(ours.value)})
    theirs = chatgpt[chatgpt.quarter == quarter]
    # OpenAI publishes fractions; show them as percentages like the other providers.
    theirs = pd.DataFrame({"activity_id": theirs.iwa_cleaned,
                           "chatgpt_pct": (pd.to_numeric(theirs.share_of_messages) * 100).round(3)})

    table = ours.merge(theirs, on="activity_id", how="outer").merge(names, on="activity_id", how="left")
    unnamed = table[table.work_activity.isna()].activity_id.tolist()
    if unnamed:
        raise ValueError(f"work activities missing from the O*NET reference: {unnamed}")
    table["work_activity"] = table.work_activity.str.rstrip(".")
    table["largest"] = table[["claude_pct", "chatgpt_pct"]].max(axis=1)
    table = table.sort_values(["largest", "activity_id"], ascending=[False, True]).reset_index(drop=True)
    return table[["activity_id", "work_activity", "claude_pct", "chatgpt_pct"]]


def occupation_groups(sources):
    """Claude's major occupation groups for its latest month, then the groups Google publishes."""
    claude, google = sources["claude"], sources["google"]
    month_start, _ = claude_month(claude)
    ours = claude[(claude.category_name == "soc_occupation") & (claude.hierarchy_level == "1")
                  & (claude.metric_id == "pct") & (claude.date_start == month_start)]
    ours = pd.DataFrame({"provider": "anthropic", "soc_code": ours.node_external_id + "-0000",
                         "occupation_group": ours.node_name, "pct": pd.to_numeric(ours.value),
                         "basis": CLAUDE_BASIS})
    theirs = google_occupation_groups(google)
    ours = ours.sort_values(["pct", "soc_code"], ascending=[False, True])
    theirs = theirs.sort_values(["pct", "soc_code"], ascending=[False, True])
    return pd.concat([ours, theirs]).reset_index(drop=True)


def google_occupation_groups(google):
    """Google's file has one row per country, with its top groups side by side. One row per group here.

    Google names the groups without codes, so soc_code is left empty. A group Google suppressed is skipped.
    """
    if len(google) != 1:
        raise ValueError(f"the Google extract should hold one row for India, found {len(google)}")
    country = google.iloc[0]
    rows = [{"provider": "google", "soc_code": "", "occupation_group": country[f"top_occupation_{n}"],
             "pct": float(country[f"top_occupation_{n}_pct"]), "basis": GOOGLE_BASIS}
            for n in GOOGLE_TOP if country[f"top_occupation_{n}"] != ""]
    if not rows:
        raise ValueError("the Google extract publishes no occupation group for India")
    if any(not 0 <= row["pct"] <= 100 for row in rows):
        raise ValueError("a Google occupation share is outside 0 to 100")
    return pd.DataFrame(rows)


def month_label(iso):
    return date.fromisoformat(iso).strftime("%B %Y")


def quarter_label(iso):
    start = date.fromisoformat(iso)
    end = date(start.year, start.month + 2, 1)
    return f"{start.strftime('%B')} to {end.strftime('%B %Y')}"


def google_label(period):
    """'2026-04-06 through 2026-04-19; ...' becomes '6 to 19 April 2026'."""
    found = re.match(r"(\d{4}-\d\d-\d\d) through (\d{4}-\d\d-\d\d)", period)
    if not found:
        raise ValueError(f"cannot read the Google period: {period!r}")
    start, end = (date.fromisoformat(d) for d in found.groups())
    if (start.year, start.month) == (end.year, end.month):
        return f"{start.day} to {end.day} {end.strftime('%B %Y')}"
    return f"{start.day} {start.strftime('%B %Y')} to {end.day} {end.strftime('%B %Y')}"


def percent(value):
    """12.85 becomes '12.9%': one decimal place, halves rounded up as a reader would expect."""
    return f"{Decimal(str(value)).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}%"


def leading(table, column, label):
    rows = table.dropna(subset=[column]).sort_values(column, ascending=False).head(TOP)
    return [{"name": name, "pct": float(pct)} for name, pct in zip(rows[label], rows[column])]


def summarise(sources, activities, groups):
    claude = sources["claude"]
    month_start, month_end = claude_month(claude)
    quarter = chatgpt_quarter(sources["chatgpt"], month_start)
    overall = claude[(claude.category_name == "overall") & (claude.date_start == month_start)]
    overall = {metric: float(value) for metric, value in zip(overall.metric_id, overall.value)}

    named = activities[activities.activity_id != OTHER_ACTIVITIES]
    both = named.dropna(subset=["claude_pct", "chatgpt_pct"])
    # Spearman rank correlation: do the two platforms rank the shared activities alike?
    # With only a handful of shared activities the figure means nothing, so it is left out.
    agreement = round(float(both.claude_pct.rank().corr(both.chatgpt_pct.rank())), 2) if len(both) >= 10 else None
    ours, theirs = groups[groups.provider == "anthropic"], groups[groups.provider == "google"]
    return {
        "claude": {"period": month_label(month_start), "date_start": month_start, "date_end": month_end,
                   "basis": CLAUDE_BASIS, "activities_published": int(named.claude_pct.notna().sum()),
                   "top_activities": leading(named, "claude_pct", "work_activity"),
                   "top_occupation_groups": leading(ours, "pct", "occupation_group"),
                   "work_pct": overall.get("use_case_work_pct"), "personal_pct": overall.get("use_case_personal_pct"),
                   "coursework_pct": overall.get("use_case_coursework_pct"),
                   "share_of_global_usage_pct": overall.get("usage_pct")},
        "chatgpt": {"period": quarter_label(quarter), "quarter": quarter, "basis": CHATGPT_BASIS,
                    "activities_published": int(named.chatgpt_pct.notna().sum()),
                    "top_activities": leading(named, "chatgpt_pct", "work_activity")},
        "google": {"period": google_label(sources["manifests"]["google"]["period"]), "basis": GOOGLE_BASIS,
                   "top_occupation_groups": leading(theirs, "pct", "occupation_group"),
                   "work_pct": float(sources["google"].work_share_pct.iloc[0])},
        "activities_published_by_both": len(both),
        "rank_agreement": agreement,
        "datasets": {provider: {"dataset": manifest["dataset"], "license": manifest["license"]}
                     for provider, manifest in sources["manifests"].items()},
    }


def listed(items, lower=False):
    """'a (1.0%), b (2.0%) and c (3.0%)'"""
    parts = [f"{item['name'].lower() if lower else item['name']} ({percent(item['pct'])})" for item in items]
    return ", ".join(parts[:-1]) + " and " + parts[-1] if len(parts) > 1 else parts[0]


def usage_block(summary):
    claude, chatgpt, google = summary["claude"], summary["chatgpt"], summary["google"]
    overlap = (f"Claude and ChatGPT both publish {summary['activities_published_by_both']} of the same work "
               "activities for India.")
    if summary["rank_agreement"] is not None:
        overlap += (f" The rank correlation between the two lists is {summary['rank_agreement']:.2f}, where 1 "
                    "would be the same order and 0 no relation.")
    return (
        f"**Measured usage in India** (Claude: {claude['period']}. ChatGPT: {chatgpt['period']}. "
        f"Google: {google['period']}.)\n\n"
        f"- **ChatGPT** ({chatgpt['basis']}): the largest work activities are "
        f"{listed(chatgpt['top_activities'], lower=True)}.\n"
        f"- **Claude** ({claude['basis']}): the largest work activities are "
        f"{listed(claude['top_activities'], lower=True)}. By occupation group, the largest are "
        f"{listed(claude['top_occupation_groups'])}. About {claude['work_pct']:.0f}% of Claude's India usage is "
        f"for work, {claude['personal_pct']:.0f}% is personal and {claude['coursework_pct']:.0f}% is coursework.\n"
        f"- **Google** (Gemini app and AI Mode) publishes only India's top {len(google['top_occupation_groups'])} "
        f"occupation groups, which are narrower groups than Claude's: {listed(google['top_occupation_groups'])}. "
        f"It classes about {google['work_pct']:.0f}% of its India conversations as work.\n\n"
        f"{overlap}\n\n"
        "These are shares of each platform's own usage. They are not on a common scale, and none of them counts "
        "how many Indian workers use AI."
    )


def build(out_dir):
    sources = load(out_dir)
    activities, groups = work_activities(sources), occupation_groups(sources)
    return activities, groups, summarise(sources, activities, groups)


def main(out_dir, readme_path):
    activities, groups, summary = build(out_dir)
    activities.to_csv(f"{out_dir}/india_usage_by_work_activity.csv", index=False)
    groups.to_csv(f"{out_dir}/india_usage_by_occupation_group.csv", index=False)
    with open(f"{out_dir}/usage_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")
    with open(readme_path) as f:
        text = f.read()
    with open(readme_path, "w") as f:
        f.write(replace_block(text, "USAGE", usage_block(summary)))
    print(f"usage: {len(activities)} work activities, {len(groups)} occupation-group rows -> {out_dir}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
