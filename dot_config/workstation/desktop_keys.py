"""Small Sway equivalents for desktop shortcuts."""

import json
import os
import subprocess as sp
import sys
from pathlib import Path


def focused(node):
    if node.get("focused"):
        return node
    for child in node.get("nodes", []) + node.get("floating_nodes", []):
        found = focused(child)
        if found:
            return found


def clipboard(action, node):
    terminal = (
        node.get("app_id") or (node.get("window_properties") or {}).get("class", "")
    ).lower()
    terminal = terminal in (
        "ghostty",
        "com.mitchellh.ghostty",
        "alacritty",
        "foot",
        "kitty",
    ) or terminal.startswith("org.workstation.")
    if action == "cut" and terminal:
        return []
    key = {"copy": "c", "paste": "v", "cut": "x", "select-all": "a"}[action]
    if terminal and action == "select-all":
        return []
    return ["wtype", "-M", "ctrl", *(["-M", "shift"] if terminal else []), "-k", key]


def main(action):
    if action == "battery":
        cells = sorted(Path("/sys/class/power_supply").glob("BAT*"))
        message = "No battery detected"
        if cells:
            cell = cells[0]
            message = (
                (cell / "capacity").read_text().strip()
                + "% · "
                + (cell / "status").read_text().strip()
            )
        sp.run(["notify-send", "Battery", message], check=True)
        return
    if action in ("gaps", "desktop-mode"):
        state = Path(os.environ["XDG_RUNTIME_DIR"]) / ("ws-" + action)
        if state.exists():
            values = json.loads(state.read_text())
            state.unlink()
        else:
            config = (Path.home() / ".config/sway/config").read_text()
            import re

            values = {}
            for side in ("inner", "outer"):
                match = re.search(r"(?m)^gaps " + side + r" (\d+)", config)
                values[side] = int(match[1]) if match else 0
            state.write_text(json.dumps(values))
            values = {"inner": 0, "outer": 0}
        sp.run(
            [
                "swaymsg",
                "; ".join(
                    "gaps " + side + " all set " + str(value)
                    for side, value in values.items()
                ),
            ],
            check=True,
        )
        if action == "desktop-mode":
            sp.run(
                ["pkill", "-USR1", "-u", str(os.getuid()), "-x", "waybar"], check=False
            )
        return
    tree = json.loads(sp.check_output(["swaymsg", "-rt", "get_tree"]))
    command = clipboard(action, focused(tree) or {})
    if command:
        sp.run(command, check=True)


if __name__ == "__main__":
    main(sys.argv[1])
