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
        "ws-center tool antigravity": "Open Antigravity CLI",
        "ws-minimize": "Minimize window",
        "ws-minimize restore": "Restore minimized window",
        "ws lofi": "Local tunes",
        "ws-maximize": "Toggle fullscreen",
        "ws-maximize --bars": "Fill workspace with bar and dock",
        "ws-fullscreen-glass": "Fill workspace with bar and dock",
        "ws links": "Quicklinks",
        "ws superfile": "Superfile",
        "ws apps": "Applications",
        "ws profiles": "Switch profile",
        "ws desktop": "Show desktop or return",
        "ws markdown": "Markdown writer",
        "ws calendar": "Google Calendar",
        "ws scale": "Display scale",
        "ws mic": "Toggle microphone mute",
        "ws camera": "Toggle webcam",
        "ws dictate": "Start or stop speech to text",
        "$term": "Open Terminal · Ghostty",
        "ws terminal-tools": "Terminal tools",
        "ws-center workspace": "Windows and projects",
        "ws-center toggles": "Quick toggles",
        "ws-center confirm-suspend": "Suspend (confirm)",
        "ws-center confirm-hibernate": "Hibernate (confirm)",
        "ws-center confirm-restart": "Restart (confirm)",
        "ws-center confirm-shutdown": "Shut down (confirm)",
        "ws-zoom": "Open Zoom",
        "ws-cache-clean": "Open BleachBit",
        "ws-power-profile performance": "Performance power mode",
        "ws-power-profile balanced": "Balanced power mode",
        "ws-power-profile power-saver": "Battery saver",
        "ws-dock-toggle": "Toggle dock",
        "ws light": "Brightness controls",
        "ws-file-here": "Files in current terminal folder",
        "ws lofi-terminal": "Terminal music player",
        "ws notifications close-latest": "Dismiss latest notification",
        "ws notifications action-latest": "Activate latest notification",
        "ws notifications clear": "Clear notifications",
        "ws notifications toggle-panel": "Toggle notification center",
        "ws notifications open": "Open notification center",
        "ws notifications dnd": "Toggle do not disturb",
        "ws brightness 1%+": "Raise brightness by 1%",
        "ws brightness 1%-": "Lower brightness by 1%",
        "ws audio 1%+": "Raise volume by 1%",
        "ws audio 1%-": "Lower volume by 1%",
        "$term --class=org.workstation.Tmux --gtk-single-instance=false -e tmux new-session -A -s main": "Open Tmux",
        "kill": "Close focused window",
        "fullscreen toggle": "Fill workspace with bar and dock",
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
        "ws networks": "Networks",
        "ws configuration": "Advanced",
        "ws saver": "Preview screensaver",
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
    tools = json.loads((config / "workstation/terminal-tools.json").read_text())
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
        cmd = cmd.removeprefix("exec ")
        cmd = re.sub(r"^(?:~|/home/[^/]+)/\.local/bin/", "", cmd)
        cmd = cmd.replace("ws-launch --new ", "ws-launch ", 1).replace(
            "ws-launch --focus ", "ws-launch ", 1
        )
        title = labels.get(cmd, cmd.capitalize())
        if cmd.startswith("ws-center tool "):
            tool = cmd.split()[-1]
            title = "Open " + tools.get(tool, {}).get("name", tool)
        elif cmd.startswith("ws-window-swap "):
            title = "Swap window " + cmd.split()[-1]
        elif "workspace number" in cmd:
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
            slug = cmd.split()[-1]
            title = "Open " + apps.get(slug, [slug])[0]
        elif cmd.startswith("ws-launch "):
            app = cmd.split()[1].split(",")[0].split(".")[-1]
            title = "Open " + {
                "VSCode": "Visual Studio Code",
                "Ptyxis": "Ptyxis terminal",
                "chromium": "Chromium",
                "Nautilus": "Files",
                "netmod-linux": "NetMod",
                "pavucontrol": "Volume Control",
            }.get(app, app)
            if "--incognito" in cmd:
                title = "Open private browser window"
            elif "#compose" in cmd:
                title = "Compose Gmail message"
            elif "x.com/compose/" in cmd:
                title = "Compose X post"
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


