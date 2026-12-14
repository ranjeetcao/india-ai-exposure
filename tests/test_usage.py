"""The side-by-side usage tables, checked on a miniature copy of each provider's extract."""
import json

import pytest

import usage

CLAUDE = """date_start,date_end,geo_id,geo_level,category_name,hierarchy_level,metric_id,value,node_name,node_external_id
2026-04-01,2026-05-01,IND,country,onet,2,pct,10.0,Edit things.,4.A.1.I01
2026-05-01,2026-06-01,IND,country,onet,2,pct,8.0,Edit things.,4.A.1.I01
2026-05-01,2026-06-01,IND,country,onet,2,pct,2.5,Gather things.,4.A.1.I02
2026-05-01,2026-06-01,IND,country,onet,3,pct,10.5,Getting information,4.A.1
2026-04-01,2026-05-01,IND,country,soc_occupation,1,pct,99.0,Computer and Mathematical,15
2026-05-01,2026-06-01,IND,country,soc_occupation,1,pct,10.0,Educational Instruction and Library,25
2026-05-01,2026-06-01,IND,country,soc_occupation,1,pct,30.0,Computer and Mathematical,15
2026-05-01,2026-06-01,IND,country,soc_occupation,0,pct,12.0,Software Developers,15-1252.00
2026-05-01,2026-06-01,IND,country,overall,0,use_case_work_pct,40.0,Overall,-
2026-05-01,2026-06-01,IND,country,overall,0,use_case_personal_pct,35.0,Overall,-
2026-05-01,2026-06-01,IND,country,overall,0,use_case_coursework_pct,25.0,Overall,-
2026-05-01,2026-06-01,IND,country,overall,0,usage_pct,7.0,Overall,-
"""
# The April quarter contains Claude's latest month (May). The other two quarters must be ignored.
CHATGPT = """quarter,country,iwa_cleaned,share_of_messages
2026-01-01,IN,4.A.1.I01,0.50000
2026-04-01,IN,4.A.1.I01,0.20000
2026-04-01,IN,4.A.1.I03,0.05000
2026-04-01,IN,Other IWA,0.01000
2026-07-01,IN,4.A.1.I01,0.90000
"""
# Google publishes one row per country. Here it has suppressed India's third occupation group.
GOOGLE = """geo_id,geo_level,geo_name,work_share_pct,intensity_quintile,top_occupation_1,top_occupation_1_pct,top_occupation_2,top_occupation_2_pct,top_occupation_3,top_occupation_3_pct
IN,country,India,10.74,2,Business Operations Specialists,11.44,Computer Occupations,10.99,,
"""
ACTIVITIES = """Element ID,IWA ID,IWA Title
4.A.1,4.A.1.I01,Edit things.
4.A.1,4.A.1.I02,Gather things.
4.A.1,4.A.1.I03,Teach things.
"""
FILES = {"anthropic": ("india_usage.csv", CLAUDE), "openai": ("india_usage.csv", CHATGPT),
         "google": ("india_usage.csv", GOOGLE), "onet": ("iwa_reference.csv", ACTIVITIES)}


@pytest.fixture
def out_dir(tmp_path):
    for provider, (name, text) in FILES.items():
        folder = tmp_path / "providers" / provider
        folder.mkdir(parents=True)
        (folder / name).write_text(text)
        manifest = {"dataset": f"{provider} test data, v1", "license": "test",
                    "period": "2026-04-06 through 2026-04-19; asset note"}
        (folder / "manifest.json").write_text(json.dumps(manifest))
    return str(tmp_path)


def test_activities_sit_side_by_side_for_matching_periods(out_dir):
    table = usage.work_activities(usage.load(out_dir))
    assert table.activity_id.tolist() == ["4.A.1.I01", "4.A.1.I03", "4.A.1.I02", "Other IWA"]   # largest share first
    assert table.work_activity.tolist()[:3] == ["Edit things", "Teach things", "Gather things"]
    edit, teach, gather, other = table.to_dict("records")
    assert (edit["claude_pct"], edit["chatgpt_pct"]) == (8.0, 20.0)   # May, and the quarter that contains May
    assert teach["chatgpt_pct"] == 5.0 and teach["claude_pct"] != teach["claude_pct"]     # not published: NaN, not 0
    assert gather["claude_pct"] == 2.5 and gather["chatgpt_pct"] != gather["chatgpt_pct"]
    assert other["work_activity"] == usage.OTHER_ACTIVITIES_NAME and other["chatgpt_pct"] == 1.0


def test_chatgpt_quarter_falls_back_to_the_latest_one(out_dir):
    chatgpt = usage.load(out_dir)["chatgpt"]
    assert usage.chatgpt_quarter(chatgpt, "2026-05-01") == "2026-04-01"
    assert usage.chatgpt_quarter(chatgpt, "2026-09-01") == "2026-07-01"
    assert usage.chatgpt_quarter(chatgpt, "2026-11-01") == "2026-07-01"   # October quarter not published yet


