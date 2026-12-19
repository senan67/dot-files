"""Menu sections. Each row pairs a visible label with a command or a page."""

pages = {
    "Workstation": [
        ("󰀻   Applications", "Applications"),
        ("   Terminal tools", "Terminal tools"),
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
        ("󰄀   Camera preview", "camera"),
        ("󰉋   Saved screenshots", ["ws-shot", "folder"]),
        ("󰉋   Saved recordings", ["ws", "record", "--folder"]),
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
        ("󰉋   Saved recordings", ["ws", "record", "--folder"]),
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
        ("󰏗   Software center", ["gnome-software", "--mode=overview"]),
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
        ("Software center updates", ["gnome-software", "--mode=updates"]),
        ("Currency rates", ["ws-rates", "--force"]),
    ],
    "Learn": [
        ("󰌌   Shortcuts", "Shortcuts"),
        ("󰋖   Launcher help", "Help"),
        ("󰂺   Read guide", "guide"),
        ("󰆍   Shell commands", "aliashelp"),
    ],
    "Help": [
        ("Calculate    12 * (8 + 2)", "Workstation"),
        ("Convert    12 km to mi", "Workstation"),
        ("Currency    50 USD to LKR", "Workstation"),
        ("Clock    time London", "Workstation"),
        ("Quicklinks    choose a link, then type", "Quicklinks"),
        ("Back    Esc or empty Backspace", "Workstation"),
    ],
    "System": [
        ("󰍹   System information", "about"),
        ("󰂚   Notifications", "notifications"),
        ("󰓅   Diagnostics", "doctor"),
        ("󰁯   Recovery", "Recovery"),
        ("󰂺   Guides & commands", "Learn"),
        ("󰍹   Preview ASCII screensaver", "saver"),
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
        ("󰌪   Battery saver", ["ws-power-profile", "power-saver"]),
        ("󰾅   Balanced power", ["ws-power-profile", "balanced"]),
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
