from __future__ import annotations

from PIL import Image

from ptouch.render import LabelSpec, render_image, render_strips


def test_a_transparent_png_prints_on_white(tmp_path):
    icon = Image.new("RGBA", (100, 100), (0, 0, 0, 0))   # black under the alpha
    icon.paste((0, 0, 0, 255), (40, 40, 60, 60))
    path = tmp_path / "icon.png"
    icon.save(path)
    label = render_image(str(path), tape_px=76).convert("L")
    assert label.getpixel((2, 2)) == 255     # background: tape, not ink
    assert label.getpixel((38, 38)) == 0     # the square still prints


def test_a_phone_photo_prints_the_right_way_up(tmp_path):
    # Stored landscape, tagged "turn 90 degrees to display": shows as portrait.
    exif = Image.Exif()
    exif[0x0112] = 6
    path = tmp_path / "phone.jpg"
    Image.new("RGB", (200, 100), "white").save(path, exif=exif.tobytes())
    assert render_image(str(path), tape_px=76).size == (38, 76)


def test_a_frame_never_lands_on_the_text():
    spec = LabelSpec(lines=["MMMMMM", "", "", ""], font="DejaVu Sans", frame=1)
    (strip,) = render_strips(spec, tape_px=76, symbol_font="DejaVu Sans")
    assert strip.height == 76
    label = strip.convert("L")
    # Columns 1-2 are the frame line, 3-4 the gap that keeps it off the text.
    for x in (3, 4):
        assert all(label.getpixel((x, y)) == 255 for y in range(5, 71)), x
    assert label.getpixel((1, 38)) == 0
