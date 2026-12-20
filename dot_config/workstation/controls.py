"""Read live bindings and offer device controls without executing menu input."""

import json
import re
import subprocess as sp


def shortcuts(config):
    labels = {
        "move scratchpad": "Minimize window",
        "scratchpad show": "Show or cycle minimized windows",
        "ws-shot smart": "Screenshot • select and copy + save",
        "ws-shot copy": "Copy area or window",
        "ws-shot save": "Save area or window",
        "ws-shot full-copy": "Copy full screen",
        "ws-shot full-save": "Save full screen",
        "ws-shot edit": "Edit last screenshot",
        "ws herdr": "Open Herdr",
        "ws rex": "Open Rex CLI",
        "ws-minimize": "Minimize window",
        "ws-minimize restore": "Restore minimized window",
        "ws lofi": "Local tunes",
        "ws-maximize": "Toggle fullscreen",
        "ws-maximize --bars": "Maximize with bars or restore",
        "ws links": "Quicklinks",
        "ws superfile": "Superfile",
        "ws apps": "Applications",
        "ws profiles": "Switch profile",
        "ws desktop": "Show desktop or return",
        "ws markdown": "Markdown writer",
        "ws scale": "Display scale",
        "ws mic": "Toggle microphone mute",
        "ws camera": "Toggle webcam",
        "ws dictate": "Start or stop speech to text",
        "$term": "Open terminal",
        "$term -e tmux new-session -A -s main": "Open Tmux",
        "kill": "Close focused window",
        "fullscreen toggle": "Toggle fullscreen",
        "floating toggle": "Toggle floating",
        "workspace next_on_output": "Next workspace",
        "workspace prev_on_output": "Previous workspace",
        "workspace back_and_forth": "Previous active workspace",
        "focus next": "Next window",
        "focus prev": "Previous window",
        "layout toggle split": "Toggle split layout",
        "layout tabbed": "Tabbed layout",
        "splith": "Split horizontally",
        "splitv": "Split vertically",
        "swap container with left": "Swap window left",
        "swap container with right": "Swap window right",
        "swap container with up": "Swap window up",
        "swap container with down": "Swap window down",
        "systemctl --user start ws-dock.service": "Open app dock",
        "swaync-client --skip-wait --close-latest": "Dismiss latest notification",
        "ws fonts": "Choose font",
        "ws": "Workstation menu",
        "ws keyhelp": "Shortcut reference",
        "ws shortcuts": "Shortcut reference",
        "ws-theme": "Choose theme",
        "ws-windows": "Find running window",
        "ws projects": "Switch project",
        "ws settings": "Desktop settings",
        "ws notifications": "Notification center",
        "swaync-client --skip-wait -a": "Notification center",
        "ws about": "System information",
        "ws doctor": "Diagnostics",
        "ws system": "System & help",
        "ws recovery": "Recovery",
        "ws learn": "Guides & commands",
        "ws appearance": "Appearance",
        "ws networks": "VPN and networks",
        "ws configuration": "Advanced",
        "ws saver": "Preview ASCII screensaver",
        "ws picker": "Copy pixel color",
        "ws wallpaper": "Choose wallpaper",
        "ws clipboard": "Clipboard history",
        "ws power": "Power menu",
        "ws commands": "Command reference",
        "ws applications": "Web applications",
        "ws record": "Start or stop recording",
        "ws lock": "Lock screen",
        "ws audio mute": "Toggle speaker mute",
        "ws audio mic": "Toggle microphone mute",
        "ws audio 5%+": "Raise volume",
        "ws audio 5%-": "Lower volume",
        "ws brightness 5%+": "Raise brightness",
        "ws brightness 5%-": "Lower brightness",
        "reload": "Reload desktop",
    }
    labels.update(
        {
            "ws screenrecord": "Recording options or stop recording",
            "ws capture": "Capture menu",
            "ws music": "Music menu",
            "ws wifi": "Wi-Fi menu",
            "ws bluetooth": "Bluetooth menu",
            "ws software": "Software menu",
            "ws install": "Install software",
            "ws update": "Update software",
            "ws passwords": "Passwords and keys",
            "ws night": "Toggle night light",
            "ws theme": "Choose theme",
            "ws next-wall": "Next wallpaper",
            "ws match-wall": "Match theme to wallpaper",
            "ws-sync-colors": "Sync app colors",
            "ws music-toggle": "Pause or resume Spotify",
            "ws music-next": "Next track",
            "ws music-previous": "Previous track",
            "ws-spotify --resume": "Resume Spotify in background",
            "ws music-pause": "Pause Spotify",
            "ws lofi-radio": "Toggle background radio",
            "ws-lofi girl": "Play Lofi Girl on Spotify",
            "ws sound": "Sound controls",
            "ws display": "Display settings",
            "ws share": "LocalSend",
            "ws key copy": "Copy",
            "ws key cut": "Cut",
            "ws key paste": "Paste",
            "ws key select-all": "Select all",
            "ws emoji": "Copy emoji",
            "ws time": "Show time",
            "ws battery": "Show battery",
            "ws bar": "Toggle top bar",
            "ws gaps": "Toggle window gaps",
            "ws desktop-mode": "Toggle bar and gaps",
            "input type:keyboard xkb_switch_layout next": "Next input language",
            "input type:keyboard xkb_switch_layout prev": "Previous input language",
            "ws-lofi toggle": "Pause or resume music",
            "ws-lofi pause": "Pause music",
            "ws-lofi next": "Next track",
            "ws-lofi previous": "Previous track",
            "ws-lofi stop": "Stop player",
        }
    )
    apps = json.loads((config / "workstation/apps.json").read_text())
    for line in (config / "sway/config").read_text().splitlines():
        match = re.match(r"^bind(sym|code|gesture) (?:--[\w-]+ )*(\S+) (.*)", line)
        if not match:
            continue
        kind, key, cmd = match.groups()
        key = (
            key.replace("$mod", "Super")
            .replace("Return", "Enter")
            .replace("space", "Space")
            .replace("slash", "/")
            .replace("comma", ",")
            .replace("BackSpace", "Backspace")
        )
        if kind == "code":
            key, num = key.rsplit("+", 1)
            key += "+" + ("Tab" if num == "23" else str((int(num) - 9) % 10))
        if kind == "gesture":
            key = key.replace("swipe:3:", "3 fingers • ")
        key = (
            key.replace("XF86Audio", "")
            .replace("XF86Mon", "")
            .replace("Caps_Lock", "Caps Lock")
            .replace("button4", "Scroll Up")
            .replace("button5", "Scroll Down")
        )
        key = " + ".join(x.upper() if len(x) == 1 else x for x in key.split("+"))
        cmd = cmd.removeprefix("exec ").replace("~/.local/bin/", "")
        cmd = cmd.replace("ws-launch --new ", "ws-launch ", 1).replace(
            "ws-launch --focus ", "ws-launch ", 1
        )
        title = labels.get(cmd, cmd.capitalize())
        if "workspace number" in cmd:
            title = (
                (
                    "Move and follow"
                    if ";" in cmd
                    else "Move window"
                    if cmd.startswith("move")
                    else "Switch"
                )
                + " to workspace "
                + cmd.split()[-1]
            )
        elif cmd.startswith("ws-launch --web "):
            title = "Open " + apps[cmd.split()[-1]][0]
        elif cmd.startswith("ws-launch "):
            app = cmd.split()[1].split(",")[0].split(".")[-1]
            title = "Open " + {
                "code": "VS Code",
                "obsidian": "Obsidian",
            }.get(app, app)
        elif "swaynag" in cmd:
            title = "Exit session"
        elif "grim " in cmd:
            title = ("Copy " if "wl-copy" in cmd else "Save ") + (
                "selected area" if "slurp" in cmd else "full screen"
            )
        elif cmd.startswith("playerctl"):
            title = "Media • " + cmd.split()[-1].replace("-", " / ")
        symbol = "󰌌"
        if kind == "gesture":
            symbol = "󰟸"
        elif "workspace" in title.lower():
            symbol = "󰖲"
        elif title.startswith("Open "):
            symbol = "󰀻"
        elif title.startswith(("Focus", "Move")):
            symbol = "󰁔"
        elif "volume" in title.lower():
            symbol = ""
        yield (symbol + "   " + title + "\t" + key, "")


