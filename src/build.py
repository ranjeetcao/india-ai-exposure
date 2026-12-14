"""Map US occupation-level AI exposure onto India's workforce.

Usage: python -I src/build.py <data_dir> <output_dir>
"""
import json, os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from soc_to_isco import soc_to_isco2  # noqa: E402

# India job groups shown in the chart, as lists of ISCO-08 two-digit groups.
JOB_GROUPS = {
    "Farmers and farm labourers": ["61", "62", "63", "92"],
    "Labourers: construction, factory, transport": ["93"],
    "Shop and market sales": ["52"],
    "Garment, food and handicraft trades": ["73", "75"],
    "Drivers and vehicle operators": ["83"],
    "Personal services, care and security": ["51", "53", "54"],
    "Building trades": ["71"],
    "Cleaners, helpers and street workers": ["91", "94", "95", "96"],
    "Metal, machinery and electrical trades": ["72", "74"],
    "Managers": ["11", "12", "13", "14"],
    "Teachers": ["23"],
    "Clerks and back-office staff": ["41", "42", "43", "44"],
    "Business, finance and admin professionals": ["24", "33"],
    "Machine operators and assemblers": ["81", "82"],
    "Health workers": ["22", "32"],
    "Engineers, scientists and technicians": ["21", "31"],
    "Legal, social, cultural and media": ["26", "34"],
    "IT professionals and technicians": ["25", "35"],
}

# Eloundou et al.'s gamma measure: a task counts if a language model, alone or with tools,
# could make it at least twice as fast. Rated once by people and once by GPT-4.
HUMAN_RATING, GPT4_RATING = "human_rating_gamma", "dv_rating_gamma"
# Their two narrower measures. Beta counts a task that needs extra tools as half a task.
# Alpha counts only tasks a language model can speed up with no extra tools.
TOOLS_AT_HALF = ("human_rating_beta", "dv_rating_beta")
NO_TOOLS = ("human_rating_alpha", "dv_rating_alpha")
RATINGS = [HUMAN_RATING, GPT4_RATING, *TOOLS_AT_HALF, *NO_TOOLS]

# The BLS employment table reports these groups of occupations as one combined row.
# Assumption: split each combined row equally among its occupations that have scores.
COMBINED_BLS_ROWS = {
    "13-1020": ["13-1021", "13-1022", "13-1023"],   # buyers and purchasing agents
    "13-2020": ["13-2022", "13-2023"],              # property appraisers and assessors
    "21-1018": ["21-1011", "21-1014"],              # substance abuse and mental health counsellors
    "25-2052": ["25-2055", "25-2056"],              # special education teachers, kindergarten and elementary
    "25-9045": ["25-9042", "25-9043"],              # teaching assistants
    "29-2010": ["29-2011", "29-2012"],              # clinical laboratory technologists and technicians
    "31-1120": ["31-1121", "31-1122"],              # home health and personal care aides
    "39-7010": ["39-7011", "39-7012"],              # tour and travel guides
    "47-4090": ["47-4091", "47-4099"],              # miscellaneous construction workers
    "51-2028": ["51-2022", "51-2023"],              # electrical and electromechanical assemblers
    "51-2090": ["51-2092", "51-2099"],              # miscellaneous assemblers and fabricators
    "53-1047": ["53-1042", "53-1043", "53-1044"],   # supervisors of transport and material-moving workers
}
BLS_SHEET = "Table 1.2"   # employment by detailed occupation, 2022 and projected 2032
BLS_CODE, BLS_TYPE, BLS_EMPLOYMENT = "2022 National Employment Matrix code", "Occupation type", "Employment, 2022"
# Stop if more than this share of US occupations has no employment figure: that would mean the
# employment file and the score files no longer use the same occupation codes.
MAX_WITHOUT_EMPLOYMENT = 0.05

# ISCO-08 groups and US occupations that the assumptions below refer to.
CULTIVATORS, SUBSISTENCE_FARMERS, FARM_LABOURERS, SALES_WORKERS = "61", "63", "92", "52"
CASHIERS, RETAIL_SALESPERSONS = "41-2011", "41-2031"

# Indian cultivators (group 61) are mostly smallholders doing manual work, unlike the US
# occupation "farmers, ranchers and agricultural managers". Assumption: treat them as half
# US farm managers and half US farmworkers (group 92). Subsistence farmers (63) get the same.
FARM_MANAGER_SHARE = 0.5
MILITARY = "55"   # SOC major group with no ISCO group in India's civilian employment data
ALL_ADULTS = "AGE_YTHADULT_YGE15"   # ILOSTAT's code for everyone aged 15 and over