def test_an_activity_without_a_name_stops_the_build(out_dir, tmp_path):
    (tmp_path / "providers/onet/iwa_reference.csv").write_text(ACTIVITIES.replace("4.A.1.I03", "4.A.9.I99"))
    with pytest.raises(ValueError, match="4.A.1.I03"):
        usage.work_activities(usage.load(out_dir))


def test_occupation_groups_keep_each_provider_separate(out_dir):
    groups = usage.occupation_groups(usage.load(out_dir))
    assert groups.provider.tolist() == ["anthropic", "anthropic", "google", "google"]
    assert groups.soc_code.tolist() == ["15-0000", "25-0000", "", ""]   # Google names its groups without codes
    assert groups.occupation_group.tolist()[2:] == ["Business Operations Specialists", "Computer Occupations"]
    assert groups.pct.tolist() == [30.0, 10.0, 11.44, 10.99]                         # May only; values unchanged
    assert groups.basis.nunique() == 2


def test_summary_carries_periods_bases_and_leaders(out_dir):
    _, _, summary = usage.build(out_dir)
    assert summary["claude"]["period"] == "May 2026"
    assert summary["chatgpt"]["period"] == "April to June 2026"
    assert summary["google"]["period"] == "6 to 19 April 2026"
    assert summary["claude"]["top_activities"][0] == {"name": "Edit things", "pct": 8.0}
    assert summary["chatgpt"]["top_activities"][0] == {"name": "Edit things", "pct": 20.0}
    assert summary["claude"]["top_occupation_groups"][0] == {"name": "Computer and Mathematical", "pct": 30.0}
    assert summary["google"]["top_occupation_groups"][0]["name"] == "Business Operations Specialists"
    assert len(summary["google"]["top_occupation_groups"]) == 2 and summary["google"]["work_pct"] == 10.74
    assert (summary["claude"]["work_pct"], summary["claude"]["coursework_pct"]) == (40.0, 25.0)
    assert summary["claude"]["activities_published"] == 2 and summary["chatgpt"]["activities_published"] == 2
    assert summary["activities_published_by_both"] == 1   # "Other IWA" is not an activity
    assert summary["rank_agreement"] is None              # too few shared activities to rank
    assert summary["datasets"]["openai"] == {"dataset": "openai test data, v1", "license": "test"}


def test_percent_rounds_halves_up():
    assert usage.percent(14.85) == "14.9%"
    assert usage.percent(0.05) == "0.1%"
    assert usage.percent(12) == "12.0%"


def test_google_period_label():
    assert usage.google_label("2026-04-06 through 2026-04-19; note") == "6 to 19 April 2026"
    assert usage.google_label("2026-04-27 through 2026-05-10") == "27 April 2026 to 10 May 2026"
    with pytest.raises(ValueError):
        usage.google_label("spring 2026")


def test_usage_block_names_every_provider_and_refuses_a_common_scale(out_dir):
    block = usage.usage_block(usage.build(out_dir)[2])
    assert "Claude: May 2026. ChatGPT: April to June 2026. Google: 6 to 19 April 2026." in block
    assert "edit things (20.0%)" in block and "edit things (8.0%)" in block
    assert "Business Operations Specialists (11.4%) and Computer Occupations (11.0%)" in block
    assert "40% of Claude's India usage is for work, 35% is personal and 25% is coursework" in block
    assert "not on a common scale" in block and "how many Indian workers use AI" in block
    assert "both publish 1 of the same work activities" in block and "rank correlation" not in block


def test_usage_block_reports_rank_agreement_when_there_is_enough_overlap(out_dir):
    summary = dict(usage.build(out_dir)[2], activities_published_by_both=120, rank_agreement=0.5)
    assert "rank correlation between the two lists is 0.50" in usage.usage_block(summary)


def test_main_writes_the_tables_and_stamps_the_readme(out_dir, tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text("before\n<!-- USAGE:START -->\nold\n<!-- USAGE:END -->\nafter\n")
    usage.main(out_dir, str(readme))
    assert (tmp_path / "india_usage_by_work_activity.csv").read_text().splitlines()[1] == \
        "4.A.1.I01,Edit things,8.0,20.0"
    assert (tmp_path / "india_usage_by_occupation_group.csv").read_text().count("\n") == 5
    assert json.loads((tmp_path / "usage_summary.json").read_text())["rank_agreement"] is None
    text = readme.read_text()
    assert text.startswith("before\n") and text.endswith("after\n") and "old" not in text
    assert "Measured usage in India" in text
