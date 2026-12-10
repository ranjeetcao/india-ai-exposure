"""Provider contract checks: failures must preserve the last good output."""
import hashlib
import io
import json
import os
import zipfile

import pytest

import refresh_provider
from providers import anthropic, google, onet, openai
from refresh_provider import parse, refresh

CLAUDE_COLUMNS = "date_start,date_end,geo_id,geo_level,category_name,hierarchy_level,metric_id,value,node_name,node_external_id\n"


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


def test_anthropic_keeps_only_the_india_rows_the_tables_use():
    rows = parse((CLAUDE_COLUMNS
                  + "2026-05-01,2026-06-01,IND,country,onet,2,pct,8.6,Gather information.,4.A.1.a.1.I04\n"
                  + "2026-05-01,2026-06-01,USA,country,onet,2,pct,9.9,Gather information.,4.A.1.a.1.I04\n"      # not India
                  + "2026-05-01,2026-06-01,IND,country,onet,0,pct,0.4,Some task,123\n"                           # task level
                  + "2026-05-01,2026-06-01,IND,country,onet,2,ai_autonomy_mean,2.9,Gather information.,4.A.1.a.1.I04\n"
                  + "2026-05-01,2026-06-01,IND,country,request,2,pct,5.0,Some topic,abc\n"
                  + "2026-05-01,2026-06-01,IND,country,soc_occupation,1,pct,26.17,Computer and Mathematical,15\n"
                  + "2026-05-01,2026-06-01,IND,country,overall,0,use_case_work_pct,44.14,Overall,-\n"
                  ).encode(), anthropic)
    assert sorted(zip(rows.category_name, rows.metric_id, rows.value)) == [
        ("onet", "pct", "8.6"), ("overall", "use_case_work_pct", "44.14"), ("soc_occupation", "pct", "26.17")]
    assert set(rows.geo_id) == {"IND"}


def test_cells_that_spell_a_missing_value_are_kept_as_text():
    rows = parse(b"country_code,geo_name,soc_l2_code,soc_l2_name,soc_l1_name,job_share_pct\n"
                 b"IN,India,15-1200,NA,None,10.99\n", google)
    assert (rows.soc_l2_name.iloc[0], rows.soc_l1_name.iloc[0]) == ("NA", "None")
    with pytest.raises(ValueError, match="keys"):   # but an empty key is still refused
        parse(b"country_code,geo_name,soc_l2_code,soc_l2_name,soc_l1_name,job_share_pct\nIN,India,,X,Y,1\n", google)


def test_onet_reference_is_read_whole_and_tab_separated():
    rows = parse(b"Element ID\tIWA ID\tIWA Title\n4.A.1\t4.A.1.I02\tGather things.\n4.A.1\t4.A.1.I01\tEdit things.\n", onet)
    assert rows["IWA ID"].tolist() == ["4.A.1.I01", "4.A.1.I02"]


def test_refresh_writes_an_extract_and_a_manifest_that_agree(tmp_path):
    source = tmp_path / "download.txt"
    source.write_bytes(b"Element ID\tIWA ID\tIWA Title\n4.A.1\t4.A.1.I01\tEdit things.\n")
    refresh("onet", root=tmp_path, source_file=source)
    out = tmp_path / "output/providers/onet"
    extract = (out / "iwa_reference.csv").read_bytes()
    manifest = json.loads((out / "manifest.json").read_text())
    assert extract == b"Element ID,IWA ID,IWA Title\n4.A.1,4.A.1.I01,Edit things.\n"
    assert manifest["output_sha256"] == hashlib.sha256(extract).hexdigest() and manifest["rows"] == 1
    assert manifest["source_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert manifest["output_file"] == "iwa_reference.csv" and "country" not in manifest
    # A local file was downloaded at an unknown earlier time, so no retrieval time is claimed.
    assert manifest["input_mode"] == "local-file" and "rebuilt_at" in manifest and "retrieved_at" not in manifest
    assert os.stat(out / "iwa_reference.csv").st_mode & 0o777 == 0o644
    assert (tmp_path / "data/providers/onet/source.bin").read_bytes() == source.read_bytes()
    assert sorted(p.name for p in out.iterdir()) == ["iwa_reference.csv", "manifest.json"]   # no stray temp files


def test_refresh_writes_into_the_repository_wherever_it_is_run_from():
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assert str(refresh_provider.ROOT) == repo


def test_unknown_provider_is_named_with_the_ones_that_exist(tmp_path):
    with pytest.raises(ValueError, match="Unknown provider 'nosuch'.*anthropic, google, onet, openai"):
        refresh("nosuch", root=tmp_path)
