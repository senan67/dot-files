"""Theme-specific, character-only landscapes. Each cell is one printable ASCII glyph."""

import math
import random
from functools import lru_cache
from math import cos, pi, sin, sqrt

import archive_art
from ascii_motion import paint as transition
from ascii_motion import phase, prepare

W, H = 144, 46
# Scene, sky, moving detail, focal point. A community palette gets a stable scene.
SCENES = {
    "Tokyo Night": ("city", "moon", "traffic", 101),
    "Tokyo Night Storm": ("city", "cloud", "rain", 43),
    "Tokyo Night Day": ("city", "sun", "birds", 76),
    "Everforest": ("pines", "moon", "fireflies", 92),
    "Everforest Light": ("pines", "sun", "birds", 48),
    "Nord": ("peaks", "aurora", "snow", 81),
    "Kanagawa": ("waves", "sun", "foam", 96),
    "Rose Pine": ("pines", "stars", "petals", 56),
    "Rose Pine Dawn": ("hills", "sun", "petals", 100),
    "Dracula": ("castle", "moon", "bats", 86),
    "Gruvbox": ("mesa", "sun", "wind", 50),
    "Gruvbox Light": ("mesa", "cloud", "birds", 90),
    "Catppuccin Mocha": ("cafe", "moon", "steam", 48),
    "Catppuccin Macchiato": ("cafe", "stars", "rain", 104),
    "Catppuccin Latte": ("cafe", "sun", "steam", 98),
    "Catppuccin Frappé": ("cafe", "cloud", "snow", 46),
    "One Dark": ("peaks", "stars", "meteor", 51),
    "Matte Black": ("dunes", "eclipse", "wind", 72),
    "OLED Black": ("orbit", "stars", "meteor", 72),
    "Hackerman": ("code", "none", "data", 72),
    "Osaka Jade": ("gate", "moon", "fireflies", 53),
    "Ristretto": ("cafe", "eclipse", "steam", 72),
    "Vesper": ("lake", "stars", "boat", 42),
    "Solarized Dark": ("dunes", "moon", "meteor", 95),
    "Solarized Light": ("dunes", "sun", "wind", 45),
    "Flexoki Light": ("hills", "cloud", "kites", 66),
    "Jade Horse": ("hills", "aurora", "wind", 62),
    "Vantablack": ("vortex", "none", "dust", 72),
    "Monokai": ("grid", "stars", "traffic", 89),
    "Nightfox": ("pines", "aurora", "snow", 86),
    "Ayu Dark": ("mesa", "stars", "meteor", 79),
    "Synthwave": ("grid", "stripes", "stars", 72),
    "synthwave84": ("grid", "stripes", "traffic", 57),
    "GitHub Dark": ("graph", "moon", "pulse", 103),
    "GitHub Light": ("graph", "cloud", "pulse", 43),
    "Breakwater": ("beacon", "cloud", "boat", 95),
    "Copper Orbit": ("orbit", "none", "dust", 89),
    "Tea Country": ("tea", "sun", "mist", 92),
    "Contour Paper": ("contours", "none", "pulse", 63),
}


def spec(name):
    return SCENES.get(name) or random.Random(name).choice(list(SCENES.values()))


class Canvas:
    def __init__(self, base=None):
        self.rows = [r[:] for r in base.rows] if base else [[" "] * W for _ in range(H)]
        self.colors = (
            [r[:] for r in base.colors] if base else [[0] * W for _ in range(H)]
        )

    def put(self, x, y, text, color=1):
        x, y = round(x), round(y)
        if y < 0 or y >= H:
            return
        for i, c in enumerate(text, x):
            if 0 <= i < W:
                self.rows[y][i] = c
                self.colors[y][i] = color

    def stamp(self, x, y, lines, color):
        for j, row in enumerate(lines):
            self.put(x, y + j, row, color)