# Each scenario changes one assumption and leaves the rest as published.
SCENARIOS = [
    ("Published estimate", {}),
    ("Farmers scored as US farm managers only", {"farm_manager_share": 1.0}),
    ("Farmers scored as US farmworkers only", {"farm_manager_share": 0.0}),
    ("Shop and market sales scored as US cashiers only", {"score_as": {SALES_WORKERS: CASHIERS}}),
    ("Shop and market sales scored as US retail salespersons only", {"score_as": {SALES_WORKERS: RETAIL_SALESPERSONS}}),
    ("Theoretical exposure from human ratings only", {"theory_ratings": (HUMAN_RATING,)}),
    ("Theoretical exposure from GPT-4 ratings only", {"theory_ratings": (GPT4_RATING,)}),
    ("Theoretical exposure with tasks that need extra tools counted as half", {"theory_ratings": TOOLS_AT_HALF}),
    ("Theoretical exposure from a language model with no extra tools", {"theory_ratings": NO_TOOLS}),
    ("US occupations weighted equally inside each job group", {"use_employment": False}),
]


def load_us_employment(data_dir):
    """US employment in 2022 per occupation code (SOC 2018), in thousands.

    From Table 1.2 of the BLS Employment Projections 2022-32. It counts all workers, including
    the self-employed and farm workers, whom the BLS wage survey leaves out.
    """
    table = pd.read_excel(f"{data_dir}/occupation_2023_final.xlsx", sheet_name=BLS_SHEET, header=1)
    missing = {BLS_CODE, BLS_TYPE, BLS_EMPLOYMENT} - set(table.columns)
    if missing:
        raise ValueError(f"BLS employment table: missing columns {sorted(missing)}")
    table = table[table[BLS_TYPE] == "Line item"]   # the other rows are subtotals
    if table[BLS_CODE].duplicated().any():
        raise ValueError("BLS employment table: an occupation appears more than once")
    employment = pd.to_numeric(table[BLS_EMPLOYMENT], errors="coerce")
    return pd.Series(employment.values, index=table[BLS_CODE].values).dropna()


def load_us_occupations(data_dir):
    """One row per US occupation (SOC 2018, six-digit) with its scores, ISCO group and weight."""
    observed = pd.read_csv(f"{data_dir}/job_exposure.csv").rename(
        columns={"occ_code": "soc6", "observed_exposure": "observed"})

    eloundou = pd.read_csv(f"{data_dir}/occ_level.csv")
    eloundou["soc6"] = eloundou["O*NET-SOC Code"].str[:7]
    ratings = eloundou.groupby("soc6")[RATINGS].mean().reset_index()

    us = observed.merge(ratings, on="soc6", how="outer")
    us["isco2"] = us.soc6.map(soc_to_isco2)
    us["major"] = us.soc6.str[:2]

    # Weight of each US occupation inside its group: the number of people employed in it.
    bls = load_us_employment(data_dir)
    us["employment"] = us.soc6.map(bls)
    for combined, members in COMBINED_BLS_ROWS.items():
        share = us.soc6.isin(members) & us.employment.isna()
        if combined in bls.index and share.any():
            us.loc[share, "employment"] = bls[combined] / share.sum()
    # Occupations still without a figure get the median of their ISCO group, or the overall
    # median if that is missing.
    us["has_employment"] = us.employment.notna()
    us["employment"] = (us.employment.fillna(us.groupby("isco2").employment.transform("median"))
                        .fillna(us.employment.median()))
    return us


def with_theory(us, theory_ratings=(HUMAN_RATING, GPT4_RATING)):
    """Add the theoretical capability score: the mean of the chosen ratings."""
    return us.assign(theory=us[list(theory_ratings)].mean(axis=1))


def weighted_mean(values, weights):
    """Weighted mean that skips missing values. NaN when nothing is left."""
    keep = values.notna()
    return np.average(values[keep], weights=weights[keep]) if keep.any() else np.nan


def score_groups(us, by, use_employment=True):
    """Average the US occupation scores within each value of `by` ("isco2" or "major")."""
    weights = us.employment if use_employment else pd.Series(1.0, index=us.index)
    us = us.assign(weight=weights).dropna(subset=[by])
    return pd.DataFrame([
        {by: key, "us_occupations": len(g),
         "theory": weighted_mean(g.theory, g.weight), "observed": weighted_mean(g.observed, g.weight)}
        for key, g in us.groupby(by)
    ])


