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

# ISCO-08 groups and US occupations that the assumptions below refer to.
CULTIVATORS, SUBSISTENCE_FARMERS, FARM_LABOURERS, SALES_WORKERS = "61", "63", "92", "52"
CASHIERS, RETAIL_SALESPERSONS = "41-2011", "41-2031"

# Indian cultivators (group 61) are mostly smallholders doing manual work, unlike the US
# occupation "farmers, ranchers and agricultural managers". Assumption: treat them as half
# US farm managers and half US farmworkers (group 92). Subsistence farmers (63) get the same.
FARM_MANAGER_SHARE = 0.5

# Each scenario changes one assumption and leaves the rest as published.
SCENARIOS = [
    ("Published estimate", {}),
    ("Farmers scored as US farm managers only", {"farm_manager_share": 1.0}),
    ("Farmers scored as US farmworkers only", {"farm_manager_share": 0.0}),
    ("Shop and market sales scored as US cashiers only", {"score_as": {SALES_WORKERS: CASHIERS}}),
    ("Shop and market sales scored as US retail salespersons only", {"score_as": {SALES_WORKERS: RETAIL_SALESPERSONS}}),
    ("Theoretical capability from human ratings only", {"theory_ratings": (HUMAN_RATING,)}),
    ("Theoretical capability from GPT-4 ratings only", {"theory_ratings": (GPT4_RATING,)}),
    ("US occupations weighted equally inside each job group", {"use_openings": False}),
]


def load_us_occupations(data_dir):
    """One row per US occupation (SOC 2018, six-digit) with its scores, ISCO group and weight."""
    observed = pd.read_csv(f"{data_dir}/job_exposure.csv").rename(
        columns={"occ_code": "soc6", "observed_exposure": "observed"})

    eloundou = pd.read_csv(f"{data_dir}/occ_level.csv")
    eloundou["soc6"] = eloundou["O*NET-SOC Code"].str[:7]
    ratings = eloundou.groupby("soc6")[[HUMAN_RATING, GPT4_RATING]].mean().reset_index()

    openings = pd.read_csv(f"{data_dir}/wage_data.csv")
    openings["soc6"] = openings.SOCcode.str[:7]
    openings = openings.groupby("soc6").JobForecast.max().reset_index()

    us = observed.merge(ratings, on="soc6", how="outer").merge(openings, on="soc6", how="left")
    us["isco2"] = us.soc6.map(soc_to_isco2)
    us["major"] = us.soc6.str[:2]
    # Weight of each US occupation inside its group: O*NET projected job openings. Occupations
    # with no figure get the median of their ISCO group, or the overall median if that is missing.
    us["openings"] = us.JobForecast.where(us.JobForecast > 0)
    us["openings"] = us.openings.fillna(us.groupby("isco2").openings.transform("median")).fillna(us.openings.median())
    return us


def with_theory(us, theory_ratings=(HUMAN_RATING, GPT4_RATING)):
    """Add the theoretical capability score: the mean of the chosen ratings."""
    return us.assign(theory=us[list(theory_ratings)].mean(axis=1))


def weighted_mean(values, weights):
    """Weighted mean that skips missing values. NaN when nothing is left."""
    keep = values.notna()
    return np.average(values[keep], weights=weights[keep]) if keep.any() else np.nan


def score_groups(us, by, use_openings=True):
    """Average the US occupation scores within each value of `by` ("isco2" or "major")."""
    weights = us.openings if use_openings else pd.Series(1.0, index=us.index)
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
                   use_openings=True, score_as=None):
    """Score every Indian ISCO group. Returns `emp` with theory and observed columns added.

    score_as maps an ISCO group to one US occupation whose scores replace the group average.
    """
    us = with_theory(us, theory_ratings)
    india = emp.merge(score_groups(us, "isco2", use_openings), on="isco2", how="left")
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


def check(india, emp, total_k, groups, job_groups=JOB_GROUPS):
    """Fail loudly rather than publish a broken chart."""
    if not 350_000 < total_k < 700_000:
        raise ValueError(f"India total employment looks wrong: {total_k}")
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
    emp, total_k, year = load_india_employment(data_dir)
    india = india_estimate(us, emp)
    groups = job_group_table(india)
    check(india, emp, total_k, groups)
    india_theory, india_observed = headline(india)
    us_theory, us_observed = us_estimate(us, data_dir)

    groups.round(1).to_csv(f"{out_dir}/india_ai_exposure_by_job_group.csv", index=False)
    india.assign(
        us_occupations=india.us_occupations.astype("Int64"),
        theoretical_capability_pct=100 * india.theory, observed_exposure_pct=100 * india.observed,
    )[["isco2", "workers_thousands", "us_occupations", "theoretical_capability_pct", "observed_exposure_pct"]
      ].round(2).to_csv(f"{out_dir}/india_ai_exposure_by_isco2.csv", index=False)
    sensitivity_table(us, emp).round(1).to_csv(f"{out_dir}/sensitivity.csv", index=False)
    result = {
        "employment_year": year,
        "workers_millions": round(total_k / 1000, 1),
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
