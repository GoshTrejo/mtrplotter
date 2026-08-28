"""
Configuration loader – reads config.json with safe defaults.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

# Default location of config.json (project root)
_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"

_DEFAULTS: Dict[str, Any] = {
    "probe_interval": 1.2,
    "ping_timeout": 1.5,
    "max_history": 600,
    "max_hops": 30,
    "route_rediscover_interval": 120,
    "thresholds": {
        "good_rtt_ms": 80,
        "regular_rtt_ms": 180,
        "good_loss_pct": 3.0,
        "regular_loss_pct": 15.0,
        "good_jitter_ms": 20,
        "regular_jitter_ms": 50,
    },
    "theme": {
        "bg_primary": "#0d1117",
        "bg_secondary": "#161b22",
        "bg_tertiary": "#21262d",
        "bg_card": "#1c2128",
        "text_primary": "#f0f6fc",
        "text_secondary": "#c9d1d9",
        "text_muted": "#8b949e",
        "accent_primary": "#00ff9d",
        "accent_secondary": "#00d4ff",
        "accent_hover": "#00cc7d",
        "success": "#00ff9d",
        "warning": "#ffcc00",
        "error": "#ff3333",
        "good": "#00ff9d",
        "regular": "#ffcc00",
        "bad": "#ff3333",
        "border": "#30363d",
        "grid": "#30363d",
    },
}


def _load_config() -> Dict[str, Any]:
    """Load config.json or fall back to defaults."""
    if _CONFIG_PATH.exists():
        try:
            with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Merge with defaults so missing keys don't break the app
            merged = _DEFAULTS.copy()
            merged.update(data)
            if "thresholds" in data:
                merged["thresholds"] = {**_DEFAULTS["thresholds"], **data["thresholds"]}
            if "theme" in data:
                merged["theme"] = {**_DEFAULTS["theme"], **data["theme"]}
            return merged
        except Exception as e:
            print(f"[config] Failed to load config.json: {e}. Using defaults.")
    return _DEFAULTS.copy()


_CFG = _load_config()

# Public constants (used by the rest of the application)
DEFAULT_PROBE_INTERVAL: float = float(_CFG["probe_interval"])
DEFAULT_PING_TIMEOUT: float = float(_CFG["ping_timeout"])
DEFAULT_MAX_HISTORY: int = int(_CFG["max_history"])
MAX_HOPS: int = int(_CFG["max_hops"])
ROUTE_REDISCOVER_INTERVAL: int = int(_CFG["route_rediscover_interval"])

GOOD_RTT_MS: float = float(_CFG["thresholds"]["good_rtt_ms"])
REGULAR_RTT_MS: float = float(_CFG["thresholds"]["regular_rtt_ms"])
GOOD_LOSS_PCT: float = float(_CFG["thresholds"]["good_loss_pct"])
REGULAR_LOSS_PCT: float = float(_CFG["thresholds"]["regular_loss_pct"])
GOOD_JITTER_MS: float = float(_CFG["thresholds"]["good_jitter_ms"])
REGULAR_JITTER_MS: float = float(_CFG["thresholds"]["regular_jitter_ms"])

COLORS: Dict[str, str] = _CFG["theme"]