def load_india_employment(data_dir):
    """India employment by ISCO-08 two-digit group for the latest year ILOSTAT has.

    Returns (table of isco2 and workers_thousands, published total in thousands, year).
    """
    ilo = pd.read_csv(f"{data_dir}/ilo_ind_oc2.csv")
    ilo = ilo[ilo.sex == "SEX_T"]
    year = int(ilo.time.max())
    ilo = ilo[ilo.time == year]
    emp = ilo[ilo.classif1.str.match(r"OC2_ISCO08_\d\d$")].copy()
    emp["isco2"] = emp.classif1.str[-2:]
    emp = emp[["isco2", "obs_value"]].rename(columns={"obs_value": "workers_thousands"}).reset_index(drop=True)
    total = ilo[ilo.classif1 == "OC2_ISCO08_TOTAL"].obs_value
    if len(total) != 1:
        raise ValueError(f"ILOSTAT {year}: expected one total row, found {len(total)}")
    if emp.isco2.duplicated().any():
        raise ValueError(f"ILOSTAT {year}: an ISCO group appears more than once")
    return emp, float(total.iloc[0]), year


def india_estimate(us, emp, farm_manager_share=FARM_MANAGER_SHARE, theory_ratings=(HUMAN_RATING, GPT4_RATING),
                   use_employment=True, score_as=None):
    """Score every Indian ISCO group. Returns `emp` with theory and observed columns added.

    score_as maps an ISCO group to one US occupation whose scores replace the group average.
    """
    us = with_theory(us, theory_ratings)
    india = emp.merge(score_groups(us, "isco2", use_employment), on="isco2", how="left")
    for col in ["theory", "observed"]:
        managers = india.loc[india.isco2 == CULTIVATORS, col].iloc[0]
        labourers = india.loc[india.isco2 == FARM_LABOURERS, col].iloc[0]
        blend = farm_manager_share * managers + (1 - farm_manager_share) * labourers
        india.loc[india.isco2.isin([CULTIVATORS, SUBSISTENCE_FARMERS]), col] = blend
        for isco2, soc6 in (score_as or {}).items():
            occupation = us.loc[us.soc6 == soc6, col]
            if len(occupation) != 1:
                raise ValueError(f"US occupation {soc6} is not in the source data")
            india.loc[india.isco2 == isco2, col] = occupation.iloc[0]
    return india


def load_modelled_employment(data_dir, year):
    """The ILO's modelled estimate of India's total employment in `year`, in thousands.

    The labour force survey's weights add up to far fewer adults than India has, so its worker
    counts are too low. The modelled series is built on United Nations population estimates.
    """
    ilo = pd.read_csv(f"{data_dir}/ilo_ind_modelled_employment.csv")
    total = ilo[(ilo.sex == "SEX_T") & (ilo.classif1 == ALL_ADULTS) & (ilo.time == year)].obs_value
    if len(total) != 1:
        raise ValueError(f"ILO modelled estimates: expected one employment total for {year}, found {len(total)}")
    return float(total.iloc[0])


def scale_to(emp, total_k):
    """Keep every group's share of workers and make the counts add up to total_k.

    The survey's own counts stay in survey_workers_thousands. Scaling every group by the same
    factor leaves all the exposure figures as they were: those depend only on the shares.
    """
    factor = total_k / emp.workers_thousands.sum()
    return emp.assign(survey_workers_thousands=emp.workers_thousands, workers_thousands=emp.workers_thousands * factor)


def headline(india):
    """All-India (theory, observed) as fractions, weighting ISCO groups by workers."""
    weights = india.workers_thousands
    return np.average(india.theory, weights=weights), np.average(india.observed, weights=weights)


def job_group_table(india, job_groups=JOB_GROUPS):
    """Roll the ISCO groups up into the chart's job groups, largest first."""
    all_workers = india.workers_thousands.sum()
    rows = []
    for name, codes in job_groups.items():
        part = india[india.isco2.isin(codes)]
        workers = part.workers_thousands
        rows.append({
            "job_group": name,
            "workers_millions": workers.sum() / 1000,
            "share_of_workers_pct": 100 * workers.sum() / all_workers,
            "theoretical_capability_pct": 100 * np.average(part.theory, weights=workers),
            "observed_exposure_pct": 100 * np.average(part.observed, weights=workers),
        })
    return pd.DataFrame(rows).sort_values("workers_millions", ascending=False)