@lru_cache(maxsize=4)
def landscape(name):
    kind, sky, _motion, cx = spec(name)
    a = Canvas()
    put = a.put
    rng = random.Random(name)
    rnd = rng.randrange
    if sky in ("moon", "stars", "aurora", "eclipse", "stripes"):
        for _ in range(108):
            put(rnd(3, W - 3), rnd(1, 26), rng.choice(".....+*"), rnd(1, 4))
    if sky in ("sun", "moon", "stripes", "eclipse"):
        r = 11 if sky == "stripes" else 8
        for y in range(-r, r + 1):
            dx = round(1.88 * sqrt(r * r - y * y))
            glyph = ".:=*#@"[min(5, int((r - y) * 2.9 / r))]
            if sky == "stripes" and y > 0 and y % 2:
                continue
            if sky == "eclipse":
                glyph = " "
            put(cx - dx, 14 + y, "(" + glyph * (2 * dx) + ")", 3)
    if sky == "cloud":
        for i in range(8):
            x, y = rnd(6, 111), rnd(2, 15)
            a.stamp(x, y, ["      .--.", "   .-(    )-.", "  (__________)"], 1)
    if kind in ("orbit", "vortex", "code", "contours", "graph"):
        return a
    if kind not in ("city", "grid", "cafe"):
        for layer in range(2):
            offset = rng.random() * 9
            for x in range(W):
                f = (
                    sin(x * 0.079 + offset)
                    + 0.38 * cos(x * 0.18 + offset)
                    + 0.18 * sin(x * 0.38)
                )
                if kind in ("peaks", "pines", "waves", "gate", "lake"):
                    f = (
                        abs((x + offset * 15) % 55 - 27) * 0.12
                        - 1.7
                        + 0.18 * sin(x * 0.9)
                    )
                y = round(22 + layer * 5 + f * (4 if kind == "peaks" else 3))
                if kind == "mesa":
                    y = round(y / 4) * 4
                for j in range(y, 34):
                    put(
                        x,
                        j,
                        ("^" if j == y else rng.choice(".::/"))
                        if not layer
                        else rng.choice("::-="),
                        1 + layer,
                    )
    if kind in ("city", "grid", "cafe"):
        for layer in range(2):
            x = 0
            while x < W:
                width = rnd(4, 12)
                y = rnd(9, 23) + layer * 5
                if kind == "grid":
                    y += int(10 * (1 - abs(x - cx) / 90))
                if kind == "cafe":
                    y += 5
                if rnd(3) == 1:
                    put(x + 2, y - 1, "|", 2)
                put(x, y, "_" * width, 2)
                for j in range(y + 1, 32):
                    put(x, j, "|" + " " * (width - 2) + "|", layer + 1)
                    for k in range(x + 1, x + width - 1, 2):
                        if j % 2 and rnd(4) == 0:
                            put(k, j, ":", 3)
                x += width
    if kind == "city":
        x = 32 if cx > 70 else 108
        for j in range(6, 32):
            n = int(((j - 5) / 26) ** 2 * 9)
            put(x - n, j, "/" + "X" * (2 * n) + "\\" if n else "|", 3)
            if j in (16, 22):
                put(x - n - 2, j, "=" * (2 * n + 6), 4)
        put(x, 5, "+", 4)
    if kind in ("pines", "peaks", "lake"):
        for x in range(0, W, 3):
            h = rnd(3, 10) + round((abs(x - W / 2) / 72) ** 3 * 12)
            if kind == "peaks":
                h = h // 2
            for j in range(h):
                d = int(j * 0.41)
                put(
                    x - d,
                    32 - h + j,
                    "/" + "#" * (2 * d) + "\\" if j else "^",
                    1 if x % 2 else 2,
                )
    if kind in ("gate", "castle", "beacon"):
        x = 45 if cx > 72 else 92
        if kind == "gate":
            for j in range(16, 32):
                put(x - 10, j, "##" + " " * 17 + "##", 3)
            put(x - 16, 15, "\\" + "=" * 31 + "/", 3)
            put(x - 14, 16, "=" * 29, 3)
            put(x - 13, 19, "-" * 27, 4)
        else:
            for d, h in (
                [(0, 15)] if kind == "beacon" else [(-10, 11), (10, 10), (0, 17)]
            ):
                for j in range(32 - h, 32):
                    put(x + d - 3, j, "|:::::|", 4 if j % 6 < 3 else 2)
                a.stamp(
                    x + d - 4,
                    28 - h,
                    ["    ^", "   /#\\", "  /###\\", " /=====\\", " | [*] |"],
                    3,
                )
    if kind == "cafe":
        for x in [4, 46, 96, 139]:
            for j in range(32):
                put(x, j, "||", 2)
        put(0, 9, "=" * W, 2)
        put(0, 32, "=" * W, 2)
    if kind in ("tea", "hills", "dunes", "mesa"):
        for row in range(6):
            for x in range(W):
                y = round(27 + row * 3 + 3 * sin(x * 0.048 + row * 0.9) + sin(x * 0.10))
                put(
                    x,
                    y,
                    "#" if kind == "tea" and x % 3 else "~" if kind == "dunes" else "-",
                    2 + row % 2,
                )
                if kind == "tea":
                    put(x, y + 1, ":", 1)
                if kind == "dunes":
                    for j in range(y + 1, min(y + 4, H)):
                        put(x, j, ".", 1)
    return a


