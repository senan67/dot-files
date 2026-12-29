"""Small, transient Wayland chooser. Visible rows track filter results."""

import errno
import json
import math
import os
import shutil
import subprocess as sp
import sys
import threading
import time
from pathlib import Path

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, Pango
from gi.repository import GtkLayerShell as Layer


SECTION_META = {
    "Applications": (
        "Desktop and web apps",
        "Browse installed desktop software and your pinned web apps.",
    ),
    "Terminal tools": (
        "CLI and developer tools",
        "Open command line tools, monitors, and terminal workflows.",
    ),
    "Windows & projects": (
        "Windows and projects",
        "Move between open windows and pick up a project.",
    ),
    "Google Calendar": (
        "Your calendar",
        "Open Google Calendar in your browser.",
    ),
    "Appearance": (
        "Themes, fonts, wallpaper",
        "Choose a palette, wallpaper, font, or night light setting.",
    ),
    "Capture & share": (
        "Screen capture and sharing",
        "Capture your screen, record, dictate, or send a file.",
    ),
    "Music": (
        "Playback controls",
        "Control Spotify and your current playback session.",
    ),
    "Settings": (
        "Network, audio, display",
        "Manage Wi-Fi, Bluetooth, sound, display, and shortcuts.",
    ),
    "System": (
        "Health and help",
        "Review system status, diagnostics, and recovery help.",
    ),
    "Power": (
        "Lock and power",
        "Lock, suspend, hibernate, restart, or shut down.",
    ),
}

SECTION_SHORTCUTS = {
    "Applications": "Super+Alt+Space",
    "Terminal tools": "Super+Alt+T",
    "Google Calendar": "Super+Shift+C",
    "Appearance": "Super+Ctrl+F2",
    "Capture & share": "Super+Ctrl+C",
    "Music": "Super+Ctrl+Alt+M",
    "Settings": "Super+Ctrl+Alt+Space",
    "System": "Super+F3",
    "Power": "Super+Ctrl+P",
}

SECTION_PAGE_TITLES = {
    "Applications": "App Library",
    "Terminal tools": "Developer Tools",
    "Windows & projects": "Workspace",
    "Appearance": "Personalize",
    "Capture & share": "Capture",
    "Music": "Audio",
    "Settings": "Devices",
    "System": "System Status",
    "Power": "Power",
}