def us_estimate(us, data_dir):
    """United States (theory, observed) for comparison.

    US occupations are averaged within the 22 SOC major groups, then the groups are weighted
    by BLS employment. This does not pass through the ISCO mapping.
    """
    title = "SOC or O*NET-SOC 2019 Title"
    soc = pd.read_csv(f"{data_dir}/SOC_Structure.csv").dropna(subset=["Major Group"])
    soc = soc[["Major Group", title]].assign(major=lambda d: d["Major Group"].str[:2])
    bls = pd.read_csv(f"{data_dir}/bls_employment_may_2023.csv").merge(soc, on=title, how="left")
    bls = bls.merge(score_groups(with_theory(us), "major"), on="major", how="left")
    unmatched = bls[bls[["major", "theory", "observed"]].isna().any(axis=1)][title].tolist()
    if unmatched:
        raise ValueError(f"BLS major groups without scores: {unmatched}")
    return (np.average(bls.theory, weights=bls.bls_distribution),
            np.average(bls.observed, weights=bls.bls_distribution))


def sensitivity_table(us, emp):
    """All-India figures with one assumption changed at a time."""
    rows = []
    for name, changes in SCENARIOS:
        theory, observed = headline(india_estimate(us, emp, **changes))
        rows.append({"scenario": name, "india_theoretical_pct": 100 * theory, "india_observed_pct": 100 * observed})
    return pd.DataFrame(rows)


def check(india, emp, total_k, groups, job_groups=JOB_GROUPS, modelled_total_k=None, us=None):
    """Fail loudly rather than publish a broken chart.

    emp and total_k are the survey's own groups and total. modelled_total_k, when given, is the
    total the published worker counts were scaled to. us, when given, is the US occupation table.
    """
    if us is not None and (~us.has_employment).mean() > MAX_WITHOUT_EMPLOYMENT:
        raise ValueError(f"{(~us.has_employment).sum()} of {len(us)} US occupations have no employment figure")
    if us is not None:
        unmapped = us[us.isco2.isna() & (us.major != MILITARY)].soc6.tolist()
        if unmapped:
            raise ValueError(f"US occupations with no ISCO group: {unmapped}")
    if not 350_000 < total_k < 700_000:
        raise ValueError(f"India total employment looks wrong: {total_k}")
    if modelled_total_k is not None:
        if not 0.8 < modelled_total_k / total_k < 1.5:
            raise ValueError(f"modelled employment {modelled_total_k} is out of line with the survey's {total_k}")
        if abs(groups.workers_millions.sum() * 1000 / modelled_total_k - 1) >= 0.001:
            raise ValueError("job groups do not add up to the modelled total")
    if abs(emp.workers_thousands.sum() / total_k - 1) >= 0.02:
        raise ValueError("ISCO groups do not add up to the total")
    grouped = [code for codes in job_groups.values() for code in codes]
    if sorted(grouped) != sorted(emp.isco2):
        raise ValueError(f"job groups and ILOSTAT groups differ: {sorted(set(grouped) ^ set(emp.isco2))}")
    if india.theory.isna().any() or india.observed.isna().any():
        raise ValueError(f"ISCO groups with no US match: {india[india.theory.isna() | india.observed.isna()].isco2.tolist()}")
    if groups.isna().any().any():
        raise ValueError("a job group has missing values")
    theory, observed = headline(india)
    if not 0 < observed < theory < 1:
        raise ValueError(f"headline figures out of order: theory {theory}, observed {observed}")


def main(data_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    us = load_us_occupations(data_dir)
    survey, survey_total_k, year = load_india_employment(data_dir)
    modelled_total_k = load_modelled_employment(data_dir, year)
    emp = scale_to(survey, modelled_total_k)
    india = india_estimate(us, emp)
    groups = job_group_table(india)
    check(india, survey, survey_total_k, groups, modelled_total_k=modelled_total_k, us=us)
    india_theory, india_observed = headline(india)
    us_theory, us_observed = us_estimate(us, data_dir)

    groups.round(1).to_csv(f"{out_dir}/india_ai_exposure_by_job_group.csv", index=False)
    india.assign(
        us_occupations=india.us_occupations.astype("Int64"),
        theoretical_capability_pct=100 * india.theory, observed_exposure_pct=100 * india.observed,
    )[["isco2", "workers_thousands", "survey_workers_thousands", "us_occupations", "theoretical_capability_pct",
       "observed_exposure_pct"]].round(2).to_csv(f"{out_dir}/india_ai_exposure_by_isco2.csv", index=False)
    sensitivity_table(us, emp).round(1).to_csv(f"{out_dir}/sensitivity.csv", index=False)
    result = {
        "employment_year": year,
        "workers_millions": round(modelled_total_k / 1000, 1),
        "survey_workers_millions": round(survey_total_k / 1000, 1),
        "india_theoretical_pct": round(100 * india_theory, 1),
        "india_observed_pct": round(100 * india_observed, 1),
        "us_theoretical_pct": round(100 * us_theory, 1),
        "us_observed_pct": round(100 * us_observed, 1),
    }
    with open(f"{out_dir}/headline.json", "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
