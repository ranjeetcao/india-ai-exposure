"""Google ATLAS: published India occupation usage shares."""
URL = ('https://ai.google/economy/atlas/embed-report-2026/atlas2026/data/'
       'visualizations/geography/global_dorling_queries_dp_top_jobs_soc_l2_08_31_2026.csv')
MEMBER = None
COUNTRY_COLUMN = 'country_code'
REQUIRED = {'country_code', 'geo_name', 'soc_l2_code', 'soc_l2_name', 'soc_l1_name', 'job_share_pct'}
KEYS = ['country_code', 'soc_l2_code']
VALUE = 'job_share_pct'
MAX_VALUE = 100
METADATA = {
    'dataset': 'Google AI & Economy ATLAS v1.0',
    'source_page': 'https://ai.google/economy/atlas/',
    'methodology': 'https://ai.google/economy/atlas/methodology/',
    'license': 'No dataset-specific reuse license verified; consult Google terms before redistribution',
    'attribution': 'Google AI & Economy ATLAS v1.0 (2026). India rows extracted without changing values.',
    'period': '2026-04-06 through 2026-04-19; filename 08_31_2026 is an asset version, not observation date',
    'metric': 'Published occupation usage share within country; top-jobs export, not a complete occupational distribution',
    'unit': 'percent',
    'limitations': 'Differentially private platform aggregates. Missing occupations are not zero. Not worker adoption, national task coverage, or comparable to Anthropic exposure scores.',
}
