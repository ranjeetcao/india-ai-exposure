"""Google ATLAS: India's row in the published geography file (work share and top occupation groups)."""
URL = 'https://ai.google/economy/atlas/embed-report-2026/atlas2026/data/atlas_v1_public_data.zip'
MEMBER = 'atlas_v1_geography_intensity.csv'
COUNTRY_COLUMN = 'geo_id'
TOP_OCCUPATIONS = [(f'top_occupation_{n}', f'top_occupation_{n}_pct') for n in (1, 2, 3)]
REQUIRED = {'geo_id', 'geo_level', 'geo_name', 'work_share_pct', 'intensity_quintile',
            *(column for pair in TOP_OCCUPATIONS for column in pair)}
KEYS = ['geo_id']
VALUE = 'work_share_pct'
MAX_VALUE = 100
METADATA = {
    'dataset': 'Google AI & Economy ATLAS v1.0',
    'source_page': 'https://ai.google/economy/atlas/',
    'methodology': 'https://ai.google/economy/atlas/methodology/',
    'license': 'CC-BY-4.0',
    'attribution': ("Iscenko et al. (2026), Google's AI & Economy ATLAS v1.0: Mapping Gemini Usage in the Economy, "
                    'Google Research Technical Report. India row extracted without changing values.'),
    'period': '2026-04-06 through 2026-04-19',
    'metric': ('One row per country: share of conversations classed as work, per-capita adoption quintile, top '
               'three languages and top three SOC minor occupation groups with their percentage shares'),
    'unit': 'percent',
    'limitations': ('Differentially private aggregates from the Gemini app and Google AI Mode. Only the top three '
                    'occupation groups are published, so missing groups are not zero. The data README defines the '
                    'occupation figure as a percentage share; the methodology glossary calls it relative volume '
                    'per capita. Not worker adoption or task coverage.'),
}
