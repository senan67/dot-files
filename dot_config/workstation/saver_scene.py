"""One filled, colored Tux screensaver with no wordmark or caption."""

import math
import sys
from functools import lru_cache

import cairo
from ascii_motion import paint as transition
from ascii_motion import prepare

COLS, ROWS = 80, 48


def rgb(value):
    return tuple(channel / 255 for channel in bytes.fromhex(value.lstrip("#")))


def tux(accent, secondary):
    """Draw a filled penguin as a color source for the character grid."""
    image = cairo.ImageSurface(cairo.FORMAT_ARGB32, COLS * 2, ROWS * 4)
    ctx = cairo.Context(image)
    ctx.scale(COLS * 2, ROWS * 4)
    body = cairo.LinearGradient(0.15, 0, 0.85, 0)
    for stop, shade in ((0, 0.08), (0.35, 0.24), (0.7, 0.12), (1, 0.06)):
        body.add_color_stop_rgb(stop, *(shade * 0.7 + value * 0.18 for value in accent))

    def ellipse(x, y, rx, ry, ink, angle=0):
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(angle)
        ctx.scale(rx, ry)
        ctx.arc(0, 0, 1, 0, math.tau)
        if isinstance(ink, cairo.Pattern):
            ctx.set_source(ink)
        else:
            ctx.set_source_rgb(*ink)
        ctx.fill()
        ctx.restore()

    white = (0.96, 0.97, 0.92)
    gold = tuple(
        0.88 * value + 0.12 * tint for value, tint in zip((1, 0.67, 0.08), secondary)
    )
    dark = (0.035, 0.045, 0.055)
    ellipse(0.26, 0.58, 0.105, 0.26, body, 0.35)
    ellipse(0.74, 0.58, 0.105, 0.26, body, -0.35)
    ellipse(0.50, 0.56, 0.285, 0.36, body)
    ellipse(0.50, 0.25, 0.195, 0.225, body)
    ellipse(0.50, 0.60, 0.205, 0.285, white)
    ellipse(0.43, 0.235, 0.061, 0.092, white, -0.12)
    ellipse(0.57, 0.235, 0.061, 0.092, white, 0.12)
    ellipse(0.445, 0.25, 0.021, 0.043, dark)
    ellipse(0.555, 0.25, 0.021, 0.043, dark)
    ellipse(0.44, 0.235, 0.008, 0.013, (1, 1, 1))
    ellipse(0.55, 0.235, 0.008, 0.013, (1, 1, 1))
    ctx.move_to(0.50, 0.30)
    ctx.curve_to(0.61, 0.30, 0.64, 0.34, 0.50, 0.395)
    ctx.curve_to(0.36, 0.34, 0.39, 0.30, 0.50, 0.30)
    ctx.set_source_rgb(*gold)
    ctx.fill()
    ellipse(0.31, 0.885, 0.19, 0.088, gold, -0.18)
    ellipse(0.69, 0.885, 0.19, 0.088, gold, 0.18)
    image.flush()
    return image


@lru_cache(maxsize=6)
def artwork(w, h, font, colors):
    source = tux(colors[1], colors[3])
    pixels = source.get_data()
    stride = source.get_stride()
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surface)
    ctx.select_font_face(font, 0, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(100)
    ratio = max(0.3, ctx.text_extents("M")[4] / 100)
    size = max(1, min(24, h * 0.70 / (ROWS * 1.15), w * 0.65 / (COLS * ratio)))
    ctx.set_font_size(size)
    dx, dy = ctx.text_extents("M")[4], size * 1.15
    x0, y0 = (w - COLS * dx) / 2, (h - ROWS * dy) / 2 + size
    inks = [colors[0]]
    tones = {}
    cells = []
    for row in range(ROWS):
        for col in range(COLS):
            offset = (row * 4 + 2) * stride + (col * 2 + 1) * 4
            pixel = int.from_bytes(pixels[offset : offset + 4], sys.byteorder)
            alpha = pixel >> 24
            if alpha < 180:
                continue
            ink = tuple(
                min(15, round(((pixel >> shift) & 255) / alpha * 15)) / 15
                for shift in (16, 8, 0)
            )
            if ink not in tones:
                tones[ink] = len(inks)
                inks.append(ink)
            tone = tones[ink]
            glyph = "@%#"[(col + row * 3) % 3]
            x, y = x0 + col * dx, y0 + row * dy
            cells.append((x, y, glyph, tone))
            ctx.set_source_rgb(*ink)
            ctx.move_to(x, y)
            ctx.show_text(glyph)
    return surface, prepare(cells), size, inks


def paint(ctx, w, h, palette, font, t):
    colors = tuple(rgb(palette[key]) for key in ("bg", "accent", "fg", "secondary"))
    surface, cells, size, inks = artwork(w, h, font, colors)
    ctx.set_source_rgb(*colors[0])
    ctx.paint()
    ctx.select_font_face(font, 0, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    if not transition(ctx, w, h, cells, inks, t):
        ctx.set_source_surface(surface, 0, 0)
        ctx.paint()
