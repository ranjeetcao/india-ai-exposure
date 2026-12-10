"""OpenAI Signals: India work-activity shares, independent of exposure estimates."""
URL = 'https://cdn.openai.com/signals/data-download-csv.zip'
MEMBER = 'public_release_csv/share_of_work_related_messages_by_onet_iwa_country_quarter.csv'
COUNTRY_COLUMN = 'country'
REQUIRED = {'quarter', 'country', 'iwa_cleaned', 'share_of_messages'}
KEYS = ['quarter', 'country', 'iwa_cleaned']
VALUE = 'share_of_messages'
MAX_VALUE = 1
METADATA = {
    'dataset': 'OpenAI Signals v3.0',
    'source_page': 'https://openai.com/signals/data-download/',
    'methodology': 'https://cdn.openai.com/signals/data-dictionary.pdf',
    'license': 'CC-BY-4.0',
    'attribution': 'OpenAI Economic Research, OpenAI Signals v3.0 (2026). India rows extracted without changing values.',
    'metric': 'Share of work-related consumer ChatGPT messages by O*NET intermediate work activity within country and quarter',
    'unit': 'fraction',
    'limitations': 'Differentially private aggregates, rounded values; excludes enterprise and Codex. Not worker adoption or task coverage. Other IWA is a grouped privacy category.',
}
