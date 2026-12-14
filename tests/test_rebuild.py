"""The published tables must be exactly what the code makes from the committed source files.

Without this, the tests could pass while output/ held tables from older code or older sources.
"""
import hashlib
import json
import os

import pytest

import build
import fetch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = os.path.join(ROOT, "sources")
OUTPUT = os.path.join(ROOT, "output")
TABLES = ["headline.json", "sensitivity.csv", "india_ai_exposure_by_job_group.csv", "india_ai_exposure_by_isco2.csv",
          "india_ai_exposure_by_us_occupation.csv"]


def test_the_committed_sources_are_the_ones_the_manifest_and_status_describe():
    with open(os.path.join(SOURCES, "manifest.json")) as f:
        manifest = json.load(f)
    with open(os.path.join(OUTPUT, "status.json")) as f:
        status = json.load(f)
    assert set(manifest["files"]) == set(fetch.SOURCES) == set(status["sources"])
    assert status["last_checked"] == manifest["fetched_at"]
    for name, recorded in manifest["files"].items():
        with open(os.path.join(SOURCES, name), "rb") as f:
            body = f.read()
        assert hashlib.sha256(body).hexdigest() == recorded["sha256"] == status["sources"][name]["sha256"], name
        assert recorded["url"] == fetch.SOURCES[name], name


@pytest.fixture(scope="module")
def rebuilt(tmp_path_factory):
    out = tmp_path_factory.mktemp("rebuilt")
    build.main(SOURCES, str(out))
    return out


@pytest.mark.parametrize("name", TABLES)
def test_rebuilding_from_the_committed_sources_gives_the_published_table(rebuilt, name):
    with open(rebuilt / name, "rb") as new, open(os.path.join(OUTPUT, name), "rb") as published:
        assert new.read() == published.read(), f"output/{name} is not what the code builds from sources/"


def test_every_table_the_build_writes_is_compared(rebuilt):
    assert sorted(os.listdir(rebuilt)) == sorted(TABLES)
