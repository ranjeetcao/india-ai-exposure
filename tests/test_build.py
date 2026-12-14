"""The pipeline's arithmetic, checked against values worked out by hand from tests/conftest.py."""
import math

import pandas as pd
import pytest

import build
from conftest import BLS_COLUMNS, BLS_OCCUPATIONS, write_bls_workbook

SMALL_JOB_GROUPS = {"IT": ["25"], "Farm": ["61", "92"], "Sales": ["52"]}


@pytest.fixture
def us(data_dir):
    return build.load_us_occupations(data_dir)


@pytest.fixture
def emp(data_dir):
    return build.load_india_employment(data_dir)[0]


def scores(frame, key, value):
    return frame.set_index(key)[value].to_dict()


def test_us_occupations_are_merged_on_six_digit_codes(us):
    assert sorted(us.soc6) == ["11-9013", "15-1251", "15-1252", "15-1299", "37-3011", "41-2011", "41-2031", "45-2092",
                               "45-2093", "55-1011"]
    assert us.set_index("soc6").title["15-1299"] == "Computer Systems Engineers"   # no Anthropic title, so Eloundou's
    programmers = us.set_index("soc6").loc["15-1299"]
    assert programmers.human_rating_gamma == pytest.approx(0.6)  # mean of its two O*NET variants
    assert math.isnan(programmers.observed)                       # no observed score published
    assert programmers.employment == 200


def test_us_employment_reads_occupation_rows_only(data_dir):
    employment = build.load_us_employment(data_dir)
    assert employment.to_dict() == {"11-9013": 100, "45-2092": 300, "45-2093": 100, "37-3011": 1200, "41-2011": 600,
                                    "41-2031": 400, "15-1251": 200, "15-1299": 200}


def test_us_employment_rejects_a_duplicated_occupation(data_dir, tmp_path):
    write_bls_workbook(tmp_path / "occupation_2023_final.xlsx",
                       BLS_OCCUPATIONS + [("Cashiers", "41-2011", "Line item", 700)])
    with pytest.raises(ValueError, match="more than once"):
        build.load_us_employment(data_dir)


def test_us_employment_rejects_a_table_with_renamed_columns(data_dir, tmp_path):
    columns = [name.replace("2022", "2023") for name in BLS_COLUMNS]
    write_bls_workbook(tmp_path / "occupation_2023_final.xlsx", columns=columns)
    with pytest.raises(ValueError, match="missing columns"):
        build.load_us_employment(data_dir)


def test_missing_employment_takes_the_group_median_then_the_overall_median(us):
    employment = scores(us, "soc6", "employment")
    assert employment["15-1252"] == 200   # median of the other two occupations in ISCO group 25
    assert employment["55-1011"] == 250   # no ISCO group, so the median of all known figures
    assert scores(us, "soc6", "has_employment") == {
        "11-9013": True, "15-1251": True, "15-1252": False, "15-1299": True, "37-3011": True, "41-2011": True,
        "41-2031": True, "45-2092": True, "45-2093": True, "55-1011": False}


def test_a_combined_bls_row_is_split_among_its_scored_occupations(data_dir, tmp_path, monkeypatch):
    # The table reports cashiers and retail salespersons as one row of 900 and software developers
    # in a row shared with an occupation that has no scores.
    rows = [row for row in BLS_OCCUPATIONS if not row[1].startswith("41-20")]
    rows += [("Cashiers and retail", "41-2010", "Line item", 900), ("Developers", "15-1250", "Line item", 500)]
    write_bls_workbook(tmp_path / "occupation_2023_final.xlsx", rows)
    monkeypatch.setattr(build, "COMBINED_BLS_ROWS", {"41-2010": ["41-2011", "41-2031"],
                                                     "15-1250": ["15-1252", "15-1259"], "99-9990": ["15-1251"]})
    us = build.load_us_occupations(data_dir)
    employment = scores(us, "soc6", "employment")
    assert employment["41-2011"] == employment["41-2031"] == 450
    assert employment["15-1252"] == 500   # the only scored occupation in its combined row
    assert employment["15-1251"] == 200   # already has its own figure, so the table leaves it alone
    assert us.set_index("soc6").has_employment["15-1252"]


