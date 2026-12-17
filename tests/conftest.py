"""Offline test setup: the project root is importable and no API keys or database are used."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

for key in ("OPENAI_API_KEY", "OPENROUTER_API_KEY", "TELEGRAM_BOT_TOKEN"):
    os.environ[key] = ""
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@127.0.0.1:1/none")
