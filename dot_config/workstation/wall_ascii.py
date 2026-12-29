"""Convert the wallpaper to a theme-colored grid, cached only in memory."""

import math
import re
from functools import lru_cache
from pathlib import Path

import cairo
from ascii_motion import paint as transition
from ascii_motion import prepare
from ascii_scenes import paint as fallback
from background import image_for
from PIL import Image, ImageFilter, ImageOps

RAMP = " .,:;!i+~=oxz*%#@"


def wallpaper(home, name, palette, choice=None, live=False):
    if live:
        config = home / ".config/sway/config"
        if config.exists():
            match = re.search(
                r"(?m)^output \* bg (.+) (fill|solid_color)$", config.read_text()
            )
            if match:
                if match[2] == "solid_color":
                    return None
                current = Path(match[1].strip('"')).expanduser()
                if current.is_file():
                    return current
                # Cache cleaners can remove the compositor's generated alias.
                # Fall through to image_for(), which recreates it from
                # the selected theme wallpaper before the saver paints.
    image = image_for(
        home,
        name,
        *(palette[k] for k in ("bg", "surface", "accent", "secondary")),
        choice=choice,
    )
    return home / ".cache/workstation/walls" / image if image else None


def rgb(value):
    return tuple(v / 255 for v in bytes.fromhex(value.lstrip("#")))


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def lum(c):
    return sum(x * y for x, y in zip(c, (0.2126, 0.7152, 0.0722)))


def grid(path, width, height, cols, rows, light, background=None):
    # Center crop in screen coordinates before accounting for tall character cells.
    with Image.open(path) as source:
        source.draft("RGB", (cols * 3, rows * 4))
        im = ImageOps.exif_transpose(source)
        if "A" in im.getbands() or "transparency" in im.info:
            layer = im.convert("RGBA")
            im = Image.new(
                "RGB", layer.size, background or ("white" if light else "black")
            )
            im.paste(layer, mask=layer.getchannel("A"))
        crop = ImageOps.fit(
            im.convert("RGB"),
            (cols * 2, round(cols * 2 * height / width)),
            Image.Resampling.LANCZOS,
        )
    small = crop.resize((cols, rows), Image.Resampling.LANCZOS)
    gray = ImageOps.autocontrast(small.convert("L"), cutoff=0.35)
    if light:
        gray = ImageOps.invert(gray)
    if gray.getextrema()[1] - gray.getextrema()[0] < 4:
        return None
    gray = gray.filter(ImageFilter.UnsharpMask(radius=1.2, percent=85, threshold=3))
    levels = gray.load()
    lines = []
    for y in range(rows):
        line = []
        for x in range(cols):
            value = levels[x, y] / 255
            gx = levels[min(cols - 1, x + 1), y] - levels[max(0, x - 1), y]
            gy = (levels[x, min(rows - 1, y + 1)] - levels[x, max(0, y - 1)]) * 0.58
            edge = math.hypot(gx, gy)
            if edge > 78 and value < 0.73:
                char = (
                    "|"
                    if abs(gx) > 2 * abs(gy)
                    else "-"
                    if abs(gy) > 2 * abs(gx)
                    else "/"
                    if gx * gy > 0
                    else chr(92)
                )
                value = max(value, 0.43)
            else:
                char = RAMP[round(value**0.81 * (len(RAMP) - 1))]
            line.append((char, round(value * 15)))
        lines.append(line)
    return lines


