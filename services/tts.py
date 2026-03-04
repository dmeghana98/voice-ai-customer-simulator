"""Text-to-speech via ElevenLabs."""

from pathlib import Path

import requests

from config.settings import ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID


def text_to_speech(text: str, output_path: str | Path) -> bool:
    """Synthesize text to audio file. Returns True on success."""
    if not ELEVENLABS_API_KEY or not text.strip():
        return False
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": ELEVENLABS_API_KEY,
    }
    # Voice settings tuned for more expressive, less monotone speech.
    payload = {
        "text": text,
        "model_id": "eleven_monolingual_v1",
        "voice_settings": {
            "stability": 0.35,
            "similarity_boost": 0.85,
            "style": 0.7,
            "use_speaker_boost": True,
        },
    }
    response = requests.post(url, json=payload, headers=headers, timeout=30)
    if response.status_code != 200:
        return False
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(response.content)
    return True
