"""A miniature copy of every source file, small enough to check the arithmetic by hand."""
import pandas as pd
import pytest

JOB_EXPOSURE = """occ_code,title,observed_exposure
11-9013,"Farmers, Ranchers, and Other Agricultural Managers",0.0
45-2092,Farmworkers and Laborers,0.02
45-2093,Farmworkers with Animals,0.02
37-3011,Landscaping Workers,0.0
41-2011,Cashiers,0.1
41-2031,Retail Salespersons,0.3
15-1252,Software Developers,0.5
15-1251,Computer Programmers,0.7
55-1011,Air Crew Officers,0.9
"""

# 15-1299 has two O*NET variants and no observed score. Landscaping workers (37-3011) map to the
# same ISCO group as farmworkers (92) and score zero, so it shows whether they are being used. Each occupation has all six ratings;
# beta is half of gamma and alpha a quarter, so those scenarios can be checked by hand.
def _occ_level():
    gamma = [("11-9013.00", "Farm managers", 0.4, 0.6), ("45-2092.00", "Farmworkers", 0.2, 0.2),
             ("45-2093.00", "Farmworkers with animals", 0.2, 0.2), ("37-3011.00", "Landscaping workers", 0.0, 0.0),
             ("41-2011.00", "Cashiers", 0.4, 0.4), ("41-2031.00", "Retail Salespersons", 0.4, 0.6),
             ("15-1252.00", "Software Developers", 0.8, 1.0), ("15-1251.00", "Computer Programmers", 0.9, 0.9),
             ("15-1299.08", "Computer Systems Engineers", 0.5, 0.5), ("15-1299.09", "IT Project Managers", 0.7, 0.7),
             ("55-1011.00", "Air Crew Officers", 1.0, 1.0)]
    lines = ["O*NET-SOC Code,Title,dv_rating_alpha,dv_rating_beta,dv_rating_gamma,"
             "human_rating_alpha,human_rating_beta,human_rating_gamma"]
    for code, title, gpt4, human in gamma:
        lines.append(f"{code},{title},{gpt4 / 4},{gpt4 / 2},{gpt4},{human / 4},{human / 2},{human}")
    return "\n".join(lines) + "\n"


OCC_LEVEL = _occ_level()

# Table 1.2 of the BLS projections workbook. Only "Line item" rows are occupations; the rest
# are subtotals. 15-1252 and 55-1011 have no employment figure.
BLS_OCCUPATIONS = [
    ("Total, all occupations", "00-0000", "Summary", 1800),
    ("Sales and related occupations", "41-0000", "Summary", 1000),
    ("Farm managers", "11-9013", "Line item", 100),
    ("Farmworkers", "45-2092", "Line item", 300),
    ("Farmworkers with animals", "45-2093", "Line item", 100),
    ("Landscaping workers", "37-3011", "Line item", 1200),
    ("Cashiers", "41-2011", "Line item", 600),
    ("Retail salespersons", "41-2031", "Line item", 400),
    ("Computer programmers", "15-1251", "Line item", 200),
    ("Computer occupations, all other", "15-1299", "Line item", 200),
]
BLS_COLUMNS = ["2022 National Employment Matrix title", "2022 National Employment Matrix code", "Occupation type",
               "Employment, 2022"]


def write_bls_workbook(path, rows=BLS_OCCUPATIONS, columns=BLS_COLUMNS):
    """Write the table as the BLS lays it out: a title in the first row, the header in the second."""
    table = pd.DataFrame(rows, columns=columns)
    with pd.ExcelWriter(path) as workbook:
        pd.DataFrame(["Occupation.xlsx contents"]).to_excel(workbook, sheet_name="Index", header=False, index=False)
        table.to_excel(workbook, sheet_name="Table 1.2", startrow=1, index=False)


SOC_STRUCTURE = """Major Group,Minor Group,SOC or O*NET-SOC 2019 Title
11-0000,,Management Occupations
,11-1000,Top Executives
15-0000,,Computer and Mathematical Occupations
41-0000,,Sales and Related Occupations
45-0000,,"Farming, Fishing, and Forestry Occupations"
"""

BLS_EMPLOYMENT = """SOC or O*NET-SOC 2019 Title,bls_distribution
Management Occupations,100
Computer and Mathematical Occupations,100
Sales and Related Occupations,200
"Farming, Fishing, and Forestry Occupations",100
"""

# 2025 is the latest year. The 2024 and SEX_M rows must be ignored.
ILO = """ref_area,source,indicator,sex,classif1,time,obs_value
IND,BA:1,EMP,SEX_T,OC2_ISCO08_TOTAL,2025,2000
IND,BA:1,EMP,SEX_T,OC2_ISCO08_61,2025,1000
IND,BA:1,EMP,SEX_T,OC2_ISCO08_92,2025,500
IND,BA:1,EMP,SEX_T,OC2_ISCO08_52,2025,300
IND,BA:1,EMP,SEX_T,OC2_ISCO08_25,2025,200
IND,BA:1,EMP,SEX_M,OC2_ISCO08_TOTAL,2025,1200
IND,BA:1,EMP,SEX_M,OC2_ISCO08_61,2025,700
IND,BA:1,EMP,SEX_T,OC2_ISCO08_TOTAL,2024,1900
IND,BA:1,EMP,SEX_T,OC2_ISCO08_61,2024,1900
"""

# The ILO's modelled total for everyone aged 15 and over in 2025. The other rows must be ignored.
ILO_MODELLED = """ref_area,source,indicator,sex,classif1,time,obs_value
IND,XA:1,EMP,SEX_T,AGE_YTHADULT_YGE15,2025,2500
IND,XA:1,EMP,SEX_T,AGE_YTHADULT_Y15-24,2025,400
IND,XA:1,EMP,SEX_M,AGE_YTHADULT_YGE15,2025,1700
IND,XA:1,EMP,SEX_T,AGE_YTHADULT_YGE15,2024,2400
"""

FILES = {
    "job_exposure.csv": JOB_EXPOSURE,
    "occ_level.csv": OCC_LEVEL,
    "SOC_Structure.csv": SOC_STRUCTURE,
    "bls_employment_may_2023.csv": BLS_EMPLOYMENT,
    "ilo_ind_oc2.csv": ILO,
    "ilo_ind_modelled_employment.csv": ILO_MODELLED,
}


@pytest.fixture
def data_dir(tmp_path):
    for name, text in FILES.items():
        (tmp_path / name).write_text(text)
    write_bls_workbook(tmp_path / "occupation_2023_final.xlsx")
    return str(tmp_path)
