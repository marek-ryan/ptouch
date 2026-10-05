from __future__ import annotations

from dataclasses import dataclass, field
from math import ceil

from PIL import Image, ImageDraw, ImageFont, ImageOps

from ptouch import fonts
from ptouch.symbols import is_symbol


@dataclass
class LabelSpec:
    mode: str = "text"  # text | image
    lines: list[str] = field(default_factory=lambda: ["", "", "", ""])
    font: str = ""
    fontsize: int = 0  # 0 = auto-fit
    line_sizes: list[int] = field(default_factory=lambda: [0, 0, 0, 0])  # 0 = global
    force_lines: int = 0  # 0 = auto (trailing empties dropped), 1-4 = fixed layout
    split: int = 1  # image mode: slice across this many tape strips
    frame: int = 0  # 0 none, 1 thin, 2 thick
    invert: bool = False
    vertical: bool = False
    numbering: bool = False
    number_start: int = 1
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
    line_sizes: list[int] | None = None,
) -> Image.Image | None:
    lines = [ln for ln in lines]
    if not any(ln.strip() for ln in lines):
        return None
    line_h = tape_px // len(lines)
    base = fontsize or _fit_size(font_path, line_h)
    sizes = [
        line_sizes[i] if line_sizes and i < len(line_sizes) and line_sizes[i] else base
        for i in range(len(lines))
    ]
    mains = [ImageFont.truetype(font_path, s) for s in sizes]
    syms = [ImageFont.truetype(symbol_font_path, s) for s in sizes]

    line_runs = [_runs(ln) for ln in lines]
    widths = [
        sum((syms[i] if s else mains[i]).getlength(text) for text, s in runs)
        for i, runs in enumerate(line_runs)
    ]
    width = ceil(max(widths)) + 2 * pad
    # draw antialiased on grayscale, threshold to 1-bit after — cleaner outlines
    img = Image.new("L", (max(width, 8), tape_px), 255)
    draw = ImageDraw.Draw(img)

    for i, runs in enumerate(line_runs):
        ascent, descent = mains[i].getmetrics()
        baseline = i * line_h + (line_h - (ascent + descent)) // 2 + ascent
        x = pad + (width - 2 * pad - widths[i]) / 2
        for text, is_sym in runs:
            font = syms[i] if is_sym else mains[i]
            draw.text((x, baseline), text, font=font, fill=0, anchor="ls")
            x += font.getlength(text)
    return img.point(lambda p: 255 if p > 128 else 0).convert("1")


def _open_gray(path: str) -> Image.Image | None:
    """Greyscale and upright. Transparent areas land on white tape: converted
    straight to greyscale they come out as whatever colour hides under the
    alpha, which in most PNGs is black."""
    try:
        with Image.open(path) as src:
            img = ImageOps.exif_transpose(src)
            if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
                rgba = img.convert("RGBA")
                flat = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                flat.alpha_composite(rgba)
                return flat.convert("L")
            return img.convert("L")
    except OSError:
        return None


def render_image(path: str, tape_px: int, pad: int = 0) -> Image.Image | None:
    gray = _open_gray(path)
    if gray is None:
        return None
    scale = tape_px / gray.height
    gray = gray.resize((max(int(gray.width * scale), 1), tape_px), Image.LANCZOS)
    mono = gray.point(lambda p: 255 if p > 128 else 0).convert("1")
    if pad:
        img = Image.new("1", (mono.width + 2 * pad, tape_px), 1)
        img.paste(mono, (pad, 0))
        return img
    return mono


def render_image_strips(
    path: str, tape_px: int, split: int, pad: int = 0
) -> list[Image.Image] | None:
    """Slice an image across `split` tape strips, top to bottom."""
    src = _open_gray(path)
    if src is None:
        return None
    total_h = tape_px * split
    scale = total_h / src.height
    gray = src.resize((max(int(src.width * scale), 1), total_h), Image.LANCZOS)
    mono = gray.point(lambda p: 255 if p > 128 else 0).convert("1")
    strips = []
    for i in range(split):
        strip = mono.crop((0, i * tape_px, mono.width, (i + 1) * tape_px))
        if pad:
            padded = Image.new("1", (strip.width + 2 * pad, tape_px), 1)
            padded.paste(strip, (pad, 0))
            strip = padded
        strips.append(strip)
    return strips


