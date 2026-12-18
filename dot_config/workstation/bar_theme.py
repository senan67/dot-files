"""Render contiguous status blocks using the active palette and readable ink."""

from string import Template


def mix(a, b, weight):
    return "#" + "".join(
        f"{round(x * (1 - weight) + y * weight):02x}"
        for x, y in zip(bytes.fromhex(a[1:]), bytes.fromhex(b[1:]))
    )


def ink(color):
    channels = [x / 255 for x in bytes.fromhex(color[1:])]
    lum = sum(
        k * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
        for k, v in zip((0.2126, 0.7152, 0.0722), channels)
    )
    return "#000000" if lum > 0.179 else "#ffffff"


def render(template, p):
    _bg, surface, fg, accent, secondary = (
        p[k] for k in ("bg", "surface", "fg", "accent", "secondary")
    )
    colors = dict(
        p, blue=accent, cyan=secondary, purple=secondary, accent_text=ink(accent)
    )
    roles = {
        "audio": mix(p["yellow"], accent, 0.23),
        "net": mix("#4096d5", accent, 0.35),
        "cpu": mix("#45be83", accent, 0.32),
        "ram": mix("#ae65cf", secondary, 0.30),
        "battery": mix("#70c9b0", secondary, 0.42),
        "lang": mix("#30b4b4", secondary, 0.36),
        "power": accent,
        "display": surface,
        "time": mix(surface, fg, 0.16),
        "alert": p["red"],
    }
    for role, value in roles.items():
        colors["block_" + role] = value
        colors["ink_" + role] = ink(value)
    return Template(template).substitute(colors)
