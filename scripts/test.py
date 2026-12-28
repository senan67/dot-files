import json
import re
import runpy
from pathlib import Path
from xml.etree import ElementTree

for f in (
    "dot_local/bin/ws-theme",
    "dot_local/bin/ws-launch",
    "dot_config/workstation/wallpaper.py",
    "scripts/install",
):
    compile(Path(f).read_text(), f, "exec")
match = runpy.run_path("dot_local/bin/ws-launch")["match"]
tree = {
    "nodes": [{"id": 7, "app_id": "Chromium"}],
    "floating_nodes": [{"window": 12, "id": 8, "window_properties": {"class": "Code"}}],
}
assert match(tree, ["code"]) == 8 and match(tree, ["chromium"]) == 7
assert match(tree, ["chrome"]) is None
p = Path("dot_config/workstation")
apps = json.loads((p / "apps.json").read_text())
assert len(apps) >= 11 and len({x[1] for x in apps.values()}) == len(apps)
assert all(
    re.fullmatch("[a-z0-9-]+", k) and v[1].startswith("https://")
    for k, v in apps.items()
)
assert "maps" in apps["maps"][1] and "photos" in apps["photos"][1]
palettes = json.loads((p / "palettes.json").read_text())
assert len(palettes) >= 20
for colors in palettes.values():
    assert all(
        re.fullmatch("#[0-9a-fA-F]{6}", v) for k, v in colors.items() if k != "light"
    )
for f in Path("extensions").rglob("*.json"):
    json.loads(f.read_text())
ElementTree.parse("dot_config/fontconfig/conf.d/55-workstation.conf")
ElementTree.parse("docs/workstation-map.svg")
assert Path("dot_config/workstation/branding/forest-explorer.png").is_file()
bar = json.loads(Path("dot_config/waybar/config.jsonc").read_text())
assert all(k in bar for k in bar["modules-right"])
s = Path("dot_config/sway/config").read_text()
for n in range(1, 11):
    assert (
        f"$mod+Shift+{n + 9} move container to workspace number {n}; workspace number {n}\n"
        in s
    )
print("Static checks passed")
for f in [
    "dot_local/bin/ws-center",
    "dot_config/workstation/background.py",
    "scripts/snapshot",
    "scripts/palettes",
    "scripts/code-theme",
    "dot_local/bin/ws-saver",
    "dot_config/workstation/appicons.py",
]:
    compile(Path(f).read_text(), f, "exec")
assert len(palettes) >= 34
bindings = []
for line in s.splitlines():
    tokens = line.split()
    if not tokens or tokens[0] not in ("bindsym", "bindcode"):
        continue
    key = next(v for v in tokens[1:] if not v.startswith("--"))
    keys = key.lower().split("+")
    if tokens[0] == "bindcode":
        code = int(keys[-1])
        keys[-1] = "tab" if code == 23 else str((code - 9) % 10)
    ident = tuple(sorted(keys))
    assert ident not in bindings, key
    bindings.append(ident)
assert "bindsym $mod+space exec ~/.local/bin/ws\n" in s
assert "bindsym $mod+Print exec ~/.local/bin/ws picker" in s
assert "bindsym $mod+Shift+g exec ~/.local/bin/ws-launch --new --web github" in s
assert "bindsym $mod+Shift+Alt+g exec ~/.local/bin/ws-launch --new --web whatsapp" in s
center_source = Path("dot_local/bin/ws-center").read_text()
assert center_source.index("XDG_DATA_DIRS") < center_source.index("from gi.repository import Gio, GioUnix")
assert ".local/share/flatpak/exports/share" in center_source
assert "/var/lib/flatpak/exports/share" in center_source
pkg = json.loads(next(Path("extensions").rglob("package.json")).read_text())
assert len(pkg["contributes"]["themes"]) == len(palettes)
print(f"{len(bindings)} unique bindings and {len(palettes)} palettes")

import sys

sys.path.insert(0, str(p))
from controls import shortcuts

