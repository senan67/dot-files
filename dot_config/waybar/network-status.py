#!/usr/bin/env python3
"""Keep a clickable Wi-Fi control visible, even when offline."""

import json
import subprocess


def run(*args):
    try:
        result = subprocess.run(
            ["nmcli", "--terse", *args],
            capture_output=True,
            text=True,
            timeout=2,
        )
        return result.stdout.strip().splitlines() if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def value(*args):
    try:
        result = subprocess.run(
            ["nmcli", "--get-values", *args],
            capture_output=True,
            text=True,
            timeout=2,
        )
        return result.stdout.strip() if result.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def fields(row):
    """Split nmcli's escaped terse fields without breaking SSIDs with ':'."""
    result, field = [], []
    escaped = False
    for char in row:
        if escaped:
            field.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":":
            result.append("".join(field))
            field = []
        else:
            field.append(char)
    if escaped:
        field.append("\\")
    result.append("".join(field))
    return result


radio = run("radio", "wifi")
devices = run("--fields", "TYPE,STATE,DEVICE,CONNECTION", "device", "status")
wifi_scan = run(
    "--fields", "IN-USE,SIGNAL,SSID", "device", "wifi", "list", "--rescan", "no"
)
active_wifi = next(
    (
        parts
        for row in wifi_scan or []
        if (parts := fields(row))[:1] == ["*"] and len(parts) >= 3
    ),
    None,
)
device_rows = [fields(row) for row in devices or []]
wifi_device = next(
    (
        parts
        for parts in device_rows
        if len(parts) >= 3 and parts[0] == "wifi" and parts[1].startswith("connected")
    ),
    None,
)
lan_connected = any(
    len(parts) >= 2 and parts[0] == "ethernet" and parts[1].startswith("connected")
    for parts in device_rows
)

if active_wifi:
    _, signal, ssid = active_wifi[:3]
    text = f"󰖩 {ssid[:12]} {signal}%" if signal.isdigit() else f"󰖩 {ssid[:16]}"
    tooltip = f"Connected to {ssid} · {signal}% signal\nClick to view connected and nearby networks"
    state = "connected"
elif wifi_device:
    device = wifi_device[2]
    profile = value("GENERAL.CONNECTION", "device", "show", device) if device else ""
    ssid = (
        value("802-11-wireless.ssid", "connection", "show", profile)
        if profile and profile != "--"
        else ""
    ) or profile or "Wi-Fi"
    text = f"󰖩 {ssid[:16]}"
    tooltip = f"Connected to {ssid} · {signal}% signal\nClick to view connected and nearby networks"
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
    if radio is None and devices is None and wifi_scan is None:
        text = "󰖩 Status?"
        tooltip = "Could not read NetworkManager status · Click to open Wi-Fi controls"
        state = "unknown"
    else:
        text = "󰖩 Offline"
        tooltip = "Not connected · Click to choose a Wi-Fi network"
        state = "disconnected"

print(json.dumps({"text": text, "tooltip": tooltip, "class": state}))
