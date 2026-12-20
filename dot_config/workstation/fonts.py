"""Desktop font and point-size preferences shared by menus, apps and themes."""

import json
import math
import os
import re
import signal
import subprocess as sp
import tempfile
from pathlib import Path

DEFAULT = "JetBrainsMono Nerd Font"
STATE = Path.home() / ".local/state/workstation/font"
CONFIG = Path.home() / ".config"
FILES = (
    "ghostty/config",
    "sway/config",
    "waybar/style.css",
    "swaync/style.css",
    "swayosd/style.css",
    "gtk-3.0/settings.ini",
    "gtk-4.0/settings.ini",
    "fuzzel/fuzzel.ini",
    "gtklock/style.css",
    "swaylock/config",
    "fontconfig/conf.d/55-workstation.conf",
    "qt5ct/qt5ct.conf",
    "qt6ct/qt6ct.conf",
    "Code/User/settings.json",
)


def valid(name):
    return bool(re.fullmatch(r"[\w][\w .+-]{0,85}", name))


def current():
    try:
        value = STATE.read_text().strip()
    except OSError:
        return DEFAULT
    return value if valid(value) else DEFAULT


def current_size():
    try:
        size = int(STATE.with_name("font-size").read_text().strip())
        return size if 8 <= size <= 32 else 13
    except (OSError, ValueError):
        return 13


def families():
    names = sp.check_output(
        ["fc-list", "-f", "%{family[0]}\\n"], text=True
    ).splitlines()
    return sorted(
        {
            n
            for n in names
            if valid(n)
            and not n.startswith(
                (
                    "MathJax",
                    "Noto Color Emoji",
                    "Noto Sans SignWriting",
                    "Symbols Nerd Font",
                    "Font Awesome",
                    "Material Design Icons",
                )
            )
        },
        key=str.casefold,
    )


def style(rel, data, name, old=DEFAULT, size=None):
    if rel not in FILES:
        return data
    size = current_size() if size is None else size
    if rel == "fontconfig/conf.d/55-workstation.conf":
        from xml.sax.saxutils import escape

        return (
            '<?xml version="1.0"?><fontconfig>'
            + "".join(
                '<alias binding="strong"><family>'
                + generic
                + "</family><prefer><family>"
                + escape(name)
                + "</family></prefer></alias>"
                # Keep the chosen font for terminal/code text, while allowing
                # browser pages to retain their intended sans/serif typography.
                for generic in ("monospace",)
            )
            + "</fontconfig>\n"
        )
    if rel == "Code/User/settings.json":
        pixels = round(size * 96 / 72)
        # VS Code zoom affects both its sidebars and editor text. Start with
        # 13 px text, then scale the whole window to the chosen desktop size.
        zoom = math.log(pixels / 13, 1.2)
        values = {
            "editor.fontFamily": name + ", monospace",
            "terminal.integrated.fontFamily": name,
            "window.zoomLevel": round(zoom, 2),
            "editor.fontSize": 13,
            "editor.lineHeight": 18,
            "terminal.integrated.fontSize": 13,
        }
        for key, value in values.items():
            pattern = r'("' + re.escape(key) + r'"\s*:\s*)(?:"(?:[^"\\]|\\.)*"|[0-9.]+)'
            if re.search(pattern, data):
                encoded = json.dumps(value)
                data = re.sub(
                    pattern,
                    lambda match, replacement=encoded: match[1] + replacement,
                    data,
                    count=1,
                )
            else:
                data = data.replace(
                    "{", "{\n  " + json.dumps(key) + ": " + json.dumps(value) + ",", 1
                )
        return data
    if rel.startswith(("qt5ct/", "qt6ct/")):
        return re.sub(
            r"(?m)^(fixed|general)=[^,\n]+,[0-9.]+",
            lambda m: m[1] + "=" + name + "," + str(size),
            data,
        )
    # Font-size is stored in points. Keep larger clock and icon styles intact.
    if rel.endswith(".css"):
        for previous_size in {13, current_size()}:
            data = re.sub(
                r"(?<=:)\s*" + str(previous_size) + r"pt\b",
                " " + str(size) + "pt",
                data,
            )
            data = re.sub(
                r"(font:\s*)" + str(previous_size) + r"pt\b",
                lambda m: m[1] + str(size) + "pt",
                data,
            )
    data = re.sub(r"(?m)^(font-size\s*=\s*)[0-9.]+", lambda m: m[1] + str(size), data)
    data = re.sub(
        r"(?m)^(font pango:).*", lambda m: m[1] + name + " " + str(size), data
    )
    data = re.sub(
        r"(?m)^(gtk-font-name\s*=\s*).*", lambda m: m[1] + name + " " + str(size), data
    )
    data = re.sub(
        r"(?m)^(font=)[^\n]+:size=[0-9.]+",
        lambda m: m[1] + name + ":size=" + str(size),
        data,
    )
    if rel == "ghostty/config":
        line = "font-family = " + name
        if not re.search(r"(?m)^font-family\s*=", data):
            return data.rstrip() + "\n" + line + "\n"
        return re.sub(r"(?m)^font-family\s*=.*$", line, data, count=1)

    def replace(m):
        value = m[0]
        for target in sorted({old, DEFAULT}, key=len, reverse=True):
            match = re.search(re.escape(target) + r'(?=["\n:]| [0-9]|$)', value)
            if match:
                return value[: match.start()] + name + value[match.end() :]
        return value

    if rel == "waybar/style.css":
        data = data.replace('"JetBrainsMono Nerd Font Propo", ', "")
        data = re.sub(
            r"(?m)^(\s*font-family:\s*).*?;",
            lambda m: (
                m[1] + '"' + name + '", "JetBrainsMono Nerd Font Propo", monospace;'
            ),
            data,
            count=1,
        )
        return data
    return re.sub(r"(?m)^.*?\bfont(?:-family|-name)?\s*[:= ].*$", replace, data)


