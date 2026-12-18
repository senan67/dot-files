"""Build application icons from installed artwork without modifying the originals."""

import base64
import io
import json
import re
from pathlib import Path

from gi.repository import Gio
from PIL import Image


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
            # Preserve the artist's colors so brand and app icons stay recognizable.
            yield name, path.read_text()
            continue
        try:
            with Image.open(path) as source_image:
                image = source_image.convert("RGBA")
            buf = io.BytesIO()
            image.save(buf, "PNG")
        except OSError:
            continue
        data = base64.b64encode(buf.getvalue()).decode()
        yield (
            name,
            (
                '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="128" height="128">'
                f'<image width="128" height="128" xlink:href="data:image/png;base64,{data}"/></svg>'
            ),
        )


def launcher_icon(icon, size, palette):
    """Load app icons with their original colors and transparent edges."""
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
    size = max(size, 24)
    im.thumbnail((round(size * 0.72), round(size * 0.72)), Image.Resampling.LANCZOS)
    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    from PIL import ImageDraw

    draw = ImageDraw.Draw(tile)
    edge = max(1, size // 28)
    draw.rounded_rectangle(
        (edge, edge, size - edge - 1, size - edge - 1),
        radius=max(4, size // 5),
        fill=palette["surface"] + "ee",
        outline=palette["accent"] + "cc",
        width=edge,
    )
    tile.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
    data = GLib.Bytes.new(tile.tobytes())
    return GdkPixbuf.Pixbuf.new_from_bytes(
        data, GdkPixbuf.Colorspace.RGB, True, 8, size, size, size * 4
    )