def output(*argv, timeout=0.6):
    return sp.run(
        argv, check=False, capture_output=True, text=True, timeout=timeout
    ).stdout.strip()


def terse_fields(row, count):
    fields, field = [], []
    escaped = False
    for char in row:
        if escaped:
            field.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":" and len(fields) < count - 1:
            fields.append("".join(field))
            field = []
        else:
            field.append(char)
    fields.append("".join(field))
    return fields


def all_wifi_profiles():
    result = sp.run(
        ["nmcli", "-t", "-f", "UUID,TYPE", "connection", "show"],
        check=False,
        capture_output=True,
        text=True,
        timeout=5,
    )
    if result.returncode:
        raise ValueError(
            result.stderr.strip()[-240:] or "Could not read saved Wi-Fi profiles"
        )
    uuids = [
        uuid for row in result.stdout.splitlines()
        for uuid, _, kind in [row.partition(":")]
        if kind == "802-11-wireless"
    ]

    def profile(uuid):
        # Keep the portable, separate field reads but avoid doing all
        # profiles in serial when a machine has many saved networks.
        ssid = output(
            "nmcli", "-g", "802-11-wireless.ssid", "connection", "show",
            "uuid", uuid, timeout=3,
        )
        if not ssid:
            return None
        psk_flags = output(
            "nmcli", "-g", "802-11-wireless-security.psk-flags", "connection",
            "show", "uuid", uuid, timeout=3,
        )
        try:
            psk_flags = int(psk_flags or "0")
        except ValueError:
            psk_flags = 0
        return {"uuid": uuid, "ssid": ssid, "psk_flags": psk_flags}

    if len(uuids) < 2:
        return [row for row in map(profile, uuids) if row is not None]
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=min(len(uuids), 4)) as workers:
        return [row for row in workers.map(profile, uuids) if row is not None]


