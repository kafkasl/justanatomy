from __future__ import annotations
import os
from pathlib import Path

def default_cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))
    return Path(base) / "justanatomy"
