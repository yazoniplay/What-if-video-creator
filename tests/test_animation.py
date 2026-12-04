import json
import shutil
import wave

import pytest

from whatif.render import anim, timeline, video
from whatif.render.characters import CharAnim
from whatif.render.spec import SceneSpec


def test_entrance_walks_in_from_the_nearer_edge_and_stops():
    left = anim.entrance_for(0.25, 1920)
    right = anim.entrance_for(0.8, 1920)
    assert left.start_dx < 0 < right.start_dx

    def state(t):
        return anim.character_anim(pose="stand", scale=1, x_fraction=0.25, width=1920, t=t,
                                   entrance=left, talking=False, seed=1)

    offsets = [state(t).dx for t in (0.2, 0.5, 0.8, 1.2, 2.0)]
    assert offsets == sorted(offsets) and offsets[-1] == 0.0  # monotonic approach, ends in place
    assert state(0.5).walk is not None and state(2.0).walk is None


def test_talking_opens_the_mouth_and_silence_closes_it():
    kwargs = dict(pose="stand", scale=1, x_fraction=0.5, width=1920, entrance=None, seed=3)
    talking = [anim.character_anim(t=i / 24, talking=True, **kwargs).mouth for i in range(24)]
    silent = [anim.character_anim(t=i / 24, talking=False, **kwargs).mouth for i in range(24)]
    assert max(talking) > 0.6 and min(talking) < 0.5 and max(silent) == 0.0


def test_blinks_are_brief_and_recur():
    flags = [anim.blinking(i / 24, 2) for i in range(24 * 10)]
    assert 0 < sum(flags) < len(flags) * 0.12
    onsets = sum(1 for a, b in zip(flags, flags[1:]) if not a and b)
    assert onsets >= 2  # separate blinks, not one long closure


def test_camera_box_stays_inside_the_frame_and_alternates_direction():
    for index in (0, 1):
        for t in (0, 1, 2, 3):
            left, top, right, bottom = anim.camera_box(t, 3, index, 0.9, 1920, 1080)
            assert 0 <= left < right <= 1920 and 0 <= top < bottom <= 1080
    assert anim.camera_box(0, 3, 0, 0.5, 1920, 1080)[2] > anim.camera_box(3, 3, 0, 0.5, 1920, 1080)[2]


def _scene(names):
    return SceneSpec.from_dict({"setting": "home", "characters": [{"name": n, "x": 0.3 + 0.3 * i} for i, n in enumerate(names)]})


SEGMENTS = [
    {"beat": 1, "kind": "narration", "speaker": "narrator", "text": "Your mother is at the hospital tonight.",
     "start": 0.0, "duration": 3.0, "word_timestamps": [
         {"words": ["Your", "mother", "is"], "start": [0.0, 0.4, 0.9], "end": [0.4, 0.9, 1.1]},
         {"words": ["at", "the", "hospital", "tonight."], "start": [1.1, 1.3, 1.5, 2.2], "end": [1.3, 1.5, 2.2, 3.0]}]},
    {"beat": 1, "kind": "dialogue", "speaker": "girl_1", "text": "It is time.", "start": 3.0, "duration": 1.5,
     "word_timestamps": []},
    {"beat": 2, "kind": "narration", "speaker": "narrator", "text": "Morning comes.", "start": 4.5, "duration": 2.0,
     "word_timestamps": []},
]
BEATS = [{"narration": "Your mother is at the hospital tonight.", "emphasis": ["mother"],
          "dialogue": [{"speaker": "girl_1", "text": "It is time."}]},
         {"narration": "Morning comes.", "emphasis": []}]


def test_plans_use_real_offsets_captions_and_speakers():
    plans = timeline.build_plans(BEATS, [_scene(["MOTHER"]), _scene(["MOTHER"])], SEGMENTS, 6.5, {"girl_1": "MOTHER"})
    first, second = plans
    assert (first.start, first.duration, second.start) == (0.0, 4.5, 4.5)
    assert first.captions[0].text.startswith("Your mother") and first.captions[0].highlight == "mother"
    assert all(a.end <= b.start for a, b in zip(first.captions, first.captions[1:]))  # no overlap
    assert first.speaking("MOTHER", 3.5) and not first.speaking("MOTHER", 1.0)
    assert second.present_before == frozenset({"MOTHER"})  # same place: she doesn't walk in again


def test_new_place_makes_everyone_walk_in_again():
    away = SceneSpec.from_dict({"setting": "street", "characters": [{"name": "MOTHER"}]})
    plans = timeline.build_plans(BEATS, [_scene(["MOTHER"]), away], SEGMENTS, 6.5)
    assert plans[1].present_before == frozenset()


def test_unusable_word_timestamps_fall_back_to_even_spacing():
    seg = {"text": "one two three", "word_timestamps": [{"words": ["one"], "start": [0], "end": [0.5]}]}
    words = timeline._flatten_words(seg, 3.0)
    assert [w[0] for w in words] == ["one", "two", "three"] and words[-1][2] == pytest.approx(3.0)


def test_missing_audio_for_a_beat_is_an_error():
    with pytest.raises(ValueError, match="beat 2"):
        timeline.build_plans(BEATS, [_scene([]), _scene([])], SEGMENTS[:2], 4.5)


def test_legacy_motion_phase_still_bobs():
    from whatif.render import compose
    spec = SceneSpec.from_dict({"setting": "home", "characters": [{}]})
    assert compose.build_svg(spec, motion_phase=0.0) != compose.build_svg(spec, motion_phase=0.25)
    assert isinstance(CharAnim(), CharAnim)


@pytest.mark.skipif(not (shutil.which("rsvg-convert") and shutil.which("ffmpeg")), reason="needs rsvg-convert and ffmpeg")
def test_video_uses_directed_scenes_and_timings(tmp_path):
    script = tmp_path / "script.json"
    script.write_text(json.dumps({"beats": BEATS}))
    directed = tmp_path / "scenes.json"
    directed.write_text(json.dumps({
        "cast": [{"name": "MOTHER", "voice": "girl_1"}],
        "scenes": [{"setting": "home", "characters": [{"name": "MOTHER", "label": "MOTHER", "x": 0.5}], "caption": "", "highlight": ""},
                   {"setting": "home", "characters": [{"name": "MOTHER", "x": 0.5}], "caption": "", "highlight": ""}]}))
    timings = tmp_path / "t.json"
    timings.write_text(json.dumps({"segments": SEGMENTS}))
    audio = tmp_path / "n.wav"
    with wave.open(str(audio), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(44100)
        w.writeframes(b"\x00\x00" * int(44100 * 6.5))
    out = video.render_video(script, audio, tmp_path / "o.mp4", directed=directed, timings=timings, fps=8)
    import subprocess
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                           capture_output=True, text=True).stdout
    assert float(probe) == pytest.approx(6.5, abs=0.2)
