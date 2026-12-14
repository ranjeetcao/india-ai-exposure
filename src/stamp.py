"""Write the results into README.md and summarise what changed since the last refresh.

Updates the STATUS and SENSITIVITY blocks in the README, rewrites <output_dir>/status.json,
and writes <data_dir>/refresh_summary.txt, which is worded to be used as a commit message.

Usage: python -I src/stamp.py <data_dir> <output_dir> <readme_path>
"""
import csv, json, os, re, sys
from decimal import Decimal, ROUND_HALF_UP

HEADLINE_LABELS = {
    "employment_year": "Employment year",
    "workers_millions": "Workers (millions)",
    "survey_workers_millions": "Workers in the survey (millions)",
    "india_theoretical_pct": "India theoretical %",
    "india_observed_pct": "India observed %",
    "india_theoretical_range_pct": "India theoretical %, several choices varied together",
    "india_observed_range_pct": "India observed %, several choices varied together",
    "india_theoretical_tools_at_half_pct": "India theoretical %, Eloundou's beta",
    "india_theoretical_no_tools_pct": "India theoretical %, Eloundou's alpha",
    "outside_farming_workers_millions": "Workers outside farming (millions)",
    "outside_farming_theoretical_pct": "Outside farming theoretical %",
    "outside_farming_observed_pct": "Outside farming observed %",
    "us_theoretical_pct": "US theoretical %",
    "us_observed_pct": "US observed %",
}


def rounded(value):
    """32.3 becomes '32'. A figure that sits on a half stays as it is ('7.5'): the published figures
    are already rounded to one decimal, and rounding 7.47 to 7.5 and then to 8 would overstate it."""
    value = Decimal(str(value))
    if value % 1 == Decimal("0.5"):
        return str(value)
    return str(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def status_block(headline, fetched_at):
    theory_low, theory_high = headline["india_theoretical_range_pct"]
    observed_low, observed_high = headline["india_observed_range_pct"]
    return (
        f"**Exploratory result ({headline['employment_year']} employment, {headline['workers_millions']:.0f} million "
        "workers).** US occupation scores, reweighted to India's occupations, give:\n\n"
        f"- **Theoretical exposure: {rounded(theory_low)}% to {rounded(theory_high)}%** on Eloundou's widest measure, "
        "depending on how farmers, shop workers, the two sets of ratings and the weights are treated. The choices "
        f"published here give {rounded(headline['india_theoretical_pct'])}%. Eloundou's two narrower measures give "
        f"{rounded(headline['india_theoretical_tools_at_half_pct'])}% and "
        f"{rounded(headline['india_theoretical_no_tools_pct'])}%.\n"
        f"- **Claude-derived proxy: {rounded(observed_low)}% to {rounded(observed_high)}%** over the same choices, and "
        f"{rounded(headline['india_observed_pct'])}% on the published ones.\n"
        f"- **Outside farming** ({headline['outside_farming_workers_millions']:.0f} million workers) the published "
        f"choices give {rounded(headline['outside_farming_theoretical_pct'])}% and "
        f"{rounded(headline['outside_farming_observed_pct'])}%. Farming is shown separately because its score rests "
        "on an assumption about how to score Indian farmers from US occupations.\n\n"
        "These figures transfer US occupation scores to Indian employment. They do not measure Indian AI adoption, "
        "the share of all work performed by AI, or productivity gains. The ranges are not confidence intervals. "
        "See [Sensitivity](#sensitivity).\n\n"
        f"Worker counts are the labour force survey's occupation shares, scaled to the ILO's modelled employment "
        f"total. The survey's own weights add up to {headline['survey_workers_millions']:.0f} million workers, "
        "which is too few for India's population. See [docs/METHODS.md](docs/METHODS.md#indias-worker-counts).\n\n"
        f"Sources last checked on {fetched_at}. Checksums of every source file are in "
        "[`output/status.json`](output/status.json)."
    )


def sensitivity_block(scenarios):
    lines = ["| One assumption changed | Theoretical exposure | Claude-derived proxy |", "|---|---|---|"]
    for s in scenarios:
        lines.append(f"| {s['scenario']} | {float(s['india_theoretical_pct']):.1f}% | {float(s['india_observed_pct']):.1f}% |")
    return "\n".join(lines)


def replace_block(text, name, body):
    """Replace what sits between the <!-- NAME:START --> and <!-- NAME:END --> markers."""
    start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
    new, count = re.subn(f"{re.escape(start)}.*?{re.escape(end)}", lambda _: f"{start}\n{body}\n{end}", text, flags=re.S)
    if count != 1:
        raise ValueError(f"README must contain exactly one {name} block")
    return new


def refresh_summary(previous, current):
    """Say which sources and headline numbers changed. The first line works as a commit subject."""
    date = current["last_checked"]
    if previous is None:
        return f"Refresh {date}: first run\n"
    changed = [name for name, source in current["sources"].items()
               if source["sha256"] != previous.get("sources", {}).get(name, {}).get("sha256")]
    subject = f"Refresh {date}: " + (f"{', '.join(changed)} changed" if changed else "no source changes")
    moved = [f"{label}: {previous.get('headline', {}).get(key)} -> {current['headline'][key]}"
             for key, label in HEADLINE_LABELS.items()
             if previous.get("headline", {}).get(key) != current["headline"][key]]
    body = "\n".join(moved) if moved else "Headline numbers unchanged."
    return f"{subject}\n\n{body}\n"


def main(data_dir, out_dir, readme_path):
    with open(f"{data_dir}/manifest.json") as f:
        manifest = json.load(f)
    with open(f"{out_dir}/headline.json") as f:
        headline = json.load(f)
    with open(f"{out_dir}/sensitivity.csv", newline="") as f:
        scenarios = list(csv.DictReader(f))

    status_path = f"{out_dir}/status.json"
    previous = None
    if os.path.exists(status_path):
        with open(status_path) as f:
            previous = json.load(f)
    status = {"last_checked": manifest["fetched_at"], "headline": headline,
              "sources": {name: {"url": source["url"], "sha256": source["sha256"]}
                          for name, source in manifest["files"].items()}}

    # Work out the new README before writing anything, so a README without its markers changes nothing.
    with open(readme_path) as f:
        text = f.read()
    text = replace_block(text, "STATUS", status_block(headline, manifest["fetched_at"]))
    text = replace_block(text, "SENSITIVITY", sensitivity_block(scenarios))
    with open(status_path, "w") as f:
        json.dump(status, f, indent=2)
    with open(readme_path, "w") as f:
        f.write(text)

    summary = refresh_summary(previous, status)
    with open(f"{data_dir}/refresh_summary.txt", "w") as f:
        f.write(summary)
    print(summary, end="")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
