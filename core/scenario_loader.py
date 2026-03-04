"""Load scenario JSON files from scenarios/ directory."""

import json
from pathlib import Path

from config.settings import SCENARIOS_DIR
from core.emotional_state import clamp

# Fallback when a scenario has no initial_emotional_state (e.g. old JSON).
DEFAULT_INITIAL_STATE = {"frustration": 0.6, "trust": 0.4, "satisfaction": 0.3}


def _normalize_initial_state(data: dict) -> dict:
    """Clamp initial_emotional_state to [0, 1]. Use default if missing."""
    raw = data.get("initial_emotional_state") or DEFAULT_INITIAL_STATE
    return {
        "frustration": clamp(float(raw.get("frustration", DEFAULT_INITIAL_STATE["frustration"]))),
        "trust": clamp(float(raw.get("trust", DEFAULT_INITIAL_STATE["trust"]))),
        "satisfaction": clamp(float(raw.get("satisfaction", DEFAULT_INITIAL_STATE["satisfaction"]))),
    }


def list_scenarios() -> list[tuple[str, str]]:
    """Return list of (display_name, file_path) for each JSON in scenarios/. Skips *_new.json to avoid duplicates."""
    if not SCENARIOS_DIR.exists():
        return []
    result = []
    for p in sorted(SCENARIOS_DIR.glob("*.json")):
        if p.stem.endswith("_new"):
            continue
        try:
            data = load_scenario(p)
            name = data.get("name", p.stem)
            result.append((name, str(p)))
        except Exception:
            result.append((p.stem, str(p)))
    return result


def load_scenario(path: str | Path) -> dict:
    """Load and return scenario JSON with normalized initial_emotional_state. Tries *_new.json if primary is empty."""
    path = Path(path)
    if not path.is_absolute():
        path = SCENARIOS_DIR / path
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        data = None
    if not data or not data.get("name"):
        fallback = path.parent / f"{path.stem}_new.json"
        if fallback.exists():
            with open(fallback, encoding="utf-8") as f:
                data = json.load(f)
    if not data:
        raise ValueError(f"Could not load scenario from {path}")
    data["initial_emotional_state"] = _normalize_initial_state(data)
    return data
