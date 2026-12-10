"""Provider contract checks: failures must preserve the last good output."""
import io
import zipfile

import pytest

from providers import google, openai
from refresh_provider import parse, refresh


def signals(csv):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        archive.writestr(openai.MEMBER, csv)
    return buffer.getvalue()


def test_openai_retains_india_periods_and_original_units():
    rows = parse(signals('quarter,country,iwa_cleaned,share_of_messages\n2026-07-01,IN,A,0.25\n2026-07-01,US,A,0.5\n'), openai)
    assert rows.country.tolist() == ['IN']
    assert rows.share_of_messages.tolist() == ['0.25']


@pytest.mark.parametrize('csv', [
    'country,wrong\nIN,1\n',
    'quarter,country,iwa_cleaned,share_of_messages\n2026-07-01,US,A,0.5\n',
    'quarter,country,iwa_cleaned,share_of_messages\n2026-07-01,IN,A,1.5\n',
    'quarter,country,iwa_cleaned,share_of_messages\n2026-07-01,IN,A,0.5\n2026-07-01,IN,A,0.2\n',
])
def test_invalid_sources_fail(csv):
    with pytest.raises(ValueError):
        parse(signals(csv), openai)


def test_google_preserves_top_jobs_without_renormalizing():
    rows = parse(b'country_code,geo_name,soc_l2_code,soc_l2_name,soc_l1_name,job_share_pct\nIN,India,15-1200,Computers,Computing,10.99\n', google)
    assert rows.job_share_pct.tolist() == ['10.99']


def test_failed_refresh_preserves_output_and_other_providers(tmp_path):
    out = tmp_path / 'output/providers/openai'
    out.mkdir(parents=True)
    (out / 'india_usage.csv').write_text('previous')
    source = tmp_path / 'bad.zip'
    source.write_bytes(signals('wrong\n1\n'))
    with pytest.raises(ValueError):
        refresh('openai', root=tmp_path, source_file=source)
    assert (out / 'india_usage.csv').read_text() == 'previous'
    assert not (tmp_path / 'output/providers/google').exists()
