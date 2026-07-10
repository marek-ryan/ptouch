from __future__ import annotations

import json
from functools import lru_cache
from importlib import resources


@lru_cache(maxsize=1)
def load_symbols() -> list[tuple[str, str]]:
    """Nerd Font glyphs as (name, char), sorted by name."""
    data = resources.files("ptouch.data").joinpath("symbols.json").read_text("utf-8")
    return sorted(json.loads(data).items())


def is_symbol(ch: str) -> bool:
    """Private-use-area codepoints are Nerd Font symbols."""
    cp = ord(ch)
    return 0xE000 <= cp <= 0xF8FF or 0xF0000 <= cp <= 0xFFFFD
