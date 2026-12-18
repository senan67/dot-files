"""Build application icons from installed artwork without modifying the originals."""

import base64
import io
import json
import re
from pathlib import Path

from gi.repository import Gio
from PIL import Image, ImageOps


def themed_icons(config, bg, accent, fg):
    source = Path("/usr/share/icons/Papirus/64x64/apps")
    local = Path.home() / ".local/share/icons"
    names = {
        "utilities-terminal",
        "terminal",
        "org.gnome.Terminal",
        "code",
        "visual-studio-code",
        "com.mitchellh.ghostty",
        "ghostty",
        "chromium",
        "org.gnome.Nautilus",
    }
    for app in Gio.AppInfo.get_all():
        icon = app.get_icon()
        if app.should_show() and isinstance(icon, Gio.ThemedIcon):
            names.add(icon.get_names()[0])
    paths = {
        name: source / (name + ".svg")
        for name in names
        if re.fullmatch(r"[\w.+-]+", name)
    }
    for key in json.loads((config / "workstation/apps.json").read_text()):
        if not re.fullmatch("[a-z0-9-]+", key):
            continue
        original = {"maps": "google-maps", "photos": "google-photos"}.get(key, key)
        path = source / (original + ".svg")
        if not path.exists():
            path = local / "webapps" / (key + ".png")
        if not path.exists():
            path = next(
                (local / "hicolor/128x128/apps").glob("custom-" + key + "-*.png"),
                source / "web-browser.svg",
            )
        paths["ws-web-" + key] = path
    for name, path in paths.items():
        if not path.is_file():
            continue
        if path.suffix == ".svg":
            # Keep the original vector geometry and shading at every size.
            def tint(match):
                rgb = bytes.fromhex(match[1])
                lum = sum(a * b for a, b in zip(rgb, (0.3, 0.59, 0.11)))
                start, end = (bg, accent) if lum < 165 else (accent, fg)
                ratio = (
                    0.06 + 0.94 * (lum / 165) ** 2 if lum < 165 else (lum - 165) / 90
                )
                pairs = zip(bytes.fromhex(start[1:]), bytes.fromhex(end[1:]))
                return "#" + bytes(round(a + (b - a) * ratio) for a, b in pairs).hex()

            yield name, re.sub(r"#([0-9a-fA-F]{6})\b", tint, path.read_text())
            continue
        try:
            im = Image.open(path).convert("RGBA")
        except OSError:
            continue
        tone = ImageOps.colorize(im.convert("L"), bg, fg, accent, midpoint=140)
        # Ensure dark glyphs stay visible against the panel.
        result = Image.blend(Image.new("RGB", im.size, accent), tone, 0.79)
        result.putalpha(im.getchannel("A"))
        buf = io.BytesIO()
        result.save(buf, "PNG")
        data = base64.b64encode(buf.getvalue()).decode()
        yield (
            name,
            (
                '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="128" height="128">'
                f'<image width="128" height="128" xlink:href="data:image/png;base64,{data}"/></svg>'
            ),
        )


def launcher_icon(icon, size, palette):
    """Tint the rendered pixels, including vendor PNGs and absolute icon paths."""
    import gi

    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf, GLib, Gtk

    theme = Gtk.IconTheme.get_default()
    path = icon
    if not icon.startswith("/"):
        info = theme.choose_icon(icon.split(), size, Gtk.IconLookupFlags.FORCE_SIZE)
        if not info:
            return None
        path = info.get_filename()
    try:
        pix = (
            GdkPixbuf.Pixbuf.new_from_file_at_scale(path, size, size, True)
            if icon.startswith("/")
            else info.load_icon()
        )
    except GLib.Error:
        if not path:
            return None
        try:
            if path.lower().endswith(".svg"):
                gi.require_version("Rsvg", "2.0")
                from gi.repository import Rsvg

                pix = Rsvg.Handle.new_from_file(path).get_pixbuf()
                if pix is None:
                    return None
                pix = pix.scale_simple(size, size, GdkPixbuf.InterpType.BILINEAR)
            else:
                with Image.open(path) as source:
                    source.thumbnail((size, size))
                    im = source.convert("RGBA")
                pix = None
        except (GLib.Error, ValueError, OSError, ImportError):
            return None
    if pix is not None:
        mode = "RGBA" if pix.get_has_alpha() else "RGB"
        im = Image.frombytes(
            mode,
            (pix.get_width(), pix.get_height()),
            pix.get_pixels(),
            "raw",
            mode,
            pix.get_rowstride(),
        ).convert("RGBA")
    w, h = im.size
    if not im.getbbox():
        return None
    mono = ImageOps.autocontrast(im.convert("L"), mask=im.getchannel("A"))
    mono = mono.point(lambda v: max(0, min(255, (v - 115) * 1.38 + 115)))
    shade = ImageOps.colorize(
        mono, palette["bg"], palette["fg"], palette["accent"], midpoint=175
    )
    tinted = Image.blend(shade, Image.new("RGB", (w, h), palette["accent"]), 0.10)
    tinted.putalpha(im.getchannel("A"))
    data = GLib.Bytes.new(tinted.tobytes())
    return GdkPixbuf.Pixbuf.new_from_bytes(
        data, GdkPixbuf.Colorspace.RGB, True, 8, w, h, w * 4
    )
