from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass

# 180 dpi print head
PX_PER_MM = 7.087

TAPE_COLORS = {
    "white": "#f2f2f2",
    "yellow": "#e8d44d",
    "red": "#d9483b",
    "blue": "#3a6fb0",
    "green": "#4a9b5e",
    "black": "#1a1a1a",
    "clear": "#d8d8d8",
    "silver": "#c0c0c0",
    "gold": "#c9a84c",
}

TEXT_COLORS = {
    "black": "#111111",
    "white": "#f2f2f2",
    "red": "#c0392b",
    "blue": "#2e5f9e",
    "gold": "#c9a84c",
}


@dataclass
class TapeInfo:
    model: str = ""
    tape_px: int = 0
    media_mm: int = 0
    media_type: str = ""
    tape_color: str = ""
    text_color: str = ""

    @property
    def tape_hex(self) -> str:
        return TAPE_COLORS.get(self.tape_color.lower(), "#f2f2f2")

    @property
    def text_hex(self) -> str:
        return TEXT_COLORS.get(self.text_color.lower(), "#111111")


def query_info() -> TapeInfo | None:
    """Parse `ptouch-print --info`; None when no printer answers."""
    try:
        proc = subprocess.run(
            ["ptouch-print", "--info"], capture_output=True, text=True, timeout=10
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    out = proc.stdout + proc.stderr
    model = re.search(r"^(\S+) found on USB", out, re.M)
    if not model:
        return None
    info = TapeInfo(model=model.group(1))
    if m := re.search(r"width for this tape is (\d+)px", out):
        info.tape_px = int(m.group(1))
    if m := re.search(r"media width = (\d+) mm", out):
        info.media_mm = int(m.group(1))
    if m := re.search(r"media type = \S+ \(([^)]+)\)", out):
        info.media_type = m.group(1)
    if m := re.search(r"tape color = \S+ \(([^)]+)\)", out):
        info.tape_color = m.group(1)
    if m := re.search(r"text color = \S+ \(([^)]+)\)", out):
        info.text_color = m.group(1)
    return info


def print_image(
    png_path: str, copies: int = 1, cutmark: bool = False, chain: bool = False
) -> tuple[bool, str]:
    cmd = ["ptouch-print"]
    if copies > 1:
        cmd.append(f"--copies={copies}")
    if chain:
        cmd.append("--chain")
    if cutmark:
        cmd.append("--cutmark")
    cmd.extend(["--image", png_path])
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        return False, "ptouch-print not found"
    except subprocess.TimeoutExpired:
        return False, "print timed out"
    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout).strip().splitlines()
        return False, msg[-1] if msg else f"exit {proc.returncode}"
    return True, "printed"
