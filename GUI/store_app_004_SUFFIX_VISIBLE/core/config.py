"""
core/config.py
--------------
Loads and saves application configuration (database connection settings +
UI preferences) to a local config.json file so the user never has to hard
code credentials into the source.
"""

import json
import os

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")

DEFAULT_CONFIG = {
    "db": {
        "host": "localhost",
        "port": 3306,
        "user": "store_gui_004",
        "password": "Gui@004123",
        "database": "online_store_004"
    },
    "ui": {
        "appearance_mode": "System",   # "System", "Dark", "Light"
        "color_theme": "blue"          # customtkinter built-in theme
    }
}


def load_config() -> dict:
    """Return the config dict, creating a default file on first run."""
    if not os.path.exists(CONFIG_PATH):
        save_config(DEFAULT_CONFIG)
        return json.loads(json.dumps(DEFAULT_CONFIG))

    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Backfill any missing keys (keeps app resilient to older config files)
        merged = json.loads(json.dumps(DEFAULT_CONFIG))
        merged["db"].update(data.get("db", {}))
        merged["ui"].update(data.get("ui", {}))
        return merged
    except (json.JSONDecodeError, OSError):
        return json.loads(json.dumps(DEFAULT_CONFIG))


def save_config(config: dict) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)
