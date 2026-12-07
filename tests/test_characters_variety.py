import random

from whatif.render.characters import BUILD_SCALE, draw_character
from whatif.render.spec import ACCESSORIES, BUILDS, HAIR, HOLDING, CharacterSpec
from whatif.render.svg import Canvas


def _draw(**kw):
    cv = Canvas(1920, 1080)
    return draw_character(cv, CharacterSpec.from_dict({"x": 0.5, **kw}), 1920, 1080, 950)


def test_every_hair_accessory_build_and_held_item_draws():
    base = _draw().body
    for hair in HAIR:
        assert _draw(hair=hair).body
    for accessory in ACCESSORIES:
        assert _draw(accessory=accessory).body
    for holding in HOLDING:
        assert _draw(holding=holding).body
    assert set(BUILDS) == set(BUILD_SCALE)
    assert _draw(accessory="tophat").body != base and _draw(hair="curly").body != base


def test_builds_change_size_and_head_ratio():
    avg, kid, tall = _draw(), _draw(build="kid"), _draw(build="tall")
    assert kid.top_y > avg.top_y > tall.top_y            # taller figures reach higher on screen
    assert kid.head_r / (950 - kid.top_y) > avg.head_r / (950 - avg.top_y)  # kids have bigger heads


def test_unknown_values_fall_back():
    spec = CharacterSpec.from_dict({"hair": "mullet", "accessory": "jetpack", "build": "giant", "holding": "sword"})
    assert (spec.hair, spec.accessory, spec.build, spec.holding) == ("none", None, "average", None)