def output(*argv):
    return sp.run(
        argv, check=False, capture_output=True, text=True, timeout=0.6
    ).stdout.strip()


def network_list():
    enabled = output("nmcli", "radio", "wifi") == "enabled"
    choices = [
        (
            "   Wi-Fi\t" + ("Turn off" if enabled else "Turn on"),
            lambda: checked("nmcli", "radio", "wifi", "off" if enabled else "on"),
        )
    ]
    if enabled:
        data = output(
            "nmcli",
            "-t",
            "--escape",
            "no",
            "-f",
            "IN-USE,SIGNAL,SECURITY,SSID",
            "device",
            "wifi",
            "list",
            "--rescan",
            "no",
        )
        seen = set()
        for row in data.splitlines():
            fields = row.split(":", 3)
            if len(fields) != 4:
                continue
            active, strength, security, ssid = fields
            if not ssid or ssid in seen:
                continue
            seen.add(ssid)
            hint = (
                "Connected"
                if active == "*"
                else strength + "%  " + (security or "Open")
            )
            cmd = lambda name=ssid: connect_wifi(name)
            if active == "*":
                device = next(
                    (
                        line.split(":", 1)[0]
                        for line in output(
                            "nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "device", "status"
                        ).splitlines()
                        if ":wifi:connected" in line
                    ),
                    None,
                )
                if device:
                    cmd = lambda name=device: checked(
                        "nmcli", "device", "disconnect", name
                    )
                    hint = "Connected · disconnect"
            choices.append(
                (
                    ("" if active == "*" else "" if security else "")
                    + "   "
                    + ssid.replace("\t", " ")
                    + "\t"
                    + hint,
                    cmd,
                )
            )
    return choices


