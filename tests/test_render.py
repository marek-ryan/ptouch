from __future__ import annotations

from PIL import Image

from ptouch.render import render_image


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
