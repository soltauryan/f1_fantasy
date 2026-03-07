"""Configuration and constants for F1 Fantasy."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ── Paths ──────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
FASTF1_CACHE_DIR = PROJECT_ROOT / ".fastf1_cache"

# ── F1 Fantasy API ─────────────────────────────────────────────────────
FANTASY_BASE_URL = "https://fantasy-api.formula1.com/f1"
AUTH_URL = "https://api.formula1.com/v2/account/subscriber/authenticate/by-password"
CURRENT_SEASON = 2026
LEAGUE_CODE = "C3XBEDCOU08"

# ── Credentials ────────────────────────────────────────────────────────
F1_FANTASY_EMAIL = os.getenv("F1_FANTASY_EMAIL", "")
F1_FANTASY_PASSWORD = os.getenv("F1_FANTASY_PASSWORD", "")

# ── Team constraints ───────────────────────────────────────────────────
BUDGET = 100.0  # $100M
MAX_DRIVERS = 5
MAX_CONSTRUCTORS = 2
TURBO_PRICE_CAP = 20.0  # Turbo driver must cost < $20M