@lru_cache(maxsize=3)
def raster(path, mtime, w, h, font, colors):
    bg, fg, accent, secondary = map(rgb, colors)
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surface)
    ctx.select_font_face(font, 0, cairo.FONT_WEIGHT_BOLD)
    size = max(8, w / 120)
    ctx.set_font_size(size)
    step = max(1, ctx.text_extents("M")[4])
    line = max(1, round(size * 1.1))
    cols, rows = math.ceil(w / step), math.ceil(h / line)
    data = grid(path, w, h, cols, rows, lum(bg) > lum(fg), colors[0])
    if data is None:
        return None
    stops = [bg, mix(bg, accent, 0.62), accent, mix(secondary, fg, 0.25), fg]
    inks = []
    for level in range(16):
        n = level * 4 / 15
        i = min(3, int(n))
        inks.append(mix(stops[i], stops[i + 1], n - i))
    for j, row in enumerate(data):
        i = 0
        while i < cols:
            k = i + 1
            tone = row[i][1]
            while k < cols and row[k][1] == tone:
                k += 1
            if tone:
                ctx.set_source_rgb(*inks[tone])
                ctx.move_to(i * step, (j + 1) * line - 2)
                ctx.show_text("".join(c for c, _ in row[i:k]))
            i = k
    # Keep a sparse set of cells to animate without rasterizing the image again.
    import random

    rng = random.Random(51)
    cells = []
    for _ in range(min(1300, cols * rows // 9)):
        x, y = rng.randrange(cols), rng.randrange(rows)
        _glyph, tone = data[y][x]
        if tone > 1:
            cells.append((x * step, y * line, tone, rng.random() * math.tau))
    particles = [
        (x * step, (y + 1) * line - 2, glyph, tone)
        for y, row in enumerate(data)
        for x, (glyph, tone) in enumerate(row)
        if tone and not glyph.isspace()
    ]
    return surface, cells, step, line, size, prepare(particles), inks


def paint(ctx, w, h, name, palette, font, t, path):
    colors = tuple(palette[k] for k in ("bg", "fg", "accent", "secondary"))
    try:
        surface = (
            raster(path, path.stat().st_mtime_ns, w, h, font, colors) if path else None
        )
    except (OSError, ValueError, Image.DecompressionBombError):
        surface = None
    if surface is None:
        fallback(ctx, w, h, name, palette, font, t)
        return False
    surface, cells, step, line, size, particles, inks = surface
    ctx.set_source_rgb(*rgb(colors[0]))
    ctx.paint()
    ctx.select_font_face(font, 0, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    if transition(ctx, w, h, particles, inks, t):
        return True
    ctx.set_source_surface(surface, 0, 0)
    ctx.paint()
    ctx.select_font_face(font, 0, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    bg, _fg, accent, secondary = map(rgb, colors)
    for x0, y0, tone, phase in cells:
        wave = math.sin(phase + t * 1.8 + x0 * 0.012 - y0 * 0.017)
        if wave < 0.15:
            continue
        alpha = (wave - 0.15) / 0.85
        ctx.set_source_rgba(*bg, alpha * 0.9)
        ctx.rectangle(x0, y0, step, line)
        ctx.fill()
        ctx.set_source_rgba(
            *(accent if phase < math.pi else secondary), alpha * (0.45 + tone / 30)
        )
        ctx.move_to(x0, y0 + line - 2)
        ctx.show_text(RAMP[min(len(RAMP) - 1, tone + int(3 * math.sin(t * 3 + phase)))])
    # The moving light follows the glyph mask. The underlying image is never drawn.
    x = ((t / 16) % 1 * 1.8 - 0.4) * w
    glow = cairo.LinearGradient(x - w * 0.22, 0, x + w * 0.22, h * 0.12)
    for offset, opacity in ((0, 0), (0.5, 0.34), (1, 0)):
        glow.add_color_stop_rgba(offset, *rgb(colors[1]), opacity)
    ctx.set_source(glow)
    ctx.mask_surface(surface, 0, 0)
    return True


# A compact 3x5 clock drawn with the same monospaced cells as the wallpaper.
DIGITS = (
    "75557",
    "26227",
    "71747",
    "71717",
    "55711",
    "74717",
    "74757",
    "71111",
    "75757",
    "75717",
)


def clock(ctx, w, h, palette, font, now):
    stamp = now.strftime("%H:%M:%S")
    lines = []
    for row in range(5):
        lines.append(
            " ".join(
                ("+" if row in (1, 3) else " ")
                if c == ":"
                else "".join(
                    "#" if int(DIGITS[int(c)][row]) & n else " " for n in (4, 2, 1)
                )
                for c in stamp
            )
        )
    ctx.save()
    ctx.select_font_face(font, 0, cairo.FONT_WEIGHT_BOLD)
    size = max(6, min(w / 76, h / 36, 30))
    ctx.set_font_size(size)
    unit = ctx.text_extents("M")[4]
    width = unit * len(lines[0])
    x = round(w - width - w * 0.05)
    y = round(h - size * 7.6 - h * 0.055)
    ctx.set_source_rgba(*rgb(palette["bg"]), 0.95)
    ctx.rectangle(x - 2 * unit, y, width + 4 * unit, size * 7.6)
    ctx.fill()
    for i, line in enumerate(lines):
        ctx.move_to(x, y + size * (i + 1.1))
        ctx.set_source_rgb(*rgb(palette["fg"]))
        ctx.show_text(line[:20])
        ctx.set_source_rgb(*rgb(palette["accent"]))
        ctx.show_text(line[20:])
    ctx.set_font_size(size * 0.84)
    ctx.set_source_rgb(*rgb(palette["secondary"]))
    ctx.move_to(x, y + size * 6.85)
    ctx.show_text(now.strftime("%a  %d %b %Y").upper())
    ctx.restore()
