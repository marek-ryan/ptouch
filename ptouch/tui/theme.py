from __future__ import annotations

import json
import os
from pathlib import Path

from textual.color import Color, ColorParseError
from textual.theme import Theme

# ptouch's own colors, each with the desktop theme role that replaces it.
# The label preview is not here: it draws the real tape and text colors.
PALETTE = {
    "pt-accent": ("#e5813e", "accent"),
    "pt-accent-light": ("#f2a468", None),
    "pt-accent-deep": ("#a85a24", "accent_deep"),
    "pt-on-accent": ("#1c1c1c", "on_accent"),
    "pt-cursor-text": ("black", "on_accent"),
    "pt-border": ("#444444", "border"),
    "pt-input-border": ("#555555", "subtle"),
    "pt-scrollbar": ("#4a4a4a", "subtle"),
    "pt-surface": ("#252525", "surface"),
    "pt-surface-alt": ("#333333", "surface_alt"),
    "pt-selection": ("#3c2a1c", "selection"),
    "pt-key": ("#e6e6e6", "text_bright"),
    "pt-hint": ("#777777", "muted"),
    "pt-muted": ("#666666", "muted"),
    "pt-error": ("red", "error"),
}
DEFAULTS = {name: value for name, (value, _) in PALETTE.items()}


def colors_path() -> Path:
    root = os.environ.get("THEME_CURRENT") or Path.home() / ".local/state/theme/current"
    return Path(root) / "colors.json"


def stamp() -> tuple[str, float] | None:
    """Changes whenever the desktop switches theme: the symlink target or its mtime."""
    path = os.path.realpath(colors_path())
    try:
        return path, os.stat(path).st_mtime
    except OSError:
        return None


def desktop_theme() -> Theme | None:
    """
    The desktop theme as a Textual theme, or None to keep ptouch's own look.

    genfukei is the desktop as it was before themes, and that look is
    ptouch's own palette, not the roles in its file.
    """
    try:
        data = json.loads(colors_path().read_text())
        if data["version"] != 1 or data["name"] == "genfukei":
            return None
        # parsed up front: a bad color would otherwise fail later, mid-redraw
        ui = {role: Color.parse(value).hex for role, value in data["ui"].items()}
        variables = {name: ui[role] for name, (_, role) in PALETTE.items() if role}
        variables["pt-accent-light"] = Color.parse(ui["accent"]).lighten(0.1).hex
        return Theme(
            name=f"desktop-{data['name']}",
            primary=ui["accent"],
            secondary=ui["secondary"],
            accent=ui["accent"],
            error=ui["error"],
            foreground=ui["text"],
            background=ui["bg"],
            surface=ui["surface"],
            panel=ui["surface_alt"],
            dark=data.get("mode", "dark") == "dark",
            variables=variables,
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ColorParseError):
        return None