def frame(name, t):
    kind, sky, motion, cx = spec(name)
    base = landscape(name)
    a = Canvas(base)
    put = a.put
    rng = random.Random(name + "motion")
    if sky == "aurora":
        for x in range(3, W - 3):
            y = 8 + 3 * sin(x * 0.08 + t * 0.45) + 2 * cos(x * 0.13 - t * 0.65)
            for j in range(6):
                put(x, y + j, ".:'|:."[j], 2 if j < 3 else 3)
    if kind in ("lake", "pines", "waves", "beacon", "gate", "castle", "peaks", "city"):
        for y in range(32, H):
            for x in range(W):
                f = sin(x * 0.16 + y * 3 + t) + sin(x * 0.33 - y * 1.6 - t * 1.3)
                if abs(x - cx) < (y - 27) * 0.73 + f * 3:
                    put(x, y, "~" if f > 0 else ".", 3)
                elif f > 1.12:
                    put(x, y, "-" if y % 2 else "~", 2)
        if kind == "waves":
            for x in range(W):
                y = (
                    27
                    + 5 * sin(x * 0.07 + t)
                    + 2 * sin(0.15 * x + t)
                    - 8 * math.exp(-(((x - 39) / 14) ** 2))
                )
                for j in range(round(y), H):
                    put(
                        x,
                        j,
                        "@" if j - y < 1 else "~" if (j - round(y)) % 4 == 0 else ":",
                        4 if j - y < 2 else 2,
                    )
        if kind == "beacon":
            for i in range(5, 66):
                put(45 + i, 16 + i * 0.08 * sin(t), "." if i % 3 else "-", 3)
    if kind == "grid":
        for y in range(31, H):
            d = y - 30
            if (12 / d - t * 0.6) % 1 < 0.19:
                put(0, y, "-" * W, 2)
            for i in range(-17, 18):
                put(cx + i * d * 0.95, y, "/" if i < 0 else "\\", 3)
    if kind == "cafe":
        for j in range(11):
            for x in [70, 74]:
                put(
                    x + sin(j * 0.63 + t * 2 + x) * 2,
                    22 - j,
                    "(.:)"[int(t * 2 + j) % 4],
                    2,
                )
        for j in range(34, 42, 3):
            put(54 + j % 4, j, "-  --    --   -", 1)
    if kind in ("orbit", "vortex"):
        for n in range(8):
            radius = 8 + n * 6 if kind == "vortex" else 15 + n * 5
            for i in range(170):
                q = i * pi / 85 + t * 0.12
                x = radius * cos(q)
                y = radius * sin(q) * 0.28
                tilt = 0.35 * sin(t * 0.3 + n * 0.4) if kind == "vortex" else -0.21
                put(
                    cx + x,
                    23 + y + x * tilt,
                    "*" if i == 1 else ".:-"[n % 3],
                    4 if i == 1 else 1 + n % 3,
                )
    if kind == "code":
        for x in range(1, W, 3):
            head = int(rng.randrange(70) + t * rng.uniform(3, 10)) % 70
            for j in range(rng.randrange(7, 23)):
                put(
                    x,
                    head - j,
                    rng.choice("01<>=:;{}$"),
                    4 if not j else 2 if j < 8 else 1,
                )
    if kind == "graph":
        for lane in range(5):
            for x in range(6, W - 6):
                y = round(28 + lane * 3 + 4 * sin(0.065 * x + lane))
                if x % 12 == 6:
                    put(x, y, "o", 3)
                elif (x - t * 8 - lane * 13) % 44 < 3:
                    put(x, y, "*", 4)
                else:
                    put(x, y, "-", 1 + lane % 2)
    if kind == "contours":
        for n in range(13):
            for i in range(230):
                q = i * pi / 115
                r = (5 + 4.1 * n) * (
                    1 + 0.18 * cos(3 * q + t * 0.24) + 0.12 * sin(q * 5 + t * 0.33)
                )
                put(cx + r * cos(q), 23 + r * 0.39 * sin(q), ".:-="[n % 4], 1 + n % 3)
    if motion in (
        "wind",
        "rain",
        "snow",
        "petals",
        "fireflies",
        "dust",
        "meteor",
        "mist",
        "stars",
    ):
        for i in range(68):
            x, y = rng.randrange(W), rng.randrange(H)
            if motion in ("snow", "rain", "petals"):
                speed = 14 if motion == "rain" else 1.6
                put(
                    (x - t * speed * 0.38 + sin(i + t)) % W,
                    (y + t * speed) % H,
                    "/" if motion == "rain" else "*" if motion == "snow" else "'",
                    4,
                )
            elif motion in ("wind", "mist"):
                put((x + t * 4) % W, y % 14 + 6, "-" if i % 3 else ".", 1)
            elif motion == "meteor" and i < 3:
                put((x + t * 8) % W, (y + t * 2) % 17, "..-*", 4)
            elif sin(t * 1.8 + i * 2) > 0.6:
                put(
                    x + sin(t + i) * 2,
                    y % 25 + (10 if motion == "fireflies" else 0),
                    "+" if i % 3 == 0 else ".",
                    3 if i % 2 else 4,
                )
    if motion in ("birds", "kites"):
        for i in range(6):
            x = (t * 3 + i * 7) % 180 - 9
            put(
                x,
                7 + sin(t + i) + i % 3 * 2,
                "<>" if motion == "kites" else "\\/" if sin(4 * t + i) > 0 else "~~",
                4,
            )
    if motion == "traffic":
        for i in range(4):
            put((i * 31 + t * (10 + i)) % W, 30 + i % 2, "--o", 4)
    archive_art.draw(a, name, kind, t)
    return a