def _hex_rgb(value, fallback=(0.5, 0.5, 0.5)):
    try:
        text = value.lstrip("#")
        if len(text) == 6:
            return tuple(int(text[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    except (AttributeError, ValueError):
        pass
    return fallback


def _rounded_rect(cr, x, y, w, h, _r=0):
    cr.rectangle(x, y, w, h)


def _read_theme_name():
    path = Path.home() / ".local/state/workstation/current-theme"
    if path.is_file():
        return path.read_text().strip() or "Desktop"
    return "Desktop"


def _read_battery():
    root = Path("/sys/class/power_supply")
    if not root.is_dir():
        return None
    bat = next(iter(sorted(root.glob("BAT*"))), None)
    if bat is None:
        return None
    try:
        pct = max(0, min(100, int((bat / "capacity").read_text().strip())))
        status = (bat / "status").read_text().strip()
        ac = next(iter(sorted(root.glob("ADP*"))), None)
        if ac is None:
            ac = next(iter(sorted(root.glob("AC*"))), None)
        plugged = ac is not None and (ac / "online").read_text().strip() == "1"
        return {"pct": pct, "status": status, "plugged": plugged}
    except (OSError, ValueError):
        return None


def _read_system_stats():
    stats = {"host": os.uname().nodename, "kernel": os.uname().release.split("-")[0]}
    os_name = "Linux"
    os_release = Path("/etc/os-release")
    if os_release.is_file():
        for line in os_release.read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                os_name = line.split("=", 1)[1].strip().strip('"')
                break
    stats["os"] = os_name
    try:
        seconds = int(float(Path("/proc/uptime").read_text().split()[0]))
        hours, rem = divmod(seconds // 60, 60)
        days, hours = divmod(hours, 24)
        if days:
            stats["uptime"] = f"{days}d {hours}h"
        elif hours:
            stats["uptime"] = f"{hours}h {rem}m"
        else:
            stats["uptime"] = f"{rem}m"
    except (OSError, ValueError, IndexError):
        stats["uptime"] = "—"
    try:
        mem = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            key, _, val = line.partition(":")
            mem[key] = int(val.strip().split()[0])
        total_gb = mem["MemTotal"] / (1024 * 1024)
        avail_gb = mem.get("MemAvailable", mem.get("MemFree", 0)) / (1024 * 1024)
        used_gb = max(0.0, total_gb - avail_gb)
        stats["ram_text"] = f"{used_gb:.1f} / {total_gb:.0f} GB"
        stats["ram_pct"] = used_gb / total_gb if total_gb else 0.0
    except (OSError, ValueError, KeyError):
        stats["ram_text"] = "—"
        stats["ram_pct"] = 0.0
    try:
        usage = shutil.disk_usage("/")
        free_gb = usage.free / (1024**3)
        total_gb = usage.total / (1024**3)
        stats["disk_text"] = f"{free_gb:.0f} GB free"
        stats["disk_pct"] = usage.used / usage.total if usage.total else 0.0
        stats["disk_total"] = f"{total_gb:.0f} GB"
    except OSError:
        stats["disk_text"] = "—"
        stats["disk_pct"] = 0.0
        stats["disk_total"] = "—"
    return stats


def _make_meter(fraction, color_hex, track_hex, height=7):
    bar = Gtk.DrawingArea()
    bar.set_size_request(-1, height)
    bar.set_hexpand(True)
    frac = max(0.0, min(1.0, float(fraction)))
    fill_rgb = _hex_rgb(color_hex, (0.5, 0.7, 0.4))
    track_rgb = _hex_rgb(track_hex, (0.2, 0.2, 0.2))

    def on_draw(widget, cr):
        alloc = widget.get_allocation()
        w, h = float(alloc.width), float(alloc.height)
        r = h / 2.0
        _rounded_rect(cr, 0, 0, w, h, r)
        cr.set_source_rgba(*track_rgb, 0.55)
        cr.fill()
        if frac > 0:
            _rounded_rect(cr, 0, 0, max(h, w * frac), h, r)
            cr.set_source_rgb(*fill_rgb)
            cr.fill()
        return False

    bar.connect("draw", on_draw)
    return bar


def _make_swatch_bar(palette):
    area = Gtk.DrawingArea()
    area.set_size_request(-1, 30)
    area.set_hexpand(True)
    keys = ("bg", "surface", "muted", "accent", "secondary", "green", "yellow", "red")
    colors = [_hex_rgb(palette.get(k, palette["accent"])) for k in keys]
    outline = _hex_rgb(palette.get("fg", "#ffffff"))

    def on_draw(widget, cr):
        alloc = widget.get_allocation()
        w, h = float(alloc.width), float(alloc.height)
        gap = 8.0
        n = len(colors)
        sw = max(18.0, (w - gap * (n - 1)) / n)
        for i, rgb in enumerate(colors):
            x = i * (sw + gap)
            _rounded_rect(cr, x + 0.5, 0.5, sw - 1.0, h - 1.0, 8.0)
            cr.set_source_rgb(*rgb)
            cr.fill_preserve()
            cr.set_source_rgba(*outline, 0.16)
            cr.set_line_width(1.0)
            cr.stroke()
        return False

    area.connect("draw", on_draw)
    return area


def _keycap_strip(shortcut):
    box = Gtk.Box(spacing=5)
    box.set_valign(Gtk.Align.CENTER)
    for part in [p.strip() for p in shortcut.split("+") if p.strip()]:
        cap = Gtk.Label(label=part)
        cap.set_name("keycap")
        cap.set_xalign(0.5)
        box.pack_start(cap, False, False, 0)
    return box


def app_matches(items, words):
    """Rank names independently of display glyphs and shortcut hints."""
    if not words:
        return list(range(len(items)))
    query = " ".join(words)
    ranked = []
    for i, item in enumerate(items):
        name = item[0].partition("\t")[0].split("   ")[-1].casefold()
        tokens = name.replace("-", " ").split()
        initials = "".join(t[0] for t in tokens)
        if name == query:
            score = 0
        elif name.startswith(query):
            score = 1
        elif all(any(t.startswith(w) for t in tokens) for w in words):
            score = 2
        elif all(w in name for w in words):
            score = 3
        elif len(query) >= 2 and initials.startswith(query):
            score = 4
        elif len(words) == 1 and len(query) >= 3:
            # Allow gaps in abbreviations such as vscode.
            letters = iter(name.replace(" ", ""))
            if not name.startswith(query[0]) or not all(c in letters for c in query):
                continue
            score = 5
        else:
            continue
        ranked.append((score, len(name), name, i))
    if len(words) == 1 and len(query) <= 3 and any(row[0] <= 2 for row in ranked):
        # For a short prefix, prefer word starts over fragments inside words.
        ranked = [row for row in ranked if row[0] <= 2]
    elif any(row[0] < 5 for row in ranked):
        ranked = [row for row in ranked if row[0] < 5]
    return [row[-1] for row in sorted(ranked)]


def menu_matches(items, words):
    names = [row[0].partition("\t")[0].split("   ")[-1].casefold() for row in items]
    query = " ".join(words)
    first = [i for i, name in enumerate(names) if name.startswith(query)]
    return first or [i for i, name in enumerate(names) if all(w in name for w in words)]


SESSION_LOCKS = {}


def page_channel(title, pages):
    """Forward launcher shortcuts to the open panel in this Wayland session."""
    if not pages or not os.getenv("XDG_RUNTIME_DIR"):
        return None
    display = Path(os.getenv("WAYLAND_DISPLAY") or "wayland-0").name
    path = Path(os.environ["XDG_RUNTIME_DIR"]) / ("ws-pages-" + display)
    try:
        os.mkfifo(path, 0o600)
    except FileExistsError:
        if not path.is_fifo():
            return None
    import fcntl
    import time

    lock = os.open(str(path) + ".lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(lock)
        # The first caller may still be opening its FIFO. Never create a second panel.
        for _ in range(40):
            try:
                fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
                break
            except OSError as error:
                if error.errno != errno.ENXIO:
                    raise
                time.sleep(0.05)
        else:
            return sys.exit(0)
    else:
        try:
            fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
        except OSError as error:
            if error.errno != errno.ENXIO:
                os.close(lock)
                raise
            fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
            SESSION_LOCKS[fd] = lock
            return fd
        os.close(lock)
    try:
        os.write(fd, (title + "\n").encode())
    finally:
        os.close(fd)
    sys.exit(0)


def pick(title, items, initial="", visible=None, apply=None, pages=None, cleanup=None):
    channel = page_channel(title, pages)
    win = Gtk.Window()
    win.set_title("Workstation Menu")
    win.set_accept_focus(True)
    win.set_focus_on_map(True)
    from monitor_target import monitor_ui_scale, preferred_monitor

    display = Gdk.Display.get_default()
    layer_shell = Layer.is_supported()
    target_monitor = preferred_monitor(display) if layer_shell else display.get_monitor(0)
    target_monitor = target_monitor or display.get_monitor(0)
    if layer_shell:
        Layer.init_for_window(win)
        Layer.set_namespace(win, "workstation-menu")
        if target_monitor is not None:
            Layer.set_monitor(win, target_monitor)
        Layer.set_exclusive_zone(win, -1)
        Layer.set_layer(win, Layer.Layer.OVERLAY)
        Layer.set_keyboard_mode(win, Layer.KeyboardMode.EXCLUSIVE)
        for edge in (Layer.Edge.LEFT, Layer.Edge.RIGHT, Layer.Edge.TOP, Layer.Edge.BOTTOM):
            Layer.set_anchor(win, edge, True)
    else:
        # KWin does not implement the layer-shell protocol. Use an ordinary
        # fullscreen window so the same Workstation menus remain available.
        win.set_decorated(False)
        win.fullscreen()
    win.set_visual(win.get_screen().get_rgba_visual())
    win.set_name("overlay")
    css = Gtk.CssProvider()
    palette = {}
    ui_scale = monitor_ui_scale(target_monitor) if target_monitor else 1.0
    icons = {}
    row_cache = {}

    def recolor():
        nonlocal palette
        icons.clear()
        row_cache.clear()
        palette = json.loads(
            (Path.home() / ".config/workstation/active.json").read_text()
        )
        bg, fg, surface, accent, muted = [
            palette[k] for k in ("bg", "fg", "surface", "accent", "muted")
        ]
        secondary = palette.get("secondary", accent)
        green = palette.get("green", accent)
        yellow = palette.get("yellow", secondary)
        red = palette.get("red", secondary)
        is_light = bool(palette.get("light", False))
        panel_alpha = "1.0"  # Keep Command Center fully opaque.
        border_alpha = "0.14" if is_light else "0.11"
        card_alpha = "0.72" if is_light else "0.52"
        hover_alpha = "0.08" if is_light else "0.07"
        from fonts import current, current_size

        family = current()
        base_size = max(8, round(current_size() * ui_scale, 1))
        mono_fonts = f'"{family}"'
        ui_fonts = mono_fonts
        css.load_from_data(
            f"""
        #overlay, #overlay > eventbox {{ background: transparent; box-shadow: none; }}
        #panel {{
            background: alpha({bg}, {panel_alpha});
            border: 1px solid alpha({fg}, {border_alpha});
            border-top: 2px solid {accent};
            border-radius: 0;
            padding: {round(18 * ui_scale)}px;
            box-shadow: 0 18px 44px rgba(0, 0, 0, 0.42);
        }}
        #panel * {{
            border-radius: 0;
            font-family: {ui_fonts};
            font-size: {base_size}pt;
            color: {fg};
        }}
        #panel.workstation-menu * {{
            font-family: {ui_fonts};
            font-size: {base_size}pt;
        }}
        #panel entry {{
            background: alpha({surface}, 0.90);
            padding: 10px 14px;
            border: 1px solid alpha({fg}, {border_alpha});
            border-left: 3px solid {accent};
            border-radius: 0;
            box-shadow: none;
            caret-color: {accent};
        }}
        #panel entry:focus {{
            border: 1px solid alpha({accent}, 0.65);
            border-left: 3px solid {accent};
            background: {surface};
        }}
        #panel entry image {{ color: {muted}; margin-right: 6px; }}
        #panel button {{
            transition: background-color 105ms ease-out, border-color 105ms ease-out;
            background: transparent;
            padding: 8px 12px;
            min-height: 28px;
            box-shadow: none;
            border: 1px solid transparent;
            border-radius: 0;
        }}
        #panel button:hover {{ background: alpha({fg}, {hover_alpha}); }}
        #panel button.active {{
            transition-duration: 0ms;
            background: alpha({accent}, 0.13);
            border: 1px solid alpha({accent}, 0.35);
            box-shadow: inset 3px 0 {accent};
        }}
        #panel button.active #description {{ font-weight: bold; }}
        #panel #glyph {{
            font-family: {ui_fonts};
            font-size: 20px;
            color: {accent};
        }}
        #panel #app-icon-tile {{
            background: alpha({fg}, 0.06);
            border: 1px solid alpha({fg}, 0.10);
            min-width: 28px;
            min-height: 28px;
        }}
        #panel button.active #app-icon-tile {{
            background: alpha({accent}, 0.10);
            border-color: alpha({accent}, 0.55);
        }}
        #panel #caption {{
            color: {fg};
            font-size: {base_size}pt;
            font-weight: bold;
            letter-spacing: 0.4px;
        }}
        #panel #hint {{ color: {muted}; font-size: {base_size}pt; }}
        #panel #keycap {{
            color: {muted};
            background: alpha({fg}, 0.07);
            border: 1px solid alpha({fg}, 0.14);
            padding: 2px 7px;
            min-width: 132px;
            border-radius: 0;
            font-family: {mono_fonts};
            font-size: {base_size}pt;
        }}
        #panel #brand-dot {{
            background: {accent};
            border-radius: 0;
            min-width: 8px;
            min-height: 8px;
        }}
        #panel #status-pill {{
            color: {accent};
            background: alpha({surface}, 0.90);
            border: 1px solid alpha({accent}, 0.35);
            padding: 4px 10px;
            border-radius: 0;
            font-size: {base_size}pt;
        }}
        #panel #row-arrow {{
            color: {muted};
            font-size: {base_size}pt;
            padding-left: 6px;
        }}
        #panel.workstation {{ padding: 20px; }}
        #panel.workstation-menu {{
            padding: 14px 18px 12px 18px;
            background: alpha({bg}, {panel_alpha});
            border: 1px solid alpha({fg}, {border_alpha});
            border-top: 2px solid {accent};
            border-radius: 0;
        }}
        #panel.command-center #caption {{
            font-size: {base_size}pt;
            font-weight: bold;
            letter-spacing: 0.6px;
            color: {fg};
        }}
        #panel.command-center #hint {{
            color: {muted};
            padding: 0;
            background: transparent;
        }}
        #panel.workstation-menu entry {{
            min-height: 40px;
            font-size: {base_size}pt;
            border-radius: 0;
            padding: 8px 14px;
            background: alpha({surface}, 0.90);
            border: 1px solid alpha({fg}, {border_alpha});
            border-left: 3px solid {accent};
        }}
        #panel.workstation-menu entry:focus {{
            border: 1px solid alpha({accent}, 0.70);
            border-left: 3px solid {accent};
        }}
        #desk-divider {{
            background: alpha({fg}, 0.11);
            min-width: 1px;
        }}
        #desk-hdivider {{
            background: alpha({fg}, 0.10);
            min-height: 1px;
        }}
        #panel.command-center {{ padding: 12px 14px 10px; }}
        #panel.command-center #status-pill {{
            color: {muted};
            background: transparent;
            border: 0;
            padding: 2px 4px;
        }}
        #panel.command-center #page-intro {{
            color: {muted};
            font-size: {max(8, round(base_size * 0.84, 1))}pt;
            margin: 0 6px 3px;
        }}
        #panel.command-center #caption {{ letter-spacing: 0; }}
        #panel.command-center #app-icon-tile {{
            background: transparent;
            border: 0;
            min-width: 26px;
            min-height: 26px;
        }}
        #panel.command-center #description {{
            font-size: {base_size}pt;
            font-weight: normal;
            color: {fg};
        }}
        #panel.command-center button.active #description {{ font-weight: bold; }}
        #panel.command-center #nav-sub {{
            font-size: {max(8, round(base_size * 0.82, 1))}pt;
            color: {muted};
        }}
        #panel.command-center #keycap {{
            min-width: 0;
            padding: 1px 6px;
            color: {accent};
            background: alpha({accent}, 0.08);
            border-color: alpha({accent}, 0.22);
        }}
        #panel.command-center #hero-icon {{
            font-family: {ui_fonts};
            font-size: 22px;
            color: {accent};
            background: alpha({accent}, 0.12);
            border: 1px solid alpha({accent}, 0.35);
            border-radius: 0;
            min-width: 44px;
            min-height: 44px;
        }}
        #panel.command-center #hero-title {{
            font-size: {base_size}pt;
            font-weight: bold;
            color: {fg};
        }}
        #panel.command-center #hero-desc {{
            font-size: {base_size}pt;
            color: {muted};
        }}
        #panel.command-center #info-card {{
            background: alpha({surface}, {card_alpha});
            border: 1px solid alpha({fg}, 0.11);
            border-left: 2px solid {accent};
            border-radius: 0;
            padding: 12px 14px;
        }}
        #panel.command-center #stat-value {{
            font-size: {base_size}pt;
            font-weight: bold;
            color: {fg};
        }}
        #panel.command-center #stat-accent {{
            font-size: {base_size}pt;
            font-weight: bold;
            color: {accent};
        }}
        #panel.command-center #stat-label {{
            font-size: {base_size}pt;
            color: {muted};
        }}
        #panel.command-center #section-kicker {{
            font-size: {base_size}pt;
            font-weight: bold;
            color: {muted};
            letter-spacing: 0.9px;
        }}
        #panel.command-center button.quick-tile {{
            background: alpha({surface}, {card_alpha});
            border: 1px solid alpha({fg}, 0.11);
            border-radius: 0;
            padding: 8px 10px;
            min-height: 36px;
        }}
        #panel.command-center button.quick-tile:hover {{
            background: alpha({accent}, 0.12);
            border: 1px solid {accent};
        }}
        #panel.command-center button.quick-tile #tile-glyph {{
            font-family: {ui_fonts};
            font-size: 14px;
            color: {accent};
        }}
        #panel.command-center button.quick-tile #tile-label {{
            font-size: {base_size}pt;
            color: {fg};
        }}
        #panel.command-center button.quick-tile.active-chip {{
            background: alpha({accent}, 0.15);
            border: 1px solid alpha({accent}, 0.50);
            box-shadow: inset 3px 0 {accent};
        }}
        #panel.command-center button.quick-tile #keycap {{
            padding: 1px 6px;
            font-size: {base_size}pt;
        }}
        #panel.command-center button.open-link {{
            background: alpha({accent}, 0.14);
            border: 1px solid {accent};
            border-radius: 0;
            padding: 5px 12px;
            min-height: 26px;
        }}
        #panel.command-center button.open-link:hover {{
            background: alpha({accent}, 0.24);
        }}
        #panel.command-center button.open-link label {{
            color: {accent};
            font-size: {base_size}pt;
            font-weight: bold;
        }}
        #panel.command-center #footer-hint {{
            font-size: {base_size}pt;
            color: {muted};
        }}
        #panel.command-center #answer-card {{
            background: alpha({accent}, 0.12);
            border: 1px solid {accent};
            border-left: 3px solid {accent};
            border-radius: 0;
            padding: 16px 18px;
        }}
        #panel.command-center #answer-value {{
            font-size: {base_size}pt;
            font-weight: bold;
            color: {fg};
        }}
        #panel.command-center #badge-green {{ color: {green}; font-weight: bold; }}
        #panel.command-center #badge-yellow {{ color: {yellow}; font-weight: bold; }}
        #panel.command-center #badge-red {{ color: {red}; font-weight: bold; }}
        """.encode()
        )

    recolor()
    Gtk.StyleContext.add_provider_for_screen(win.get_screen(), css, 900)
    outer = Gtk.EventBox()
    win.add(outer)
    panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    panel.set_name("panel")
    panel.set_halign(Gtk.Align.CENTER)
    panel.set_valign(Gtk.Align.CENTER)
    outer.add(panel)

    def click(_w, event):
        a = panel.get_allocation()
        if not (a.x <= event.x < a.x + a.width and a.y <= event.y < a.y + a.height):
            Gtk.main_quit()

    outer.connect("button-press-event", click)

    def label(text, name, align=0):
        widget = Gtk.Label(label=text, xalign=align)
        widget.set_name(name)
        if name == "keycap":
            widget.set_xalign(0.5)
        return widget

    top = Gtk.Box(spacing=10)
    top.set_margin_start(4)
    top.set_margin_end(4)
    caption = label(title, "caption")
    back_button = Gtk.Button(label="‹")
    back_button.set_can_focus(False)
    back_button.set_no_show_all(True)
    back_button.connect("clicked", lambda _: back())
    top.pack_start(back_button, False, False, 0)
    top.pack_start(caption, True, True, 0)
    count = label("", "hint", 1)
    top.pack_end(count, False, False, 0)
    panel.add(top)
    entry = Gtk.Entry()
    entry.set_placeholder_text(
        "Search keys or actions…"
        if title == "Shortcuts"
        else "Search apps, commands, settings, or actions…"
        if title == "Workstation"
        else "Search…"
    )
    if pages:
        entry.set_icon_from_icon_name(
            Gtk.EntryIconPosition.PRIMARY, "system-search-symbolic"
        )
        entry.set_icon_activatable(Gtk.EntryIconPosition.PRIMARY, False)
    entry.set_has_frame(False)
    panel.add(entry)
    page_intro = label("", "page-intro")
    page_intro.set_no_show_all(True)
    panel.add(page_intro)
    body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    panel.add(body)
    page_animation = 0

    def reveal_rows():
        nonlocal page_animation
        if page_animation:
            body.remove_tick_callback(page_animation)
            page_animation = 0
        if not Gtk.Settings.get_default().get_property("gtk-enable-animations"):
            body.set_opacity(1)
            return
        started = GLib.get_monotonic_time()
        body.set_opacity(0.84)

        def frame(widget, clock):
            nonlocal page_animation
            progress = min(1, max(0, (clock.get_frame_time() - started) / 110_000))
            widget.set_opacity(1 - 0.16 * (1 - progress) ** 3)
            if progress >= 1:
                page_animation = 0
                return False
            return True

        page_animation = body.add_tick_callback(frame)

    monitor = target_monitor.get_workarea()
    preview = 22
    row_height = round({"Wallpaper": 92, "Themes": 92}.get(title, 42) * ui_scale)
    if title in ("Themes", "Wallpaper"):
        preview = 128
    limit = min(
        7 if title == "Wallpaper" else 9, max(3, (monitor.height - 170) // row_height)
    )
    if title in ("Themes", "Wallpaper"):
        limit = min(
            6,
            max(
                1,
                (monitor.height - round(210 * ui_scale))
                // max(1, round(96 * ui_scale)),
            ),
        )
    width = (
        560
        if title in ("Themes", "Wallpaper")
        else 620
        if title in ("Shortcuts", "Workstation")
        else 536
    )
    panel.set_size_request(
        min(round(width * ui_scale), monitor.width - round(32 * ui_scale)), -1
    )
    if title in ("Themes", "Wallpaper"):
        body.set_size_request(-1, limit * round(92 * ui_scale))
    history = []
    applications = False
    music_status = {"text": None}
    desk_state = {"preview": None}

    def fetch_music_async():
        if not shutil.which("playerctl"):
            return

        def worker():
            import subprocess

            try:
                res = subprocess.run(
                    [
                        "playerctl",
                        "--player=spotify",
                        "metadata",
                        "--format",
                        "{{status}}\t{{artist}}\t{{title}}",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=0.5,
                    check=False,
                )
                raw = res.stdout.strip()
                if res.returncode == 0 and raw:
                    parts = raw.split("\t", 2)
                    if len(parts) == 3 and parts[2]:
                        state, artist, track = parts
                        text = f"{state} · {track}" + (f" — {artist}" if artist else "")
                        music_status["text"] = text
                        GLib.idle_add(
                            lambda: (
                                redraw_desk_preview()
                                if title == "Workstation"
                                and not entry.get_text().strip()
                                else None,
                                False,
                            )[1]
                        )
            except (OSError, subprocess.SubprocessError):
                pass

        threading.Thread(target=worker, daemon=True).start()

    if pages:
        fetch_music_async()

    load_serial = 0
    page_loading = False

    def enter(name, remember=True, query="", selected=0, scroll_pos=0):
        nonlocal title, items, visible, limit, applications, preview, load_serial
        nonlocal page_loading
        nonlocal pos, offset
        if remember:
            history.append((title, entry.get_text(), pos, offset))
        row_cache.clear()
        desk_state["preview"] = None
        title = name
        load_serial += 1
        serial = load_serial
        source = pages[name]
        async_page = callable(source)
        devices_page = name in {
            "Wi-Fi", "Saved connections", "Bluetooth", "Audio outputs", "Audio inputs"
        }
        page_loading = async_page
        if async_page:
            loading = "Loading devices…" if devices_page else "Loading…"
            items, visible = [(loading, "", None)], None
        else:
            items, visible = source() if callable(source) else source
        main_menu = name == "Workstation"
        command_center_page = main_menu or name in SECTION_PAGE_TITLES
        display_title = SECTION_PAGE_TITLES.get(name, name)
        caption.set_text("Command Center" if main_menu else display_title)
        page_summary = SECTION_META.get(name, ("", ""))[1]
        page_intro.set_text(page_summary)
        page_intro.set_visible(name in SECTION_PAGE_TITLES)
        gallery = name in ("Themes", "Wallpapers")
        section = name not in (
            "Applications",
            "Themes",
            "Wallpapers",
            "Shortcuts",
            "Quicklinks",
        ) and not command_center_page
        style = panel.get_style_context()
        (style.add_class if section else style.remove_class)("workstation")
        style.add_class("workstation-menu")
        (style.add_class if command_center_page else style.remove_class)("command-center")
        panel.set_spacing(8)
        body.set_spacing(2)
        panel.set_halign(Gtk.Align.CENTER)
        panel.set_valign(Gtk.Align.CENTER)
        panel.set_margin_start(0)
        panel.set_margin_top(0)
        back_button.set_visible(bool(history) or name != "Workstation")
        count.set_name("status-pill")
        applications = name == "Applications"
        limit = min(12, max(3, (monitor.height - 205) // 46))
        preview = 26 if applications else 128 if gallery else 22
        body.set_size_request(-1, -1)
        panel.set_margin_bottom(0)
        if gallery:
            limit = min(6, max(1, (monitor.height - 210) // 96))
            body.set_size_request(-1, limit * 92)
        if name == "Wallpapers":
            columns = 4 if monitor.width >= 1000 else 3
            limit = columns * max(1, min(5, (monitor.height - 190) // 145))
            preview = min(210, (monitor.width - 100) // columns - 28)
            body.set_size_request(-1, (limit // columns) * 145)
        # Keep the Command Center and every ordinary subpage on one shared
        # frame; only the wallpaper gallery needs a wider canvas.
        width = (
            min(1060, monitor.width - 50)
            if name == "Wallpapers"
            else 620
            if command_center_page
            else 664
        )
        panel.set_size_request(min(width, monitor.width - 40), -1)
        entry.set_placeholder_text(
            "Search apps, commands, settings, or actions…"
            if main_menu
            else "Search themes…  Ctrl+P previews ASCII"
            if name == "Themes"
            else "Search backgrounds…"
            if name == "Wallpapers"
            else "Search " + display_title.lower() + "…"
        )
        if entry.get_text() != query:
            entry.set_text(query)
        else:
            filter_rows(entry)
        if matches and (selected or scroll_pos):
            pos = min(selected, len(matches) - 1)
            offset = max(0, pos - limit + 1, min(scroll_pos, pos))
            redraw()
        entry.grab_focus()
        entry.set_position(-1)
        if not async_page:
            reveal_rows()
        if async_page:
            import threading

            def show_rows(loaded, scanning=False):
                nonlocal items, visible, page_loading, pos, offset
                if serial != load_serial or title != name or busy:
                    return False
                current = items[matches[pos]][0].partition("\t")[0] if matches else None
                previous_offset = offset
                first_result = page_loading
                page_loading = False
                row_cache.clear()
                items, visible = loaded
                filter_rows(entry)
                for index, match in enumerate(matches):
                    if items[match][0].partition("\t")[0] == current:
                        pos = index
                        offset = max(pos - limit + 1, min(pos, previous_offset))
                        redraw()
                        break
                if scanning:
                    count.set_text("Scanning…")
                if first_result and not entry.get_text():
                    reveal_rows()
                return False

            def show_error(exc):
                if serial == load_serial and title == name and not busy:
                    if page_loading:
                        show_rows(([], None))
                    count.set_text("Device refresh failed" if devices_page else "Could not load this page")
                    count.set_tooltip_text(str(exc))
                return False

            def load_page():
                preview_rows = getattr(source, "preview", None)
                if preview_rows:
                    try:
                        GLib.idle_add(show_rows, preview_rows(), True)
                    except Exception:
                        pass  # The fresh scan can still recover the page.
                try:
                    GLib.idle_add(show_rows, source())
                except Exception as exc:
                    GLib.idle_add(show_error, exc)

            threading.Thread(target=load_page, daemon=True).start()

    def back():
        if busy:
            return True
        if history:
            previous, query, selected, scroll_pos = history.pop()
            enter(previous, False, query, selected, scroll_pos)
        elif pages and title != "Workstation":
            enter("Workstation", False)
        else:
            Gtk.main_quit()
        return True

    result = []
    matches = []
    pos = offset = 0
    remainder = 0.0
    busy = False

    def apply_choice(i, action, adjust=False, next_page=None):
        import threading

        nonlocal busy
        busy = True
        if adjust:
            progress = "Updating…"
        elif title in ("Wi-Fi", "Saved connections") and i is not None and i < len(items):
            selected_label = items[i][0]
            selected_row = selected_label.partition("\t")[0]
            if "   Wi-Fi" in selected_row:
                progress = "Updating Wi-Fi…"
            elif "Disconnect" in selected_label:
                progress = "Disconnecting…"
            elif "Password required" in selected_label:
                progress = "Password required…"
            elif "\tSaved ·" in selected_label:
                progress = "Switching to saved network…"
            elif "\tNew ·" in selected_label:
                progress = "Password prompt…"
            else:
                progress = "Connecting…"
        elif title == "Bluetooth" and i is not None and i < len(items):
            name = items[i][0]
            if "Scan nearby" in name:
                progress = "Scanning nearby…"
            elif "Disconnect" in name:
                progress = "Disconnecting…"
            elif "Connect" in name:
                progress = "Connecting…"
            else:
                progress = "Applying…"
        else:
            progress = "Applying…"
        count.set_text(progress)
        entry.set_editable(False)
        # This menu is a fullscreen layer-shell overlay. A regular Zenity
        # password window cannot be raised above that surface, so unmap the
        # menu for password entry and restore it when the connection finishes.
        selected_label = items[i][0] if i is not None and i < len(items) else ""
        password_flow = title in ("Wi-Fi", "Saved connections") and any(
            marker in selected_label
            for marker in ("\tNew ·", "\tSaved · Ask each time", "Password required")
        )
        if password_flow:
            win.hide()

        def complete(error):
            nonlocal busy
            busy = False
            entry.set_editable(True)
            if error is not None:
                count.set_text(
                    "No active player"
                    if adjust and title in ("Music", "Playback controls")
                    else "Wi-Fi connection failed"
                    if title in ("Wi-Fi", "Saved connections")
                    else "Could not apply"
                )
                count.set_tooltip_text(str(error))
                if title in ("Wi-Fi", "Saved connections"):
                    try:
                        sp.Popen(
                            ["notify-send", "Wi-Fi connection failed", str(error)]
                        )
                    except OSError:
                        pass
            elif next_page:
                enter(next_page, remember=next_page != title)
            elif adjust:
                count.set_tooltip_text(None)
                count.set_text("Updated")
            else:
                count.set_tooltip_text(None)
                recolor()
                for j, (name, *rest) in enumerate(items):
                    if not callable(rest[-1]):
                        continue
                    items[j] = (
                        name.split("\t")[0] + ("\tActive" if j == i else ""),
                        *rest,
                    )
                redraw()
            if password_flow:
                win.show_all()
                win.present()
            entry.grab_focus()
            return False

        def worker():
            try:
                action()
            except (Exception, SystemExit) as exc:  # noqa: BLE001 - keep the menu open on action errors
                GLib.idle_add(complete, exc)
            else:
                GLib.idle_add(complete, None)

        threading.Thread(target=worker).start()

    def activate_target(obj, i=None):
        if busy or page_loading:
            return True
        if pages:
            if isinstance(obj, str) and obj in pages:
                if obj == "Workstation":
                    history.clear()
                enter(obj, obj != "Workstation")
                return
            if isinstance(obj, tuple) and obj[0] == "page-action":
                apply_choice(i, obj[1], next_page=obj[2])
                return
            if callable(obj):
                apply_choice(i, obj)
                return
            if isinstance(obj, tuple) and obj[0] == "adjust":
                import subprocess

                apply_choice(
                    i,
                    lambda: subprocess.run(
                        [str(Path.home() / ".local/bin/ws"), *obj[1].split()],
                        check=True,
                        timeout=5,
                    ),
                    True,
                )
                return
            if isinstance(obj, tuple) and obj[0] == "copy":
                import subprocess

                subprocess.run(["wl-copy"], check=False, input=obj[1], text=True)
                count.set_text("Copied")
                return
            result.append(obj)
            Gtk.main_quit()
            return
        if apply:
            apply_choice(i, lambda: apply(i))
            return
        result.append(i)
        Gtk.main_quit()

    def finish(i):
        if busy or page_loading:
            return True
        activate_target(items[i][2] if pages else None, i)

    def clear_rows():
        for child in body.get_children():
            if child in row_cache.values():
                body.remove(child)
            else:
                child.destroy()

    def _split_row(raw):
        text, _, hint = raw.partition("\t")
        symbol, sep, rest = text.partition("   ")
        if sep and len(symbol) <= 2:
            return symbol, rest, hint
        return "›", text, hint

    def _page_rows(page_name):
        if not pages or page_name not in pages:
            return []
        source = pages[page_name]
        if callable(source):
            return []
        data = source
        return data[0] if isinstance(data, tuple) else data

    def _quick_tile(glyph, text, target, icon="", is_active=False, shortcut=""):
        btn = Gtk.Button()
        btn.set_can_focus(False)
        ctx = btn.get_style_context()
        ctx.add_class("quick-tile")
        if is_active:
            ctx.add_class("active-chip")
        row = Gtk.Box(spacing=9)
        mark = None
        if icon:
            from appicons import launcher_icon

            key = (icon, 20)
            if key not in icons:
                icons[key] = launcher_icon(icon, 20, palette)
            if icons[key]:
                mark = Gtk.Image.new_from_pixbuf(icons[key])
        if mark is None:
            mark = label(glyph, "tile-glyph", 0.5)
            mark.set_size_request(18, -1)
        row.pack_start(mark, False, False, 0)
        txt = label(text, "tile-label")
        txt.set_ellipsize(Pango.EllipsizeMode.END)
        txt.set_max_width_chars(24)
        row.pack_start(txt, True, True, 0)
        if shortcut and "+" in shortcut:
            btn.set_tooltip_text(f"{text}   {shortcut}")
        if is_active:
            badge = label("●", "badge-green", 1)
            row.pack_end(badge, False, False, 0)
        elif shortcut and "+" in shortcut and len(shortcut) <= 14:
            cap = label(shortcut, "keycap", 1)
            row.pack_end(cap, False, False, 0)
        btn.add(row)
        btn.connect("clicked", lambda _b, t=target: activate_target(t))
        return btn

    def _make_card(spacing=8):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
        card.set_name("info-card")
        return card

    def _kicker(text):
        lbl = label(text.upper(), "section-kicker")
        return lbl

    def redraw_desk_preview():
        preview_box = desk_state.get("preview")
        if preview_box is None or not matches:
            return
        for child in preview_box.get_children():
            child.destroy()
        idx = matches[pos]
        raw, _icon, target = items[idx][:3]
        symbol, section_title, shortcut = _split_row(raw)
        key = target if isinstance(target, str) else section_title
        meta_sub, meta_desc = SECTION_META.get(
            key, ("Quick section", "Open to browse available actions.")
        )
        # Hero header inside right pane
        hero = Gtk.Box(spacing=14)
        hero_icon = label(symbol, "hero-icon", 0.5)
        hero_icon.set_valign(Gtk.Align.CENTER)
        hero_icon.set_size_request(46, 46)
        hero.pack_start(hero_icon, False, False, 0)
        hero_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        hero_text.set_valign(Gtk.Align.CENTER)
        hero_text.pack_start(label(section_title, "hero-title"), False, False, 0)
        desc_lbl = label(meta_desc, "hero-desc")
        desc_lbl.set_line_wrap(True)
        hero_text.pack_start(desc_lbl, False, False, 0)
        hero.pack_start(hero_text, True, True, 0)
        if shortcut and "+" in shortcut:
            hero.pack_end(_keycap_strip(shortcut), False, False, 0)
        preview_box.pack_start(hero, False, False, 0)

        hdiv = Gtk.Box()
        hdiv.set_name("desk-hdivider")
        hdiv.set_size_request(-1, 1)
        preview_box.pack_start(hdiv, False, False, 0)

        # Live contextual content per section
        if key == "Appearance":
            from fonts import current, current_size

            card = _make_card(10)
            top_row = Gtk.Box(spacing=12)
            theme_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            theme_box.pack_start(label("ACTIVE THEME", "section-kicker"), False, False, 0)
            theme_box.pack_start(label(_read_theme_name(), "stat-value"), False, False, 0)
            top_row.pack_start(theme_box, True, True, 0)
            font_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            font_box.pack_start(label("TYPOGRAPHY", "section-kicker", 1), False, False, 0)
            font_box.pack_start(
                label(f"{current()} · {current_size()}pt", "stat-accent", 1),
                False,
                False,
                0,
            )
            top_row.pack_end(font_box, False, False, 0)
            card.pack_start(top_row, False, False, 0)
            card.pack_start(_make_swatch_bar(palette), False, False, 0)
            preview_box.pack_start(card, False, False, 0)
        elif key == "System":
            stats = _read_system_stats()
            card = _make_card(10)
            top_grid = Gtk.Grid(column_spacing=18, row_spacing=4)
            top_grid.set_column_homogeneous(True)
            for col, (lbl, val) in enumerate(
                [
                    ("OS", stats["os"]),
                    ("UPTIME", stats["uptime"]),
                    ("HOST", stats["host"]),
                ]
            ):
                cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
                cell.pack_start(label(lbl, "section-kicker"), False, False, 0)
                v = label(val, "stat-accent" if col == 1 else "tile-label")
                v.set_ellipsize(Pango.EllipsizeMode.END)
                cell.pack_start(v, False, False, 0)
                top_grid.attach(cell, col, 0, 1, 1)
            card.pack_start(top_grid, False, False, 0)
            meters = Gtk.Grid(column_spacing=16, row_spacing=5)
            meters.set_column_homogeneous(True)
            ram_hdr = Gtk.Box()
            ram_hdr.pack_start(label("MEMORY", "section-kicker"), True, True, 0)
            ram_hdr.pack_end(label(stats["ram_text"], "hint", 1), False, False, 0)
            meters.attach(ram_hdr, 0, 0, 1, 1)
            meters.attach(
                _make_meter(
                    stats["ram_pct"],
                    palette.get("accent", "#8aa070"),
                    palette.get("muted", "#666666"),
                ),
                0,
                1,
                1,
                1,
            )
            dsk_hdr = Gtk.Box()
            dsk_hdr.pack_start(label("STORAGE", "section-kicker"), True, True, 0)
            dsk_hdr.pack_end(label(stats["disk_text"], "hint", 1), False, False, 0)
            meters.attach(dsk_hdr, 1, 0, 1, 1)
            meters.attach(
                _make_meter(
                    stats["disk_pct"],
                    palette.get("secondary", palette["accent"]),
                    palette.get("muted", "#666666"),
                ),
                1,
                1,
                1,
                1,
            )
            card.pack_start(meters, False, False, 0)
            preview_box.pack_start(card, False, False, 0)
        elif key == "Power":
            bat = _read_battery()
            power_rows = _page_rows("Power")
            active_profile = next(
                (
                    _split_row(r[0])[1].removesuffix(" · Active")
                    for r in power_rows
                    if _split_row(r[0])[2] == "Active" or _split_row(r[0])[1].endswith(" · Active")
                ),
                "Balanced",
            )
            card = _make_card(8)
            head = Gtk.Box(spacing=12)
            left_info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            left_info.pack_start(
                label("BATTERY" if bat else "POWER MODE", "section-kicker"),
                False,
                False,
                0,
            )
            if bat:
                pct_color = (
                    palette.get("red", palette["accent"])
                    if bat["pct"] <= 20 and not bat["plugged"]
                    else palette.get("green", palette["accent"])
                    if bat["plugged"]
                    else palette["accent"]
                )
                left_info.pack_start(
                    label(
                        f"{bat['pct']}%  ·  {'Plugged in' if bat['plugged'] else bat['status']}",
                        "stat-value",
                    ),
                    False,
                    False,
                    0,
                )
            else:
                left_info.pack_start(label("AC Power", "stat-value"), False, False, 0)
                pct_color = palette["accent"]
            head.pack_start(left_info, True, True, 0)
            prof_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            prof_box.pack_start(label("PROFILE", "section-kicker", 1), False, False, 0)
            prof_box.pack_start(label(active_profile, "stat-accent", 1), False, False, 0)
            head.pack_end(prof_box, False, False, 0)
            card.pack_start(head, False, False, 0)
            if bat:
                card.pack_start(
                    _make_meter(
                        bat["pct"] / 100.0,
                        pct_color,
                        palette.get("muted", "#666666"),
                        height=8,
                    ),
                    False,
                    False,
                    0,
                )
            preview_box.pack_start(card, False, False, 0)
        elif key == "Applications":
            all_apps = _page_rows("Applications")
            web_count = sum(
                1
                for r in all_apps
                if isinstance(r[2], tuple) and r[2][0] == "web"
            )
            tool_count = len(_page_rows("Terminal tools"))
            desk_count = max(0, len(all_apps) - web_count)
            card = _make_card(6)
            stat_row = Gtk.Grid(column_spacing=12)
            stat_row.set_column_homogeneous(True)
            for col, (lbl, num) in enumerate(
                [
                    ("DESKTOP APPS", str(desk_count)),
                    ("WEB APPS", str(web_count)),
                    ("CLI TOOLS", str(tool_count)),
                ]
            ):
                cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
                cell.pack_start(label(lbl, "section-kicker"), False, False, 0)
                cell.pack_start(label(num, "stat-value"), False, False, 0)
                stat_row.attach(cell, col, 0, 1, 1)
            card.pack_start(stat_row, False, False, 0)
            preview_box.pack_start(card, False, False, 0)
        elif key == "Music":
            card = _make_card(4)
            card.pack_start(label("SPOTIFY STATUS", "section-kicker"), False, False, 0)
            status_line = music_status["text"] or "Ready · Open Spotify or press play to resume"
            st_lbl = label(status_line, "stat-accent" if music_status["text"] else "tile-label")
            st_lbl.set_ellipsize(Pango.EllipsizeMode.END)
            card.pack_start(st_lbl, False, False, 0)
            preview_box.pack_start(card, False, False, 0)
        elif key == "Settings":
            bat = _read_battery()
            card = _make_card(6)
            stat_row = Gtk.Grid(column_spacing=12)
            stat_row.set_column_homogeneous(True)
            for col, (lbl, val) in enumerate(
                [
                    ("THEME", _read_theme_name()),
                    ("POWER", f"{bat['pct']}%" if bat else "AC"),
                    ("MODE", "Light" if palette.get("light") else "Dark"),
                ]
            ):
                cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
                cell.pack_start(label(lbl, "section-kicker"), False, False, 0)
                v = label(val, "stat-accent" if col == 0 else "tile-label")
                v.set_ellipsize(Pango.EllipsizeMode.END)
                cell.pack_start(v, False, False, 0)
                stat_row.attach(cell, col, 0, 1, 1)
            card.pack_start(stat_row, False, False, 0)
            preview_box.pack_start(card, False, False, 0)

        # Quick-launch items grid pulled live from the selected page
        sub_rows = _page_rows(key)
        if sub_rows:
            preview_box.pack_start(
                _kicker(
                    "Featured"
                    if key == "Applications"
                    else "Quick actions"
                ),
                False,
                False,
                0,
            )
            max_items = 6 if key in ("Applications", "Terminal tools", "Settings", "Capture & share", "Power") else 6
            grid = Gtk.Grid(column_spacing=8, row_spacing=8)
            grid.set_column_homogeneous(True)
            shown = sub_rows[:max_items]
            for j, srow in enumerate(shown):
                s_glyph, s_text, s_hint = _split_row(srow[0])
                s_icon = srow[1] if len(srow) > 1 else ""
                s_target = srow[2] if len(srow) > 2 else None
                tile = _quick_tile(
                    s_glyph,
                    s_text,
                    s_target,
                    icon=s_icon if not s_icon.startswith("/") else "",
                    is_active=(s_hint == "Active" or s_text.endswith(" · Active")),
                    shortcut=s_hint,
                )
                grid.attach(tile, j % 2, j // 2, 1, 1)
            preview_box.pack_start(grid, False, False, 0)

        # Bottom action strip with clean open button and navigation cues
        preview_box.pack_start(Gtk.Box(), True, True, 0)
        fdiv = Gtk.Box()
        fdiv.set_name("desk-hdivider")
        fdiv.set_size_request(-1, 1)
        preview_box.pack_start(fdiv, False, False, 0)
        footer = Gtk.Box(spacing=10)
        cues = label("↑↓ Navigate   → Open   ↵ Select   Esc Close", "footer-hint")
        footer.pack_start(cues, True, True, 0)
        open_btn = Gtk.Button(label=f"Open {section_title}  →")
        open_btn.set_can_focus(False)
        open_btn.get_style_context().add_class("open-link")
        open_btn.connect("clicked", lambda _b, k=idx: finish(k))
        footer.pack_end(open_btn, False, False, 0)
        preview_box.pack_start(footer, False, False, 0)
        preview_box.show_all()

    def redraw():
        desk_state["preview"] = None
        clear_rows()
        wallpaper_grid = title == "Wallpapers"
        columns = 4 if monitor.width >= 1000 else 3
        grid = None
        if wallpaper_grid:
            grid = Gtk.Grid(column_spacing=8, row_spacing=8)
            grid.set_column_homogeneous(True)
            body.add(grid)

        def add_button(button, index):
            if grid is None:
                body.add(button)
            else:
                grid.attach(
                    button,
                    (index - offset) % columns,
                    (index - offset) // columns,
                    1,
                    1,
                )

        count.set_text(f"{pos + 1} / {len(matches)}" if matches else "0 results")
        if wallpaper_grid and matches:
            count.set_text(
                f"{offset + 1}–{min(offset + limit, len(matches))} / {len(matches)} · Scroll for more"
            )
        start = offset
        if not matches:
            empty = (
                "No minimized windows"
                if title == "Minimized windows" and not items
                else "No matches"
            )
            if title == "Install APT" and not entry.get_text().strip():
                empty = "Type a package name"
            if title == "Install Snap":
                empty = "Type the exact Snap name"
            if title == "Plugins":
                empty = "No plugins installed yet"
            if not items and title.startswith(("Remove", "Update")):
                empty = "Nothing installed"
            body.add(label("  " + empty, "hint"))
        for n in range(start, min(start + limit, len(matches))):
            i = matches[n]
            cacheable = not wallpaper_grid and (
                title != "Workstation" or bool(entry.get_text().strip())
            )
            if cacheable and i in row_cache:
                btn = row_cache[i]
                style = btn.get_style_context()
                (style.add_class if n == pos else style.remove_class)("active")
                add_button(btn, n)
                continue
            raw, icon = items[i][:2]
            text, _, hint = raw.partition("\t")
            if wallpaper_grid and hint:
                text += " ✓" if hint == "Active" else ""
                hint = ""
            btn = Gtk.Button()
            btn.set_can_focus(False)
            row = Gtk.Box(
                orientation=Gtk.Orientation.VERTICAL
                if wallpaper_grid
                else Gtk.Orientation.HORIZONTAL,
                spacing=6 if wallpaper_grid else 12,
            )
            if wallpaper_grid:
                btn.set_size_request(preview + 20, 137)
            if n == pos:
                btn.get_style_context().add_class("active")
            symbol, sep, rest = text.partition("   ")
            app_art = pages and icon and not icon.startswith("/") and title != "Themes"
            if sep and len(symbol) <= 2:
                text = rest
            if sep and len(symbol) <= 2 and not app_art:
                mark = label(symbol, "glyph", 0.5)
            elif applications or app_art or (
                pages
                and (
                    items[i][2] == "lazydocker"
                    or hasattr(items[i][2], "get_icon")
                    or isinstance(items[i][2], tuple)
                    and items[i][2][0] == "web"
                    or isinstance(items[i][2], tuple)
                    and items[i][2][0] == "tool"
                )
            ):
                from appicons import launcher_icon

                icon_size = 20 if applications or app_art else preview
                key = (icon, icon_size)
                if key not in icons:
                    icons[key] = launcher_icon(icon, icon_size, palette) if icon else None
                pix = icons[key]
                if pix:
                    mark = Gtk.Image.new_from_pixbuf(pix)
                else:
                    mark = label("", "glyph", 0.5)
                    mark.set_markup(
                        '<span size="16000">'
                        + GLib.markup_escape_text(text[:1].upper())
                        + "</span>"
                    )
            elif icon:
                if icon.startswith("/"):
                    from gi.repository import GdkPixbuf

                    try:
                        cache_key = (icon, preview)
                        if cache_key not in icons:
                            icons[cache_key] = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                                icon,
                                preview,
                                90 if wallpaper_grid else min(78, preview),
                                True,
                            )
                        mark = Gtk.Image.new_from_pixbuf(icons[cache_key])
                    except GLib.Error:
                        mark = label("◆", "glyph", 0.5)
                else:
                    theme = Gtk.IconTheme.get_default()
                    key = next(
                        (v for v in icon.split() if theme.has_icon(v)),
                        "application-x-executable",
                    )
                    mark = Gtk.Image.new_from_icon_name(key, Gtk.IconSize.MENU)
                    mark.set_pixel_size(preview)
            else:
                mark = label("›", "glyph", 0.5)
            section_summary = None
            if title == "Workstation":
                section_key = items[i][2] if isinstance(items[i][2], str) else text
                section_summary = SECTION_META.get(section_key, ("", ""))[0]
            icon_tiles = bool(pages) and title not in ("Themes", "Wallpapers")
            if icon_tiles:
                tile = Gtk.EventBox()
                tile.set_name("app-icon-tile")
                tile.set_size_request(28, 28)
                tile.set_halign(Gtk.Align.CENTER)
                tile.set_valign(Gtk.Align.CENTER)
                mark.set_size_request(20, 20)
                tile.add(mark)
                mark = tile
            else:
                mark.set_size_request(max(preview, 24), 90 if wallpaper_grid else -1)
            row.pack_start(mark, False, False, 0)
            desc = label(text, "description")
            if pages and isinstance(items[i][2], tuple) and items[i][2][0] == "manage":
                btn.set_tooltip_text(text)
            if title == "Apply font" and callable(items[i][2]):
                attrs = Pango.AttrList()
                attrs.insert(Pango.attr_family_new(text))
                desc.set_attributes(attrs)
            desc.set_ellipsize(Pango.EllipsizeMode.END)
            desc.set_max_width_chars(24 if wallpaper_grid else 33)
            if applications or wallpaper_grid:
                btn.set_tooltip_text(text)
            if title == "Workstation":
                text_stack = Gtk.Box(
                    orientation=Gtk.Orientation.VERTICAL, spacing=0
                )
                text_stack.pack_start(desc, False, False, 0)
                if section_summary:
                    text_stack.pack_start(
                        label(section_summary, "nav-sub"), False, False, 0
                    )
                row.pack_start(text_stack, True, True, 0)
            else:
                row.pack_start(desc, True, True, 0)
            trailing_arrow = (
                pages
                and title != "Workstation"
                and isinstance(items[i][2], str)
                and items[i][2] in pages
            )
            if title in ("Ubuntu apps", "APT", "Snap", "Flatpak") and isinstance(
                items[i][2], tuple
            ):
                hint = "Remove"
            if title == "Workstation":
                section_key = items[i][2] if isinstance(items[i][2], str) else text
                hint = hint or SECTION_SHORTCUTS.get(section_key) or "↵"
            if trailing_arrow:
                row.pack_end(label("›", "row-arrow", 1), False, False, 0)
            if hint:
                hint_label = label(
                    hint,
                    "keycap" if "+" in hint else "hint",
                    1,
                )
                hint_label.set_max_width_chars(24 if applications else 32)
                hint_label.set_ellipsize(Pango.EllipsizeMode.END)
                row.pack_end(hint_label, False, False, 0)
            btn.add(row)
            btn.connect("clicked", lambda _b, k=i: finish(k))
            if cacheable:
                if len(row_cache) >= 48:
                    row_cache.pop(next(iter(row_cache)))
                row_cache[i] = btn
            add_button(btn, n)
        body.show_all()

    def filter_rows(_entry):
        nonlocal pos, offset, remainder, page_animation
        # Search responds at full opacity as soon as the user starts typing.
        if page_animation:
            body.remove_tick_callback(page_animation)
            page_animation = 0
            body.set_opacity(1)
        offset = 0
        remainder = 0.0
        if title == "Workstation":
            from answers import answer

            value = answer(entry.get_text())
            if value is not None:
                count.set_text("Result")
                matches.clear()
                desk_state["preview"] = None
                clear_rows()
                card = _make_card(4)
                card.set_name("answer-card")
                card.pack_start(label("INSTANT ANSWER", "section-kicker"), False, False, 0)
                card.pack_start(label(value[:56], "answer-value"), False, False, 0)
                card.pack_start(label("Press Enter to copy to clipboard", "hint"), False, False, 0)
                body.set_size_request(-1, -1)
                panel.set_margin_bottom(0)
                body.add(card)
                body.show_all()
                return
        words = entry.get_text().casefold().replace("+", " ").split()
        if title == "Install Snap":
            import re

            ident = entry.get_text().strip()
            items[:] = (
                [(ident + "\tInstall", "", ("manage", "Snap", "Install", ident))]
                if re.fullmatch("[a-z0-9][a-z0-9-]{0,38}[a-z0-9]", ident)
                else []
            )
            row_cache.clear()
            matches[:] = list(range(len(items)))
        elif title == "Install APT":
            query = entry.get_text().strip().casefold()
            if not query:
                matches[:] = []
            else:
                hits = [i for i, row in enumerate(items) if query in row[2][-1]]
                matches[:] = sorted(
                    hits, key=lambda i: not items[i][2][-1].startswith(query)
                )
        elif words and title not in (
            "Workstation",
            "Applications",
            "Shortcuts",
        ):
            matches[:] = menu_matches(items, words)
        elif applications or (pages and words and title != "Shortcuts"):
            matches[:] = app_matches(items, words)
        else:
            matches[:] = [
                i
                for i, item in enumerate(items)
                if all(w in item[0].casefold() for w in words)
            ]
            if words:
                matches.sort(
                    key=lambda i: (
                        not items[i][0].casefold().split("   ")[-1].startswith(words[0])
                    )
                )
        if not words and visible is not None:
            del matches[visible:]
        if pages and title not in (
            "Themes",
            "Wallpapers",
            "Shortcuts",
            "Quicklinks",
        ):
            # Keep the search field steady while shrinking the painted panel.
            if title == "Workstation" and not words:
                body.set_size_request(-1, -1)
                panel.set_margin_bottom(0)
            else:
                rows = max(1, min(limit, len(matches)))
                stride = 44 if applications else 46
                height = rows * stride
                reserved = min(limit, 9) * stride
                body.set_size_request(-1, height)
                panel.set_margin_bottom(max(0, reserved - height))
        pos = 0
        redraw()

    def move(step):
        nonlocal pos, offset
        if matches:
            pos = (pos + step) % len(matches)
            start = offset
            if title == "Wallpapers":
                offset = (pos // limit) * limit
                redraw()
                return True
            offset = max(pos + 1 - limit, min(offset, pos))
            if start != offset:
                redraw()
            else:
                count.set_text(f"{pos + 1} / {len(matches)}")
                for index, button in enumerate(body.get_children(), start):
                    style = button.get_style_context()
                    (style.add_class if index == pos else style.remove_class)("active")
        return True

    def key(_w, event):
        if event.state & (Gdk.ModifierType.SUPER_MASK | Gdk.ModifierType.MOD4_MASK):
            return True
        k = Gdk.keyval_name(event.keyval)
        if (
            title == "Themes"
            and matches
            and k
            and k.lower() == "p"
            and event.state & Gdk.ModifierType.CONTROL_MASK
        ):
            import subprocess

            args = ["--preview", items[matches[pos]][0].partition("\t")[0]]
            subprocess.Popen([str(Path.home() / ".local/bin/ws-saver"), *args])
            return True
        if title == "Workstation" and k in ("Return", "KP_Enter"):
            from answers import answer

            value = answer(entry.get_text())
            if value is not None:
                import subprocess

                subprocess.run(["wl-copy"], check=False, input=value, text=True)
                Gtk.main_quit()
                return True
        if pages and (
            k == "Escape"
            or (k == "BackSpace" and not entry.get_text())
            or (k == "Left" and event.state & Gdk.ModifierType.MOD1_MASK)
        ):
            return back()
        if k == "BackSpace" and not entry.get_text() and title != "Workstation":
            import os

            os.execl(str(Path.home() / ".local/bin/ws"), "ws")
        if k == "Escape":
            Gtk.main_quit()
            return True
        if title == "Workstation" and not entry.get_text() and k in ("Up", "Down"):
            return move(-1 if k == "Up" else 1)
        if title == "Wallpapers" and not event.state & Gdk.ModifierType.MOD1_MASK:
            columns = 4 if monitor.width >= 1000 else 3
            if k in ("Left", "Right", "Up", "Down"):
                return move(
                    {"Left": -1, "Right": 1, "Up": -columns, "Down": columns}[k]
                )
        if pages and k == "Right" and not entry.get_text() and matches:
            target = items[matches[pos]][2]
            if isinstance(target, str) and target in pages:
                finish(matches[pos])
                return True
        if pages and k == "Left" and not entry.get_text() and title != "Workstation":
            return back()
        if k == "Home" and not entry.get_text():
            return move(-pos)
        if k == "End" and not entry.get_text():
            return move(len(matches) - pos - 1)
        if k in ("Down", "Tab"):
            return move(1)
        if k in ("Up", "ISO_Left_Tab"):
            return move(-1)
        if k == "Page_Down":
            return move(limit)
        if k == "Page_Up":
            return move(-limit)
        if k in ("Return", "KP_Enter") and matches:
            finish(matches[pos])
            return True
        return False

    def scroll(_w, event):
        nonlocal offset, pos, remainder
        if event.direction == Gdk.ScrollDirection.SMOOTH:
            delta = event.get_scroll_deltas()[2]
            if not delta:
                remainder = 0.0
                return False
            if delta * remainder < 0:
                remainder = 0.0
            remainder += delta
            steps = int(remainder)
            remainder -= steps
        elif event.direction in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.DOWN):
            steps = 1 if event.direction == Gdk.ScrollDirection.DOWN else -1
        else:
            return False
        stride = (4 if monitor.width >= 1000 else 3) if title == "Wallpapers" else 1
        target = max(0, min(max(0, len(matches) - limit), offset + steps * stride))
        if target != offset:
            pos = min(len(matches) - 1, pos + target - offset)
            offset = target
            redraw()
        return True

    win.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
    win.connect("scroll-event", scroll)
    win.connect("key-press-event", key)
    entry.connect("changed", filter_rows)
    if pages:
        enter(title, False, initial)
    elif initial:
        entry.set_text(initial)
    else:
        filter_rows(entry)
    # Retire menus built from old files when the workstation is updated.
    watched = [
        Path(__file__),
        Path.home() / ".config/workstation/pages.py",
        Path.home() / ".config/workstation/appicons.py",
        Path.home() / ".config/workstation/hibernation.py",
        Path.home() / ".config/workstation/controls.py",
        Path.home() / ".config/workstation/apps.json",
        Path.home() / ".config/workstation/terminal-tools.json",
        Path.home() / ".local/share/applications",
        Path("/usr/share/applications"),
        Path.home() / ".local/bin/ws-center",
        Path.home() / ".config/sway/config",
        Path.home() / ".local/share/workstation/plugins/installed.json",
    ]
    versions = [p.stat().st_mtime_ns if p.exists() else 0 for p in watched]

    def updated():
        if not busy and any(
            (p.stat().st_mtime_ns if p.exists() else 0) != version
            for p, version in zip(watched, versions)
        ):
            Gtk.main_quit()
            return False
        return True

    update_watch = GLib.timeout_add_seconds(1, updated)
    def activate_menu():
        timestamp = Gdk.CURRENT_TIME
        window = win.get_window()
        if window is not None and "X11" in type(Gdk.Display.get_default()).__name__:
            try:
                gi.require_version("GdkX11", "3.0")
                from gi.repository import GdkX11
                timestamp = GdkX11.x11_get_server_time(window)
            except (ImportError, ValueError, AttributeError):
                pass
        win.present_with_time(timestamp)
        entry.grab_focus()
        return False

    win.show_all()
    GLib.idle_add(activate_menu)
    entry.grab_focus()
    entry.set_position(-1)
    if channel is not None:

        def switch_page(fd, condition):
            for name in os.read(fd, 4096).decode().splitlines():
                if not busy and name in pages and name != title:
                    if name == "Workstation":
                        history.clear()
                    enter(name, name != "Workstation")
            activate_menu()
            return True

        watch = GLib.io_add_watch(
            channel, GLib.PRIORITY_DEFAULT, GLib.IO_IN, switch_page
        )
    try:
        Gtk.main()
    finally:
        desk_state["preview"] = None
        if cleanup:
            cleanup()
        if GLib.MainContext.default().find_source_by_id(update_watch):
            GLib.source_remove(update_watch)
        if channel is not None:
            GLib.source_remove(watch)
            os.close(channel)
            lock = SESSION_LOCKS.pop(channel, None)
            if lock is not None:
                os.close(lock)
        win.destroy()
        # Complete layer-surface destruction before another selector requests input.
        display = Gdk.Display.get_default()
        if display:
            display.sync()
    if not result:
        sys.exit(0)
    return result[0]
