"""Shared theme previews for the shortcut and the Style menu."""

import hashlib
import os

from background import image_for
from PIL import Image, ImageDraw, ImageOps


def previews(home):
    cfg = home / ".config/workstation"
    state = home / ".local/state/workstation"
    marker = state / "current-theme"
    active = marker.read_text().strip() if marker.exists() else ""
    from theme_catalog import catalog

    colors = catalog(cfg)
    cache = home / ".cache/workstation"
    from scenery import prints

    cache.mkdir(parents=True, exist_ok=True)
    for name in sorted(
        colors, key=lambda n: (n != active, n not in prints, n.casefold())
    ):
        palette = colors[name]
        image = image_for(home, name, *palette[:4], preview=True)
        source = cache / "walls" / image if image else None
        key = hashlib.sha256(
            str((palette, image, source.stat().st_mtime_ns if source else 0)).encode()
        ).hexdigest()[:24]
        icon = cache / ("theme-" + key + ".png")
        if not icon.exists():
            tile = Image.new("RGB", (240, 144), palette[0])
            if source:
                with Image.open(source) as im:
                    im.draft("RGB", (480, 240))
                    tile.paste(ImageOps.fit(im.convert("RGB"), (240, 120)))
            draw = ImageDraw.Draw(tile)
            for i, c in enumerate(palette):
                draw.rectangle((i * 48, 124, i * 48 + 47, 143), fill=c)
            temp = icon.with_suffix(f".{os.getpid()}.tmp")
            tile.save(temp, "PNG")
            temp.replace(icon)
        yield name + ("\tActive" if name == active else ""), str(icon)
