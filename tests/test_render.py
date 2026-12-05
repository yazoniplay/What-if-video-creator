import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from whatif.render import compose
from whatif.render.backgrounds import BACKGROUNDS
from whatif.render.spec import SceneSpec, SpecError

ROOT = Path(__file__).resolve().parent.parent
needs_rsvg = pytest.mark.skipif(not shutil.which("rsvg-convert"), reason="rsvg-convert missing")


def test_bad_values_fall_back_to_defaults():
    spec = SceneSpec.from_dict({
        "setting": "atlantis", "characters": [{"pose": "moonwalk", "outfit": "red", "x": 9, "label": " mum "}],
    })
    ch = spec.characters[0]
    assert spec.setting == "street"
    assert (ch.pose, ch.x, ch.label) == ("stand", 0.95, "MUM")
    assert ch.outfit.startswith("#")


def test_non_object_spec_rejected():
    with pytest.raises(SpecError):
        SceneSpec.from_dict([])


def test_character_count_is_capped():
    spec = SceneSpec.from_dict({"characters": [{}] * 20})
    assert len(spec.characters) == 6


@pytest.mark.parametrize("setting", sorted(BACKGROUNDS))
def test_every_setting_builds_valid_svg(setting):
    import xml.dom.minidom as md
    svg = compose.build_svg(SceneSpec.from_dict({
        "setting": setting, "time_of_day": "night", "caption": "Test caption here",
        "characters": [{"label": "A", "holding": "baby", "hair": "bun"}],
    }))
    md.parseString(svg)


@needs_rsvg
def test_example_scenes_render_png(tmp_path):
    for example in sorted((ROOT / "examples").glob("*.json")):
        out = tmp_path / f"{example.stem}.png"
        compose.render_scene(SceneSpec.from_dict(json.loads(example.read_text())), out)
        assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


@needs_rsvg
def test_cli_scene(tmp_path):
    out = tmp_path / "s.png"
    r = subprocess.run([sys.executable, "-m", "whatif.cli", "scene", str(ROOT / "examples/street.json"), "--out", str(out)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert out.exists()