def write(file, text):
    with tempfile.NamedTemporaryFile(mode="w", dir=file.parent, delete=False) as f:
        f.write(text)
    os.replace(f.name, file)


def browser_profiles(size, seed=False, family=None):
    """Set Chromium's page font size, including its fresh default profile."""
    roots = [
        Path.home() / "snap/chromium/common/chromium",
        Path.home() / ".config/chromium",
        Path.home() / ".local/share/workstation/web",
    ]
    default_file = roots[0] / "Default/Preferences"
    family = family or current()
    def match(generic):
        try:
            return sp.check_output(
                ["fc-match", "-f", "%{family[0]}", generic],
                text=True,
                timeout=3,
            ).strip()
        except (OSError, sp.SubprocessError):
            return generic

    sans_family = match("sans-serif")
    serif_family = match("serif")
    if seed and not default_file.exists() and not default_file.is_symlink():
        default_file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        default_file.write_text("{}\n")
    for root in roots:
        if not root.exists():
            continue
        for file in [root / "Default/Preferences", *root.glob("*/Default/Preferences")]:
            if (
                file.is_symlink()
                or not file.exists()
                or (file.parent.parent / "SingletonLock").is_symlink()
            ):
                continue
            try:
                data = json.loads(file.read_text())
                webprefs = data.setdefault("webkit", {}).setdefault("webprefs", {})
                webprefs["default_font_size"] = round(size * 96 / 72 * 0.88)
                webprefs["default_fixed_font_size"] = round(size * 96 / 72 * 0.78)
                webprefs["standard_font_family"] = sans_family
                webprefs["sans_serif_font_family"] = sans_family
                webprefs["serif_font_family"] = serif_family
                webprefs["fixed_font_family"] = family
                write(file, json.dumps(data, separators=(",", ":")))
            except (OSError, ValueError):
                continue


def update_browser_theme(name, size):
    """Update the live page stylesheet and ask the extension to reapply it."""
    stylesheet = CONFIG / "workstation/chatgpt-theme/browser.css"
    if not stylesheet.is_file() or stylesheet.is_symlink():
        return
    data = stylesheet.read_text()
    data, size_changes = re.subn(
        r"(?m)^(html\s*\{\s*font-size:\s*)[0-9.]+%\s*(!important;\s*\})$",
        lambda match: match[1] + f"{size / 12 * 100:.2f}% " + match[2],
        data,
        count=1,
    )
    data, family_changes = re.subn(
        r'(?m)^(body, body \*[^\n]*\{\s*font-family:\s*)[^;]+(!important;\s*\})$',
        lambda match: match[1] + json.dumps(name) + ", monospace " + match[2],
        data,
        count=1,
    )
    if not size_changes or not family_changes:
        return
    if data != stylesheet.read_text():
        write(stylesheet, data)
    bridge = CONFIG.parent / ".local/bin/ws-theme-native-host"
    if bridge.is_file() and os.access(bridge, os.X_OK):
        try:
            sp.run([str(bridge), "--notify"], timeout=0.5, check=False,
                   stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        except (OSError, sp.TimeoutExpired):
            pass


def apply(name, size=None):
    size = current_size() if size is None else size
    if not isinstance(size, int) or not 8 <= size <= 32:
        raise ValueError("Choose a font size between 8 and 32 points")
    if name not in families():
        raise ValueError("Font unavailable")
    previous = current()
    STATE.parent.mkdir(parents=True, exist_ok=True)
    changes = {}
    for rel in FILES:
        file = CONFIG / rel
        if not file.is_file() or file.is_symlink():
            continue
        old = file.read_text()
        new = style(rel, old, name, previous, size)
        if new != old:
            changes[file] = (old, new)
    written = []
    try:
        for file, (_, new) in changes.items():
            write(file, new)
            written.append(file)
        write(STATE, name + "\n")
        write(STATE.with_name("font-size"), str(size) + "\n")
    except OSError:
        for file in written:
            write(file, changes[file][0])
        raise
    browser_profiles(size, family=name)
    update_browser_theme(name, size)
    for key in ("font-name", "document-font-name", "monospace-font-name"):
        try:
            sp.run(
                [
                    "gsettings",
                    "set",
                    "org.gnome.desktop.interface",
                    key,
                    name + " " + str(size),
                ],
                timeout=3,
                check=False,
                stdout=sp.DEVNULL,
                stderr=sp.DEVNULL,
            )
        except (OSError, sp.TimeoutExpired):
            pass
    if not os.getenv("SWAYSOCK"):
        return
    for cmd in (
        ["swaymsg", "font pango:" + name + " " + str(size)],
        ["pkill", "-USR2", "-u", str(os.getuid()), "-x", "waybar"],
        [
            "systemctl",
            "--user",
            "--no-block",
            "restart",
            "ws-dock.service",
            "ws-osd.service",
        ],
        ["swaync-client", "-rs"],
    ):
        try:
            sp.run(cmd, timeout=2, check=False, stdout=sp.DEVNULL)
        except (OSError, sp.TimeoutExpired):
            pass
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            if proc.stat().st_uid != os.getuid() or (proc / "exe").readlink() != Path(
                "/usr/bin/ghostty"
            ):
                continue
            mask = int((proc / "status").read_text().split("SigCgt:")[1].split()[0], 16)
            if mask & (1 << (signal.SIGUSR2 - 1)):
                os.kill(int(proc.name), signal.SIGUSR2)
        except (OSError, IndexError):
            pass