def test_military_occupations_have_no_isco_group(us):
    assert pd.isna(us.set_index("soc6").isco2["55-1011"])  # None or NaN, depending on the pandas version


def test_group_scores_are_weighted_by_employment(us):
    isco = build.score_groups(build.with_theory(us), "isco2")
    # Group 92 as mapped: farmworkers (400 workers at 0.2) diluted by landscaping workers (1,200 at 0).
    assert scores(isco, "isco2", "theory") == pytest.approx({"25": 0.8, "52": 0.44, "61": 0.5, "92": 0.05})
    # Group 25's observed score skips the occupation that has none.
    assert scores(isco, "isco2", "observed") == pytest.approx({"25": 0.6, "52": 0.18, "61": 0.0, "92": 0.005})
    assert scores(isco, "isco2", "us_occupations") == {"25": 3, "52": 2, "61": 1, "92": 3}


def test_group_scores_can_ignore_employment(us):
    isco = build.score_groups(build.with_theory(us), "isco2", use_employment=False)
    assert scores(isco, "isco2", "theory")["52"] == pytest.approx(0.45)
    assert scores(isco, "isco2", "observed")["52"] == pytest.approx(0.2)


def test_theory_can_use_one_set_of_ratings(us):
    human = build.score_groups(build.with_theory(us, (build.HUMAN_RATING,)), "isco2")
    assert scores(human, "isco2", "theory") == pytest.approx({"25": 2.5 / 3, "52": 0.48, "61": 0.6, "92": 0.05})


def test_india_employment_uses_the_latest_year_and_both_sexes(data_dir):
    emp, total, year = build.load_india_employment(data_dir)
    assert year == 2025 and total == 2000
    assert scores(emp, "isco2", "workers_thousands") == {"61": 1000, "92": 500, "52": 300, "25": 200}


def test_modelled_employment_is_the_all_adults_total_for_the_survey_year(data_dir):
    assert build.load_modelled_employment(data_dir, 2025) == 2500
    assert build.load_modelled_employment(data_dir, 2024) == 2400
    with pytest.raises(ValueError, match="2023"):
        build.load_modelled_employment(data_dir, 2023)


def test_scaling_changes_the_counts_and_nothing_else(us, emp):
    scaled = build.scale_to(emp, 2500)
    assert scores(scaled, "isco2", "workers_thousands") == pytest.approx({"61": 1250, "92": 625, "52": 375, "25": 250})
    assert scores(scaled, "isco2", "survey_workers_thousands") == {"61": 1000, "92": 500, "52": 300, "25": 200}
    assert build.headline(build.india_estimate(us, scaled)) == pytest.approx(build.headline(build.india_estimate(us, emp)))
    before = build.job_group_table(build.india_estimate(us, emp), SMALL_JOB_GROUPS).set_index("job_group")
    after = build.job_group_table(build.india_estimate(us, scaled), SMALL_JOB_GROUPS).set_index("job_group")
    assert after.workers_millions.sum() == pytest.approx(2.5)
    for column in ["share_of_workers_pct", "theoretical_capability_pct", "observed_exposure_pct"]:
        assert after[column].to_dict() == pytest.approx(before[column].to_dict())


def test_india_employment_rejects_a_duplicated_group(data_dir, tmp_path):
    with open(tmp_path / "ilo_ind_oc2.csv", "a") as f:
        f.write("IND,BX:2,EMP,SEX_T,OC2_ISCO08_61,2025,900\n")
    with pytest.raises(ValueError, match="more than once"):
        build.load_india_employment(data_dir)


def test_india_employment_rejects_a_missing_total(data_dir, tmp_path):
    path = tmp_path / "ilo_ind_oc2.csv"
    path.write_text("".join(line for line in path.read_text().splitlines(True) if "TOTAL,2025" not in line))
    with pytest.raises(ValueError, match="one total row"):
        build.load_india_employment(data_dir)