def paint(ctx, w, h, name, palette, font, t):
    def rgb(key):
        return tuple(v / 255 for v in bytes.fromhex(palette[key].lstrip("#")))

    bg, fg, accent, second = map(rgb, ("bg", "fg", "accent", "secondary"))
    colors = [
        bg,
        tuple(0.48 * x + 0.52 * y for x, y in zip(bg, accent)),
        accent,
        second,
        fg,
    ]
    ctx.set_source_rgb(*bg)
    ctx.paint()
    ctx.select_font_face(font, 0, 1)
    ctx.set_font_size(100)
    size = min(
        w * 0.96 / (W * max(0.3, ctx.text_extents("M")[4] / 100)), h * 0.94 / (H * 1.13)
    )
    ctx.set_font_size(max(1, size))
    dx = ctx.text_extents("M")[4]
    dy = size * 1.13
    x0 = (w - W * dx) / 2
    y0 = (h - H * dy) / 2 + size
    canvas = frame(name, t)
    cells = (
        (x0 + i * dx, y0 + j * dy, glyph, canvas.colors[j][i])
        for j, row in enumerate(canvas.rows)
        for i, glyph in enumerate(row)
        if canvas.colors[j][i] and not glyph.isspace()
    )
    if phase(t) is not None and transition(ctx, w, h, prepare(cells), colors, t):
        return
    for j, row in enumerate(canvas.rows):
        start = 0
        while start < W:
            color = canvas.colors[j][start]
            end = start + 1
            while end < W and canvas.colors[j][end] == color:
                end += 1
            if color:
                ctx.set_source_rgb(*colors[color])
                ctx.move_to(x0 + start * dx, y0 + j * dy)
                ctx.show_text("".join(row[start:end]))
            start = end
