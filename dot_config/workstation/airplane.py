"""Toggle airplane mode while remembering the user's previous radio states."""

import json
import os
from pathlib import Path
import subprocess
import tempfile


class AirplaneError(RuntimeError):
    pass


def command(args):
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=5, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise AirplaneError(f"Cannot run {args[0]}: {error}") from error
    if result.returncode:
        raise AirplaneError(result.stderr.strip() or f"{args[0]} exited {result.returncode}")
    return result.stdout.strip()


def radio(name, run=command):
    value = run(["nmcli", "radio", name]).strip().lower()
    if value not in {"enabled", "disabled"}:
        raise AirplaneError(f"Unexpected NetworkManager {name} state: {value or 'empty'}")
    return value == "enabled"


def bluetooth(run=command):
    try:
        output = run(["bluetoothctl", "show"])
    except AirplaneError as error:
        message = str(error)
        if "No such file" in message or "No default controller" in message:
            return None
        raise
    if "No default controller available" in output:
        return None
    for line in output.splitlines():
        if line.strip().startswith("Powered:"):
            return line.split(":", 1)[1].strip().lower() == "yes"
    return None


def states(run=command):
    return {"wifi": radio("wifi", run), "wwan": radio("wwan", run), "bluetooth": bluetooth(run)}


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".airplane-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(value, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def set_states(value, run=command):
    for name in ("wifi", "wwan"):
        enabled = value.get(name)
        if isinstance(enabled, bool):
            run(["nmcli", "radio", name, "on" if enabled else "off"])
    enabled = value.get("bluetooth")
    if isinstance(enabled, bool):
        run(["bluetoothctl", "power", "on" if enabled else "off"])


def status(home=None, run=command):
    home = Path(home or Path.home())
    active = home / ".local/state/workstation/airplane.json"
    on = active.is_file()
    current = states(run)
    return {
        "text": "󰀝" if on else "󰀟",
        "class": "enabled" if on else "disabled",
        "tooltip": (
            "Airplane mode on · Wi-Fi, cellular and Bluetooth disabled\n"
            "Click to restore their previous states"
            if on
            else "Airplane mode off · Click to disable wireless radios"
        ),
        "radios": current,
    }


def toggle(home=None, run=command):
    home = Path(home or Path.home())
    active = home / ".local/state/workstation/airplane.json"
    if active.exists():
        try:
            previous = json.loads(active.read_text())
        except (OSError, json.JSONDecodeError) as error:
            raise AirplaneError(f"Cannot read saved radio state: {error}") from error
        if not isinstance(previous, dict) or any(
            not isinstance(previous.get(key), bool | type(None))
            for key in ("wifi", "wwan", "bluetooth")
        ):
            raise AirplaneError("Saved radio state is invalid; refusing to guess")
        set_states(previous, run)
        active.unlink()
    else:
        previous = states(run)
        save(active, previous)
        try:
            target = {
                "wifi": False,
                "wwan": False,
                # None means there is no Bluetooth controller to change.
                "bluetooth": False if previous["bluetooth"] is not None else None,
            }
            set_states(target, run)
        except AirplaneError:
            try:
                set_states(previous, run)
                active.unlink(missing_ok=True)
            except AirplaneError:
                pass
            raise
    return status(home, run)
