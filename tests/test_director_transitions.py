import json

from pipeline import scene_director


def test_the_directors_transition_is_read():
    cut, _ = scene_director.parse(json.dumps(dict(scenes=[dict(template="speaker_title", first=0, last=3, transition="whip")])))
    assert cut.scenes[0].transition == "whip"