rows = list(shortcuts(Path("dot_config")))
assert len(rows) == len(bindings) + s.count("bindgesture ")
assert all("exec " not in label and "~/" not in label for label, _ in rows)
assert "{windows}" in bar["sway/workspaces"]["format"]
assert "custom/settings" not in bar["modules-right"]
wifi = bar["custom/network"]
assert "custom/network" in bar["modules-right"]
assert wifi["on-click"].endswith("ws wifi")
assert wifi["on-click-right"] == "nm-connection-editor"
assert "tray" not in bar["modules-right"]
assert Path("dot_config/waybar/network-status.py").is_file()
airplane = bar["custom/airplane"]
assert "custom/airplane" in bar["modules-right"]
assert airplane["on-click"] == "$HOME/.local/bin/ws-airplane toggle"
assert airplane["exec"] == "$HOME/.local/bin/ws-airplane status"
assert Path("dot_local/bin/ws-airplane").stat().st_mode & 0o111
assert Path("dot_local/bin/ws-waybar-start").stat().st_mode & 0o111
assert "exec_always ~/.local/bin/ws-waybar-start" in Path("dot_config/sway/config").read_text()
assert "default_border pixel 2" in Path("dot_config/sway/config").read_text()
assert "default_floating_border pixel 2" in Path("dot_config/sway/config").read_text()
assert "[all] border pixel 2" in Path("dot_local/bin/ws-window-decorations").read_text()
assert "[all] floating_border pixel 2" in Path("dot_local/bin/ws-window-decorations").read_text()
theme_service = Path("dot_config/systemd/user/ws-theme-apply.service").read_text()
assert "ExecStart=%h/.local/bin/ws-theme-session" in theme_service
assert "WantedBy=graphical-session.target" in theme_service
session_start = Path("dot_local/bin/ws-session").read_text()
assert "systemctl --user start --no-block ws-theme-apply.service" in session_start
assert "could not queue the selected theme" in session_start
assert Path("dot_local/bin/ws-theme-session").stat().st_mode & 0o111
notification_service = Path("dot_local/share/dbus-1/services/org.freedesktop.Notifications.service").read_text()
assert "Name=org.freedesktop.Notifications" in notification_service
assert "SystemdService=swaync.service" in notification_service
swayfx_launcher = Path("dot_local/bin/ws-swayfx-session").read_text()
assert swayfx_launcher.index('export LD_LIBRARY_PATH="/opt/swayfx/lib') < swayfx_launcher.index('/opt/swayfx/bin/sway --version')
assert 'LD_LIBRARY_PATH="/opt/swayfx/lib' in Path("scripts/workstation-swayfx-session").read_text()
compile((p / "panel.py").read_text(), "panel.py", "exec")
# Full-screen overlays must cover the space reserved by Waybar and the dock.
for overlay in [
    p / "panel.py",
    *(Path("dot_local/bin") / name for name in ("ws-saver", "ws-minimize")),
]:
    source = overlay.read_text()
    assert re.search(r"Layer\.set_exclusive_zone\(win,\s*-1\)", source), overlay
    assert all(
        "Layer.Edge." + edge in source for edge in ("LEFT", "RIGHT", "TOP", "BOTTOM")
    ), overlay
import tempfile

from plugins import actions, calculate

assert (
    calculate("=2*(5+3)") == "16"
    and calculate("=1/0") is None
    and calculate("=exec(1)") is None
)
read = runpy.run_path("dot_local/bin/ws-battery")["read"]
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / "BAT0").mkdir()
    (root / "ADP1").mkdir()
    (root / "BAT0/capacity").write_text("9")
    for ac, state, style in [
        ("1", "Full", "plugged"),
        ("1", "Charging", "charging"),
        ("1", "Not charging", "plugged"),
        ("0", "Discharging", "critical"),
    ]:
        (root / "ADP1/online").write_text(ac)
        (root / "BAT0/status").write_text(state)
        assert read(root)["class"] == style
    (root / "bad.json").write_text("{}")
    (root / "repo-ok.json").write_text('{"name":"Test","argv":["true"]}')
    (root / "legacy.json").write_text('{"name":"Old action","argv":["true"]}')
    assert len(list(actions(root))) == 1
for f in ["ws-preview", "ws-dictate", "ws-lock", "ws-battery", "ws-osd"]:
    compile(Path("dot_local/bin", f).read_text(), f, "exec")
import tomllib
from superfile import render

for colors in palettes.values():
    values = [colors[k] for k in ("bg", "surface", "fg", "accent", "secondary")]
    result = tomllib.loads(render(*values, *(["#112233"] * 5), colors["light"]))
    assert result["file_panel_border_active"] == colors["accent"]
    assert result["sidebar_bg"] == colors["surface"]
assert "Alt+{n-start" not in (p / "panel.py").read_text()
import answers

assert answers.answer("12 km to mi").startswith("7.456")
assert answers.answer("32 f to c") == "0 C"
assert answers.answer("time Colombo") and answers.answer("time ../etc") is None
assert answers.answer("2+3*4") == "14"
with tempfile.TemporaryDirectory() as temp:
    answers.cache = Path(temp) / "fx"
    answers.cache.write_text('[{"quote":"LKR","rate":320,"date":"2026-01-01"}]')
    assert answers.answer("2 USD to LKR") == "640.00 LKR  2026-01-01"
for script in ["ws-maximize", "ws-rates"]:
    compile(Path("dot_local/bin", script).read_text(), script, "exec")