def test_farmers_are_half_farm_managers_and_half_farmworkers(us, emp):
    india = build.india_estimate(us, emp)
    assert scores(india, "isco2", "theory")["61"] == pytest.approx(0.35)    # (0.5 + 0.2) / 2
    assert scores(india, "isco2", "observed")["61"] == pytest.approx(0.01)  # (0.0 + 0.02) / 2
    assert scores(india, "isco2", "us_occupations")["61"] == 3              # one farm manager, two farmworkers


def test_farm_labourers_are_scored_as_farmworkers_not_landscaping_workers(us, emp):
    india = build.india_estimate(us, emp)
    assert scores(india, "isco2", "theory")["92"] == pytest.approx(0.2)
    assert scores(india, "isco2", "observed")["92"] == pytest.approx(0.02)
    assert scores(india, "isco2", "us_occupations")["92"] == 2
    as_mapped = build.india_estimate(us, emp, farm_labourers_as_mapped=True)
    assert scores(as_mapped, "isco2", "theory")["92"] == pytest.approx(0.05)   # landscaping workers pull it down


def test_composition_weights_add_up_to_one_in_every_group(us):
    composition = build.group_composition(us)
    assert composition.groupby("isco2").weight.sum().to_dict() == pytest.approx(
        {"25": 1, "52": 1, "61": 1, "63": 1, "92": 1})
    cultivators = composition[composition.isco2 == "61"].set_index("soc6").weight.to_dict()
    # Half to the farm manager; the other half split between the farmworkers by employment, 300 to 100.
    assert cultivators == pytest.approx({"11-9013": 0.5, "45-2092": 0.375, "45-2093": 0.125})
    assert "37-3011" not in set(composition.soc6)   # mapped to group 92, but not one of the picked farmworkers


def test_subsistence_farmers_follow_the_cultivators_unless_told_otherwise(us, emp):
    emp = pd.concat([emp, pd.DataFrame([{"isco2": "63", "workers_thousands": 100}])], ignore_index=True)
    assert scores(build.india_estimate(us, emp), "isco2", "theory")["63"] == pytest.approx(0.35)
    as_farmworkers = build.india_estimate(us, emp, subsistence_as_farmworkers=True)
    assert scores(as_farmworkers, "isco2", "theory")["63"] == pytest.approx(0.2)
    assert scores(as_farmworkers, "isco2", "theory")["61"] == pytest.approx(0.35)   # cultivators are untouched


def test_a_missing_farm_occupation_stops_the_build(us, emp):
    with pytest.raises(ValueError, match="45-2093 is not in the source data"):
        build.india_estimate(us[us.soc6 != "45-2093"], emp)


def test_occupation_contributions_add_up_to_the_headline(us, emp):
    table = build.occupation_contributions(us, emp)
    theory, observed = build.headline(build.india_estimate(us, emp))
    assert table.theory_points.sum() == pytest.approx(100 * theory)
    assert table.observed_points.sum() == pytest.approx(100 * observed)
    assert table.theory_points.is_monotonic_decreasing              # largest contributor first
    top = table.iloc[0]
    # The farm manager stands in for half of group 61, which is half of all workers: 0.5 * 0.5 * 0.5.
    assert (top.isco2, top.soc6, top.title) == ("61", "11-9013", "Farmers, Ranchers, and Other Agricultural Managers")
    assert top.theory_points == pytest.approx(12.5)
    unscored = table[table.soc6 == "15-1299"].iloc[0]
    assert unscored.observed_points == 0 and unscored.theory_points > 0   # no observed score: adds nothing to it


def test_joint_range_spans_the_choices_varied_together(us, emp, monkeypatch):
    (theory_low, theory_high), (observed_low, observed_high) = build.joint_range(us, emp)
    theory, observed = build.headline(build.india_estimate(us, emp))
    assert theory_low < theory < theory_high and observed_low < observed < observed_high
    # Lowest theory: farmers at a quarter managers, sales as cashiers, GPT-4 ratings, landscapers counted.
    lowest = build.headline(build.india_estimate(
        us, emp, farm_manager_share=0.25, score_as={"52": "41-2011"}, theory_ratings=(build.GPT4_RATING,),
        farm_labourers_as_mapped=True))[0]
    assert theory_low == pytest.approx(lowest)
    monkeypatch.setattr(build, "JOINT_CHOICES", {"farm_manager_share": [0.5]})
    assert build.joint_range(us, emp) == ((pytest.approx(theory),) * 2, (pytest.approx(observed),) * 2)


