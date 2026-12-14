"""The committed results must agree with each other and with the README."""
import hashlib
import json
import os
import re

import pandas as pd
import pytest

import build
import chart
import stamp
import usage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT = os.path.join(ROOT, "output")


@pytest.fixture(scope="module")
def headline():
    with open(os.path.join(OUTPUT, "headline.json")) as f:
        return json.load(f)


@pytest.fixture(scope="module")
def sensitivity():
    return pd.read_csv(os.path.join(OUTPUT, "sensitivity.csv"))


@pytest.fixture(scope="module")
def readme():
    with open(os.path.join(ROOT, "README.md")) as f:
        return f.read()


def block(text, name):
    return re.search(f"<!-- {name}:START -->\n(.*?)\n<!-- {name}:END -->", text, flags=re.S).group(1)


def test_job_groups_cover_the_whole_workforce(headline):
    groups = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_job_group.csv"))
    assert list(groups.job_group) == list(groups.sort_values("workers_millions", ascending=False).job_group)
    assert set(groups.job_group) == set(build.JOB_GROUPS)
    assert groups.workers_millions.sum() == pytest.approx(headline["workers_millions"], rel=0.02)
    assert groups.share_of_workers_pct.sum() == pytest.approx(100, abs=0.5)
    assert (groups.observed_exposure_pct <= groups.theoretical_capability_pct).all()


def test_isco_detail_matches_the_job_groups(headline):
    isco = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_isco2.csv"), dtype={"isco2": str})
    codes = [code for group in build.JOB_GROUPS.values() for code in group]
    assert sorted(isco.isco2) == sorted(codes)
    workers = isco.workers_thousands
    assert workers.sum() / 1000 == pytest.approx(headline["workers_millions"], rel=0.02)
    # The headline is the worker-weighted mean of the ISCO rows.
    assert (isco.theoretical_capability_pct * workers).sum() / workers.sum() == pytest.approx(
        headline["india_theoretical_pct"], abs=0.1)
    assert (isco.observed_exposure_pct * workers).sum() / workers.sum() == pytest.approx(
        headline["india_observed_pct"], abs=0.1)


def test_job_groups_are_the_roll_up_of_the_isco_detail():
    """The charts are drawn from the job-group table, so it must agree with the detail it summarises."""
    isco = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_isco2.csv"), dtype={"isco2": str})
    groups = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_job_group.csv")).set_index("job_group")
    for name, codes in build.JOB_GROUPS.items():
        part = isco[isco.isco2.isin(codes)]
        workers = part.workers_thousands
        assert groups.workers_millions[name] == pytest.approx(workers.sum() / 1000, abs=0.06), name
        for column in ["theoretical_capability_pct", "observed_exposure_pct"]:
            assert groups[column][name] == pytest.approx((part[column] * workers).sum() / workers.sum(), abs=0.06), name


def test_us_occupation_contributions_add_up_to_the_headline(headline):
    table = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_us_occupation.csv"), dtype={"isco2": str})
    assert table.theory_points.sum() == pytest.approx(headline["india_theoretical_pct"], abs=0.1)
    assert table.observed_points.sum() == pytest.approx(headline["india_observed_pct"], abs=0.1)
    assert table.groupby("isco2").weight_in_group_pct.sum().round(1).eq(100).all()
    assert sorted(set(table.isco2)) == sorted(code for codes in build.JOB_GROUPS.values() for code in codes)


def test_outside_farming_figures_match_the_isco_detail(headline):
    isco = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_isco2.csv"), dtype={"isco2": str})
    rest = isco[~isco.isco2.isin(build.JOB_GROUPS[build.FARMING])]
    workers = rest.workers_thousands
    assert workers.sum() / 1000 == pytest.approx(headline["outside_farming_workers_millions"], abs=0.1)
    assert (rest.theoretical_capability_pct * workers).sum() / workers.sum() == pytest.approx(
        headline["outside_farming_theoretical_pct"], abs=0.1)
    low, high = headline["india_theoretical_range_pct"]
    assert low < headline["india_theoretical_pct"] < high
    low, high = headline["india_observed_range_pct"]
    assert low < headline["india_observed_pct"] < high


