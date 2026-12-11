"""Anthropic Economic Index: India's Claude usage by work activity and occupation group."""
URL = ('https://huggingface.co/datasets/Anthropic/EconomicIndex/resolve/main/'
       'release_2026_06_26/data/aei_claude_ai_2026-06-26.csv')
MEMBER = None
COUNTRY_COLUMN = 'geo_id'
COUNTRY_VALUE = 'IND'
REQUIRED = {'date_start', 'date_end', 'geo_id', 'geo_level', 'category_name', 'hierarchy_level',
            'metric_id', 'value', 'node_name', 'node_external_id'}
KEYS = ['date_start', 'category_name', 'hierarchy_level', 'metric_id', 'node_external_id']
VALUE = 'value'
MAX_VALUE = 100
# The source has every metric for every geography. Keep India's shares by work activity
# (O*NET intermediate and generalized work activities) and by occupation (SOC detailed
# occupations and major groups), and the country-level figures that put them in context.
ROWS = [
    {'category_name': ['onet'], 'hierarchy_level': ['2', '3'], 'metric_id': ['pct']},
    {'category_name': ['soc_occupation'], 'hierarchy_level': ['0', '1'], 'metric_id': ['pct']},
    {'category_name': ['overall'], 'metric_id': ['usage_pct', 'usage_per_capita_index', 'use_case_work_pct',
                                                 'use_case_personal_pct', 'use_case_coursework_pct']},
]
METADATA = {
    'dataset': 'Anthropic Economic Index, release 2026-06-26',
    'source_page': 'https://huggingface.co/datasets/Anthropic/EconomicIndex',
    'methodology': ('https://huggingface.co/datasets/Anthropic/EconomicIndex/blob/main/'
                    'release_2026_06_26/data_documentation.md'),
    'license': 'CC-BY',
    'attribution': ('Anthropic, Anthropic Economic Index report: Cadences (2026-06-26). '
                    'India rows extracted without changing values.'),
    'metric': ("pct: percentage of India's Claude usage in each O*NET work activity or SOC occupation, "
               'by calendar month. Overall rows: use-case split, share of global usage, per-capita index.'),
    'unit': 'percent, except usage_per_capita_index',
    'limitations': ('Claude chat and Cowork on Free, Pro and Max plans; API usage is published only globally. '
                    "Cells below Anthropic's privacy thresholds are not published: missing is not zero. "
                    'Shares are of all usage, including personal and coursework use. Automated classification. '
                    'Not worker adoption.'),
}