def test_headline_weights_groups_by_workers(us, emp):
    theory, observed = build.headline(build.india_estimate(us, emp))
    assert theory == pytest.approx(0.371)    # (1000*0.35 + 500*0.2 + 300*0.44 + 200*0.8) / 2000
    assert observed == pytest.approx(0.097)  # (1000*0.01 + 500*0.02 + 300*0.18 + 200*0.6) / 2000


@pytest.mark.parametrize("changes, theory, observed", [
    ({"farm_manager_share": 1.0}, 0.446, 0.092),
    ({"farm_manager_share": 0.0}, 0.296, 0.102),
    ({"score_as": {"52": "41-2011"}}, 0.365, 0.085),
    ({"score_as": {"52": "41-2031"}}, 0.380, 0.115),
    ({"theory_ratings": (build.GPT4_RATING,)}, 1010 / 3000, 0.097),  # (1000*0.3 + 500*0.2 + 300*0.4 + 200*2.3/3) / 2000
    ({"theory_ratings": build.TOOLS_AT_HALF}, 0.371 / 2, 0.097),  # every beta rating is half its gamma
    ({"theory_ratings": build.NO_TOOLS}, 0.371 / 4, 0.097),       # and every alpha rating a quarter
    ({"farm_labourers_as_mapped": True}, 0.3335, 0.09325),        # group 92 at 0.05 and 0.005, not 0.2 and 0.02
    ({"use_employment": False}, 0.3725, 0.100),
])
def test_one_assumption_changed(us, emp, changes, theory, observed):
    got_theory, got_observed = build.headline(build.india_estimate(us, emp, **changes))
    assert got_theory == pytest.approx(theory)
    assert got_observed == pytest.approx(observed)


def test_scoring_a_group_as_an_unknown_occupation_fails(us, emp):
    with pytest.raises(ValueError, match="99-9999"):
        build.india_estimate(us, emp, score_as={"52": "99-9999"})


def test_sensitivity_table_starts_with_the_published_estimate(us, emp):
    table = build.sensitivity_table(us, emp)
    assert list(table.scenario) == [name for name, _ in build.SCENARIOS]
    assert table.scenario[0] == "Published estimate"
    assert table.india_theoretical_pct[0] == pytest.approx(37.1)
    assert table.india_observed_pct[0] == pytest.approx(9.7)


def test_job_groups_roll_up_and_sort_by_workers(us, emp):
    groups = build.job_group_table(build.india_estimate(us, emp), SMALL_JOB_GROUPS)
    assert list(groups.job_group) == ["Farm", "Sales", "IT"]
    farm = groups.set_index("job_group").loc["Farm"]
    assert farm.workers_millions == pytest.approx(1.5)
    assert farm.share_of_workers_pct == pytest.approx(75.0)
    assert farm.theoretical_capability_pct == pytest.approx(30.0)    # (1000*0.35 + 500*0.2) / 1500
    assert farm.observed_exposure_pct == pytest.approx(100 * 20 / 1500)


def test_us_estimate_weights_major_groups_by_bls_employment(us, data_dir):
    theory, observed = build.us_estimate(us, data_dir)
    assert theory == pytest.approx(0.476)    # (0.5*100 + 0.8*100 + 0.44*200 + 0.2*100) / 500
    assert observed == pytest.approx(0.196)  # (0.0*100 + 0.6*100 + 0.18*200 + 0.02*100) / 500


def test_us_estimate_fails_when_a_major_group_has_no_scores(us, data_dir, tmp_path):
    with open(tmp_path / "bls_employment_may_2023.csv", "a") as f:
        f.write("Legal Occupations,50\n")
    with pytest.raises(ValueError, match="Legal Occupations"):
        build.us_estimate(us, data_dir)


