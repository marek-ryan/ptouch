from __future__ import annotations

from pathlib import Path

from ptouch.tui.modals.picker import FuzzyPickerModal

EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}
MAX_FILES = 5000


def scan_images(dirs: list[str]) -> list[str]:
    found: list[str] = []
    for d in dirs:
        root = Path(d).expanduser()
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if path.suffix.lower() in EXTENSIONS and path.is_file():
                found.append(str(path))
                if len(found) >= MAX_FILES:
                    return sorted(found)
    return sorted(found)


class ImagePickerModal(FuzzyPickerModal):
    def __init__(self, image_dirs: list[str], **kwargs) -> None:
        home = str(Path.home())
        items = [
            (path.replace(home, "~", 1), path.replace(home, "~", 1), path)
            for path in scan_images(image_dirs)
        ]
        super().__init__("Image", items, placeholder="fuzzy search images...", **kwargs)
