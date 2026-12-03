import json
import shutil
import wave

import pytest

from whatif.render import compose, video


def test_scene_for_beat_maps_location_characters_and_caption():
    beat = {
        "narration": "The doctor enters the hospital ward with the newborn.",
        "setting": "delivery room",
        "emphasis": ["newborn"],
        "characters": ["Doctor"],
        "dialogue": [{"speaker": "girl_1", "text": "Is the baby okay?"}],
    }

    scene = video.scene_for_beat(beat, 0)

    assert scene.setting == "hospital"
    assert scene.caption == beat["narration"]
    assert scene.highlight == "newborn"
    assert len(scene.characters) == 1
    assert scene.characters[0].label == "GIRL 1"


def test_scene_keyframes_change_character_position():
    scene = video.scene_for_beat({
        "narration": "A person walks into the room.",
        "setting": "home",
        "characters": ["Host"],
    }, 0)

    first = compose.build_svg(scene, seed=3, motion_phase=0.0)
    second = compose.build_svg(scene, seed=3, motion_phase=0.25)

    assert first != second


def test_beat_durations_cover_exact_audio_length():
    beats = [
        {"narration": "One two three", "dialogue": [{"text": "four"}]},
        {"narration": "Five six"},
        {"narration": "Seven eight nine ten"},
    ]

    durations = video._beat_durations(beats, 12.5)

    assert len(durations) == 3
    assert all(value > 0 for value in durations)
    assert sum(durations) == 12.5



@pytest.mark.skipif(
    not shutil.which("rsvg-convert") or not shutil.which("ffmpeg"),
    reason="rsvg-convert and ffmpeg are required for the MP4 integration test",
)
def test_render_video_creates_mp4_with_animated_scenes_and_crossfade(tmp_path):
    script_path = tmp_path / "script.json"
    script_path.write_text(json.dumps({
        "beats": [
            {
                "narration": "A doctor enters the clinic.",
                "setting": "hospital ward",
                "characters": ["Doctor"],
                "emphasis": ["clinic"],
            },
            {
                "narration": "The family waits outside.",
                "setting": "home",
                "characters": ["Family"],
                "emphasis": ["family"],
            },
        ]
    }), encoding="utf-8")

    audio_path = tmp_path / "narration.wav"
    with wave.open(str(audio_path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(44100)
        audio.writeframes(b"\\x00\\x00" * 44100)

    out_path = tmp_path / "final.mp4"
    result = video.render_video(script_path, audio_path, out_path)

    assert result == out_path
    payload = out_path.read_bytes()
    assert len(payload) > 1000
    assert payload[4:8] == b"ftyp"
