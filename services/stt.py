"""Speech-to-text via OpenAI Whisper."""

from pathlib import Path

from openai import OpenAI

from config.settings import OPENAI_API_KEY, WHISPER_MODEL


def transcribe(audio_path: str | Path) -> str:
    """Transcribe audio file to text. Returns empty string on failure."""
    if not OPENAI_API_KEY:
        return ""
    client = OpenAI(api_key=OPENAI_API_KEY)
    path = Path(audio_path)
    if not path.exists():
        return ""
    with open(path, "rb") as f:
        response = client.audio.transcriptions.create(
            model=WHISPER_MODEL,
            file=f,
        )
    return (response.text or "").strip()