def test_readme_prose_quotes_the_current_figures(headline, readme):
    """Numbers written by hand in the README and the methods page, checked against the tables they come from."""
    with open(os.path.join(ROOT, "docs", "METHODS.md")) as f:
        methods = " ".join(f.read().split())
    words = " ".join(readme.split())
    usage_summary = json.load(open(os.path.join(OUTPUT, "usage_summary.json")))
    groups = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_job_group.csv")).set_index("job_group")
    table = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_us_occupation.csv"), dtype={"isco2": str})
    usage_groups = pd.read_csv(os.path.join(OUTPUT, "india_usage_by_occupation_group.csv"), dtype={"soc_code": str})

    most_exposed = groups.loc[["Clerks and back-office staff", "Business, finance and admin professionals",
                               "IT professionals and technicians"]]
    exposed = (f"about {most_exposed.workers_millions.sum():.0f} million people, "
               f"{most_exposed.share_of_workers_pct.sum():.0f}% of the workforce")
    assert words.count(exposed) == 2   # in the opening paragraph and under "What stands out"
    farming = groups.loc[build.FARMING]
    farm_points = farming.share_of_workers_pct * farming.theoretical_capability_pct / 100
    assert f"About {farming.share_of_workers_pct:.0f}% of workers are farmers and farm labourers" in words
    assert f"About {farming.share_of_workers_pct:.0f}% of workers farm." in words
    assert f"Their theoretical score of {farming.theoretical_capability_pct:.0f}% supplies {farm_points:.0f} of the " \
           f"{headline['india_theoretical_pct']:.0f} points" in words
    assert f"Outside farming the figures are {stamp.rounded(headline['outside_farming_theoretical_pct'])}% and " \
           f"{stamp.rounded(headline['outside_farming_observed_pct'])}%" in words
    farm_rows = table[table.isco2.isin(build.JOB_GROUPS[build.FARMING])]
    farm_managers = farm_rows[farm_rows.soc6.isin(build.FARM_MANAGERS)].theory_points.sum()
    assert 0.62 < farm_managers / farm_rows.theory_points.sum() < 0.72 and "About two thirds of that comes" in words

    by_occupation = table.groupby("soc6").theory_points.sum().sort_values(ascending=False)
    assert f"Ten US occupations supply {100 * by_occupation.head(10).sum() / by_occupation.sum():.0f}% of the " \
           "theoretical figure" in words
    sales = groups.loc["Shop and market sales"]
    sales_share = sales.workers_millions * sales.observed_exposure_pct / (
        groups.workers_millions * groups.observed_exposure_pct).sum()
    assert f"about {sales.observed_exposure_pct:.0f}% on the Claude-derived proxy across about " \
           f"{sales.workers_millions:.0f} million workers" in words
    assert 0.29 < sales_share < 0.33 and "nearly a third of the overall proxy figure" in words
    sales_rows = table[table.isco2 == "52"]
    retail = sales_rows[sales_rows.title == "Retail Salespersons"].observed_points.sum()
    assert retail / sales_rows.observed_points.sum() > 0.5 and "More than half of the score comes from" in words

    # The cross-check: each US major group's share of the proxy against its share of India's Claude usage.
    proxy = table.groupby(table.soc6.str[:2]).observed_points.sum()
    proxy = 100 * proxy / proxy.sum()
    claude = usage_groups[usage_groups.provider == "anthropic"]
    used = claude.set_index(claude.soc_code.str[:2]).pct
    assert f"US sales occupations supply {proxy['41']:.0f}% of the proxy figure, but sales is {used['41']:.0f}% of " \
           "India's Claude usage" in words
    assert f"Computer and mathematical occupations supply {proxy['15']:.0f}% of the proxy and {used['15']:.0f}% of " \
           "the usage" in words
    assert f"Farm occupations supply {proxy['45']:.0f}% of the proxy and {used['45']}% of the usage" in words
    assert f"computer and mathematical work is {used['15']:.0f}% of Claude's usage in India, and farm work is " \
           f"{used['45']}%" in words
    for text in (words, methods):
        assert "40 of 798 assignments" in text
    assert f"which gives {headline['workers_millions']:.0f} million workers" in words
    assert f"{headline['survey_workers_millions']:.0f} million workers" in methods
    low, high = headline["india_theoretical_range_pct"]
    proxy_low, proxy_high = headline["india_observed_range_pct"]
    assert f"{stamp.rounded(low)}% to {stamp.rounded(high)}% theoretical, {stamp.rounded(proxy_low)}% to " \
           f"{stamp.rounded(proxy_high)}% Claude-derived proxy" in words   # the comparison table
    assert f"from about {stamp.rounded(headline['india_theoretical_pct'])}% down to " \
           f"{stamp.rounded(headline['india_theoretical_tools_at_half_pct'])}% or " \
           f"{stamp.rounded(headline['india_theoretical_no_tools_pct'])}%" in methods
    assert usage_summary["claude"]["period"] and "open an issue" in words

    thin = table.groupby("isco2").agg(occupations=("soc6", "size"), largest=("weight_in_group_pct", "max"))
    thin = thin[(thin.occupations <= 3) | (thin.largest > 60)]
    isco = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_isco2.csv"), dtype={"isco2": str}).set_index("isco2")
    thin_share = 100 * isco.workers_thousands[thin.index].sum() / isco.workers_thousands.sum()
    for text in (words, methods):
        assert len(thin) == 9 and f"In nine ISCO groups, holding {thin_share:.0f}% of Indian workers" in text


