"""Settings helper: MRU persistence and basic settings storage."""
from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Dict, List, Optional


def _get_config_path() -> str:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        cfg_dir = os.path.join(xdg, "tablet_editor")
    else:
        cfg_dir = os.path.join(os.path.expanduser("~"), ".config", "tablet_editor")
    os.makedirs(cfg_dir, exist_ok=True)
    return os.path.join(cfg_dir, "settings.json")


def load_settings() -> Dict:
    path = _get_config_path()
    if not os.path.exists(path):
        return {"mru": [], "spell_lang": "de_DE", "mru_limit": 10}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"mru": [], "spell_lang": "de_DE", "mru_limit": 10}


def save_settings(data: Dict) -> None:
    path = _get_config_path()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    try:
        os.replace(tmp, path)
    except Exception:
        os.remove(tmp)


def add_mru(file_path: str) -> None:
    settings = load_settings()
    mru: List[Dict] = settings.get("mru", [])
    # normalize path
    p = os.path.abspath(file_path)
    # remove existing
    mru = [e for e in mru if e.get("path") != p]
    mru.insert(0, {"path": p, "last_opened": datetime.utcnow().isoformat() + "Z"})
    limit = settings.get("mru_limit", 10)
    settings["mru"] = mru[:limit]
    save_settings(settings)


def get_mru() -> List[Dict]:
    settings = load_settings()
    return settings.get("mru", [])
