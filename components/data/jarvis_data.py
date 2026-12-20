"""JSON persistence helpers for Jarvis workspace and conversation files.

These functions centralize file I/O and keep JSON-format behavior in one
module without changing the data stored by Jarvis.
"""

import json
from pathlib import Path


def load_json(path, expected_type, fallback):
    """Load a JSON file and reject values that do not match the expected type."""
    try:
        file_path = Path(path)
        if file_path.is_file():
            payload = json.loads(file_path.read_text(encoding="utf-8"))
            if isinstance(payload, expected_type):
                return payload
    except (OSError, json.JSONDecodeError):
        pass
    return fallback


def save_json(path, payload):
    """Save JSON with UTF-8 text and stable, readable indentation."""
    return Path(path).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8")