def test_sensitivity_starts_from_the_headline(headline, sensitivity):
    assert list(sensitivity.scenario) == [name for name, _ in build.SCENARIOS]
    assert sensitivity.india_theoretical_pct[0] == headline["india_theoretical_pct"]
    assert sensitivity.india_observed_pct[0] == headline["india_observed_pct"]


def test_status_file_matches_the_headline(headline):
    with open(os.path.join(OUTPUT, "status.json")) as f:
        status = json.load(f)
    assert status["headline"] == headline
    assert all(len(source["sha256"]) == 64 for source in status["sources"].values())


def test_readme_shows_the_current_numbers(headline, sensitivity, readme):
    with open(os.path.join(OUTPUT, "status.json")) as f:
        last_checked = json.load(f)["last_checked"]
    scenarios = sensitivity.astype(str).to_dict("records")
    assert block(readme, "STATUS") == stamp.status_block(headline, last_checked)
    assert block(readme, "SENSITIVITY") == stamp.sensitivity_block(scenarios)


def copy_tables(tmp_path):
    for name in ["india_ai_exposure_by_job_group.csv", "headline.json"]:
        with open(os.path.join(OUTPUT, name), "rb") as source, open(tmp_path / name, "wb") as copy:
            copy.write(source.read())
    return str(tmp_path)


def read_chart(draw, out_dir, monkeypatch):
    """Draw a chart and return (path, figure, every word on it)."""
    figures = []
    monkeypatch.setattr(chart.plt, "close", figures.append)   # keep the figure so its text can be read
    path = draw(out_dir)
    monkeypatch.undo()
    figure = figures[0]
    words = " ".join(" ".join(text.get_text().split()) for text in figure.findobj(chart.matplotlib.text.Text))
    chart.plt.close(figure)
    return path, figure, words


def test_exposure_chart_draws_from_the_committed_tables(tmp_path):
    path = chart.draw_bars(copy_tables(tmp_path))
    assert os.path.basename(path) == "india_ai_exposure_chart.png"
    with open(path, "rb") as f:
        assert f.read(8) == b"\x89PNG\r\n\x1a\n"
    assert os.path.getsize(path) > 50_000
    assert os.path.exists(os.path.join(OUTPUT, "india_ai_exposure_chart.png"))  # and the committed copy is there


def test_exposure_chart_says_what_it_measures_and_what_it_does_not(tmp_path, monkeypatch, headline):
    """The image is shared without the README, so the finding, the unit and the main warnings must be on it."""
    _, _, words = read_chart(chart.draw_bars, copy_tables(tmp_path), monkeypatch)
    assert "the jobs most exposed to AI employ few workers" in words             # the finding, as the title
    assert "Scores of the matching US occupations" in words                      # what a percentage is
    assert "share of tasks AI could speed up" in words                           # the two measures
    assert "Anthropic's observed exposure score" in words and "tasks seen in Claude use" not in words
    assert "AI use in India is not measured" in words and "not specific to India" in words
    assert "farming rows rest on an assumption" in words and "shop and market sales is likely overstated" in words
    assert "All workers" in words and "Workers outside farming" in words
    assert "scaled to the ILO's modelled total" in words
    assert "not an Anthropic chart" in words and chart.CREDIT in words
    for key in ("india_theoretical_pct", "outside_farming_theoretical_pct", "outside_farming_observed_pct"):
        assert f"{stamp.rounded(headline[key])}%" in words


def test_the_charts_are_drawn_in_the_font_that_ships_with_the_repository():
    for weight in ("Regular", "Bold"):
        assert os.path.getsize(os.path.join(chart.FONT_DIR, f"Inter-{weight}.otf")) > 100_000
    assert os.path.exists(os.path.join(chart.FONT_DIR, "OFL.txt"))   # the font's licence travels with it
    chart.use_fonts()
    assert chart.plt.rcParams["font.family"][0] == "Inter"
    assert any(font.name == "Inter" for font in chart.fm.fontManager.ttflist)


