from pipeline import custom


def test_the_directors_own_effects_stay_in_the_frame_and_off_the_face():
    made = custom.effects([dict(word=1, text="4 DAYS", x=.5, y=.25, size=999), dict(word=99, text="x"), dict(word=0, shape="nope")], 5)
    assert len(made) == 1
    head = dict(found=True, l=350, r=730, top=300, chin=800)
    p = custom.place(made[0], head, False)
    assert p["y"] > head["chin"] and 60 <= p["x"] <= 1020 and p["px"] <= 200
    assert custom.place(made[0], head, True)["y"] < head["chin"]


def test_only_choices_the_app_can_draw_are_kept():
    assert custom.design(dict(grade="mono", cap="nope", theme="mint", caps="yes"), {"mint": {}}) == dict(grade="mono", theme="mint")


def test_an_effect_keeps_off_the_captions_and_the_face():
    e = custom.effects([dict(word=0, text="BHAR", x=.5, y=.49, size=160)], 1)[0]
    head = dict(found=True, l=350, r=730, top=300, chin=800)
    p = custom.place(e, head, False, [850, 1200])
    half = p["px"] * 1.3 / 2
    assert p["y"] + half <= 850 or p["y"] - half >= 1200
    assert p["y"] + half <= head["top"] or p["y"] - half >= head["chin"]


def test_two_effects_on_screen_together_do_not_cover_each_other():
    first, second = custom.effects([dict(word=0, text="CS", y=.2), dict(word=0, text="BHAR", y=.2)], 1)
    head = dict(found=False)
    a = dict(first, **custom.place(first, head, True))
    b = dict(second, **custom.place(second, head, True, None, [custom.height(a)]))
    assert custom.height(b)[0] >= custom.height(a)[1] or custom.height(b)[1] <= custom.height(a)[0]
