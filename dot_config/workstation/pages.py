"""Menu sections. Each row pairs a visible label with a command or a page."""

pages = {
    "Workstation": [
        ("󰀻   Applications", "Applications"),
        ("   Terminal tools", "Terminal tools"),
        ("󰃭   Calendar", ["ws", "calendar"]),
        ("󰖲   Windows & projects", "Windows & projects"),
        ("󰏘   Appearance", "Appearance"),
        ("󰄀   Capture & share", "Capture & share"),
        ("󰎆   Music", "Music"),
        ("󰒓   Settings", "Settings"),
        ("󰋼   System & help", "System"),
        ("󰐥   Power", "Power"),
    ],
    "Windows & projects": [
        ("󰖲   Switch window", "windows"),
        ("󰁝   Minimized windows", "Minimized windows"),
        ("󰉋   Projects", "projects"),
        ("󰐃   Minimize\tSuper+M", ["ws-minimize"]),
        ("󰁝   Show next window\tSuper+Alt+M", ["ws-minimize", "restore"]),
        ("󰐃   Quick Genie minimize", ["ws-minimize", "instant"]),
        ("󰇄   Show desktop\tSuper+Alt+D", "desktop"),
        ("󰌷   Quicklinks", "Quicklinks"),
    ],
    "Appearance": [
        ("󰛖   Fonts", "Fonts"),
        ("󰏘   Themes", "theme"),
        ("󰸉   Backgrounds", "wallpaper"),
        ("󰖔   Night light", "night"),
    ],
    "Music": [
        ("󰓇   Open Spotify", ["ws-spotify"]),
        ("󰐊   Resume Spotify", ["ws-spotify", "--resume"]),
        ("󰐎   Pause or resume Spotify", "music-toggle"),
        ("󰒮   Previous track", "music-previous"),
        ("󰒭   Next track", "music-next"),
        ("󰏤   Pause Spotify", ["ws", "music-pause"]),
    ],
    "Capture & share": [
        (
            "󰅍   LocalSend",
            [
                "ws-launch",
                "--focus",
                "org.localsend.localsend_app,localsend_app",
                "localsend_app",
            ],
        ),
        ("󰅌   Clipboard history · Super+Ctrl+V", "clipboard"),
        ("󰍬   Speech to text", "dictate"),
        ("󰹑   Screenshot", "screenshot"),
        ("󰏫   Edit last screenshot", ["ws-shot", "edit"]),
        ("󰍹   Copy full screen", ["ws-shot", "full-copy"]),
        ("󰑋   Record screen", "Record screen"),
        ("󰈋   Pick color", "picker"),
        ("󰄀   Guvcview camera", "camera"),
        ("󰉋   Saved screenshots", ["ws-shot", "folder"]),
        ("󰉋   Saved screen recordings", ["ws", "record", "--folder"]),
    ],
    "Record screen": [
        ("󰑋   Record region · no audio", ["ws", "record"]),
        ("󰕾   Record region · desktop audio", ["ws", "record", "--audio", "desktop"]),
        ("   Record region · microphone", ["ws", "record", "--audio", "microphone"]),
        ("󰍹   Record display · no audio", ["ws", "record", "--fullscreen"]),
        (
            "󰕾   Record display · desktop audio",
            ["ws", "record", "--fullscreen", "--audio", "desktop"],
        ),
        (
            "   Record display · microphone",
            ["ws", "record", "--fullscreen", "--audio", "microphone"],
        ),
        ("󰓛   Stop recording", ["ws", "record", "--stop"]),
        ("󰐊   Play last recording", ["ws", "record", "--open"]),
        ("󰉋   Saved screen recordings", ["ws", "record", "--folder"]),
    ],
    "Settings": [
        ("󰏘   Appearance", "Appearance"),
        ("󰌌   Shortcuts", "Shortcuts"),
        ("󰏗   Software", "Software"),
        ("󰖩   Wi-Fi", "Wi-Fi"),
        ("󰌾   VPN and networks", "Networks"),
        ("󰂯   Bluetooth", "Bluetooth"),
        ("󰕾   Sound", "Sound"),
        ("󰍹   Display", "Display"),
        ("󰌆   Passwords and keys", "passwords"),
        ("󰒓   Advanced", "Configuration"),
    ],
    "Networks": [
        ("󰖩   Wi-Fi", "Wi-Fi"),
        (
            "󰌾   VPN and saved connections",
            ["ws-launch", "--focus", "nm-connection-editor", "nm-connection-editor"],
        ),
    ],
    "Sound": [
        ("󰕾   Output device", "Audio outputs"),
        ("   Input device", "Audio inputs"),
        ("󰝚   Set output to 125%", ["wpctl", "set-volume", "-l", "1.5", "@DEFAULT_AUDIO_SINK@", "1.25"]),
        ("󰝚   Set output to 100%", ["wpctl", "set-volume", "-l", "1.5", "@DEFAULT_AUDIO_SINK@", "1"]),
        ("   Volume up", "audio 5%+"),
        ("   Volume down", "audio 5%-"),
        ("󰝟   Toggle speaker mute", "audio mute"),
        ("   Toggle microphone mute", "audio mic"),
        ("󰒓   Advanced mixer…", ["ws-launch", "--focus", "pavucontrol", "pavucontrol"]),
    ],
    "Brightness": [
        ("󰃠   Brighter", "brightness 5%+"),
        ("󰃞   Dimmer", "brightness 5%-"),
        ("󰖔   Night light", "night"),
    ],
    "Bluetooth": [
        (
            "   Connect a device",
            ["ws-launch", "--focus", "blueman-manager", "blueman-manager"],
        ),
        (
            "󰒓   Adapters",
            ["ws-launch", "--focus", "blueman-adapters", "blueman-adapters"],
        ),
    ],
    "Plugins": [],
    "Configuration": [
        ("󰀄   Tool profiles", "Profiles"),
        ("󰣀   SSH connections", "ssh"),
        (
            "󰣀   SSH tunnel",
            [
                "ws-launch",
                "--focus",
                "org.workstation.Tunnel",
                "ghostty",
                "--class=org.workstation.Tunnel",
                "--gtk-single-instance=false",
                "-e",
                "ws",
                "tunnel-connect",
            ],
        ),
        ("󰏫   Edit configuration", "edit"),
        ("󰐱   Manage plugins", "plugins"),
    ],
    "Display": [
        ("󰃠   Brightness", "Brightness"),
        ("󰍹   Display scale", "Display scale"),
        ("󰍺   Arrange monitors", ["ws-launch", "--focus", "wdisplays", "wdisplays"]),
    ],
    "Fonts": [
        ("󰛖   Apply font", "Apply font"),
        ("󰝤   Font size", "Font size"),
        ("󰇚   Install font", "Install fonts"),
        ("󰚰   Update font", "Update fonts"),
        ("󰆴   Remove font", "Remove fonts"),
    ],
    **{
        action + " fonts": [
            (
                "Nerd Fonts"
                + (" · installs and applies" if action == "Install" else ""),
                action + " font",
            ),
            ("Ubuntu fonts", action + " Ubuntu font"),
        ]
        for action in ("Install", "Update", "Remove")
    },
    "Install software": [
        ("Install Ubuntu package", "Install APT"),
        ("Install Flatpak", "Install Flatpak"),
        ("Install Snap by name", "Install Snap"),
    ],
    "Remove software": [
        ("Remove Ubuntu application", "Ubuntu apps"),
        ("Remove Ubuntu package", "APT"),
        ("Remove Flatpak", "Flatpak"),
        ("Remove Snap", "Snap"),
    ],
    "Software": [
        ("󰏗   Install software", "Install software"),
        ("󰆴   Remove software · Uninstall", "Remove software"),
        ("󰚰   Update software", "Update"),
        ("󰏗   Browse Flatpak apps · Bazaar", ["flatpak", "run", "io.github.kolunmi.Bazaar"]),
        ("󰛖   Fonts", "Fonts"),
        ("󰒋   Tool profiles", "toolhelp"),
    ],
    "Update": [
        ("Refresh Ubuntu package lists", ("manage", "APT", "Refresh", "lists")),
        ("Update all Ubuntu packages", ("manage", "APT", "Update", "*")),
        ("Update one Ubuntu package", "Update APT"),
        ("Update all Flatpaks", ("manage", "Flatpak", "Update", "*")),
        ("Update one Flatpak", "Update Flatpak"),
        ("Update all Snaps", ("manage", "Snap", "Update", "*")),
        ("Update one Snap", "Update Snap"),
        ("Currency rates", ["ws-rates", "--force"]),
    ],
    "Learn": [
        ("󰌌   Shortcuts", "Shortcuts"),
        ("󰂺   Read guide", "guide"),
        ("󰆍   Shell commands", "aliashelp"),
    ],
    "System": [
        ("󰃢   Choose cache cleaners · BleachBit", ["ws-cache-clean"]),
        ("󰍹   System information", "about"),
        ("󰂚   Notifications", "notifications"),
        ("󰓅   Diagnostics", "doctor"),
        ("󰁯   Recovery", "Recovery"),
        ("󰂺   Guides & commands", "Learn"),
        ("󰍹   Preview screensaver", "saver"),
        ("󰌾   Lock", "lock"),
    ],
    "Recovery": [
        ("󰆓   Backup", "backup"),
        ("󰁯   Restore", "restore"),
        ("󰏘   Roll back theme", "rollback"),
    ],
    "Confirm log out": [("Cancel", "Power"), ("Log out", ["swaymsg", "exit"])],
    "Confirm restart": [("Cancel", "Power"), ("Restart", ["systemctl", "reboot"])],
    "Confirm shut down": [
        ("Cancel", "Power"),
        ("Shut down", ["systemctl", "poweroff"]),
    ],
    "Power": [
        ("   Performance", ["ws-power-profile", "performance"]),
        ("󰾅   Balanced power", ["ws-power-profile", "balanced"]),
        ("󰌪   Battery saver", ["ws-power-profile", "power-saver"]),
        ("󰌾   Lock", "lock"),
        ("󰒲   Suspend", "suspend"),
        ("󰍃   Log out", "Confirm log out"),
        ("󰜉   Restart", "Confirm restart"),
        ("󰐥   Shut down", "Confirm shut down"),
    ],
}

from pathlib import Path

if Path("/usr/bin/spotifast").exists():
    pages["Remove software"].append(
        ("Remove Spotifast", ("manage", "APT", "Remove", "spotifast"))
    )
