#!/usr/bin/env python3
"""Keep a clickable Wi-Fi control visible, even when offline."""

import json
import subprocess


def run(*args):
    try:
        result = subprocess.run(
            ["nmcli", "--terse", "--escape", "no", *args],
            capture_output=True,
            text=True,
            timeout=2,
        )
        return result.stdout.strip().splitlines() if result.returncode == 0 else []
    except (OSError, subprocess.TimeoutExpired):
        return []


radio = run("radio", "wifi")
devices = run("--fields", "TYPE,STATE,CONNECTION", "device", "status")
wifi_connected = any(row.startswith("wifi:connected:") for row in devices)
lan_connected = any(row.startswith("ethernet:connected:") for row in devices)

if wifi_connected:
    signal = next(
        (row.rsplit(":", 1)[-1] for row in run("--fields", "IN-USE,SIGNAL", "device", "wifi") if row.startswith("*:")),
        "?",
    )
    text = f"󰖩 {signal}%" if signal.isdigit() else "󰖩 Wi-Fi"
    tooltip = f"Wi-Fi connected · {signal}% signal\nClick to manage networks"
    state = "connected"
elif lan_connected:
    text = "󰈀 LAN"
    tooltip = "Connected by cable · Wi-Fi is available from this control"
    state = "lan"
elif radio and radio[0] == "disabled":
    text = "󰖩 Off"
    tooltip = "Wi-Fi is turned off · Click to manage connections"
    state = "disconnected"
else:
    text = "󰖩 Offline"
    tooltip = "Not connected · Click to choose a Wi-Fi network"
    state = "disconnected"

print(json.dumps({"text": text, "tooltip": tooltip, "class": state}))
