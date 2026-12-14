"""Provider contract checks: failures must preserve the last good output."""
import hashlib
import io
import json
import os
from pathlib import Path
import zipfile

import pytest

import refresh_provider
from providers import anthropic, google, onet, openai
from refresh_provider import parse, refresh

CLAUDE_COLUMNS = "date_start,date_end,geo_id,geo_level,category_name,hierarchy_level,metric_id,value,node_name,node_external_id\n"


def zipped(csv, provider):
    """The provider's file inside a ZIP archive, as OpenAI and Google publish theirs."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        archive.writestr(provider.MEMBER, csv)
    return buffer.getvalue()


def signals(csv):
    return zipped(csv, openai)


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


GOOGLE_COLUMNS = (b"geo_id,geo_level,geo_name,work_share_pct,intensity_quintile,top_occupation_1,top_occupation_1_pct,top_occupation_2,top_occupation_2_pct,top_occupation_3,top_occupation_3_pct\n")


def test_google_keeps_indias_row_and_not_indianas():
    rows = parse(zipped(GOOGLE_COLUMNS + b"IN,country,India,10.74,2,Business,11.44,Computer,10.99,Art,10.15\n"
                        b"US-IN,state,Indiana,7.9,3,Computer,15.63,Business,9.89,Office,6.49\n", google), google)
    assert rows.geo_name.tolist() == ["India"]
    assert rows.top_occupation_1_pct.tolist() == ["11.44"]   # values stay as published text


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
    rows = parse(zipped(GOOGLE_COLUMNS + b"IN,country,India,10.74,2,NA,11.44,None,10.99,,\n", google), google)
    assert (rows.top_occupation_1.iloc[0], rows.top_occupation_2.iloc[0], rows.top_occupation_3.iloc[0]) == (
        "NA", "None", "")
    with pytest.raises(ValueError, match="keys"):   # but a duplicated key is still refused
        parse(zipped(GOOGLE_COLUMNS + b"IN,country,India,10.74,2,A,1,B,1,C,1\n" * 2, google), google)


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


@pytest.mark.parametrize('existing', [False, True])
@pytest.mark.parametrize('failed_file', ['manifest.json', 'source.bin'])
def test_publication_failure_restores_extract_and_manifest(tmp_path, monkeypatch, existing, failed_file):
    source = tmp_path / 'download.txt'
    source.write_bytes(b'Element ID\tIWA ID\tIWA Title\n4.A.1\t4.A.1.I01\tEdit things.\n')
    out = tmp_path / 'output/providers/onet'
    out.mkdir(parents=True)
    extract, manifest = out / 'iwa_reference.csv', out / 'manifest.json'
    raw = tmp_path / 'data/providers/onet/source.bin'
    raw.parent.mkdir(parents=True)
    if existing:
        extract.write_bytes(b'old extract')
        extract.chmod(0o640)
        manifest.write_bytes(b'{"source_sha256": "old"}')
        raw.write_bytes(b'old source')
    other = tmp_path / 'output/providers/google/india_usage.csv'
    other.parent.mkdir(parents=True)
    other.write_bytes(b'untouched')
    original_replace = Path.replace

    def fail_publication(self, target):
        if target == (manifest if failed_file == 'manifest.json' else raw):
            raise OSError('publication failed')
        return original_replace(self, target)

    monkeypatch.setattr(Path, 'replace', fail_publication)
    with pytest.raises(OSError, match='publication failed'):
        refresh('onet', root=tmp_path, source_file=source)
    if existing:
        assert extract.read_bytes() == b'old extract'
        assert extract.stat().st_mode & 0o777 == 0o640
        assert manifest.read_bytes() == b'{"source_sha256": "old"}'
        assert raw.read_bytes() == b'old source'
    else:
        assert not extract.exists() and not manifest.exists()
        assert not raw.exists()
    assert sorted(p.name for p in out.iterdir()) == (['iwa_reference.csv', 'manifest.json'] if existing else [])
    assert other.read_bytes() == b'untouched'
    assert sorted(p.name for p in raw.parent.iterdir()) == (['source.bin'] if existing else [])


def test_failed_rollback_retains_backups_for_recovery(tmp_path, monkeypatch):
    extract, manifest = tmp_path / 'extract.csv', tmp_path / 'manifest.json'
    extract.write_bytes(b'old extract')
    manifest.write_bytes(b'old manifest')
    original_replace = Path.replace
    calls = 0

    def fail_after_first(self, target):
        nonlocal calls
        calls += 1
        if calls > 1:
            raise OSError('filesystem unavailable')
        return original_replace(self, target)

    monkeypatch.setattr(Path, 'replace', fail_after_first)
    with pytest.raises(OSError, match='rollback was incomplete; recover:') as error:
        refresh_provider.atomic_write({extract: b'new extract', manifest: b'new manifest'})
    backups = [p for p in tmp_path.iterdir() if p not in (extract, manifest)]
    assert any(p.read_bytes() == b'old extract' and str(p) in str(error.value) for p in backups)
    assert manifest.read_bytes() == b'old manifest'