class TestCheck:
    """The sanity checks need a realistic total, so scale the miniature workforce up to 500 million."""

    @pytest.fixture
    def inputs(self, us, emp):
        emp = emp.assign(workers_thousands=emp.workers_thousands * 250)
        india = build.india_estimate(us, emp)
        return india, emp, 500_000.0, build.job_group_table(india, SMALL_JOB_GROUPS)

    def test_passes_on_consistent_inputs(self, inputs):
        build.check(*inputs, job_groups=SMALL_JOB_GROUPS)

    def test_rejects_an_implausible_total(self, inputs):
        india, emp, _, groups = inputs
        with pytest.raises(ValueError, match="total employment"):
            build.check(india, emp, 2000.0, groups, job_groups=SMALL_JOB_GROUPS)

    def test_rejects_groups_that_do_not_add_up(self, inputs):
        india, emp, _, groups = inputs
        with pytest.raises(ValueError, match="add up"):
            build.check(india, emp, 600_000.0, groups, job_groups=SMALL_JOB_GROUPS)

    def test_accepts_counts_scaled_to_a_modelled_total(self, us, inputs):
        _, emp, total, _ = inputs
        india = build.india_estimate(us, build.scale_to(emp, 600_000.0))
        groups = build.job_group_table(india, SMALL_JOB_GROUPS)
        build.check(india, emp, total, groups, job_groups=SMALL_JOB_GROUPS, modelled_total_k=600_000.0)

    def test_rejects_a_modelled_total_out_of_line_with_the_survey(self, inputs):
        india, emp, total, groups = inputs
        with pytest.raises(ValueError, match="out of line"):
            build.check(india, emp, total, groups, job_groups=SMALL_JOB_GROUPS, modelled_total_k=900_000.0)

    def test_rejects_counts_that_were_not_scaled_to_the_modelled_total(self, inputs):
        india, emp, total, groups = inputs   # groups still add up to the survey's 500 million
        with pytest.raises(ValueError, match="modelled total"):
            build.check(india, emp, total, groups, job_groups=SMALL_JOB_GROUPS, modelled_total_k=600_000.0)

    def test_rejects_us_occupations_that_mostly_lack_employment(self, us, inputs):
        build.check(*inputs, job_groups=SMALL_JOB_GROUPS, us=us.assign(has_employment=True))
        with pytest.raises(ValueError, match="2 of 10 US occupations have no employment figure"):
            build.check(*inputs, job_groups=SMALL_JOB_GROUPS, us=us)   # 2 of 10 is over the 5% limit

    def test_rejects_a_civilian_us_occupation_with_no_isco_group(self, us, inputs):
        us = us.assign(has_employment=True)
        build.check(*inputs, job_groups=SMALL_JOB_GROUPS, us=us)   # the military occupation is allowed to have none
        with pytest.raises(ValueError, match=r"no ISCO group: \['41-2011'\]"):
            build.check(*inputs, job_groups=SMALL_JOB_GROUPS, us=us.assign(isco2=us.isco2.where(us.soc6 != "41-2011")))

    def test_rejects_an_isco_group_missing_from_the_job_groups(self, inputs):
        with pytest.raises(ValueError, match=r"differ: \['52'\]"):
            build.check(*inputs, job_groups={"IT": ["25"], "Farm": ["61", "92"]})

    def test_rejects_an_isco_group_with_no_us_match(self, inputs):
        india, emp, total, groups = inputs
        india = india.assign(observed=india.observed.where(india.isco2 != "25"))
        with pytest.raises(ValueError, match=r"no US match: \['25'\]"):
            build.check(india, emp, total, groups, job_groups=SMALL_JOB_GROUPS)


def test_the_published_job_groups_use_each_isco_group_once():
    codes = [code for group in build.JOB_GROUPS.values() for code in group]
    assert len(codes) == len(set(codes)) == 40
    assert len(build.JOB_GROUPS) == 18
