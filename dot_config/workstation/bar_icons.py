"""Expose the same palette images to Waybar's text-only workspace labels."""

import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
from struct import pack, unpack_from
import subprocess
import tempfile
from urllib.parse import urlsplit

from gi.repository import Gio
from PIL import Image

from appicons import _artwork, app_icon_name, desktop_index, palette_apps


def write_font(images, family, out):
    """Build a local OpenType sbix strike. Glyph zero is the missing glyph."""
    # fonttosfnt supplies the metrics, character map and name tables. Replace
    # its one-bit strike with PNGs so Pango can display full palette artwork.
    size = 32
    spec = f"""STARTFONT 2.1
FONT -ws-{family}-medium-r-normal--32-320-72-72-c-320-iso10646-1
SIZE 32 72 72
FONTBOUNDINGBOX 32 32 0 -6
STARTPROPERTIES 7
FONT_ASCENT 26
FONT_DESCENT 6
FAMILY_NAME "{family}"
CHARSET_REGISTRY "ISO10646"
CHARSET_ENCODING "1"
WEIGHT_NAME "Medium"
SLANT "R"
ENDPROPERTIES
CHARS {len(images)}
"""
    data = bytearray()
    offsets = [0]
    for code, image in images.items():
        spec += f"""STARTCHAR uni{code:04X}
ENCODING {code}
SWIDTH 1000 0
DWIDTH 32 0
BBX 32 32 0 -6
BITMAP
""" + ('FFFFFFFF\n' * 32) + "ENDCHAR\n"
        offsets.append(len(data))
        png = io.BytesIO()
        image.resize((size, size), Image.Resampling.LANCZOS).save(png, "PNG")
        data.extend(pack(">hh4s", 0, -6, b"png ") + png.getvalue())
    spec += "ENDFONT\n"
    offsets.append(len(data))
    subprocess.run(["fonttosfnt", "-m", "2", "-o", out], input=spec.encode(), check=True)
    orig = out.read_bytes()
    tables = {}
    for i in range(unpack_from(">H", orig, 4)[0]):
        tag, _, pos, length = unpack_from(">4sIII", orig, 12 + i * 16)
        if tag not in (b"EBDT", b"EBLC", b"EBSC"):
            tables[tag] = orig[pos:pos + length]
    if unpack_from(">H", tables[b"maxp"], 4)[0] != len(images) + 1:
        raise ValueError("Unexpected font glyph count")
    tables[b"sbix"] = (
        pack(">HHIIHH", 1, 1, 1, 12, size, 72)
        + b"".join(pack(">I", n + 4 + 4 * len(offsets)) for n in offsets) + data
    )

    def checksum(data):
        return sum(struct.unpack(f">{len(data) // 4}I", data)) & 0xffffffff

    # Rebuild the sfnt directory with aligned offsets and checksums.
    n = len(tables)
    k = n.bit_length() - 1
    header = bytearray(pack(">IHHHH", 65536, n, 16 << k, k, n * 16 - (16 << k)))
    body = bytearray()
    for key, table in sorted(tables.items()):
        pos = 12 + n * 16 + len(body)
        if key == b"head":
            at = pos + 8
            table = table[:8] + bytes(4) + table[12:]
        padded = table + bytes(-len(table) % 4)
        header.extend(pack(">4sIII", key, checksum(padded), pos, len(table)))
        body.extend(padded)
    result = header + body
    struct.pack_into(">I", result, at, (0xb1b0afba - checksum(result)) & 0xffffffff)
    out.write_bytes(result)


