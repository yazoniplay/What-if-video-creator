"""Generate narration audio and word timestamps with Cartesia Sonic."""

from __future__ import annotations

import json
import wave
from pathlib import Path
from typing import Any

from cartesia import Cartesia

from whatif.config import Settings

SAMPLE_RATE = 44100


class VoiceError(RuntimeError):
    """Raised when a script or Cartesia response cannot be processed."""


def _plain(value: Any) -> Any:
    """Convert SDK timestamp objects into JSON-serializable values."""
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if hasattr(value, "dict"):
        return value.dict()
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if hasattr(value, "__dict__"):
        return {k: _plain(v) for k, v in vars(value).items()}
    return value


def load_narration(script_path: Path) -> tuple[str, list[dict[str, Any]]]:
    try:
        data = json.loads(script_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise VoiceError(f"Could not read script JSON: {error}") from error

    beats = data.get("beats") if isinstance(data, dict) else None
    if not isinstance(beats, list) or not beats:
        raise VoiceError("Script JSON must contain a non-empty beats array")

    clean_beats: list[dict[str, Any]] = []
    for index, beat in enumerate(beats, start=1):
        narration = beat.get("narration") if isinstance(beat, dict) else None
        if not isinstance(narration, str) or not narration.strip():
            raise VoiceError(f"Beat {index} has no narration")
        clean_beats.append({"n": index, "narration": narration.strip()})

    transcript = " ".join(beat["narration"] for beat in clean_beats)
    return transcript, clean_beats


def generate_voice(settings: Settings, script_path: Path, out_path: Path, log=None) -> Path:
    transcript, beats = load_narration(script_path)
    say = log or (lambda _message: None)
    say(f"Sending {len(beats)} narration beats to Cartesia ({len(transcript.split())} words)")

    client = Cartesia(api_key=settings.cartesia_api_key)
    try:
        stream = client.tts.generate_sse(
            model_id=settings.cartesia_model,
            transcript=transcript,
            voice={"mode": "id", "id": settings.cartesia_voice_id},
            output_format={
                "container": "raw",
                "encoding": "pcm_s16le",
                "sample_rate": SAMPLE_RATE,
            },
            language="en",
            add_timestamps=True,
        )
        audio_chunks: list[bytes] = []
        timestamps: list[Any] = []
        for event in stream:
            if event.type == "chunk" and event.audio:
                audio_chunks.append(event.audio)
            elif event.type == "timestamps" and event.word_timestamps:
                timestamps.append(_plain(event.word_timestamps))
            elif event.type == "error":
                raise VoiceError(f"Cartesia: {event.title}: {event.message}")
    except VoiceError:
        raise
    except Exception as error:
        raise VoiceError(f"Cartesia narration request failed: {error}") from error

    if not audio_chunks:
        raise VoiceError("Cartesia returned no audio")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as audio_file:
        audio_file.setnchannels(1)
        audio_file.setsampwidth(2)
        audio_file.setframerate(SAMPLE_RATE)
        audio_file.writeframes(b"".join(audio_chunks))

    timestamp_path = out_path.with_suffix(".timestamps.json")
    timestamp_path.write_text(
        json.dumps(
            {
                "voice_id": settings.cartesia_voice_id,
                "model_id": settings.cartesia_model,
                "sample_rate": SAMPLE_RATE,
                "transcript": transcript,
                "beats": beats,
                "word_timestamps": timestamps,
            },
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )
    say(f"Saved narration audio to {out_path}")
    say(f"Saved word timestamps to {timestamp_path}")
    return out_path
