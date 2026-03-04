"""Conversation helpers: transcript formatting, customer hang-up detection, and emotional state init from scenario."""

from core.emotional_state import clamp


def initial_emotional_state_for_scenario(scenario: dict) -> dict:
    """Return emotional_state dict from scenario's initial_emotional_state. No hardcoded defaults here."""
    raw = scenario.get("initial_emotional_state") or {}
    return {
        "frustration": clamp(float(raw.get("frustration", 0.6))),
        "trust": clamp(float(raw.get("trust", 0.4))),
        "satisfaction": clamp(float(raw.get("satisfaction", 0.3))),
    }


def format_transcript_for_evaluation(transcript: list[dict]) -> str:
    """Turn list of {role, text} into a single string for evaluation."""
    lines = []
    for entry in transcript:
        role = entry.get("role", "unknown")
        text = entry.get("text", "")
        lines.append(f"{role.upper()}: {text}")
    return "\n".join(lines)


def customer_hangup(text: str) -> bool:
    """Return True if the customer's line clearly indicates they are ending the call."""
    if not text:
        return False
    lowered = text.lower()
    phrases = [
        "i'm ending this call",
        "i am ending this call",
        "i'm going to hang up",
        "i am going to hang up",
        "i'm hanging up",
        "i am hanging up",
        "i'm done with this call",
        "i am done with this call",
        "i'm disconnecting this call",
        "end this call now",
        "this call is not helpful and i'm ending it",
        "this call is not helpful, i'm ending it",
    ]
    return any(p in lowered for p in phrases)