def workspace_icons(config):
    """Map window classes, launch aliases and Chromium app IDs to our icon keys."""
    apps = desktop_index(Gio.AppInfo.get_all())
    icons = {}
    for alias, app in apps.items():
        name = app_icon_name(app)
        if not name or not app.should_show():
            continue
        for key in (alias, app.get_id().removesuffix(".desktop"), app.get_startup_wm_class()):
            if key and re.fullmatch(r"[\w.+-]+", key):
                icons[key] = name
    for tool in json.loads((config / "terminal-tools.json").read_text()):
        for alias in (tool, tool.capitalize(), "Neovim" if tool == "nvim" else tool):
            icons["org.workstation." + alias] = "ws-tool-" + tool
    for key, (_, url) in json.loads((config / "apps.json").read_text()).items():
        host = urlsplit(url).hostname.removeprefix("www.")
        for alias in ("webapp-" + key, "chrome-" + host + "_.*", "chrome-www." + host + "_.*"):
            icons[alias] = "ws-web-" + key
    for alias in ("org.workstation.Project.*", "org.workstation.About",
                  "org.workstation.AiUsage", "org.workstation.Cliamp"):
        icons[alias] = "com.mitchellh.ghostty"
    for alias in ("org.libreoffice.*", "libreoffice.*"):
        icons[alias] = "libreoffice-startcenter"
    icons["google-chrome.*"] = "chromium"
    return icons


def _refresh(config, palette):
    """Generate an override that includes the normal bar for all other settings."""
    base = config / "waybar/config.jsonc"
    override = base.with_name("config")
    marker = "workstation-icon-font"
    if not base.is_file() or not shutil.which("fonttosfnt"):
        return False
    if override.is_symlink() or (override.exists() and marker not in override.read_text()):
        return False
    original = json.loads(base.read_text())["sway/workspaces"]["window-rewrite"]
    aliases = workspace_icons(config / "workstation")
    lower = {k.casefold(): v for k, v in aliases.items()}
    # Override every matching spelling already present in the fallback table.
    for rule in original:
        key = rule.removeprefix("class<").removesuffix(">")
        if key.casefold() in lower:
            aliases[key] = lower[key.casefold()]
    directory = palette_apps(palette)
    images, codes = {}, {}
    digest = hashlib.sha256(b"ws-icons-v1")
    for name in sorted(set(aliases.values())):
        if not re.fullmatch(r"[\w.+-]+", name):
            continue
        path = directory / (name + ".svg")
        if not path.is_file():
            continue
        data = path.read_bytes()
        if data not in images:
            images[data] = (0xF400 + len(images), path)
            digest.update(data)
        codes[name] = chr(images[data][0])
    if not images or len(images) > 0x500:
        return False
    family = "WSLogos" + digest.hexdigest()[:12]
    rules = {f"class<{key}>": f" <span font_family='{family}' fallback='false'>{codes[name]}</span> "
             for key, name in aliases.items() if name in codes}
    result = json.dumps(
        {
            marker: family,
            "include": str(base),
            "sway/workspaces": {"window-rewrite": rules},
            # The focused app already has its shared icon on the workspace.
            "sway/window": {"icon": False},
        },
        ensure_ascii=False, indent=2,
    ) + "\n"
    fonts = Path.home() / ".local/share/fonts/workstation"
    target = fonts / (directory.parent.parent.name + ".ttf")
    if target.is_file() and override.is_file() and override.read_text() == result:
        return False
    fonts.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=fonts) as tmp:
        font = Path(tmp) / "icons.ttf"
        write_font({code: _artwork(path) for code, path in images.values()}, family, font)
        os.replace(font, target)
    match = subprocess.check_output(["fc-match", "-f", "%{family}", family], text=True)
    if match != family:
        raise ValueError("Fontconfig could not load the workspace icons")
    with tempfile.NamedTemporaryFile(mode="w", dir=override.parent, delete=False) as temp:
        temp.write(result)
    os.replace(temp.name, override)
    return True


def refresh(config, palette):
    """A missing font utility must never prevent a desktop theme change."""
    from gi.repository import GLib
    import sys

    try:
        return _refresh(config, palette)
    except (OSError, ValueError, GLib.Error, subprocess.SubprocessError) as exc:
        print(f"Workspace icons could not refresh: {exc}", file=sys.stderr)
        return False
