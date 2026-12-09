import json

from sceneai import lexicon, pipeline, srt
from sceneai.finder import Settings, find_scenes
from sceneai.review import apply_verdict

SRT = """1
00:01:00,000 --> 00:01:03,000
Hello, how was school?

2
00:10:00,000 --> 00:10:02,000
[door closes]

3
00:41:05,000 --> 00:41:07,000
Kiss me.

4
00:41:10,000 --> 00:41:12,000
[kissing]

5
00:41:30,500 --> 00:41:33,000
[both moaning]

6
00:41:50,000 --> 00:41:52,000
<i>[bed creaking]</i>

7
00:42:05,000 --> 00:42:07,000
(breathing heavily)

8
01:10:00,000 --> 01:10:02,000
[gunshots]

9
01:30:00,000 --> 01:30:03,000
The end.
"""


def test_parse_srt_strips_tags_and_sorts():
    cues = srt.parse(SRT)
    assert len(cues) == 9
    assert cues[5].text == "[bed creaking]"
    assert cues[4].start_ms == 2_490_500


def test_vtt_and_crlf():
    vtt = "WEBVTT\r\n\r\n00:00:01.000 --> 00:00:02.500\r\n[moaning]\r\n"
    assert srt.parse(vtt)[0].end_ms == 2500


def test_clues():
    assert lexicon.clues("[both moaning]")[0][0] == "sexual_activity"
    assert lexicon.clues("(breathing heavily)")[0][0] == "sexual_activity"
    assert lexicon.clues("Kiss me.")[0][0] == "suggestive"
    assert lexicon.clues("Hello, how was school?") == []
    # a word in normal dialogue is not a sound cue
    assert all(c[0] != "sexual_activity" or c[1] < 60 for c in lexicon.clues("He was moaning about work all day"))


def test_finds_one_padded_sex_scene_and_absorbs_kiss():
    scenes = find_scenes(srt.parse(SRT))
    sex = [s for s in scenes if s.category == "sexual_activity"]
    assert len(sex) == 1
    s = sex[0]
    assert s.start_ms == 2_490_500 - 20_000          # padded before first strong clue
    assert s.end_ms == 2_527_000 + 10_000            # padded after last clue
    assert s.severity == "high"
    # the kiss overlaps the sex scene, so it is not listed separately
    assert not any(x.category == "suggestive" for x in scenes)
    assert any(x.category == "violence" for x in scenes)


def test_lone_weak_clue_dropped():
    weak = "1\n00:05:00,000 --> 00:05:02,000\nYou look so sexy.\n"
    assert find_scenes(srt.parse(weak)) == []


def test_min_score_setting():
    assert find_scenes(srt.parse(SRT), Settings(min_score=100)) == []


def test_pipeline_and_publish(tmp_path):
    res = pipeline.build("The Example Movie", SRT)
    assert res.sdh and res.duration_ms == 5_403_000
    assert "TITLE The Example Movie" in res.mcf_text
    assert "00:41:10.500 --> 00:42:17.000\nsexual_activity=high" in res.mcf_text
    p = pipeline.publish(res, tmp_path)
    idx = json.loads((tmp_path / "index.json").read_text())
    entry = idx["titles"]["the example movie"]
    assert entry["file"].endswith(p.name) and entry["scenes"] == len(res.scenes)


def test_title_key_matches_tv_rules():
    assert pipeline.title_key("Spider-Man: No Way Home") == "spider man no way home"
    assert pipeline.title_key("Amélie") == "amelie"


def test_review_verdicts():
    sc = find_scenes(srt.parse(SRT))[0]
    assert apply_verdict(sc, '{"keep": false}') is None
    up = apply_verdict(sc, 'Sure: {"keep": true, "category": "sexual_activity", "severity": "high"}')
    assert up.score >= 90
    assert apply_verdict(sc, "not json") is sc   # unclear answer keeps the scene


def test_lone_panting_is_not_enough():
    run = "1\n00:20:00,000 --> 00:20:02,000\n[panting]\n"
    assert not any(x.category == "sexual_activity" for x in find_scenes(srt.parse(run)))
    both = run + "\n2\n00:20:10,000 --> 00:20:12,000\n[moaning]\n"
    assert any(x.category == "sexual_activity" for x in find_scenes(srt.parse(both)))


def test_publish_aliases(tmp_path):
    res = pipeline.build("365 Days", "1\n00:10:00,000 --> 00:10:02,000\n[moaning]\n")
    pipeline.publish(res, tmp_path, ["365 dni", "365 jours", "365 Days!"])
    titles = json.loads((tmp_path / "index.json").read_text())["titles"]
    assert set(titles) == {"365 days", "365 dni", "365 jours"}
    assert titles["365 jours"]["file"] == titles["365 days"]["file"]