def network_list(rescan=True):
    status = sp.run(
        ["nmcli", "radio", "wifi"],
        check=False,
        capture_output=True,
        text=True,
        timeout=3,
    )
    if status.returncode:
        raise ValueError(
            status.stderr.strip()[-240:] or "Could not read Wi-Fi radio state"
        )
    state = status.stdout.strip()
    if state not in ("enabled", "disabled"):
        raise ValueError("NetworkManager returned an unknown Wi-Fi radio state")
    enabled = state == "enabled"

    def toggle_wifi():
        target = "disabled" if enabled else "enabled"
        if not enabled:
            try:
                sp.run(
                    ["rfkill", "unblock", "wifi"],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=3,
                )
            except (OSError, sp.TimeoutExpired):
                # NetworkManager still reports the authoritative state below.
                pass
        checked("nmcli", "radio", "wifi", "off" if enabled else "on")
        confirmed = output("nmcli", "radio", "wifi", timeout=3)
        if confirmed != target:
            raise ValueError(
                "Wi-Fi radio is still " + (confirmed or "unavailable") + " after the toggle"
            )

    choices = [
        (
            "   Wi-Fi\t" + ("Turn off" if enabled else "Turn on"),
            toggle_wifi,
        )
    ]
    if enabled:
        # The first paint uses NetworkManager's existing list. The page
        # worker asks for a fresh scan after the rows become available.
        cmd = ["nmcli", "--wait", "6", "-t", "-f", "IN-USE,SIGNAL,SECURITY,SSID",
               "device", "wifi", "list", "--rescan"]
        try:
            scan = sp.run(
                [*cmd, "yes" if rescan else "no"],
                check=False, capture_output=True, text=True, timeout=8 if rescan else 2,
            )
        except sp.TimeoutExpired:
            if not rescan:
                raise
            return network_list(rescan=False)
        if scan.returncode:
            if rescan:
                return network_list(rescan=False)
            raise ValueError(
                scan.stderr.strip()[-240:] or "Could not read nearby Wi-Fi networks"
            )
        # A single SSID can appear several times when an access point has
        # multiple radios or nearby mesh nodes. Keep the active BSSID if any
        # duplicate is in use, otherwise retain the strongest signal. Without
        # this, an earlier inactive duplicate can hide the connected row and
        # make a click open the password flow again.
        seen = {}
        for row in scan.stdout.splitlines():
            fields = []
            field = []
            escaped = False
            for char in row:
                if escaped:
                    field.append(char)
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == ":" and len(fields) < 3:
                    fields.append("".join(field))
                    field = []
                else:
                    field.append(char)
            fields.append("".join(field))
            if len(fields) != 4:
                continue
            active, strength, security, ssid = fields
            if not ssid:
                continue
            current = seen.get(ssid)
            if current is None:
                seen[ssid] = {
                    "active": active == "*",
                    "strength": strength,
                    "security": security,
                }
            else:
                current["active"] = current["active"] or active == "*"
                try:
                    stronger = int(strength) > int(current["strength"])
                except (TypeError, ValueError):
                    stronger = bool(strength and not current["strength"])
                if stronger:
                    current["strength"] = strength
                if not current["security"] and security:
                    current["security"] = security

        try:
            saved_profiles = {}
            for profile in all_wifi_profiles():
                saved_profiles.setdefault(profile["ssid"], []).append(profile)
        except (OSError, sp.TimeoutExpired, ValueError):
            saved_profiles = None

        def signal_rank(info):
            try:
                return int(info["strength"])
            except (TypeError, ValueError):
                return 0

        network_rows = sorted(
            seen.items(),
            key=lambda item: (
                not item[1]["active"],
                saved_profiles is None or item[0] not in saved_profiles,
                -signal_rank(item[1]),
                item[0].casefold(),
            ),
        )
        for ssid, info in network_rows:
            active = "*" if info["active"] else ""
            strength = info["strength"]
            security = info["security"]
            if active == "*":
                hint = "Connected"
            elif saved_profiles is None:
                hint = strength + "% · " + (security or "Open")
            elif ssid in saved_profiles:
                asks_each_time = all(
                    profile["psk_flags"] & 2 for profile in saved_profiles[ssid]
                )
                hint = (
                    "Saved · Ask each time"
                    if asks_each_time and security
                    else "Saved · " + strength + "% · " + (security or "Open")
                )
            elif security and saved_profiles is not None:
                hint = "New · " + strength + "% · " + security
            else:
                # A secured network may already know us through another agent;
                # don't claim that a password is definitely required.
                hint = strength + "% · " + (security or "Open")
            cmd = lambda name=ssid, secured=bool(security): connect_wifi(name, secured)
            if active == "*":
                # The active network has an explicit disconnect action, never
                # the connect/password path used for other networks.
                cmd = lambda name=ssid: disconnect_wifi(name)
                hint = "Connected · " + strength + "% · Disconnect"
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


def networks(rescan=True):
    try:
        rows = network_list(rescan=rescan)
    except (OSError, sp.TimeoutExpired, ValueError) as exc:
        detail = str(exc).strip() or "NetworkManager is unavailable"
        rows = [("   Wi-Fi\tStatus unavailable: " + detail[-120:], "")]
    return rows + [
        (
            "󰒓   Saved connections",
            "Saved connections",
        )
    ]


def checked(*args):
    result = sp.run(list(args), check=False, capture_output=True, text=True, timeout=25)
    if result.returncode:
        raise ValueError(
            result.stderr.strip()[-240:] or "Could not change device settings"
        )


def disconnect_wifi(ssid):
    active = sp.run(
        ["nmcli", "-t", "-f", "UUID,TYPE,DEVICE", "connection", "show", "--active"],
        check=False,
        capture_output=True,
        text=True,
        timeout=5,
    )
    if active.returncode:
        raise ValueError(
            active.stderr.strip()[-240:] or "Could not read the active Wi-Fi connection"
        )
    for line in active.stdout.splitlines():
        fields = terse_fields(line, 3)
        if len(fields) != 3:
            continue
        profile, kind, device = fields
        if kind != "802-11-wireless" or not device:
            continue
        saved_ssid = output(
            "nmcli", "-g", "802-11-wireless.ssid", "connection", "show",
            "uuid", profile, timeout=3,
        )
        if saved_ssid == ssid:
            # Disconnect the Wi-Fi device so autoconnect does not immediately
            # bring the same profile back up after the user asks to disconnect.
            checked("nmcli", "device", "disconnect", device)
            return
    raise ValueError("That Wi-Fi network is no longer connected")


