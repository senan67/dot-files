"""Choose the GTK monitor that hosts Sway's focused workspace."""

import json
import subprocess


def preferred_monitor(display):
    """Prefer an attached external screen, then the focused Sway output."""
    fallback = display.get_primary_monitor() or display.get_monitor(0)
    if fallback is None:
        return None
    try:
        workspaces = json.loads(
            subprocess.check_output(
                ["swaymsg", "-r", "-t", "get_workspaces"],
                text=True,
                timeout=1,
            )
        )
        outputs = json.loads(
            subprocess.check_output(
                ["swaymsg", "-r", "-t", "get_outputs"],
                text=True,
                timeout=1,
            )
        )
        workspace = next(item for item in workspaces if item.get("focused"))
        active = [item for item in outputs if item.get("active")]
        focused_name = workspace.get("output")
        external = [
            item
            for item in active
            if not item.get("name", "").startswith(("eDP-", "LVDS-"))
        ]
        output = next(
            (item for item in external if item.get("name") == focused_name),
            next(
                (item for item in external if item.get("name") == "HDMI-A-1"),
                next(iter(external), None),
            ),
        )
        if output is None:
            output = next(item for item in active if item.get("name") == focused_name)
        rect = output["rect"]
        cx = rect["x"] + rect["width"] / 2
        cy = rect["y"] + rect["height"] / 2
        best = (0, fallback)
        for index in range(display.get_n_monitors()):
            monitor = display.get_monitor(index)
            geometry = monitor.get_geometry()
            if (
                geometry.x <= cx < geometry.x + geometry.width
                and geometry.y <= cy < geometry.y + geometry.height
            ):
                return monitor
            overlap = max(
                0,
                min(rect["x"] + rect["width"], geometry.x + geometry.width)
                - max(rect["x"], geometry.x),
            ) * max(
                0,
                min(rect["y"] + rect["height"], geometry.y + geometry.height)
                - max(rect["y"], geometry.y),
            )
            if overlap > best[0]:
                best = (overlap, monitor)
        return best[1]
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, StopIteration):
        return fallback


def monitor_ui_scale(monitor):
    """Scale UI spacing gently for the logical size of the target screen."""
    geometry = monitor.get_geometry()
    return max(0.78, min(1.18, min(geometry.width / 1920, geometry.height / 1080)))
