"""Static, seeded Workstation prints. Render once per palette and size."""

from math import cos, pi, sin
from random import Random

from bar_theme import mix
from PIL import Image, ImageDraw

prints = ("Breakwater", "Copper Orbit", "Tea Country", "Contour Paper")


def paint(name, key, bg, surface, a, b, width=2560):
    rng = Random(key)
    kind = prints.index(name) if name in prints else int(key[:6], 16) % 4
    scale = width / 2560
    sky = mix(bg, b, 0.24)
    canvas = Image.new("RGB", (1, 1440))
    canvas.putdata(
        [
            tuple(bytes.fromhex(mix(bg, sky, sin(y * pi / 1600) ** 2)[1:]))
            for y in range(1440)
        ]
    )
    canvas = canvas.resize((width, round(1440 * scale)))
    d = ImageDraw.Draw(canvas)

    def points(seq):
        return [(round(x * scale), round(y * scale)) for x, y in seq]

    def line(seq, c, w=2):
        d.line(points(seq), fill=c, width=max(1, round(w * scale)))

    def disk(x, y, r, c):
        d.ellipse(points([(x - r, y - r), (x + r, y + r)]), fill=c)

    def poly(seq, c):
        d.polygon(points(seq), fill=c)

    x = rng.randint(1570, 2030)
    if name in ("Synthwave", "synthwave84"):
        horizon = 840
        disk(1280, 650, 355, a)
        for j in range(13):
            v = 555 + j * 24
            poly([(900, v), (1660, v), (1660, v + 4 + j), (900, v + 4 + j)], bg)
        if name == "Synthwave":
            for u in range(0, 2560, 48):
                h = rng.randint(50, 550) * abs(u - 1280) / 1280
                poly(
                    [
                        (u, horizon),
                        (u, horizon - h),
                        (u + 48, horizon - h),
                        (u + 48, horizon),
                    ],
                    bg,
                )
                for y in range(int(horizon - h) + 12, horizon, 24):
                    if rng.random() < 0.5:
                        line([(u + 8, y), (u + 23, y)], b, 4)
        poly([(0, horizon), (2560, horizon), (2560, 1440), (0, 1440)], bg)
        if name == "Synthwave":
            for u in range(-4800, 7400, 240):
                line([(1280 + (u - 1280) * 0.12, horizon), (u, 1440)], b, 3)
            for i in range(17):
                y = horizon + 600 * (i / 16) ** 2
                line([(0, y), (2560, y)], a, 3)
        else:
            for j in range(64):
                y = horizon + j * 10
                w = rng.randrange(40, 370)
                line([(1280 - w, y), (1280 + w, y)], mix(bg, b, 1 - j / 70), 5)
    elif name in ("Solarized Light", "Rose Pine Dawn", "Catppuccin Latte"):
        for j in range(7):
            x = 300 + j * 340
            y = 900 + 300 * sin(j * 1.3)
            color = mix(bg, a if j % 2 else b, 0.32 + j * 0.09)
            disk(x, y, 155, color)
            if name == "Solarized Light":
                poly(
                    [(x - 155, y), (x + 155, y), (x + 155, 1440), (x - 155, 1440)],
                    color,
                )
            elif name == "Rose Pine Dawn":
                disk(x - 39, y - 18, 105, bg)
            else:
                line([(x, y + 155), (x, 1440)], color, 8)
    elif name in ("Osaka Jade", "Rose Pine", "Everforest Light"):
        for j in range(36):
            x = rng.randint(60, 2500)
            y = rng.randrange(440, 1430)
            color = mix(bg, a if j % 4 else b, rng.uniform(0.18, 0.9))
            line([(x, 1440), (x, y)], color, 6)
            for v in range(y, 1440, 90):
                sign = rng.choice([-1, 1])
                poly(
                    [
                        (x, v + 70),
                        (x + 45 * sign, v - 15),
                        (x + 155 * sign, v - 61),
                        (x + 96 * sign, v + 30),
                    ],
                    color,
                )
    elif name in ("Hackerman", "Matte Black", "Vantablack", "GitHub Dark"):
        for i in range(65):
            x = i * 40
            start = rng.randint(0, 1180)
            for j in range(rng.randint(3, 22)):
                y = start + j * 23
                color = mix(
                    bg, a, (1 - j / 22) * (0.69 if name == "Hackerman" else 0.18)
                )
                if name == "GitHub Dark":
                    disk(x, y, 6, color)
                elif name == "Matte Black":
                    line([(x, y), (x + 200, y - 200)], color, 3)
                else:
                    line([(x, y), (x + 13, y)], color, 10)
    elif name in ("Monokai", "Flexoki Light", "Gruvbox Light", "Tokyo Night Day"):
        for i in range(15):
            t = i * pi / 7.5
            u, v = 1620 + 355 * cos(t), 720 + 355 * sin(t)
            color = mix(bg, a if i % 3 else b, 0.38 + 0.6 * i / 15)
            if name == "Monokai":
                disk(u, v, 96, color)
            elif name == "Tokyo Night Day":
                line([(u, v), (u + 440 * cos(t), v + 440 * sin(t))], color, 33)
            else:
                poly(
                    [(u, v), (u + 270 * cos(t + 1), v + 270 * sin(t + 1)), (1620, 720)],
                    color,
                )
    elif kind == 0:
        disk(x, 700, 205, a)
        for j in range(6):
            t = x - rng.randint(200, 750)
            y = rng.randint(380, 580)
            line([(t - 20, y - 6), (t, y), (t + 15, y - 11)], bg, 4)
        poly([(0, 814), (2560, 814), (2560, 1440), (0, 1440)], surface)
        for _ in range(1250):
            y = rng.randrange(815, 1440)
            u = rng.randrange(2560)
            color = mix(surface, b, rng.uniform(0.04, 0.22))
            if abs(u - x) < rng.uniform(65, 230):
                color = mix(surface, a, rng.uniform(0.22, 0.86))
            line([(u, y), (u + rng.randint(6, 110), y)], color, rng.randint(1, 6))
        for u, y in [(x - 480, 950), (x + 355, 870)]:
            poly([(u - 67, y), (u + 73, y), (u + 51, y + 17), (u - 42, y + 17)], bg)
            poly([(u, y - 153), (u, y - 8), (u - 61, y - 8)], b)
            poly([(u + 7, y - 125), (u + 7, y - 8), (u + 53, y - 8)], a)
    elif kind == 1:
        for _ in range(490):
            disk(
                rng.randrange(2560),
                rng.randrange(1440),
                rng.choice([1, 1, 2]),
                mix(bg, b, rng.random()),
            )
        tilt = rng.uniform(-0.6, -0.21)

        def orbit(r, start):
            return [
                (x + r * cos(t), 700 + tilt * r * cos(t) + r * 0.17 * sin(t))
                for t in (start + i * pi / 400 for i in range(401))
            ]

        for start in [pi, 0]:
            if start == 0:
                disk(x, 700, 353, a)
                disk(x - 60, 645, 290, mix(bg, a, 0.36))
                disk(x - 89, 614, 263, surface)
            for r in range(427, 913, 9):
                line(
                    orbit(r, start),
                    mix(bg, b, rng.uniform(0.19, 0.78)),
                    rng.choice([1, 2, 4]),
                )
        disk(x - 785, 269, 58, b)
    elif kind == 2:
        disk(x, 540, 152, b)
        for j in range(7):
            phase = rng.random() * 6

            def ridge(u, layer=j, offset=phase):
                return (
                    625
                    + layer * 121
                    + 117 * sin(u / 525 + offset)
                    + 39 * cos(u / 213 + offset)
                )

            color = mix(bg, a, 0.59 - j * 0.09)
            poly(
                [(u, ridge(u)) for u in range(0, 2561, 5)] + [(2560, 1440), (0, 1440)],
                color,
            )
            for u in range(0, 2560, 6):
                h = rng.uniform(6, 10 + j * 14)
                y = ridge(u)
                poly([(u - h * 0.3, y + 5), (u, y - h), (u + h * 0.3, y + 5)], color)
    else:
        phase = rng.random() * 6
        for j in range(125):
            r = 85 + 11 * j
            seq = []
            for i in range(721):
                t = i * pi / 360
                v = r * (
                    1
                    + 0.18 * sin(3 * t + phase + r / 430)
                    + 0.08 * cos(5 * t - r / 290)
                    + 0.04 * sin(9 * t)
                )
                seq.append((x + v * cos(t), 770 + 0.83 * v * sin(t)))
            line(
                seq,
                mix(bg, b if j % 8 else a, 0.35 if j % 8 else 0.78),
                2 if j % 8 else 4,
            )
        disk(x, 770, 37, a)
    return canvas
