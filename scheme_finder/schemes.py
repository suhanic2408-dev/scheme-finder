"""Load scheme rules from data/schemes.json."""

import json
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "schemes.json"


@lru_cache(maxsize=1)
def load_schemes(path: str | None = None) -> list[dict]:
    """Return the list of schemes. Cached, because the file never changes at runtime."""
    file = Path(path) if path else DATA_FILE
    with open(file, encoding="utf-8") as f:
        return json.load(f)["schemes"]


def get_scheme(scheme_id: str) -> dict | None:
    return next((s for s in load_schemes() if s["id"] == scheme_id), None)
