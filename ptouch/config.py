from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_FONT = "JetBrainsMono Nerd Font"
DEFAULT_IMAGE_DIRS = ["~/Pictures", "~/Downloads"]
FALLBACK_TAPE_PX = 76


@dataclass
class Config:
    default_font: str = DEFAULT_FONT
    symbol_font: str = DEFAULT_FONT
    image_dirs: list[str] = field(default_factory=lambda: list(DEFAULT_IMAGE_DIRS))
    fallback_tape_px: int = FALLBACK_TAPE_PX


def get_config_path() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME", "")
    base = Path(xdg) if xdg else Path.home() / ".config"
    cfg_dir = base / "ptouch"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    return cfg_dir / "config.toml"


def load_config() -> Config:
    path = get_config_path()
    if not path.exists():
        save_config(Config())
        return Config()
    with open(path, "rb") as f:
        data = tomllib.load(f)
    general = data.get("general", {})
    cfg = Config()
    cfg.default_font = general.get("default_font", cfg.default_font)
    cfg.symbol_font = general.get("symbol_font", cfg.symbol_font)
    cfg.image_dirs = general.get("image_dirs", cfg.image_dirs)
    cfg.fallback_tape_px = general.get("fallback_tape_px", cfg.fallback_tape_px)
    return cfg


def save_config(cfg: Config) -> None:
    path = get_config_path()
    tmp = path.with_suffix(".toml.tmp")
    lines = [
        "[general]\n",
        f'default_font = "{cfg.default_font}"\n',
        f'symbol_font = "{cfg.symbol_font}"\n',
        "image_dirs = [" + ", ".join(f'"{d}"' for d in cfg.image_dirs) + "]\n",
        f"fallback_tape_px = {cfg.fallback_tape_px}\n",
    ]
    tmp.write_text("".join(lines), encoding="utf-8")
    os.replace(tmp, path)
