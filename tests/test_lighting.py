import random

from whatif.render import backgrounds, scenery
from whatif.render.spec import SceneSpec
from whatif.render.svg import Canvas


def test_rooms_with_windows_get_a_light_beam():
    cv = Canvas(1920, 1080)
    for setting in backgrounds.WINDOWS:
        for tod in ("day", "dusk", "night"):
            assert "polygon" in backgrounds.window_light(cv, setting, tod, 1920, 1080)
    assert backgrounds.window_light(cv, "street", "day", 1920, 1080) == ""


def test_weather_is_reproducible_and_moves():
    a = backgrounds.draw_weather("rain", 1.0, 1920, 1080, 7)
    assert a == backgrounds.draw_weather("rain", 1.0, 1920, 1080, 7) and a != backgrounds.draw_weather("rain", 1.5, 1920, 1080, 7)
    assert backgrounds.draw_weather("snow", 1.0, 1920, 1080, 7).count("<circle") > 50


def test_weather_follows_the_narration_and_validates():
    assert scenery.guess_weather("A storm rolled in") == "rain"
    assert scenery.guess_weather("Heavy snow covered the city") == "snow"
    assert scenery.guess_weather("A calm day") is None
    assert SceneSpec.from_dict({"weather": "rain"}).weather == "rain"
    assert SceneSpec.from_dict({"weather": "lava"}).weather is None
