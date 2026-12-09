"""
Application configuration and path settings.
Centralizes all filesystem paths and environment settings using pathlib.
"""

import os
from pathlib import Path

# Base Paths
CONFIG_DIR = Path(__file__).resolve().parent
APP_DIR = CONFIG_DIR.parent
PROJECT_ROOT = APP_DIR.parent

# Data Paths
DATA_DIR = Path(os.environ.get("MEETING_DATA_DIR", PROJECT_ROOT / "data"))
DB_PATH = Path(os.environ.get("MEETING_DB_PATH", DATA_DIR / "meetings.db"))
AUDIO_DIR = Path(os.environ.get("MEETING_AUDIO_DIR", DATA_DIR / "audio"))

# Ensure runtime directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# App Configuration
APP_NAME = "Automated Meeting Intelligence and Minutes Generation System"
APP_VERSION = "1.0.0"
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "base")
