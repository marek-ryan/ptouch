"""Try ptouch without a printer and without touching your own setup.

`ptouch --demo` points config and history at a fresh temp folder, fills the
history with a few sample labels, and pretends a 12 mm white tape is loaded.
Printing writes the label PNG into that folder instead of sending it.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw

from ptouch import db
from ptouch.config import Config, save_config
from ptouch.printer import TapeInfo
from ptouch.render import LabelSpec

TAPE = TapeInfo(
    model="PT-P700 (demo)",
    tape_px=76,
    media_mm=12,
    media_type="Laminated tape",
    tape_color="white",
    text_color="black",
)

CABLE, BOX, SHAKER, TOOLS, COFFEE, PLUG = (
    "\U000f1394", "\U000f03d6", "\U000f110e", "\U000f1323", "\U000f0176", "\U000f06a5",
)


def _samples(images: Path) -> list[tuple[str, LabelSpec]]:
    """(printed at, label) pairs, oldest first."""
    return [
        ("2026-09-12T10:14", LabelSpec(lines=[f"{TOOLS} Toolbox", "", "", ""], invert=True)),
        ("2026-09-12T10:21", LabelSpec(lines=[f"{BOX} Box {{n}}", "Christmas lights", "", ""],
                                       numbering=True, copies=3)),
        ("2026-09-20T18:02", LabelSpec(lines=[f"{SHAKER} Smoked paprika", "", "", ""])),
        ("2026-09-20T18:05", LabelSpec(lines=[f"{COFFEE} Coffee", "whole beans", "", ""], frame=1)),
        ("2026-09-28T21:40", LabelSpec(lines=[f"{PLUG} Router", "", "", ""], vertical=True)),
        ("2026-10-01T09:33", LabelSpec(mode="image", image_path=str(images / "heart.png"))),
        ("2026-10-03T16:48", LabelSpec(lines=[f"{CABLE} Cables", "USB-C · HDMI", "", ""], frame=1)),
    ]


def _sample_image(path: Path) -> None:
    """A transparent PNG, the kind image mode has to land on white tape."""
    img = Image.new("RGBA", (240, 220), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    ink = (0, 0, 0, 255)
    draw.ellipse((20, 20, 124, 124), fill=ink)
    draw.ellipse((116, 20, 220, 124), fill=ink)
    draw.polygon([(26, 96), (214, 96), (120, 200)], fill=ink)
    img.save(path)


def prepare() -> Path:
    """Set up a fresh demo folder and point config and history at it."""
    root = Path(tempfile.mkdtemp(prefix="ptouch-demo-"))
    os.environ["XDG_CONFIG_HOME"] = str(root / "config")
    os.environ["XDG_DATA_HOME"] = str(root / "data")
    images = root / "images"
    images.mkdir()
    _sample_image(images / "heart.png")
    save_config(Config(image_dirs=[str(images)]))
    db.init_db()
    for when, spec in _samples(images):
        spec.font = Config().default_font
        stamp = datetime.fromisoformat(when).replace(tzinfo=timezone.utc)
        db.add_entry(spec, created_at=stamp)
    return root


def saver(root: Path):
    """Stand-in for print_image that keeps the label PNG instead."""
    prints = root / "prints"

    def save(png_path: str, copies: int = 1, cutmark: bool = False, chain: bool = False):
        prints.mkdir(exist_ok=True)
        target = prints / f"label-{len(list(prints.iterdir())) + 1}.png"
        shutil.copy(png_path, target)
        return True, f"Demo: saved {target}, nothing sent to a printer"

    return save
