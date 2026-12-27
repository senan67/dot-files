"""A quiet wallpaper screensaver with a clear clock and no fake progress."""

from datetime import datetime
from functools import lru_cache
from pathlib import Path

import cairo
from PIL import Image, ImageOps


def rgb(value):
    return tuple(channel / 255 for channel in bytes.fromhex(value.lstrip("#")))


@lru_cache(maxsize=4)
def wallpaper_surface(path, mtime, width, height):
    """Cache one screen-sized crop so animation ticks never decode the source."""
    with Image.open(path) as source:
        image = ImageOps.fit(
            ImageOps.exif_transpose(source).convert("RGB"),
            (width, height),
            method=Image.Resampling.LANCZOS,
        ).convert("RGBA")
    data = bytearray(image.tobytes("raw", "BGRA"))
    surface = cairo.ImageSurface.create_for_data(
        data, cairo.FORMAT_ARGB32, width, height, width * 4
    )
    return surface, data


def paint(ctx, width, height, palette, font, _elapsed, image_path=None):
    """Draw the selected wallpaper dimmed beneath a calm, legible clock."""
    bg = rgb(palette["bg"])
    surface_data = None
    if image_path:
        path = Path(image_path)
        try:
            surface, surface_data = wallpaper_surface(
                str(path), path.stat().st_mtime_ns, width, height
            )
            ctx.set_source_surface(surface, 0, 0)
            ctx.paint()
        except (OSError, ValueError, Image.DecompressionBombError):
            surface_data = None
    if surface_data is None:
        gradient = cairo.LinearGradient(0, 0, width, height)
        gradient.add_color_stop_rgb(0, *bg)
        gradient.add_color_stop_rgb(1, *rgb(palette["surface"]))
        ctx.set_source(gradient)
        ctx.paint()

    # A steady overlay keeps the wallpaper recognizable and the clock clear.
    shade = cairo.LinearGradient(0, 0, 0, height)
    shade.add_color_stop_rgba(0, *bg, 0.52)
    shade.add_color_stop_rgba(0.48, *bg, 0.69)
    shade.add_color_stop_rgba(1, *bg, 0.58)
    ctx.set_source(shade)
    ctx.paint()

    accent = rgb(palette["accent"])
    cx, cy = width / 2, height / 2
    glow = cairo.RadialGradient(cx, cy, 0, cx, cy, min(width, height) * 0.38)
    glow.add_color_stop_rgba(0, *accent, 0.13)
    glow.add_color_stop_rgba(1, *accent, 0)
    ctx.set_source(glow)
    ctx.paint()

    fg = rgb(palette["fg"])
    ctx.save()
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_source_rgba(*fg, 0.96)
    ctx.set_font_size(max(54, min(width, height) * 0.105))
    time_text = datetime.now().strftime("%H:%M:%S")
    time_width = ctx.text_extents(time_text)[4]
    ctx.move_to(cx - time_width / 2, cy + min(width, height) * 0.035)
    ctx.show_text(time_text)

    ctx.set_font_size(max(17, min(width, height) * 0.022))
    date_text = datetime.now().strftime("%A  ·  %d %B")
    date_width = ctx.text_extents(date_text)[4]
    ctx.set_source_rgba(*fg, 0.78)
    ctx.move_to(cx - date_width / 2, cy + min(width, height) * 0.105)
    ctx.show_text(date_text)

    # Small palette marker ties the screen to the active workstation theme.
    dot_y = cy + min(width, height) * 0.16
    ctx.set_source_rgba(*accent, 0.9)
    ctx.arc(cx, dot_y, max(2.5, min(width, height) * 0.004), 0, 6.283185307)
    ctx.fill()
    ctx.restore()


def clock(ctx, width, height, palette, font):
    """Compatibility helper for consumers that only need a clock overlay."""
    paint(ctx, width, height, palette, font, 0)
