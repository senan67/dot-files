"""Build icon-theme entries while preserving each application's logo artwork."""

import base64
import io
import json
import re
from pathlib import Path

from gi.repository import Gio
from PIL import Image, ImageColor, ImageDraw, ImageOps

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib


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


def desktop_index(apps):
    """Resolve a window by desktop ID first, then class, then unique short names."""
    by_id, by_class, aliases = {}, {}, {}
    for app in sorted(apps, key=lambda a: (a.should_show(), a.get_id() or "")):
        if not app.get_id():
            continue
        key = app.get_id().removesuffix(".desktop").casefold()
        by_id[key] = app
        wm_class = getattr(app, "get_startup_wm_class", lambda: None)()
        if wm_class:
            by_class[wm_class.casefold()] = app
        if not app.should_show():
            continue
        exe = Path((app.get_executable() or "").strip('"')).name.casefold()
        for alias in {exe, key.rsplit(".", 1)[-1]}:
            if alias in {"", "env", "sh", "bash", "flatpak", "ws-launch", "gtk-launch"}:
                continue
            if alias in aliases:
                aliases[alias] = None
            else:
                aliases[alias] = app
    result = {k: a for k, a in aliases.items() if a}
    result.update(by_class)
    result.update(by_id)
    for alias, key in {
        "code": "com.microsoft.vscode",
        "ghostty": "com.mitchellh.ghostty",
        "google-chrome": "chromium",
        "chromium-browser": "chromium",
        "zoom": "us.zoom.zoom",
        "obsidian": "md.obsidian.obsidian",
    }.items():
        if key in by_id:
            result[alias] = by_id[key]
    return result


def action_icon(target, apps):
    """Reuse app art for launch actions while retaining control glyphs."""
    if isinstance(target, list) and target:
        if target[:2] == ["flatpak", "run"] and len(target) >= 3:
            target = target[2]
        elif target[0] == "ws-launch" and len(target) >= 3:
            target = target[2].split(",")[0]
        elif target[0] == "ws" and len(target) == 2:
            target = target[1]
        elif len(target) == 1:
            target = target[0]
    if not isinstance(target, str):
        return ""
    if target == "calendar":
        return "ws-web-calendar"
    key = {
        "terminal": "ghostty",
        "camera": "guvcview",
        "markdown": "md.obsidian.obsidian",
        "ws-spotify": "com.spotify.client",
        "ws-cache-clean": "org.bleachbit.bleachbit",
    }.get(target, target.casefold())
    return app_icon_name(apps[key]) if key in apps else ""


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


def _artwork(path, size=128):
    """Render at launcher resolution, including SVGs with a tiny default viewport."""
    if path.suffix.lower() != ".svg":
        with Image.open(path) as src:
            image = src.convert("RGBA")
        image.thumbnail((size, size), Image.Resampling.LANCZOS)
        return image
    import cairo

    gi.require_version("Rsvg", "2.0")
    from gi.repository import Rsvg

    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    viewport = Rsvg.Rectangle()
    viewport.width = viewport.height = size
    Rsvg.Handle.new_from_file(str(path)).render_document(cairo.Context(surface), viewport)
    buf = io.BytesIO()
    surface.write_to_png(buf)
    return Image.open(buf).convert("RGBA")


