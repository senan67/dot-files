"""Build icon-theme entries while preserving each application's logo artwork."""

import base64
import io
import json
import re
from collections import deque
from pathlib import Path

from gi.repository import Gio
from PIL import Image

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk


def app_icon_name(app):
    """Return a theme lookup name, wrapping absolute app artwork when needed."""
    icon = app.get_icon()
    identity = (app.get_id() or "").removesuffix(".desktop")
    if identity.startswith("webapp-"):
        return "ws-web-" + identity.removeprefix("webapp-")
    if identity.casefold() in {"chromium", "chromium-browser", "google-chrome"}:
        return "chromium"
    if identity.casefold() == "texdoctk":
        # TeXdoctk ships no application icon; use the matching TeX editor
        # artwork instead of a generic executable tile.
        return "texmaker"
    if isinstance(icon, Gio.FileIcon):
        identity = identity or Path(icon.get_file().get_path()).stem
        identity = re.sub(r"[^a-zA-Z0-9_.+-]+", "-", identity.removesuffix(".desktop"))
        return "ws-app-" + identity
    return icon.to_string() if icon else ""


def _palette_color(value, bg, accent, fg):
    """Keep app-logo silhouettes while recoloring them with the active palette."""
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        return value
    rgb = tuple(int(value[i : i + 2], 16) / 255 for i in (1, 3, 5))
    lightness = max(rgb) * 0.45 + sum(rgb) / 3 * 0.55
    if lightness <= 0.32:
        return accent
    if lightness >= 0.78:
        return fg
    mix = (lightness - 0.32) / (0.78 - 0.32)
    return "#" + "".join(
        f"{round(int(accent[i:i + 2], 16) * (1 - mix) + int(fg[i:i + 2], 16) * mix):02x}"
        for i in (1, 3, 5)
    )


