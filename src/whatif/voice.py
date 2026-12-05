"""Generate narration and character dialogue audio with Cartesia Sonic."""
from __future__ import annotations
import json
import wave
from pathlib import Path
from typing import Any
from cartesia import Cartesia
from whatif import announce
from whatif.config import Settings

SAMPLE_RATE = 44100
BYTES_PER_SECOND = SAMPLE_RATE * 2  # mono, 16-bit PCM

class VoiceError(RuntimeError):
    """Raised when a script or Cartesia response cannot be processed."""

def _plain(value: Any) -> Any:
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

def load_segments(script_path: Path, settings: Settings) -> list[dict[str, Any]]:
    try:
        data = json.loads(script_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise VoiceError(f"Could not read script JSON: {error}") from error
    beats = data.get("beats") if isinstance(data, dict) else None
    if not isinstance(beats, list) or not beats:
        raise VoiceError("Script JSON must contain a non-empty beats array")
    announcements = announce.plan(beats, data.get("title") if isinstance(data, dict) else None)
    segments: list[dict[str, Any]] = []
    for index, beat in enumerate(beats, start=1):
        if not isinstance(beat, dict):
            raise VoiceError(f"Beat {index} must be an object")
        narration = beat.get("narration")
        if not isinstance(narration, str) or not narration.strip():
            raise VoiceError(f"Beat {index} has no narration")
        spoken = announcements.get(index - 1)
        if spoken:  # the narrator reads the title or chapter heading as its card appears
            segments.append({"beat": index, "kind": "announcement", "speaker": "narrator",
                             "voice_id": settings.cartesia_voice_id, "text": spoken.text})
        segments.append({"beat": index, "kind": "narration", "speaker": "narrator",
                         "voice_id": settings.cartesia_voice_id, "text": narration.strip()})
        dialogue = beat.get("dialogue", [])
        if not isinstance(dialogue, list):
            raise VoiceError(f"Beat {index} dialogue must be a list")
        for line_no, line in enumerate(dialogue, start=1):
            if not isinstance(line, dict) or line.get("speaker") not in {"girl_1", "girl_2", "girl_3", "boy_1", "boy_2"}:
                raise VoiceError(f"Beat {index} dialogue line {line_no} has an invalid speaker")
            spoken_text = line.get("text")
            if not isinstance(spoken_text, str) or not spoken_text.strip():
                raise VoiceError(f"Beat {index} dialogue line {line_no} has no text")
            speaker = line["speaker"]
            voice_index = int(speaker.rsplit("_", 1)[1]) - 1
            voices = settings.girl_voice_ids if speaker.startswith("girl_") else settings.boy_voice_ids
            if voice_index >= len(voices):
                raise VoiceError(f"No Cartesia voice configured for {speaker}")
            voice_id = voices[voice_index]
            segments.append({"beat": index, "kind": "dialogue", "speaker": speaker,
                             "voice_id": voice_id, "text": spoken_text.strip()})
    return segments

def generate_voice(settings: Settings, script_path: Path, out_path: Path, log=None) -> Path:
    segments = load_segments(script_path, settings)
    say = log or (lambda _message: None)
    word_count = sum(len(segment["text"].split()) for segment in segments)
    say(f"Generating {len(segments)} audio segments ({word_count} words) with narrator and character voices")
    clients = [(name, Cartesia(api_key=key)) for name, key in settings.cartesia_keys]
    active = 0  # index of the key in use; a key that fails is dropped for the rest of the run
    audio_chunks: list[bytes] = []
    timestamp_segments: list[dict[str, Any]] = []
    elapsed_bytes = 0  # PCM bytes written so far; gives each segment's start offset

    def synthesize(client: Cartesia, segment: dict[str, Any]) -> tuple[list[bytes], list[Any]]:
        stream = client.tts.generate_sse(
            model_id=settings.cartesia_model, transcript=segment["text"],
            voice={"mode": "id", "id": segment["voice_id"]},
            output_format={"container": "raw", "encoding": "pcm_s16le", "sample_rate": SAMPLE_RATE},
            language="en", add_timestamps=True,
        )
        chunks: list[bytes] = []
        timestamps: list[Any] = []
        for event in stream:
            if event.type == "chunk" and event.audio:
                chunks.append(event.audio)
            elif event.type == "timestamps" and event.word_timestamps:
                timestamps.append(_plain(event.word_timestamps))
            elif event.type == "error":
                raise VoiceError(f"Cartesia: {event.title}: {event.message}")
        if not chunks:
            raise VoiceError(f"Cartesia returned no audio for beat {segment['beat']} ({segment['speaker']})")
        return chunks, timestamps

    for position, segment in enumerate(segments, start=1):
        say(f"Audio {position}/{len(segments)}: {segment['speaker']} (beat {segment['beat']})")
        errors: list[str] = []
        while True:
            name, client = clients[active]
            try:
                chunks, timestamps = synthesize(client, segment)
                break
            except Exception as error:
                errors.append(f"{name}: {error}")
                if active + 1 >= len(clients):
                    detail = "; ".join(errors)
                    raise VoiceError(
                        f"Cartesia failed on beat {segment['beat']} ({segment['speaker']}) "
                        f"with {'the only key' if len(clients) == 1 else 'all ' + str(len(clients)) + ' keys'}. {detail}"
                    ) from error
                active += 1
                say(f"Cartesia {name} key failed on beat {segment['beat']}; switching to {clients[active][0]} key")
        audio_chunks.extend(chunks)
        size = sum(len(chunk) for chunk in chunks)
        # Word timestamps are relative to the start of their own segment.
        timestamp_segments.append({
            **segment,
            "start": round(elapsed_bytes / BYTES_PER_SECOND, 3),
            "duration": round(size / BYTES_PER_SECOND, 3),
            "word_timestamps": timestamps,
        })
        elapsed_bytes += size
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as audio_file:
        audio_file.setnchannels(1)
        audio_file.setsampwidth(2)
        audio_file.setframerate(SAMPLE_RATE)
        audio_file.writeframes(b"".join(audio_chunks))
    timestamp_path = out_path.with_suffix(".timestamps.json")
    timestamp_path.write_text(json.dumps({
        "model_id": settings.cartesia_model, "sample_rate": SAMPLE_RATE,
        "segments": timestamp_segments,
        "transcript": " ".join(segment["text"] for segment in segments),
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    say(f"Saved mixed-voice audio to {out_path}")
    say(f"Saved per-speaker word timestamps to {timestamp_path}")
    return out_path