def _logo_svg(image, bg, accent, fg):
    """Scale each logo's tonal range independently so details survive recoloring."""
    alpha = image.getchannel("A")
    solid = alpha.point(lambda a: 255 if a >= 160 else 0)
    gray = ImageOps.grayscale(image)
    tones = [i for i, count in enumerate(gray.histogram(solid)) if count]
    low, high = (tones[0], tones[-1]) if tones else (0, 0)
    if high - low < 18:
        tinted = Image.new("RGB", image.size, accent)
    else:
        gray = ImageOps.autocontrast(gray, cutoff=1, mask=solid)
        # Keep the darkest parts visible even on the matching panel background.
        base = tuple(round(a * 0.52 + b * 0.48)
                     for a, b in zip(ImageColor.getrgb(bg), ImageColor.getrgb(accent)))
        tinted = ImageOps.colorize(gray, base, fg, mid=accent, midpoint=106)
    tinted.putalpha(alpha)
    buf = io.BytesIO()
    tinted.save(buf, "PNG")
    data = base64.b64encode(buf.getvalue()).decode()
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="128" height="128">'
        f'<image width="128" height="128" preserveAspectRatio="xMidYMid meet" xlink:href="data:image/png;base64,{data}"/></svg>'
    )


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
    vendor = Gtk.IconTheme.new()
    vendor.set_custom_theme("hicolor")
    paths = {}
    for name in names:
        if not re.fullmatch(r"[\w.+-]+", name):
            continue
        info = vendor.lookup_icon(name, 128, 0)
        if name == "com.mitchellh.ghostty" or not info or not Path(info.get_filename() or "").is_file():
            info = original_theme.lookup_icon(name, 128, 0)
        # Gtk may return its generic executable fallback for an unknown name.
        # Don't cache that fallback over the real hicolor/vendor logo.
        if info and info.get_filename():
            resolved = Path(info.get_filename())
            if resolved.stem not in {"application-x-executable", "application-default-icon"}:
                paths[name] = resolved
    paths.update(file_icons)
    # Waybar also looks up the window class directly when the desktop file
    # contains an absolute icon path or the app reports a short name.
    for alias, app in desktop_index(Gio.AppInfo.get_all()).items():
        name = app_icon_name(app)
        if name in paths and re.fullmatch(r"[\w.+-]+", alias):
            paths[alias] = paths[name]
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
        # The Papirus "gemini" entry belongs to a different product.
        if key in {"gemini", "udemy"} and (local / "webapps" / (key + ".png")).exists():
            path = local / "webapps" / (key + ".png")
        paths["ws-web-" + key] = path
    tools = json.loads((config / "workstation/terminal-tools.json").read_text())
    tool_art = {
        "claude": "claude",
        "copilot": "copilot",
        "gemini": "gemini",
        "grok": "grok",
        "ghui": "github",
        "gh": "github",
    }
    for tool, spec in tools.items():
        icon = spec.get("icon")
        if icon:
            custom = config / "workstation/icons" / (tool + ".svg")
            custom_png = config / "workstation/icons" / (tool + ".png")
            image = local / "webapps" / (tool_art.get(tool, icon) + ".png")
            candidates = [custom_png, custom, source / (icon + ".svg"), image]
            shared = paths.get("ws-web-" + tool_art.get(tool, "")) or paths.get(icon)
            if shared:
                candidates.insert(2, shared)
            if tool == "lazydocker":
                candidates.insert(0, source / "docker-desktop.svg")
            if tool == "glow":
                candidates.insert(0, source.parent / "mimetypes/text-markdown.svg")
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
    # Short command names distinguish tools with no installed logo of their own.
    for tool, mark in {"lf": "lf", "ranger": "r", "nnn": "nnn", "gitui": "GUI",
                       "tig": "tig", "screen": "S", "cava": "▂▆▄"}.items():
        if tool in tools:
            paths.pop("ws-tool-" + tool, None)
            yield "ws-tool-" + tool, (
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">'
                f'<rect x="9" y="14" width="110" height="100" rx="16" fill="{bg}" stroke="{accent}" stroke-width="7"/>'
                f'<text x="64" y="83" font-family="DejaVu Sans Mono" font-weight="bold" font-size="{54 if len(mark)>2 else 73}" text-anchor="middle" fill="{fg}">{mark}</text></svg>'
            )
    rendered = {}
    for name, path in paths.items():
        if not path.is_file():
            continue
        try:
            if path not in rendered:
                image = _artwork(path)
                if name == "ws-web-chatgpt" and min(image.getpixel((0, 0))) > 240:
                    ImageDraw.floodfill(image, (0, 0), (0, 0, 0, 0), thresh=36)
                rendered[path] = _logo_svg(image, bg, accent, fg)
            yield name, rendered[path]
        except (OSError, ValueError, GLib.Error):
            continue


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
    if direct_file and path.lower().endswith(".svg"):
        try:
            # Our palette SVGs already contain local artwork. Render them
            # directly instead of starting an image decoder for every row.
            im = _artwork(Path(path), size=size)
            if im.getbbox():
                return GdkPixbuf.Pixbuf.new_from_bytes(
                    GLib.Bytes.new(im.tobytes()), GdkPixbuf.Colorspace.RGB,
                    True, 8, im.width, im.height, im.width * 4,
                )
        except (GLib.Error, OSError, ValueError):
            pass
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
