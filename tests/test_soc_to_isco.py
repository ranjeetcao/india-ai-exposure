"""The hand-built SOC to ISCO-08 mapping."""
import csv
from collections import Counter
from pathlib import Path

import pytest

from soc_to_isco import CORRECTED, EXACT, PREFIX, soc_to_isco2

AUDIT = Path(__file__).resolve().parents[1] / "docs" / "mapping_audit.csv"

# ISCO-08 sub-major groups, without the armed forces (01 to 03).
ISCO08_GROUPS = {
    "11", "12", "13", "14", "21", "22", "23", "24", "25", "26", "31", "32", "33", "34", "35",
    "41", "42", "43", "44", "51", "52", "53", "54", "61", "62", "63", "71", "72", "73", "74", "75",
    "81", "82", "83", "91", "92", "93", "94", "95", "96",
}


@pytest.mark.parametrize("soc6, isco2", [
    ("11-9013", "61"),  # Farmers, ranchers and other agricultural managers -> market-oriented farmers
    ("15-1252", "25"),  # Software developers -> ICT professionals
    ("15-1232", "35"),  # Computer user support specialists -> ICT technicians
    ("25-2021", "23"),  # Elementary school teachers -> teaching professionals
    ("29-1141", "22"),  # Registered nurses -> health professionals
    ("33-9032", "54"),  # Security guards -> protective services workers
    ("41-2011", "52"),  # Cashiers -> sales workers
    ("41-9091", "95"),  # Street vendors -> street and related sales workers
    ("43-9061", "41"),  # Office clerks, general -> general and keyboard clerks
    ("45-2092", "92"),  # Farmworkers, crop -> agricultural labourers
    ("47-2061", "93"),  # Construction laborers -> labourers in construction
    ("47-2111", "74"),  # Electricians -> electrical trades workers
    ("53-3032", "83"),  # Heavy truck drivers -> drivers and mobile plant operators
])
def test_known_occupations(soc6, isco2):
    assert soc_to_isco2(soc6) == isco2


def test_military_occupations_are_left_out():
    assert soc_to_isco2("55-1011") is None


def test_an_unknown_major_group_maps_to_nothing():
    assert soc_to_isco2("99-9999") is None


@pytest.mark.parametrize("code", ["11-1011.00", "11-101", "111011", "", "chief executives"])
def test_anything_but_a_six_digit_code_is_rejected(code):
    # "11-1011.00" used to slip past the exact-code table and come back as group 12, not 11.
    with pytest.raises(ValueError, match="not a six-digit SOC code"):
        soc_to_isco2(code)


def test_exact_codes_win_over_prefixes():
    assert soc_to_isco2("41-3091") == "33"  # sales representatives of services, by exact code
    assert soc_to_isco2("41-2031") == "52"  # retail salespersons, by the "41-" prefix


def test_the_longest_prefix_wins():
    assert soc_to_isco2("21-2011") == "26"  # clergy: "21-2011" beats "21-2"
    assert soc_to_isco2("21-2021") == "34"  # directors of religious activities: "21-2" beats "21-"
    assert soc_to_isco2("21-1013") == "26"  # marriage and family therapists: only "21-" applies


def test_audited_corrections_win_over_the_rules():
    assert soc_to_isco2("21-1012") == "23"  # school counsellors are teaching professionals (ISCO-08 unit 2359)
    assert soc_to_isco2("29-1292") == "32"  # dental hygienists: unit 3251, not health professionals
    assert soc_to_isco2("37-1012") == "61"  # landscaping supervisors: unit 6113, not cleaning supervisors
    assert EXACT["37-1012"] == "51" and CORRECTED["37-1012"] == "61"   # the correction is what answers


def test_the_published_audit_list_matches_the_corrections():
    with open(AUDIT, newline="") as f:
        audit = list(csv.DictReader(f))
    assert {row["soc6"]: row["isco2_alternative"] for row in audit if row["finding"] == "corrected"} == CORRECTED
    left_alone = [row for row in audit if row["finding"] != "corrected"]
    assert Counter(row["finding"] for row in left_alone) == {"doubtful": 24, "split": 9}
    for row in left_alone:
        assert soc_to_isco2(row["soc6"]) == row["isco2_before_audit"] != row["isco2_alternative"]
    assert all(row["isco08_unit_group"] and row["reason"] for row in audit)


def test_every_target_is_an_isco08_group():
    assert set(EXACT.values()) | set(CORRECTED.values()) | {group for _, group in PREFIX} <= ISCO08_GROUPS


def test_every_isco08_group_except_subsistence_farmers_is_reachable():
    # No US occupation matches subsistence farming (63); build.py scores it like group 61.
    assert set(EXACT.values()) | {group for _, group in PREFIX} == ISCO08_GROUPS - {"63"}


def test_codes_are_well_formed():
    assert all(len(code) == 7 and code[2] == "-" and code.replace("-", "").isdigit() for code in EXACT)
    assert len({prefix for prefix, _ in PREFIX}) == len(PREFIX)
