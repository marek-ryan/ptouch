from __future__ import annotations

import subprocess
from functools import lru_cache


@lru_cache(maxsize=1)
def list_families() -> list[str]:
    try:
        proc = subprocess.run(
            ["fc-list", "--format", "%{family[0]}\n"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return []
    return sorted({line.strip() for line in proc.stdout.splitlines() if line.strip()})


@lru_cache(maxsize=64)
def resolve(family: str) -> str | None:
    """Font family name -> font file path via fontconfig."""
    try:
        proc = subprocess.run(
            ["fc-match", "--format", "%{file}", family],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    path = proc.stdout.strip()
    return path or None