def networks():
    try:
        rows = network_list()
    except (OSError, sp.TimeoutExpired):
        rows = []
    return rows + [
        (
            "󰒓   Saved connections",
            ["ws-launch", "--focus", "nm-connection-editor", "nm-connection-editor"],
        )
    ]


def checked(*args):
    result = sp.run(list(args), check=False, capture_output=True, text=True, timeout=25)
    if result.returncode:
        raise ValueError(
            result.stderr.strip()[-240:] or "Could not change device settings"
        )


def connect_wifi(ssid):
    # Try saved credentials first. Request a password only when one is needed.
    result = sp.run(
        ["nmcli", "--wait", "15", "device", "wifi", "connect", ssid],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if not result.returncode:
        return
    if not any(
        word in (result.stdout + result.stderr).lower()
        for word in ("secret", "password", "security")
    ):
        raise ValueError(result.stderr.strip()[-240:])
    password = sp.run(
        ["zenity", "--password", "--title=Wi-Fi: " + ssid],
        check=False,
        capture_output=True,
        text=True,
    )
    if password.returncode:
        return
    import tempfile

    # Keep the secret out of command arguments and process listings.
    with tempfile.NamedTemporaryFile("w") as secret:
        secret.write(
            "802-11-wireless-security.psk:" + password.stdout.rstrip("\n") + "\n"
        )
        secret.flush()
        checked(
            "nmcli",
            "--wait",
            "15",
            "--passwd-file",
            secret.name,
            "device",
            "wifi",
            "connect",
            ssid,
        )


def bluetooth():
    try:
        status = output("bluetoothctl", "show")
    except (OSError, sp.TimeoutExpired):
        return [
            (
                "Bluetooth settings…",
                "",
                ["ws-launch", "--focus", "blueman-manager", "blueman-manager"],
            )
        ]
    powered = "Powered: yes" in status

    def row(label, command):
        return (label, "", ("page-action", lambda c=command: checked(*c), "Bluetooth"))

    rows = [
        row(
            "Bluetooth\t" + ("Turn off" if powered else "Turn on"),
            ["bluetoothctl", "power", "off" if powered else "on"],
        )
    ]
    if powered:
        for line in output("bluetoothctl", "devices").splitlines():
            parts = line.split(" ", 2)
            if len(parts) != 3 or not re.fullmatch(
                r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}", parts[1]
            ):
                continue
            _, address, name = parts
            connected = "Connected: yes" in output("bluetoothctl", "info", address)
            rows.append(
                row(
                    name + ("\tDisconnect" if connected else "\tConnect"),
                    ["bluetoothctl", "disconnect" if connected else "connect", address],
                )
            )
    rows.append(
        (
            "Pair a new device…",
            "",
            ["ws-launch", "--focus", "blueman-manager", "blueman-manager"],
        )
    )
    return rows


def audio_devices(kind):
    page = "Audio outputs" if kind == "sink" else "Audio inputs"
    active = output("pactl", "get-default-" + kind)
    devices = json.loads(output("pactl", "-f", "json", "list", kind + "s") or "[]")
    return [
        (
            device.get("description", device["name"])
            + ("\tActive" if device["name"] == active else ""),
            "",
            (
                "page-action",
                lambda name=device["name"]: checked(
                    "pactl", "set-default-" + kind, name
                ),
                page,
            ),
        )
        for device in devices
        if not device["name"].endswith(".monitor")
    ]
