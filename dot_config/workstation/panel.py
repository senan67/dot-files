"""Small, transient Wayland chooser. Visible rows track filter results."""

import errno
import json
import os
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, Pango
from gi.repository import GtkLayerShell as Layer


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
    if any(row[0] < 5 for row in ranked):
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
    Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
    win = Gtk.Window()
    Layer.init_for_window(win)
    Layer.set_namespace(win, "workstation-menu")
    Layer.set_exclusive_zone(win, -1)  # Cover the space reserved by the bar and dock.
    Layer.set_layer(win, Layer.Layer.OVERLAY)
    Layer.set_keyboard_mode(win, Layer.KeyboardMode.EXCLUSIVE)
    for edge in (Layer.Edge.LEFT, Layer.Edge.RIGHT, Layer.Edge.TOP, Layer.Edge.BOTTOM):
        Layer.set_anchor(win, edge, True)
    win.set_visual(win.get_screen().get_rgba_visual())
    win.set_name("overlay")
    css = Gtk.CssProvider()
    palette = {}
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
        from fonts import current, current_size

        family = current()
        css.load_from_data(
            f"""
        #overlay, #overlay > eventbox {{ background: transparent; box-shadow: none; }}
        #panel {{background: {bg}; border:2px solid {accent};padding:9px;}}
        #panel * {{transition:none; border-radius:0; font: {current_size()}pt "{family}", "JetBrainsMono Nerd Font";color:{fg};}}
        #panel entry {{background:{surface};padding:7px 10px; border:0; border-radius:0;box-shadow:none;caret-color:{accent};}}
        #panel button {{background:transparent;padding:7px 13px;min-height:25px;box-shadow:none;border:0;border-radius:0;}}
        #panel button.active {{background:{surface};box-shadow:inset 3px 0 {accent};}}
        #panel #glyph, #panel #caption {{color:{accent};}}
        #panel.workstation {{padding:16px; border:1px solid {accent};}}
        #panel.workstation button:hover {{background:alpha({accent},0.12);}}
        #panel.workstation button.active {{background:{surface};box-shadow:inset 3px 0 {accent};}}
        #panel.workstation #keycap {{color:{fg};background:alpha({accent},0.10);padding:1px 7px;border-radius:0;}}
        #panel.workstation entry image {{color:{muted};}}
        #panel.workstation #glyph {{font-family:"JetBrainsMono Nerd Font";font-size: 20px;}}
        #panel.workstation #caption {{font-weight:bold;}}
        #panel.workstation entry {{padding:10px 14px;}}
        #panel.workstation button {{padding:9px 12px;min-height:26px;}}
        #panel #hint {{color:{muted};}}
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
        return widget

    top = Gtk.Box(spacing=10)
    top.set_margin_start(10)
    top.set_margin_end(10)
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
        else "Search apps, actions or = calculation…"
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
    body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
    panel.add(body)
    monitor = Gdk.Display.get_default().get_monitor(0).get_workarea()
    preview = 22
    row_height = {"Wallpaper": 92, "Themes": 92}.get(title, 42)
    if title in ("Themes", "Wallpaper"):
        preview = 128
    limit = min(
        7 if title == "Wallpaper" else 9, max(3, (monitor.height - 170) // row_height)
    )
    if title in ("Themes", "Wallpaper"):
        limit = min(6, max(1, (monitor.height - 210) // 96))
    width = (
        560
        if title in ("Themes", "Wallpaper")
        else 620
        if title == "Shortcuts"
        else 536
    )
    panel.set_size_request(min(width, monitor.width - 32), -1)
    if title in ("Themes", "Wallpaper"):
        body.set_size_request(-1, limit * 92)
    history = []
    applications = False

    def enter(name, remember=True, query="", selected=0, scroll_pos=0):
        nonlocal title, items, visible, limit, applications, preview
        nonlocal pos, offset
        if remember:
            history.append((title, entry.get_text(), pos, offset))
        row_cache.clear()
        title = name
        items, visible = pages[name]() if callable(pages[name]) else pages[name]
        caption.set_text(name)
        main_menu = name == "Workstation"
        gallery = name in ("Themes", "Wallpapers")
        section = name not in (
            "Applications",
            "Themes",
            "Wallpapers",
            "Shortcuts",
            "Help",
            "Quicklinks",
        )
        style = panel.get_style_context()
        (style.add_class if section else style.remove_class)("workstation")
        panel.set_spacing(10 if section else 6)
        body.set_spacing(2 if section else 1)
        back_button.set_visible(bool(history) or name != "Workstation")
        applications = name == "Applications"
        limit = min(9, max(3, (monitor.height - 160) // 48))
        if section:
            limit = min(10, max(1, (monitor.height - 175) // 46))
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
        width = (
            min(1060, monitor.width - 50)
            if name == "Wallpapers"
            else 600
            if section
            else 560
            if gallery
            else 600
            if applications
            else 680
            if name == "Shortcuts"
            else 536
        )
        panel.set_size_request(min(width, monitor.width - 36), -1)
        entry.set_placeholder_text(
            "Search apps, tools and settings…"
            if main_menu
            else "Search themes…  Ctrl+P previews ASCII"
            if name == "Themes"
            else "Search backgrounds…"
            if name == "Wallpapers"
            else "Search " + title.lower() + "…"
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
        count.set_text("Updating…" if adjust else "Applying…")
        entry.set_editable(False)

        def complete(error):
            nonlocal busy
            busy = False
            entry.set_editable(True)
            if error is not None:
                count.set_text(
                    "No active player"
                    if adjust and title in ("Music", "Playback controls")
                    else "Could not apply"
                )
                count.set_tooltip_text(str(error))
            elif next_page:
                enter(next_page)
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

    def finish(i):
        if busy:
            return True
        if pages:
            obj = items[i][2]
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

    def clear_rows():
        for child in body.get_children():
            if child in row_cache.values():
                body.remove(child)
            else:
                child.destroy()

    def redraw():
        clear_rows()
        wallpaper_grid = title == "Wallpapers"
        columns = 4 if monitor.width >= 1000 else 3
        grid = None
        if wallpaper_grid:
            grid = Gtk.Grid(column_spacing=6, row_spacing=6)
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

        if title == "Workstation" and not entry.get_text():
            theme_file = Path.home() / ".local/state/workstation/current-theme"
            count.set_text(
                theme_file.read_text().strip() if theme_file.is_file() else "Desktop"
            )
        else:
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
            if (
                title == "Workstation"
                and not entry.get_text()
                and n in (3, 6, 9)
                and n != start
            ):
                btn.set_margin_top(7)
            row = Gtk.Box(
                orientation=Gtk.Orientation.VERTICAL
                if wallpaper_grid
                else Gtk.Orientation.HORIZONTAL,
                spacing=6 if wallpaper_grid else 16 if title == "Workstation" else 12,
            )
            if wallpaper_grid:
                btn.set_size_request(preview + 20, 137)
            if n == pos:
                btn.get_style_context().add_class("active")
            symbol, sep, rest = text.partition("   ")
            if sep and len(symbol) <= 2:
                mark = label(symbol, "glyph", 0.5)
                text = rest
            elif applications or (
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

                key = (icon, preview)
                if key not in icons:
                    icons[key] = launcher_icon(icon, preview, palette) if icon else None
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
            desc.set_max_width_chars(
                24 if wallpaper_grid else 42 if applications else 33
            )
            if applications or wallpaper_grid:
                btn.set_tooltip_text(text)
            row.pack_start(desc, True, True, 0)
            if (
                pages
                and title != "Workstation"
                and isinstance(items[i][2], str)
                and items[i][2] in pages
            ):
                hint = (hint + "  " if hint else "") + "›"
            if title in ("Ubuntu apps", "APT", "Snap", "Flatpak") and isinstance(
                items[i][2], tuple
            ):
                hint = "Remove"
            if title == "Workstation" and not entry.get_text().strip():
                hint = hint or "›"
            if hint:
                if applications:
                    hint = (
                        hint.replace("Super", "◆")
                        .replace("Shift", "⇧")
                        .replace("Alt", "⌥")
                        .replace("Ctrl", "⌃")
                        .replace("Enter", "↵")
                    )
                hint_label = label(
                    hint,
                    "keycap" if pages and "+" in hint and not applications else "hint",
                    1,
                )
                hint_label.set_max_width_chars(16 if applications else 32)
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
        nonlocal pos, offset, remainder
        offset = 0
        remainder = 0.0
        if title == "Workstation":
            from answers import answer

            value = answer(entry.get_text())
            if value is not None:
                count.set_text("Result")
                matches.clear()
                clear_rows()
                body.add(label("  " + value[:42] + "   ↵ Copy", "caption"))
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
            "Help",
        ):
            matches[:] = menu_matches(items, words)
        elif applications or (pages and words and title not in ("Shortcuts", "Help")):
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
            "Help",
            "Quicklinks",
        ):
            # Keep the search field steady while shrinking the painted panel.
            rows = max(1, min(limit, len(matches)))
            stride = 41 if applications else 46
            gap = (
                0
                if applications or words or title != "Workstation"
                else 7 * ((rows - 1) // 3)
            )
            height = rows * stride - (1 if applications else 2) + gap
            body.set_size_request(-1, height)
            reserved = (
                limit * stride
                - (1 if applications else 2)
                + (0 if applications else 7 * ((limit - 1) // 3))
            )
            panel.set_margin_bottom(reserved - height)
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
                if title != "Workstation" or entry.get_text():
                    count.set_text(f"{pos + 1} / {len(matches)}")
                for index, button in enumerate(body.get_children(), start):
                    style = button.get_style_context()
                    (style.add_class if index == pos else style.remove_class)("active")
        return True

    def key(_w, event):
        if busy:
            return True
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
        if busy:
            return True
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
        Path.home() / ".config/workstation/apps.json",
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
    win.show_all()
    entry.grab_focus()
    entry.set_position(-1)
    if channel is not None:

        def switch_page(fd, condition):
            for name in os.read(fd, 4096).decode().splitlines():
                if not busy and name in pages and name != title:
                    if name == "Workstation":
                        history.clear()
                    enter(name, name != "Workstation")
            return True

        watch = GLib.io_add_watch(
            channel, GLib.PRIORITY_DEFAULT, GLib.IO_IN, switch_page
        )
    try:
        Gtk.main()
    finally:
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