def wifi_profiles(ssid):
    matches = [profile for profile in all_wifi_profiles() if profile["ssid"] == ssid]
    # Try each stored profile for the SSID. Duplicate profile order is not a
    # credential priority: a failed one must never hide a later valid profile.
    return matches


def saved_wifi_connections():
    profiles = all_wifi_profiles()
    active = sp.run(
        ["nmcli", "-t", "-f", "UUID,TYPE", "connection", "show", "--active"],
        check=False,
        capture_output=True,
        text=True,
        timeout=4,
    )
    active_uuids = set()
    if not active.returncode:
        active_uuids = {
            uuid
            for row in active.stdout.splitlines()
            for uuid, sep, kind in [row.partition(":")]
            if sep and kind == "802-11-wireless"
        }
    by_ssid = {}
    for profile in profiles:
        entry = by_ssid.setdefault(profile["ssid"], profile)
        if profile["uuid"] in active_uuids:
            entry = profile
            by_ssid[profile["ssid"]] = entry
    rows = [("No saved Wi-Fi networks", "")] if not profiles else []
    for ssid, profile in sorted(by_ssid.items()):
        connected = profile["uuid"] in active_uuids
        asks_each_time = all(
            item["psk_flags"] & 2
            for item in profiles if item["ssid"] == ssid
        )
        hint = (
            "Connected · Disconnect"
            if connected
            else "Saved · Ask each time"
            if asks_each_time
            else "Saved · Connect"
        )
        action = (
            (lambda name=ssid: disconnect_wifi(name))
            if connected
            else (lambda name=ssid: connect_wifi(name, secured=True))
        )
        rows.append((
            ("" if connected else "󰌾") + "   " + ssid + "\t" + hint,
            action,
        ))
    rows.append((
        "󰒓   Manage connection settings",
        ["ws-launch", "--focus", "nm-connection-editor", "nm-connection-editor"],
    ))
    return rows


def active_wifi_profile(ssid):
    active = sp.run(
        ["nmcli", "-t", "-f", "UUID,TYPE", "connection", "show", "--active"],
        check=False,
        capture_output=True,
        text=True,
        timeout=4,
    )
    if active.returncode:
        return None
    for line in active.stdout.splitlines():
        uuid, sep, kind = line.partition(":")
        if sep and kind == "802-11-wireless":
            if output(
                "nmcli", "-g", "802-11-wireless.ssid", "connection", "show",
                "uuid", uuid, timeout=3,
            ) == ssid:
                return uuid
    return None


