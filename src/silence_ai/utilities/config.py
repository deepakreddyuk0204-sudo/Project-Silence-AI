"""Configuration loading: defaults -> profile -> environment variables."""

from __future__ import annotations

import copy
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
CONFIG_DIR = ROOT / "configs"


def _load_dotenv(path: Path) -> None:
    """Minimal .env reader (KEY=VALUE lines). Existing environment variables win."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def _deep_update(base: dict, upd: dict) -> dict:
    for k, v in upd.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_update(base[k], v)
        else:
            base[k] = v
    return base


@lru_cache(maxsize=4)
def load_config(profile: str | None = None) -> dict[str, Any]:
    _load_dotenv(ROOT / ".env")
    cfg = yaml.safe_load((CONFIG_DIR / "default.yaml").read_text())
    profiles = yaml.safe_load((CONFIG_DIR / "profiles.yaml").read_text())
    name = profile or os.environ.get("SILENCE_PROFILE", "standard")
    if name not in profiles:
        raise ValueError(f"Unknown profile {name!r}; choose from {sorted(profiles)}")
    cfg = copy.deepcopy(cfg)
    cfg["profile"] = {"name": name, **profiles[name]}
    if "batch_size" in profiles[name]:
        cfg["detection"]["batch_size"] = profiles[name]["batch_size"]
    if os.environ.get("SEC_MAX_RPS"):
        cfg["sec"]["max_rps"] = float(os.environ["SEC_MAX_RPS"])
    cfg["sec"]["user_agent"] = os.environ.get(
        "SEC_USER_AGENT", "SILENCE-AI-Research/0.1 (independent non-commercial research)")
    cfg["device"] = os.environ.get("SILENCE_DEVICE", profiles[name].get("device", "auto"))
    return cfg


def path(key: str) -> Path:
    """Absolute path for a configured data location, created if missing."""
    p = ROOT / load_config()["paths"][key]
    p.mkdir(parents=True, exist_ok=True)
    return p
