"""Application settings loaded from environment."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root (parent of config/)
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCENARIOS_DIR = PROJECT_ROOT / "scenarios"
DB_PATH = os.environ.get("DB_PATH", str(PROJECT_ROOT / "voice_simulator.db"))

# OpenAI
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "whisper-1")
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")

# ElevenLabs
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "")
ELEVENLABS_VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")

# Conversation
MAX_TURNS = int(os.environ.get("MAX_TURNS", "8"))
SATISFACTION_THRESHOLD = float(os.environ.get("SATISFACTION_THRESHOLD", "0.75"))
