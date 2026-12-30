from pipeline import looks, scene_director as sd, scene_video as sv

NEW = ("cine_promo", "earthy")  # the owner removed the other five from the app; they stay readable by name in styles_parked


def test_the_three_reel_styles_replace_the_four_old_ones():
    assert tuple(looks.every()) == NEW and all(looks.get(n) for n in ("bold", "cool", "creator", "ferocious"))
    kit = sd.templates(True)
    for name, look in looks.every().items():
        assert look["calm"] and look["brand"]["captions"] and set(look["only"]) <= set(kit), name
        assert set(look["swap"]) <= set(sv.SWAP) - set(sv.SHAKY), name
    assert not looks.get("auto_earthy")["calm"]
    assert (sd.KIT / "guide_calm.md").exists()


def test_captions_are_cut_into_two_short_lines():
    words = [dict(i=i, text=t, start=i * .3) for i, t in enumerate("these are softwares or CRMs that offer you features".split())]
    s = dict(fullscreen=False, band=[0, 0], groups=[dict(first=0, lines=[dict(style="small", accent=False, px=60, words=words)])])
    sv.caption_chunks(s, dict(chin=900))
    assert [w["i"] for g in s["groups"] for l in g["lines"] for w in l["words"]] == list(range(len(words)))
    assert all(sum(len(l["words"]) for l in g["lines"]) <= 5 and len(g["lines"]) <= 2 for g in s["groups"])
    assert s["band"][0] > 900