def themed_svg(svg, bg, accent, fg):
    def color(match):
        value = match.group()
        if value.startswith("#") and len(value) == 4:
            value = "#" + "".join(c * 2 for c in value[1:])
            return _palette_color(value, bg, accent, fg)
        named = {
            "white": fg,
            "silver": fg,
            "black": accent,
            "gray": accent,
            "grey": accent,
        }
        if value.startswith("#"):
            return _palette_color(value, bg, accent, fg)
        return named.get(value.lower(), value)

    svg = re.sub(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?", color, svg)
    return re.sub(
        r"((?:fill|stroke|color)\s*[:=]\s*['\"]?)(white|silver|black|gray|grey|red|blue|green|yellow)(['\"]?)",
        lambda match: match.group(1) + color_value(match.group(2), accent, fg) + match.group(3),
        svg,
        flags=re.IGNORECASE,
    )


def color_value(value, accent, fg):
    return {
        "white": fg,
        "silver": fg,
        "black": accent,
        "gray": accent,
        "grey": accent,
    }.get(value.lower(), value)


def themed_symbolic_svg(svg, accent, fg):
    """Tint toolbar/status glyphs with the theme accent and paper highlights."""
    def color(match):
        value = match.group()
        rgb = tuple(int(value[i : i + 2], 16) for i in (1, 3, 5))
        if min(rgb) >= 238 and max(rgb) - min(rgb) <= 12:
            return fg
        return accent

    return re.sub(r"#[0-9a-fA-F]{6}", color, svg)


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
        "org.gnome.Nautilus",
        "texmaker",
    }
    file_icons = {}
    for app in Gio.AppInfo.get_all():
        icon = app.get_icon()
        if not app.should_show() or not icon:
            continue
        if isinstance(icon, Gio.ThemedIcon):
            # Desktop files often provide a preferred name followed by aliases.
            # Generate every alias in the active palette theme so GTK, Qt bridges,
            # launchers, and docks all resolve the same themed artwork.
            names.update(icon.get_names())
        elif isinstance(icon, Gio.FileIcon):
            path = icon.get_file().get_path()
            if path:
                file_icons[app_icon_name(app)] = Path(path)
    original_theme = Gtk.IconTheme.new()
    original_theme.set_custom_theme("Papirus-Dark")
    paths = {}
    for name in names:
        if not re.fullmatch(r"[\w.+-]+", name):
            continue
        info = original_theme.choose_icon(
            [name], 128, Gtk.IconLookupFlags.FORCE_SIZE
        )
        # Gtk may return its generic executable fallback for an unknown name.
        # Don't cache that fallback over the real hicolor/vendor logo.
        if info and info.get_filename():
            resolved = Path(info.get_filename())
            if resolved.stem not in {"application-x-executable", "application-default-icon"}:
                paths[name] = resolved
    paths.update(file_icons)
    for key in json.loads((config / "workstation/apps.json").read_text()):
        if not re.fullmatch("[a-z0-9-]+", key):
            continue
        original = {
            "discord": "discord",
            "zoom": "Zoom",
            "google-meet": "google-meet",
            "teams": "teams",
            "maps": "google-maps",
            "photos": "google-photos",
            "calendar": "google-agenda",
            "outlook": "ms-outlook",
            "x": "twitter-x",
            "chrome-web-store": "chrome-store",
            # Use the Papirus icon with Twitch's purple chat mark. The
            # similarly named tc-twitch icon belongs to another app and can
            # resolve to an unrelated settings-looking glyph in the dock.
            "twitch": "com.vinszent.GnomeTwitch",
            "yandex": "yandex-browser",
            "reddit": "reddit",
        }.get(key, key)
        custom = config / "workstation/icons" / (key + ".svg")
        path = custom if custom.is_file() else source / (original + ".svg")
        if not path.exists():
            path = local / "webapps" / (key + ".png")
        if not path.exists():
            path = next(
                (local / "hicolor/128x128/apps").glob("custom-" + key + "-*.png"),
                source / "web-browser.svg",
            )
        paths["ws-web-" + key] = path
    tools = json.loads((config / "workstation/terminal-tools.json").read_text())
    tool_art = {
        "claude": "claude",
        "copilot": "copilot",
        "gemini": "gemini",
        "grok": "grok",
        "ghui": "github",
    }
    for tool, spec in tools.items():
        icon = spec.get("icon")
        if icon:
            custom = config / "workstation/icons" / (tool + ".svg")
            custom_png = config / "workstation/icons" / (tool + ".png")
            image = local / "webapps" / (tool_art.get(tool, icon) + ".png")
            candidates = [custom, custom_png, source / (icon + ".svg"), image]
            if tool == "herdr":
                # The Herdr desktop app ships its official artwork separately
                # from the CLI. Prefer that asset whenever the app is present.
                official = (
                    Path.home()
                    / ".local/share/icons/hicolor/scalable/apps/herdr-app.svg"
                )
                candidates.insert(0, official)
            if tool == "copilot":
                copilot = sorted(
                    (Path.home() / ".cache/copilot/pkg/linux-x64").glob(
                        "*/assets/copilot.svg"
                    )
                )
                if copilot:
                    candidates.insert(1, copilot[-1])
            # Resolve icon IDs through Papirus as well as its apps/ directory;
            # some useful IDs live in other hicolor subdirectories or use
            # desktop app IDs as their icon names.
            themed = original_theme.choose_icon(
                [icon], 128, Gtk.IconLookupFlags.FORCE_SIZE
            )
            if themed and themed.get_filename():
                candidate = Path(themed.get_filename())
                if candidate.stem not in {
                    "application-x-executable",
                    "application-default-icon",
                }:
                    candidates.append(candidate)
            selected = next(
                (
                    p
                    for p in candidates
                    if p.is_file()
                    and p.stem
                    not in {"application-x-executable", "application-default-icon"}
                ),
                None,
            )
            if selected:
                paths["ws-tool-" + tool] = selected
    for name, path in paths.items():
        if not path.is_file():
            continue
        if path.suffix == ".svg":
            yield name, themed_svg(path.read_text(), bg, accent, fg)
            continue
        try:
            with Image.open(path) as source_image:
                image = source_image.convert("RGBA")
            pixels = image.load()
            queue = deque()
            for x in range(image.width):
                queue.extend(((x, 0), (x, image.height - 1)))
            for y in range(image.height):
                queue.extend(((0, y), (image.width - 1, y)))
            seen = set()
            while queue:
                x, y = queue.popleft()
                if (x, y) in seen:
                    continue
                seen.add((x, y))
                red, green, blue, alpha = pixels[x, y]
                if alpha and min(red, green, blue) > 242 and max(red, green, blue) - min(red, green, blue) < 12:
                    pixels[x, y] = (red, green, blue, 0)
                    if x:
                        queue.append((x - 1, y))
                    if x + 1 < image.width:
                        queue.append((x + 1, y))
                    if y:
                        queue.append((x, y - 1))
                    if y + 1 < image.height:
                        queue.append((x, y + 1))
            for y in range(image.height):
                for x in range(image.width):
                    red, green, blue, alpha = pixels[x, y]
                    if alpha:
                        color = _palette_color(
                            f"#{red:02x}{green:02x}{blue:02x}", bg, accent, fg
                        )
                        pixels[x, y] = (
                            int(color[1:3], 16),
                            int(color[3:5], 16),
                            int(color[5:7], 16),
                            alpha,
                        )
            buf = io.BytesIO()
            image.save(buf, "PNG")
        except OSError:
            continue
        data = base64.b64encode(buf.getvalue()).decode()
        yield (
            name,
            (
                '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="128" height="128">'
                f'<image width="128" height="128" preserveAspectRatio="xMidYMid meet" xlink:href="data:image/png;base64,{data}"/></svg>'
            ),
        )


def palette_apps(palette):
    bg = palette["bg"].lstrip("#")
    accent = palette["accent"].lstrip("#")
    variant = "light" if palette.get("light") else "dark"
    return (Path.home() / ".local/share/icons" / f"Palette-{bg}-{accent}-{variant}"
            / "scalable/apps")


def launcher_icon(icon, size, palette):
    """Resolve the active palette before falling back to GTK's cached theme."""
    import gi

    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf, GLib, Gtk

    path = icon
    direct_file = icon.startswith("/")
    if not direct_file:
        folder = palette_apps(palette)
        for name in icon.split():
            if re.fullmatch(r"[\w.+-]+", name) and (folder / f"{name}.svg").is_file():
                path = str(folder / f"{name}.svg")
                direct_file = True
                break
        else:
            theme = Gtk.IconTheme.get_default()
            if not theme:
                return None
            info = theme.choose_icon(
                icon.split(), size, Gtk.IconLookupFlags.FORCE_SIZE
            )
            if not info:
                return None
            path = info.get_filename()
    try:
        pix = (
            GdkPixbuf.Pixbuf.new_from_file_at_scale(path, size, size, True)
            if direct_file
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
    if not im.getbbox():
        return None
    size = max(size, 24)
    im.thumbnail((size, size), Image.Resampling.LANCZOS)
    data = GLib.Bytes.new(im.tobytes())
    return GdkPixbuf.Pixbuf.new_from_bytes(
        data, GdkPixbuf.Colorspace.RGB, True, 8, im.width, im.height, im.width * 4
    )
