"""O*NET: names of the intermediate work activities the usage datasets are classified into.

Not a usage dataset. OpenAI publishes activity codes without names, and Anthropic names only
the activities it publishes for India, so the names come from O*NET itself.
"""
URL = 'https://www.onetcenter.org/dl_files/database/db_30_2_text/IWA%20Reference.txt'
MEMBER = None
SEPARATOR = '\t'
REQUIRED = {'Element ID', 'IWA ID', 'IWA Title'}
KEYS = ['IWA ID']
OUTPUT = 'iwa_reference.csv'
METADATA = {
    'dataset': 'O*NET 30.2 Database, IWA Reference',
    'source_page': 'https://www.onetcenter.org/database.html',
    'methodology': 'https://www.onetcenter.org/dictionary/30.2/text/iwa_reference.html',
    'license': 'CC BY 4.0',
    'attribution': ('This repository includes information from the O*NET 30.2 Database by the U.S. Department '
                    'of Labor, Employment and Training Administration (USDOL/ETA). Used under the CC BY 4.0 '
                    'license. Rows copied without changing values.'),
    'metric': 'Reference table: intermediate work activity IDs and titles',
    'unit': 'none',
    'limitations': 'Names only. Providers may classify against a different O*NET version.',
}
