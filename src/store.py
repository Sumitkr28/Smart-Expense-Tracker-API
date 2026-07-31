"""Expense persistence: one JSON file, no database.

The file path comes from the EXPENSES_FILE env var (default `data/expenses.json`) and is
read on every call, which is what lets the tests point at a temp file with no mocking.
"""

import json
import os
from pathlib import Path

DEFAULT_PATH = "data/expenses.json"


def _path() -> Path:
    return Path(os.environ.get("EXPENSES_FILE", DEFAULT_PATH))


def load() -> list[dict]:
    """All expenses, oldest first. Missing or unreadable file -> empty list."""
    path = _path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        # a truncated/hand-edited file shouldn't 500 every request
        return []
    return data if isinstance(data, list) else []


def save(expenses: list[dict]) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(expenses, indent=2), encoding="utf-8")


# ponytail: full read + full write per request, no cache and no file lock. Fine for a
# personal expense list; move to SQLite if this ever sees concurrent writers.
