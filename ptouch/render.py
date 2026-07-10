from __future__ import annotations

from dataclasses import dataclass, field
from math import ceil

from PIL import Image, ImageDraw, ImageFont

from ptouch import fonts
from ptouch.symbols import is_symbol


@dataclass
class LabelSpec:
    mode: str = "text"  # text | image
    lines: list[str] = field(default_factory=lambda: ["", "", "", ""])
    font: str = ""
    fontsize: int = 0  # 0 = auto-fit
    force_lines: int = 0  # 0 = auto (trailing empties dropped), 1-4 = fixed layout
    pad: int = 0
    copies: int = 1
    cutmark: bool = False
    chain: bool = False
    image_path: str = ""

    def active_lines(self) -> list[str]:
        lines = [ln.rstrip() for ln in self.lines]
        while lines and not lines[-1]:
            lines.pop()
        return lines or []


def _runs(text: str) -> list[tuple[str, bool]]:
    """Split a line into (run, is_symbol) segments for font switching."""
    runs: list[tuple[str, bool]] = []
    for ch in text:
        sym = is_symbol(ch)
        if runs and runs[-1][1] == sym:
            runs[-1] = (runs[-1][0] + ch, sym)
        else:
            runs.append((ch, sym))
    return runs


def _fit_size(font_path: str, line_h: int) -> int:
    size = line_h
    while size > 4:
        ascent, descent = ImageFont.truetype(font_path, size).getmetrics()
        if ascent + descent <= line_h:
            break
        size -= 1
    return size


def render_text(
    lines: list[str],
    font_path: str,
    symbol_font_path: str,
    tape_px: int,
    fontsize: int = 0,
    pad: int = 0,
) -> Image.Image | None:
    lines = [ln for ln in lines]
    if not any(ln.strip() for ln in lines):
        return None
    line_h = tape_px // len(lines)
    size = fontsize or _fit_size(font_path, line_h)
    main = ImageFont.truetype(font_path, size)
    sym = ImageFont.truetype(symbol_font_path, size)

    line_runs = [_runs(ln) for ln in lines]
    widths = [
        sum((sym if s else main).getlength(text) for text, s in runs)
        for runs in line_runs
    ]
    width = ceil(max(widths)) + 2 * pad
    # draw antialiased on grayscale, threshold to 1-bit after — cleaner outlines
    img = Image.new("L", (max(width, 8), tape_px), 255)
    draw = ImageDraw.Draw(img)

    ascent, descent = main.getmetrics()
    for i, runs in enumerate(line_runs):
        baseline = i * line_h + (line_h - (ascent + descent)) // 2 + ascent
        x = pad + (width - 2 * pad - widths[i]) / 2
        for text, is_sym in runs:
            font = sym if is_sym else main
            draw.text((x, baseline), text, font=font, fill=0, anchor="ls")
            x += font.getlength(text)
    return img.point(lambda p: 255 if p > 128 else 0).convert("1")


def render_image(path: str, tape_px: int, pad: int = 0) -> Image.Image | None:
    try:
        src = Image.open(path)
    except OSError:
        return None
    gray = src.convert("L")
    scale = tape_px / gray.height
    gray = gray.resize((max(int(gray.width * scale), 1), tape_px), Image.LANCZOS)
    mono = gray.point(lambda p: 255 if p > 128 else 0).convert("1")
    if pad:
        img = Image.new("1", (mono.width + 2 * pad, tape_px), 1)
        img.paste(mono, (pad, 0))
        return img
    return mono


def render_spec(spec: LabelSpec, tape_px: int, symbol_font: str) -> Image.Image | None:
    if spec.mode == "image":
        if not spec.image_path:
            return None
        return render_image(spec.image_path, tape_px, spec.pad)
    if spec.force_lines:
        active = (spec.lines + [""] * spec.force_lines)[: spec.force_lines]
    else:
        active = spec.active_lines()
    if not any(ln.strip() for ln in active):
        return None
    font_path = fonts.resolve(spec.font)
    sym_path = fonts.resolve(symbol_font) or font_path
    if not font_path:
        return None
    return render_text(active, font_path, sym_path, tape_px, spec.fontsize, spec.pad)
