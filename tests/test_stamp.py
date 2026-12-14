"""README stamping and the refresh summary."""
import json

import pytest

import stamp

HEADLINE = {"employment_year": 2025, "workers_millions": 596.4, "survey_workers_millions": 476.6,
            "india_theoretical_pct": 32.0, "india_observed_pct": 4.9,
            "india_theoretical_range_pct": [25.4, 44.5], "india_observed_range_pct": [3.3, 6.4],
            "india_theoretical_tools_at_half_pct": 21.2, "india_theoretical_no_tools_pct": 8.3,
            "outside_farming_workers_millions": 349.3, "outside_farming_theoretical_pct": 35.6,
            "outside_farming_observed_pct": 7.5, "us_theoretical_pct": 48.9, "us_observed_pct": 13.0}
SCENARIOS = [
    {"scenario": "Published estimate", "india_theoretical_pct": "32.0", "india_observed_pct": "4.9"},
    {"scenario": "Farmers scored as US farmworkers only", "india_theoretical_pct": "24.9", "india_observed_pct": "5.0"},
    {"scenario": "Equal weights", "india_theoretical_pct": "39.1", "india_observed_pct": "3.6"},
]


def status(date="2026-12-16", ilo="aaa", observed=4.9):
    return {"last_checked": date, "headline": dict(HEADLINE, india_observed_pct=observed),
            "sources": {"ilo_ind_oc2.csv": {"url": "u1", "sha256": ilo}, "occ_level.csv": {"url": "u2", "sha256": "bbb"}}}


def test_status_block_leads_with_the_ranges():
    block = stamp.status_block(HEADLINE, "2026-12-09")
    assert "2025 employment, 596 million workers" in block
    assert "scaled to the ILO's modelled employment total" in block and "add up to 477 million workers" in block
    assert "**Theoretical exposure: 25% to 44.5%**" in block and "published here give 32%" in block
    assert "narrower measures give 21% and 8%" in block
    assert "**Claude-derived proxy: 3% to 6%**" in block and "5% on the published ones" in block
    assert "**Outside farming** (349 million workers) the published choices give 36% and 7.5%" in block
    assert "**32%**" not in block            # the single figure is not the headline
    assert "Indian AI adoption" in block
    assert "United States" not in block
    assert "not confidence intervals" in block
    assert "Sources last checked on 2026-12-09" in block


def test_a_figure_on_a_half_is_not_rounded_a_second_time():
    # 7.47 is published as 7.5; rounding that again would print 8
    assert [stamp.rounded(value) for value in (4.5, 4.4, 4.6, 32.3, 0.5, 7.47)] == ["4.5", "4", "5", "32", "0.5", "7"]
    block = stamp.status_block(dict(HEADLINE, india_observed_pct=4.5), "2026-12-09")
    assert "4.5% on the published ones" in block


def test_sensitivity_block_is_a_markdown_table():
    lines = stamp.sensitivity_block(SCENARIOS).splitlines()
    assert lines[0].startswith("| One assumption changed |") and lines[1] == "|---|---|---|"
    assert lines[2] == "| Published estimate | 32.0% | 4.9% |"
    assert len(lines) == 2 + len(SCENARIOS)


def test_replace_block_swaps_only_the_marked_part():
    text = "before\n<!-- STATUS:START -->\nold\n<!-- STATUS:END -->\nafter\n"
    assert stamp.replace_block(text, "STATUS", "new \\1 text") == (
        "before\n<!-- STATUS:START -->\nnew \\1 text\n<!-- STATUS:END -->\nafter\n")


@pytest.mark.parametrize("text", ["no markers", "<!-- X:START -->a<!-- X:END --><!-- X:START -->b<!-- X:END -->"])
def test_replace_block_needs_exactly_one_block(text):
    with pytest.raises(ValueError, match="exactly one X block"):
        stamp.replace_block(text, "X", "new")


def test_summary_of_a_first_run():
    assert stamp.refresh_summary(None, status()) == "Refresh 2026-12-16: first run\n"


def test_summary_when_nothing_changed():
    assert stamp.refresh_summary(status("2026-12-09"), status()) == (
        "Refresh 2026-12-16: no source changes\n\nHeadline numbers unchanged.\n")


def test_summary_names_changed_sources_and_numbers():
    summary = stamp.refresh_summary(status("2026-12-09"), status(ilo="ccc", observed=5.1))
    assert summary == "Refresh 2026-12-16: ilo_ind_oc2.csv changed\n\nIndia observed %: 4.9 -> 5.1\n"


def test_main_updates_the_readme_status_file_and_summary(tmp_path):
    data, out = tmp_path / "data", tmp_path / "output"
    data.mkdir(), out.mkdir()
    (data / "manifest.json").write_text(json.dumps({"fetched_at": "2026-12-16", "files": {
        "ilo_ind_oc2.csv": {"url": "u1", "bytes": 9, "sha256": "ccc"},
        "occ_level.csv": {"url": "u2", "bytes": 9, "sha256": "bbb"}}}))
    (out / "headline.json").write_text(json.dumps(HEADLINE))
    (out / "sensitivity.csv").write_text(
        "scenario,india_theoretical_pct,india_observed_pct\nPublished estimate,32.0,4.9\nOther,24.9,3.6\n")
    (out / "status.json").write_text(json.dumps(status("2026-12-09")))
    readme = tmp_path / "README.md"
    readme.write_text("# Title\n<!-- STATUS:START -->\nold\n<!-- STATUS:END -->\ntext\n"
                      "<!-- SENSITIVITY:START -->\nold\n<!-- SENSITIVITY:END -->\nend\n")

    stamp.main(str(data), str(out), str(readme))

    text = readme.read_text()
    assert "old" not in text and text.startswith("# Title\n") and text.endswith("\nend\n")
    assert "Sources last checked on 2026-12-16" in text and "| Other | 24.9% | 3.6% |" in text
    written = json.loads((out / "status.json").read_text())
    assert written["last_checked"] == "2026-12-16"
    assert written["sources"]["ilo_ind_oc2.csv"] == {"url": "u1", "sha256": "ccc"}
    assert (data / "refresh_summary.txt").read_text().startswith("Refresh 2026-12-16: ilo_ind_oc2.csv changed\n")


def test_a_readme_without_its_markers_leaves_the_status_file_alone(tmp_path):
    data, out = tmp_path / "data", tmp_path / "output"
    data.mkdir(), out.mkdir()
    (data / "manifest.json").write_text(json.dumps({"fetched_at": "2026-12-16", "files": {}}))
    (out / "headline.json").write_text(json.dumps(HEADLINE))
    (out / "sensitivity.csv").write_text("scenario,india_theoretical_pct,india_observed_pct\nPublished estimate,32.0,4.9\n")
    (out / "status.json").write_text(json.dumps(status("2026-12-09")))
    readme = tmp_path / "README.md"
    readme.write_text("# Title, no markers\n")
    with pytest.raises(ValueError, match="exactly one STATUS block"):
        stamp.main(str(data), str(out), str(readme))
    assert json.loads((out / "status.json").read_text())["last_checked"] == "2026-12-09"
    assert readme.read_text() == "# Title, no markers\n"
