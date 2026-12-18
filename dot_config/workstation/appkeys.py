"""Add actual installed application shortcuts to desktop search."""

import shutil
import subprocess as sp
from pathlib import Path

import tomllib


def extra():
    file = Path.home() / ".config/superfile/hotkeys.toml"
    if file.exists():
        for action, keys in tomllib.loads(file.read_text()).items():
            if isinstance(keys, list) and keys and isinstance(keys[0], str):
                yield (
                    "   Superfile • "
                    + action.replace("_", " ")
                    + "\t"
                    + " / ".join(filter(None, keys)),
                    "",
                )
    if shutil.which("tmux"):
        result = sp.run(
            ["tmux", "list-keys", "-T", "prefix"],
            check=False,
            capture_output=True,
            text=True,
        )
        source = "Tmux"
        if result.returncode:
            import tempfile

            with tempfile.TemporaryDirectory() as folder:
                result = sp.run(
                    [
                        "tmux",
                        "-S",
                        folder + "/socket",
                        "-f",
                        "/dev/null",
                        "start-server",
                        ";",
                        "list-keys",
                        "-T",
                        "prefix",
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                )
            source = "Tmux defaults"
        for line in result.stdout.splitlines():
            parts = line.split()
            if "prefix" in parts:
                key, *cmd = parts[parts.index("prefix") + 1 :]
                if cmd:
                    yield ("   " + source + " • " + cmd[0] + "\tPrefix " + key, "")