def render_vertical(
    text: str,
    font_path: str,
    symbol_font_path: str,
    tape_px: int,
    fontsize: int = 0,
    pad: int = 0,
) -> Image.Image | None:
    """Characters rotated 90° and laid along the tape — reads when the label hangs."""
    text = text.strip()
    if not text:
        return None
    size = fontsize
    if not size:
        size = tape_px
        while size > 4:
            f = ImageFont.truetype(font_path, size)
            if ceil(max(f.getlength(ch) for ch in text)) <= tape_px:
                break
            size -= 2
    main = ImageFont.truetype(font_path, size)
    sym = ImageFont.truetype(symbol_font_path, size)

    tiles = []
    for ch in text:
        font = sym if is_symbol(ch) else main
        adv = max(ceil(font.getlength(ch)), 1)
        ascent, descent = font.getmetrics()
        tile = Image.new("L", (adv, ascent + descent), 255)
        ImageDraw.Draw(tile).text((0, ascent), ch, font=font, fill=0, anchor="ls")
        tiles.append(tile.rotate(90, expand=True))

    width = sum(t.width for t in tiles) + 2 * pad
    img = Image.new("L", (max(width, 8), tape_px), 255)
    x = pad
    for tile in tiles:
        img.paste(tile, (x, (tape_px - tile.height) // 2))
        x += tile.width
    return img.point(lambda p: 255 if p > 128 else 0).convert("1")


def _apply_number(lines: list[str], number: int) -> list[str]:
    """Substitute {n}, or append the counter to the last non-empty line."""
    if any("{n}" in ln for ln in lines):
        return [ln.replace("{n}", str(number)) for ln in lines]
    out = list(lines)
    for i in reversed(range(len(out))):
        if out[i].strip():
            out[i] = f"{out[i]} {number}"
            break
    return out


def _frame_width(frame: int) -> int:
    return 2 if frame == 1 else 5


def _frame_margin(frame: int) -> int:
    """Room the frame takes on each side, line plus a gap before the content."""
    return 1 + _frame_width(frame) + 2 if frame else 0


def _apply_frame(img: Image.Image, frame: int) -> Image.Image:
    """Grow the canvas by the frame margin and draw the frame around it, so the
    frame never lands on the content."""
    m = _frame_margin(frame)
    framed = Image.new("1", (img.width + 2 * m, img.height + 2 * m), 1)
    framed.paste(img, (m, m))
    draw = ImageDraw.Draw(framed)
    draw.rectangle(
        [1, 1, framed.width - 2, framed.height - 2], outline=0, width=_frame_width(frame)
    )
    return framed


def render_strips(
    spec: LabelSpec, tape_px: int, symbol_font: str, number: int | None = None
) -> list[Image.Image]:
    """Everything the printer will output, one image per tape strip."""
    # The frame takes its margin out of the tape height, so content is
    # rendered smaller and the framed strip still fills the tape exactly.
    tape_px -= 2 * _frame_margin(spec.frame)
    if spec.mode == "image":
        if not spec.image_path:
            strips = []
        elif spec.split > 1:
            strips = render_image_strips(spec.image_path, tape_px, spec.split, spec.pad) or []
        else:
            img = render_image(spec.image_path, tape_px, spec.pad)
            strips = [img] if img else []
    else:
        if spec.force_lines:
            active = (spec.lines + [""] * spec.force_lines)[: spec.force_lines]
        else:
            active = spec.active_lines()
        if spec.numbering and any(ln.strip() for ln in active):
            active = _apply_number(active, spec.number_start if number is None else number)
        font_path = fonts.resolve(spec.font)
        sym_path = fonts.resolve(symbol_font) or font_path
        if not any(ln.strip() for ln in active) or not font_path:
            strips = []
        elif spec.vertical:
            joined = " ".join(ln for ln in active if ln.strip())
            img = render_vertical(joined, font_path, sym_path, tape_px, spec.fontsize, spec.pad)
            strips = [img] if img else []
        else:
            img = render_text(
                active, font_path, sym_path, tape_px, spec.fontsize, spec.pad, spec.line_sizes
            )
            strips = [img] if img else []

    if spec.frame:
        strips = [_apply_frame(s, spec.frame) for s in strips]
    if spec.invert:
        strips = [ImageOps.invert(s.convert("L")).convert("1") for s in strips]
    return strips


def stack_strips(strips: list[Image.Image]) -> Image.Image | None:
    """Compose strips vertically with divider lines for the preview."""
    if not strips:
        return None
    if len(strips) == 1:
        return strips[0]
    gap = 2
    width = max(s.width for s in strips)
    height = sum(s.height for s in strips) + gap * (len(strips) - 1)
    img = Image.new("1", (width, height), 0)
    y = 0
    for strip in strips:
        img.paste(strip, (0, y))
        y += strip.height + gap
    return img