def test_usage_tables_match_the_provider_extracts():
    """Rebuilding from the committed extracts must give the committed tables, to the byte."""
    activities, groups, summary = usage.build(OUTPUT)
    for table, name in ((activities, "india_usage_by_work_activity.csv"), (groups, "india_usage_by_occupation_group.csv")):
        with open(os.path.join(OUTPUT, name), newline="") as f:
            assert f.read() == table.to_csv(index=False), name
    with open(os.path.join(OUTPUT, "usage_summary.json")) as f:
        assert json.load(f) == summary


def test_readme_shows_the_current_usage_figures(readme):
    with open(os.path.join(OUTPUT, "usage_summary.json")) as f:
        assert block(readme, "USAGE") == usage.usage_block(json.load(f))


@pytest.mark.parametrize("provider", sorted(os.listdir(os.path.join(OUTPUT, "providers"))))
def test_each_provider_extract_matches_its_manifest(provider):
    folder = os.path.join(OUTPUT, "providers", provider)
    with open(os.path.join(folder, "manifest.json")) as f:
        manifest = json.load(f)
    with open(os.path.join(folder, manifest.get("output_file", "india_usage.csv")), "rb") as f:
        extract = f.read()
    assert hashlib.sha256(extract).hexdigest() == manifest["output_sha256"]
    assert extract.count(b"\n") - 1 == manifest["rows"]
    assert manifest["license"] and manifest["attribution"] and manifest["source_url"].startswith("https://")


def test_usage_chart_says_what_it_shows_and_what_it_does_not(tmp_path, monkeypatch):
    for name in ["india_usage_by_work_activity.csv", "usage_summary.json"]:
        with open(os.path.join(OUTPUT, name), "rb") as source, open(tmp_path / name, "wb") as copy:
            copy.write(source.read())
    path, figure, words = read_chart(chart.draw_usage, str(tmp_path), monkeypatch)
    assert os.path.basename(path) == "india_ai_usage_chart.png" and os.path.getsize(path) > 50_000
    assert os.path.exists(os.path.join(OUTPUT, "india_ai_usage_chart.png"))   # and the committed copy is there
    for provider in ("Claude", "ChatGPT", "Google"):
        assert provider in words
    assert "share of all its usage in India" in words and "share of its work-related consumer messages" in words
    assert "Neither counts how many Indian workers use AI" in words
    assert "not on a common scale" in words and "compare the order, not the percentages" in words
    assert "narrower than Claude's" in words
    assert "not endorsed by any of them" in words and chart.CREDIT in words
    # One panel per platform, each on its own scale, each with that platform's largest activities.
    assert len(figure.axes) == 2
    activities = pd.read_csv(os.path.join(OUTPUT, "india_usage_by_work_activity.csv"))
    activities = activities[activities.activity_id != chart.OTHER_ACTIVITIES]
    for axis, column in zip(figure.axes, ["claude_pct", "chatgpt_pct"]):
        shown = [" ".join(label.get_text().split()) for label in axis.get_yticklabels()]
        assert shown == activities.sort_values(column, ascending=False).head(chart.USAGE_ACTIVITIES).work_activity.tolist()


@pytest.mark.parametrize("page", ["README.md", "docs/METHODS.md", "docs/DATA.md", "docs/REFRESH.md", "CHANGELOG.md"])
def test_links_between_pages_and_files_resolve(page):
    """Every relative link on a page must point at a file or folder that is in the repository."""
    with open(os.path.join(ROOT, page)) as f:
        text = f.read()
    targets = re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", text)
    local = [target for target in targets if not target.startswith(("http://", "https://"))]
    assert local or page == "CHANGELOG.md"
    for target in local:
        assert os.path.exists(os.path.join(ROOT, os.path.dirname(page), target)), f"{page} links to missing {target}"


def test_in_page_links_point_at_real_headings(readme):
    headings = {re.sub(r"[^a-z0-9 -]", "", line.lstrip("#").strip().lower()).replace(" ", "-")
                for line in readme.splitlines() if line.startswith("#")}
    for anchor in re.findall(r"\]\(#([^)]+)\)", readme):
        assert anchor in headings, f"README links to #{anchor}, which is not a heading"
