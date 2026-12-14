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
    """Numbers written by hand in the README, checked against the tables they come from."""
    words = " ".join(readme.split())
    groups = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_job_group.csv")).set_index("job_group")
    table = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_us_occupation.csv"), dtype={"isco2": str})
    usage_groups = pd.read_csv(os.path.join(OUTPUT, "india_usage_by_occupation_group.csv"), dtype={"soc_code": str})

    most_exposed = groups.loc[["Clerks and back-office staff", "Business, finance and admin professionals",
                               "IT professionals and technicians"]]
    assert f"about {most_exposed.workers_millions.sum():.0f} million people, " \
           f"{most_exposed.share_of_workers_pct.sum():.0f}% of the workforce" in words
    farming = groups.loc[build.FARMING]
    farm_points = farming.share_of_workers_pct * farming.theoretical_capability_pct / 100
    assert f"About {farming.share_of_workers_pct:.0f}% of workers are farmers and farm labourers" in words
    assert f"Their theoretical score of {farming.theoretical_capability_pct:.0f}% supplies {farm_points:.0f} of the " \
           f"{headline['india_theoretical_pct']:.0f} points" in words
    assert f"Outside farming the figures are {stamp.whole(headline['outside_farming_theoretical_pct'])}% and " \
           f"{stamp.whole(headline['outside_farming_observed_pct'])}%" in words

    by_occupation = table.groupby("soc6").theory_points.sum().sort_values(ascending=False)
    assert f"Ten US occupations supply {100 * by_occupation.head(10).sum() / by_occupation.sum():.0f}% of the " \
           "theoretical figure" in words
    sales = groups.loc["Shop and market sales"]
    sales_share = sales.workers_millions * sales.observed_exposure_pct / (
        groups.workers_millions * groups.observed_exposure_pct).sum()
    assert f"about {sales.observed_exposure_pct:.0f}% on the Claude-derived proxy across about " \
           f"{sales.workers_millions:.0f} million workers" in words
    assert 0.29 < sales_share < 0.33 and "nearly a third of the overall proxy figure" in words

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

    thin = table.groupby("isco2").agg(occupations=("soc6", "size"), largest=("weight_in_group_pct", "max"))
    thin = thin[(thin.occupations <= 3) | (thin.largest > 60)]
    isco = pd.read_csv(os.path.join(OUTPUT, "india_ai_exposure_by_isco2.csv"), dtype={"isco2": str}).set_index("isco2")
    thin_share = 100 * isco.workers_thousands[thin.index].sum() / isco.workers_thousands.sum()
    assert len(thin) == 9 and f"In nine ISCO groups, holding {thin_share:.0f}% of Indian workers" in words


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


@pytest.mark.parametrize("draw, filename", [
    (chart.draw_bars, "india_ai_exposure_chart.png"),
    (chart.draw_radar, "india_ai_exposure_radar.png"),
])
def test_charts_draw_from_the_committed_tables(tmp_path, draw, filename):
    path = draw(copy_tables(tmp_path))
    assert os.path.basename(path) == filename
    with open(path, "rb") as f:
        assert f.read(8) == b"\x89PNG\r\n\x1a\n"
    assert os.path.getsize(path) > 50_000
    assert os.path.exists(os.path.join(OUTPUT, filename))  # and the committed copy is there


@pytest.mark.parametrize("draw", [chart.draw_bars, chart.draw_radar])
def test_each_chart_says_what_it_measures_and_what_it_does_not(tmp_path, monkeypatch, draw):
    """The image is shared without the README, so the unit and the main warnings must be on it."""
    figures = []
    monkeypatch.setattr(chart.plt, "close", figures.append)   # keep the figure so its text can be read
    draw(copy_tables(tmp_path))
    figure = figures[0]
    try:
        words = " ".join(" ".join(text.get_text().split()) for text in figure.findobj(chart.matplotlib.text.Text))
    finally:
        monkeypatch.undo()
        chart.plt.close(figure)
    assert "Scores of the matching US occupations" in words                      # what a percentage is
    assert "share of tasks AI could speed up" in words                           # the two measures
    assert "Anthropic's observed exposure score" in words and "tasks seen in Claude use" not in words
    assert "do not measure AI use in India" in words
    assert "not a lower bound on AI use in India" in words
    assert "Shop and market sales is the least certain row" in words and "likely overstated" in words
    assert "All workers" in words and "scaled to the ILO's modelled total" in words
    assert "not an Anthropic chart" in words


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
    for name in ["india_usage_by_work_activity.csv", "india_usage_by_occupation_group.csv", "usage_summary.json"]:
        with open(os.path.join(OUTPUT, name), "rb") as source, open(tmp_path / name, "wb") as copy:
            copy.write(source.read())
    figures = []
    monkeypatch.setattr(chart.plt, "close", figures.append)   # keep the figure so its text can be read
    path = chart.draw_usage(str(tmp_path))
    figure = figures[0]
    try:
        words = " ".join(" ".join(text.get_text().split()) for text in figure.findobj(chart.matplotlib.text.Text))
    finally:
        monkeypatch.undo()
        chart.plt.close(figure)
    assert os.path.basename(path) == "india_ai_usage_chart.png" and os.path.getsize(path) > 50_000
    assert os.path.exists(os.path.join(OUTPUT, "india_ai_usage_chart.png"))   # and the committed copy is there
    for provider in ("Claude", "ChatGPT", "Google"):
        assert provider in words
    assert "share of each platform's own usage in India" in words               # what a percentage is
    assert "None of them counts how many Indian workers use AI" in words
    assert "not on a common scale" in words and "missing, not zero" in words
    assert "narrower groups, Google's own measure" in words
    assert "not endorsed by any of them" in words
    assert len(figure.axes) == 3
    assert len(figure.axes[0].get_yticklabels()) == chart.USAGE_ACTIVITIES


def test_radar_has_one_spoke_per_job_group():
    assert len(chart.RADAR_ORDER) == len(set(chart.RADAR_ORDER))
    assert set(chart.RADAR_ORDER) == set(build.JOB_GROUPS)


def test_radar_refuses_a_table_with_different_job_groups(tmp_path):
    out_dir = copy_tables(tmp_path)
    table = tmp_path / "india_ai_exposure_by_job_group.csv"
    table.write_text(table.read_text().replace("Teachers", "Tutors"))
    with pytest.raises(ValueError, match="Teachers.*Tutors"):
        chart.draw_radar(out_dir)
