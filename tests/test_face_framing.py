from pipeline.scene_video import MOST_CROP, framing


def test_a_well_placed_face_is_left_alone():
    assert framing((.4, .22, .6, .42)) == 1.0


def test_a_low_or_side_face_is_cropped_towards_the_upper_centre():
    assert 1.0 < framing((.4, .35, .6, .55)) <= MOST_CROP
    assert 1.0 < framing((.2, .22, .4, .42)) <= MOST_CROP
    assert framing((.0, .7, .2, .9)) == MOST_CROP