def connect_wifi(ssid, secured=False):
    if active_wifi_profile(ssid):
        return

    radio = output("nmcli", "radio", "wifi", timeout=3).lower()
    if radio == "disabled":
        sp.run(
            ["rfkill", "unblock", "wifi"],
            check=False,
            capture_output=True,
            text=True,
            timeout=3,
        )
        checked("nmcli", "radio", "wifi", "on")
        if output("nmcli", "radio", "wifi", timeout=3).lower() != "enabled":
            raise ValueError("Wi-Fi could not be turned on")

    profiles = wifi_profiles(ssid)
    profile = profiles[0]["uuid"] if profiles else None
    if profiles:
        errors = []
        secret_words = ("secret", "password", "no agents", "authentication")
        credential_profile = None
        for saved in profiles:
            candidate = saved["uuid"]
            # NetworkManager marks one-time secrets explicitly. Ask before
            # activation so its GUI agent cannot race our password dialog.
            if saved["psk_flags"] & 2:
                credential_profile = credential_profile or candidate
                continue
            result = sp.run(
                ["nmcli", "--wait", "20", "connection", "up", "uuid", candidate],
                check=False,
                capture_output=True,
                text=True,
                timeout=24,
            )
            if not result.returncode:
                return
            error = (result.stdout + result.stderr).strip()
            errors.append(error)
            if any(word in error.lower() for word in secret_words):
                credential_profile = credential_profile or candidate
        if not secured or not credential_profile:
            error = next((item for item in reversed(errors) if item), "")
            raise ValueError(error[-240:] or "Could not connect to this Wi-Fi network")
        profile = credential_profile
    elif not secured:
        # Let NetworkManager handle open networks and any already-known secrets.
        result = sp.run(
            ["nmcli", "--wait", "12", "device", "wifi", "connect", ssid],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
        if not result.returncode:
            return
        error = (result.stdout + result.stderr).strip()
        if not any(
            word in error.lower()
            for word in ("secret", "password", "no agents", "authentication")
        ):
            raise ValueError(error[-240:] or "Could not connect to this Wi-Fi network")
    # Ask before activation when there is no reusable secret. This avoids a
    # failed connection attempt followed by a second, confusing password step.

    password = sp.run(
        ["zenity", "--password", "--title=Wi-Fi: " + ssid],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if password.returncode:
        raise ValueError("Wi-Fi connection cancelled")
    import tempfile

    # Keep the secret out of command arguments and process listings.
    with tempfile.NamedTemporaryFile("w") as secret:
        secret.write(
            "802-11-wireless-security.psk:" + password.stdout.rstrip("\n") + "\n"
        )
        secret.flush()
        if not profile:
            profiles = wifi_profiles(ssid)
            profile = profiles[0]["uuid"] if profiles else None
        if not profile:
            added = sp.run(
                [
                    "nmcli", "connection", "add", "type", "wifi", "ifname", "*",
                    "con-name", "Wi-Fi (" + ssid + ")", "ssid", ssid,
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if added.returncode:
                raise ValueError(
                    added.stderr.strip()[-240:] or "Could not save this Wi-Fi network"
                )
            import re

            match = re.search(
                r"\(([0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12})\)",
                added.stdout,
            )
            profile = match.group(1) if match else profiles()
        if not profile:
            raise ValueError("NetworkManager did not create a saved Wi-Fi profile")
        checked(
            "nmcli", "connection", "modify", "uuid", profile,
            "802-11-wireless-security.key-mgmt", "wpa-psk",
            "802-11-wireless-security.psk-flags", "0",
            "connection.autoconnect", "yes",
        )
        connected = sp.run(
            ["nmcli", "--wait", "25", "connection", "up", "uuid", profile,
             "passwd-file", secret.name],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if connected.returncode:
            raise ValueError(
                connected.stderr.strip()[-240:]
                or connected.stdout.strip()[-240:]
                or "NetworkManager could not connect to this Wi-Fi network"
            )


def _bluetooth_audio_sink(address, wait=0.0):
    """Find a PipeWire/PulseAudio sink for a connected Bluetooth address."""
    import time

    address_key = re.sub(r"[^0-9a-f]", "", address.casefold())
    address_name = address.casefold().replace(":", "_")
    deadline = time.monotonic() + wait
    while True:
        result = sp.run(
            ["pactl", "-f", "json", "list", "sinks"],
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
        )
        if result.returncode == 0:
            try:
                sinks = json.loads(result.stdout)
            except ValueError:
                sinks = []
            for sink in sinks:
                name = str(sink.get("name", ""))
                props = sink.get("properties") or {}
                addresses = [
                    str(value)
                    for key, value in props.items()
                    if key in ("api.bluez5.address", "device.string")
                ]
                matched = any(
                    re.sub(r"[^0-9a-f]", "", value.casefold()) == address_key
                    for value in addresses
                ) or (
                    name.casefold().startswith("bluez_output.")
                    and address_name in name.casefold()
                )
                if matched:
                    return name
        if time.monotonic() >= deadline:
            return None
        time.sleep(0.35)


def set_audio_sink(sink, volume=None):
    """Switch the default output and move currently playing audio to it."""
    checked("pactl", "set-default-sink", sink)
    if volume is not None:
        checked("pactl", "set-sink-volume", sink, volume)
    try:
        streams = json.loads(
            output("pactl", "-f", "json", "list", "sink-inputs", timeout=1.2)
            or "[]"
        )
    except (OSError, ValueError, sp.TimeoutExpired):
        streams = []
    for stream in streams:
        stream_id = stream.get("index")
        if stream_id is None:
            continue
        # A stream may end between listing and moving; don't fail the whole
        # output switch for that normal race.
        try:
            sp.run(
                ["pactl", "move-sink-input", str(stream_id), sink],
                check=False,
                capture_output=True,
                text=True,
                timeout=2,
            )
        except (OSError, sp.TimeoutExpired):
            pass


def use_bluetooth_audio(address, wait=0.0):
    sink = _bluetooth_audio_sink(address, wait)
    if sink is None:
        return False
    set_audio_sink(sink)
    return True


def bluetooth_snapshot():
    """Read adapter, devices and battery properties in one BlueZ request."""
    from gi.repository import Gio, GLib

    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        reply = bus.call_sync(
            "org.bluez", "/", "org.freedesktop.DBus.ObjectManager",
            "GetManagedObjects", None, GLib.VariantType.new("(a{oa{sa{sv}}})"),
            Gio.DBusCallFlags.NO_AUTO_START, 1200, None,
        )
    except GLib.Error:
        return None
    objects, = reply.unpack()
    adapters = [(path, values["org.bluez.Adapter1"]) for path, values in objects.items()
                if "org.bluez.Adapter1" in values]
    if len(adapters) != 1:
        # The command-line client selects the default adapter on multi-adapter setups.
        return None
    adapter, settings = adapters[0]
    powered = settings.get("Powered", False)
    paired, connected, discovered, batteries = {}, {}, {}, {}
    for values in objects.values():
        device = values.get("org.bluez.Device1", {})
        if device.get("Adapter") != adapter:
            continue
        address = device.get("Address", "").upper()
        if not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", address):
            continue
        raw_name = device.get("Alias") or device.get("Name") or address
        name = "".join(char for char in raw_name if char.isprintable()).strip() or address
        if device.get("Paired") or device.get("Bonded"):
            paired[address] = name
        if powered:
            discovered[address] = name
            if device.get("Connected"):
                connected[address] = name
                pct = values.get("org.bluez.Battery1", {}).get("Percentage")
                if isinstance(pct, int) and 0 <= pct <= 100:
                    batteries[address] = pct
    return powered, paired, connected, discovered, batteries


def bluetooth():
    """List Bluetooth devices and provide short, explicit scan controls."""
    manager = ["ws-launch", "--focus", "blueman-manager", "blueman-manager"]
    snapshot = bluetooth_snapshot()
    batteries = {}
    if snapshot is None:
        try:
            status = sp.run(
                ["bluetoothctl", "show"],
                check=False,
                capture_output=True,
                text=True,
                timeout=2,
            )
        except (OSError, sp.TimeoutExpired):
            status = None
        if status is None or status.returncode or "Controller " not in status.stdout:
            return [
                ("Bluetooth adapter unavailable", "", ""),
                ("Open Bluetooth settings…", "", manager),
            ]
        powered = "Powered: yes" in status.stdout
    else:
        powered, paired, connected, discovered, batteries = snapshot

    def row(label, command):
        action = command if callable(command) else lambda c=command: checked(*c)
        return (label, "", ("page-action", action, "Bluetooth"))

    def scan_nearby():
        if not powered:
            checked("bluetoothctl", "power", "on")
        checked("bluetoothctl", "--timeout", "8", "scan", "on")

    rows = [
        row(
            "󰂯   Bluetooth · " + ("On\tTurn off" if powered else "Off\tTurn on"),
            ["bluetoothctl", "power", "off" if powered else "on"],
        ),
        row("󰔉   Scan nearby devices · 8 sec", scan_nearby),
    ]
    def parse_devices(text):
        devices = {}
        for line in text.splitlines():
            # Device names can contain terminal escape sequences (some
            # Bluetooth firmware includes them literally in its advertised
            # name). Strip ANSI controls before handing labels to GTK.
            line = re.sub(
                r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))",
                "",
                line,
            )
            parts = line.split(" ", 2)
            if len(parts) != 3 or not re.fullmatch(
                r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}", parts[1]
            ):
                continue
            name = "".join(
                char
                for char in parts[2]
                if char.isprintable() and char != "\ufffd"
            ).strip()
            if name:
                devices[parts[1].upper()] = name
        return devices

    if snapshot is None:
        def list_devices(*filters):
            try:
                return parse_devices(output("bluetoothctl", "devices", *filters))
            except (OSError, sp.TimeoutExpired):
                return {}

        paired = list_devices("Paired")
        connected = list_devices("Connected") if powered else {}
        discovered = list_devices() if powered else {}

    def device_info(address):
        try:
            return output("bluetoothctl", "info", address, timeout=1.2)
        except (OSError, sp.TimeoutExpired):
            return ""

    def battery_percentage(info):
        match = re.search(
            r"^\s*Battery Percentage:\s*(?:0x[0-9a-fA-F]+\s*)?\((\d{1,3})\)",
            info,
            re.MULTILINE,
        ) or re.search(
            r"^\s*Battery Percentage:\s*(\d{1,3})\s*%?\s*$",
            info,
            re.MULTILINE,
        )
        if not match:
            return None
        percentage = int(match.group(1))
        return percentage if 0 <= percentage <= 100 else None

    devices = {**discovered, **paired, **connected}

    def connect_saved_device(address, power_on=False):
        if power_on:
            checked("bluetoothctl", "power", "on")
        checked("bluetoothctl", "trust", address)
        checked("bluetoothctl", "connect", address)
        info = device_info(address).casefold()
        if any(term in info for term in ("audio sink", "headset", "handsfree")):
            use_bluetooth_audio(address, wait=4.0)

    for address, name in sorted(
        devices.items(), key=lambda item: (item[0] not in connected, item[1].casefold())
    ):
        active = address in connected
        saved = address in paired
        if active:
            battery = (batteries.get(address) if snapshot is not None
                       else battery_percentage(device_info(address)))
            battery_status = f"{battery}%" if battery is not None else "Battery n/a"
            rows.append(
                row(
                    name + f"\tConnected · {battery_status} · Disconnect",
                    ["bluetoothctl", "disconnect", address],
                )
            )
            def select_audio(address=address):
                if not use_bluetooth_audio(address):
                    raise ValueError(
                        "No Bluetooth audio output is available for this device"
                    )

            rows.append(row("Use " + name + " for audio", select_audio))
        elif saved and powered:
            rows.append(
                row(
                    name + "\tPaired · Connect",
                    lambda address=address: connect_saved_device(address),
                )
            )
        elif saved:
            rows.append(
                row(
                    name + "\tPaired · Turn on and connect",
                    lambda address=address: connect_saved_device(
                        address, power_on=True
                    ),
                )
            )
        else:
            rows.append(row(name + "\tNearby · Pair in settings", manager))

    if not devices:
        rows.append(("No devices found yet · run a scan", "", ""))
    rows.append(("󰒓   Pair or manage devices…", "", manager))
    return rows


def audio_devices(kind):
    page = "Audio outputs" if kind == "sink" else "Audio inputs"
    active = output("pactl", "get-default-" + kind)
    devices = json.loads(output("pactl", "-f", "json", "list", kind + "s") or "[]")

    def select_device(name):
        if kind == "sink":
            set_audio_sink(name)
        else:
            checked("pactl", "set-default-source", name)

    rows = [
        (
            device.get("description", device["name"])
            + ("\tActive" if device["name"] == active else ""),
            "",
            (
                "page-action",
                lambda name=device["name"]: select_device(name),
                page,
            ),
        )
        for device in devices
        if not device["name"].endswith(".monitor")
    ]
    if kind == "sink":
        def pavilion_speaker_full_volume():
            speaker = next(
                (
                    device["name"]
                    for device in devices
                    if "sofhdadsp" in device["name"].casefold()
                ),
                None,
            )
            if speaker is None:
                raise ValueError("HP Pavilion built-in speaker output was not found")
            checked(
                "amixer", "-c", "sofhdadsp", "sset",
                "Speaker Playback Volume", "100%", "unmute",
            )
            set_audio_sink(speaker, volume="100%")

        rows.insert(
            0,
            (
                "HP Pavilion built-in speakers\tSet full volume",
                "",
                ("page-action", pavilion_speaker_full_volume, page),
            ),
        )
    return rows
