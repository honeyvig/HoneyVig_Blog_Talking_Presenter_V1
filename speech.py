"""Offline Windows text-to-speech using pyttsx3/SAPI where available."""
from __future__ import annotations
from pathlib import Path


def list_voices() -> list[dict]:
    import pyttsx3
    engine = pyttsx3.init()
    voices = []
    for i, voice in enumerate(engine.getProperty("voices") or []):
        voices.append({"index": i, "id": voice.id, "name": voice.name})
    engine.stop()
    return voices


def synthesize(text: str, output_path: str, voice_index: int | None = None,
               rate: int = 165, volume: float = 1.0) -> str:
    if not text or not text.strip():
        raise ValueError("There is no narration text to speak.")
    import pyttsx3
    engine = pyttsx3.init()
    voices = engine.getProperty("voices") or []
    if voice_index is not None and 0 <= voice_index < len(voices):
        engine.setProperty("voice", voices[voice_index].id)
    engine.setProperty("rate", int(rate))
    engine.setProperty("volume", max(0.0, min(float(volume), 1.0)))
    path = str(Path(output_path).resolve())
    engine.save_to_file(text, path)
    engine.runAndWait()
    engine.stop()
    if not Path(path).exists() or Path(path).stat().st_size < 1024:
        raise RuntimeError("Speech file was not created. Check that Windows has a working speech voice, or upload an MP3/WAV narration instead.")
    return path
