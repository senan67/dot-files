"""User-installed repository plugins with explicit Sway and Waybar integrations."""

import argparse
import fcntl
import json
import os
import re
import shlex
import shutil
import subprocess as sp
import tempfile
from pathlib import Path

HOME = Path.home()
ROOT = HOME / ".local/share/workstation/plugins"
CONFIG = HOME / ".config/workstation/plugins"
BAR = HOME / ".config/waybar/config.jsonc"
STATE = ROOT / "installed.json"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
        json.dump(value, f, indent=2)
        f.write("\n")
    os.replace(f.name, path)


def read(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def execute(args, **kwargs):
    try:
        sp.run(list(map(str, args)), check=True, **kwargs)
    except sp.CalledProcessError as exc:
        raise ValueError(
            "Command failed: " + shlex.join(list(map(str, args[:3])))
        ) from exc


def identity(value):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,100}", value):
        raise ValueError("Invalid plugin identifier")
    return value


def manifest(repo, url):
    native = repo / "workstation-plugin.json"
    if native.exists():
        data = read(native, {})
        if data.get("schemaVersion") != 1:
            raise ValueError("Unsupported plugin schema version")
        identity(data["id"])
        if data.get("release"):
            data.setdefault("requires", data["release"]["binaries"])
        if not isinstance(data.get("name"), str):
            raise ValueError("Plugin needs a display name")
        for action in data.get("actions", []):
            if (
                not isinstance(action.get("name"), str)
                or not isinstance(action.get("argv"), list)
                or not action["argv"]
                or not all(isinstance(a, str) and "\0" not in a for a in action["argv"])
            ):
                raise ValueError("Invalid plugin action")
        if not data.get("actions") and not data.get("waybar"):
            raise ValueError("Plugin has no supported actions or bar widgets")
        for widget in data.get("waybar", []):
            if not re.fullmatch(
                r"custom/[a-zA-Z0-9_-]+", widget["id"]
            ) or not isinstance(widget.get("config"), dict):
                raise ValueError("Invalid bar widget")
        return data
    # A repository adapter uses the portable CLI, not a shell-specific QML UI.
    if (
        url.rstrip("/").removesuffix(".git")
        == "https://github.com/akitaonrails/ai-usagebar"
    ):
        return {
            "schemaVersion": 1,
            "id": "akitaonrails.ai-usagebar",
            "name": "AI Usage",
            "build": "usagebar",
            "requires": ["ai-usagebar", "ai-usagebar-tui"],
            "actions": [
                {
                    "name": "AI usage",
                    "argv": [
                        "ws-launch",
                        "org.workstation.AIUsage",
                        "ghostty",
                        "--class=org.workstation.AIUsage",
                        "--gtk-single-instance=false",
                        "-e",
                        "ai-usagebar-tui",
                    ],
                }
            ],
            "waybar": [
                {
                    "id": "custom/ws-ai-usage",
                    "config": {
                        "exec": "ai-usagebar --json",
                        "return-type": "json",
                        "interval": 300,
                        "tooltip": True,
                        "on-click": "ws-plugin open akitaonrails.ai-usagebar",
                    },
                }
            ],
        }
    upstream = read(repo / "manifest.json", {})
    kinds = upstream.get("kinds", [])
    if kinds:
        ident = identity(upstream.get("id", ""))
        return {
            "schemaVersion": 1,
            "id": ident,
            "name": upstream.get("name", ident),
            "runtime": "qml-shell",
            "requires": ["quickshell"],
            "actions": [],
            "waybar": [],
            "entryPoints": upstream.get("entryPoints", {}),
            "compatibility": "Requires the QML plugin host, its shared UI modules and matching desktop services.",
        }
    raise ValueError(
        "No workstation-plugin.json was found. This repository needs a compatible plugin manifest."
    )


def prepare(entry, force=False, source=False):
    if entry.get("runtime") == "qml-shell":
        raise ValueError(
            entry["name"]
            + " was downloaded but cannot start. "
            + entry["compatibility"]
        )
    if entry.get("build") == "usagebar" or entry.get("release"):
        output = Path(entry["path"]) / "runtime"
        bins = output / "bin"
        if entry.get("build") == "usagebar":
            entry.setdefault(
                "release",
                {
                    "repository": "https://github.com/akitaonrails/ai-usagebar",
                    "asset": "ai-usagebar-linux-{arch}.tar.gz",
                    "binaries": ["ai-usagebar", "ai-usagebar-tui"],
                },
            )
        if source:
            if entry.get("build") != "usagebar":
                raise ValueError("No source build recipe is available")
            execute(
                [
                    "cargo",
                    "install",
                    "--force",
                    "--locked",
                    "--path",
                    entry["path"],
                    "--root",
                    output,
                    "--bin",
                    "ai-usagebar",
                    "--bin",
                    "ai-usagebar-tui",
                ]
            )
        elif force or not all(
            shutil.which(name) or (bins / name).exists() for name in entry["requires"]
        ):
            from plugin_release import install

            install(entry, force)
        for name in entry["requires"]:
            target = HOME / ".local/bin" / name
            if shutil.which(name):
                continue
            if target.exists() or target.is_symlink():
                raise ValueError("Executable path is already in use: " + name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(bins / name)
    missing = [name for name in entry.get("requires", []) if not shutil.which(name)]
    if missing:
        raise ValueError("Missing requirements: " + ", ".join(missing))


def refresh_bar(entries):
    configs = read(BAR, {})
    bars = configs if isinstance(configs, list) else [configs]
    managed = {w["id"] for e in entries.values() for w in e.get("waybar", [])}
    for bar in bars:
        for side in ("left", "center", "right"):
            key = "modules-" + side
            bar[key] = [name for name in bar.get(key, []) if name not in managed]
        for ident in managed:
            bar.pop(ident, None)
        for entry in entries.values():
            if not entry.get("enabled"):
                continue
            for widget in entry.get("waybar", []):
                ident = widget["id"]
                if ident in bar:
                    raise ValueError("Bar widget name is already in use: " + ident)
                bar[ident] = widget["config"]
                bar.setdefault("modules-right", []).insert(0, ident)
    write(BAR, configs)
    sp.run(
        ["pkill", "-USR2", "-u", str(os.getuid()), "-x", "waybar"],
        check=False,
        stdout=sp.DEVNULL,
        stderr=sp.DEVNULL,
    )


def activate(entries, ident, enabled):
    entry = entries[ident]
    if enabled:
        prepare(entry)
    entry["enabled"] = enabled
    refresh_bar(entries)
    (CONFIG / ("repo-" + ident + ".json")).unlink(missing_ok=True)
    for old in CONFIG.glob("repo-" + ident + "-*.json"):
        old.unlink()
    if enabled:
        for index, action in enumerate(entry.get("actions", [])):
            write(
                CONFIG / ("repo-" + ident + "-" + str(index) + ".json"),
                {
                    "name": action["name"],
                    "argv": ["ws-plugin", "open", ident, "--action", str(index)],
                },
            )
    write(STATE, entries)


def add(url, enabled):
    if not re.fullmatch(
        r"https://[a-zA-Z0-9.-]+/[a-zA-Z0-9_./-]+(?:\.git)?", url
    ) or ".." in url.split("/"):
        raise ValueError("Use an HTTPS repository URL")
    entries = read(STATE, {})
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="download-") as folder:
        repo = Path(folder) / "source"
        execute(
            [
                "git",
                "-c",
                "core.hooksPath=/dev/null",
                "clone",
                "--depth=1",
                "--",
                url,
                repo,
            ]
        )
        data = manifest(repo, url)
        ident = identity(data["id"])
        if ident in entries:
            raise ValueError("Already installed. Use ws plugin update " + ident)
        existing_bar = read(BAR, {})
        bars = existing_bar if isinstance(existing_bar, list) else [existing_bar]
        other_widgets = {w["id"] for e in entries.values() for w in e.get("waybar", [])}
        for widget in data.get("waybar", []):
            if widget["id"] in other_widgets or any(widget["id"] in b for b in bars):
                raise ValueError("Bar widget name is already in use: " + widget["id"])
        destination = ROOT / ident
        if destination.exists():
            raise ValueError("Plugin directory already exists")
        shutil.move(repo, destination)
    entry = dict(data, path=str(destination), url=url, enabled=False)
    entries[ident] = entry
    write(STATE, entries)
    if enabled:
        activate(entries, ident, True)
    print(("Enabled " if enabled else "Added ") + entry["name"])


def update(entries, ident):
    entry = entries[ident]
    execute(
        [
            "git",
            "-c",
            "core.hooksPath=/dev/null",
            "-C",
            entry["path"],
            "pull",
            "--ff-only",
        ]
    )
    new = manifest(Path(entry["path"]), entry["url"])
    if new["id"] != ident:
        raise ValueError("Updated plugin identifier changed")
    candidate = dict(new, path=entry["path"], url=entry["url"], enabled=False)
    was = entry.get("enabled", False)
    if was:
        prepare(candidate, force=True)
    activate(entries, ident, False)
    entries[ident] = candidate
    activate(entries, ident, was)


def schedule(enabled):
    unit = HOME / ".config/systemd/user/ws-plugin-update.timer"
    wants = unit.parent / "timers.target.wants" / unit.name
    wants.parent.mkdir(parents=True, exist_ok=True)
    if enabled and not wants.exists():
        wants.symlink_to("../" + unit.name)
    if not enabled:
        wants.unlink(missing_ok=True)
    sp.run(
        ["systemctl", "--user", "daemon-reload"],
        check=False,
        stdout=sp.DEVNULL,
        stderr=sp.DEVNULL,
    )
    result = sp.run(
        ["systemctl", "--user", "start" if enabled else "stop", unit.name],
        check=False,
        stdout=sp.DEVNULL,
        stderr=sp.DEVNULL,
    )
    print(
        "Automatic plugin updates "
        + ("enabled" if enabled else "disabled")
        + (" for the next desktop login" if result.returncode else "")
    )


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="ws plugin", description="Manage Workstation repository plugins"
    )
    commands = parser.add_subparsers(dest="action", required=True)
    p = commands.add_parser("add")
    p.add_argument("url")
    p.add_argument("--enable", action="store_true", default=True)
    for name in ("enable", "disable", "remove", "update", "open", "build", "info"):
        p = commands.add_parser(name)
        p.add_argument("id")
        if name == "open":
            p.add_argument("--action", dest="action_index", type=int, default=0)
    commands.add_parser("list")
    commands.add_parser("update-all")
    p = commands.add_parser("auto")
    p.add_argument("state", choices=["on", "off"])
    args = parser.parse_args(argv)
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / "manager.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError(
                "Another plugin operation is running. Cancel its terminal before retrying."
            )
        if args.action == "auto":
            return schedule(args.state == "on")
        if args.action == "add":
            entries = read(STATE, {})
            existing = next(
                (ident for ident, e in entries.items() if e["url"] == args.url), None
            )
            if existing:
                if args.enable:
                    activate(entries, existing, True)
                print(
                    "Enabled existing plugin" if args.enable else "Plugin already added"
                )
                return
            return add(args.url, args.enable)
        entries = read(STATE, {})
        if args.action == "update-all":
            failures = []
            for ident in list(entries):
                try:
                    update(entries, ident)
                except (OSError, ValueError, sp.SubprocessError) as error:
                    failures.append(ident + ": " + str(error))
            if failures:
                raise ValueError("Updates failed: " + "; ".join(failures))
            return
        if args.action == "list":
            for ident, entry in entries.items():
                print(
                    ident
                    + "\t"
                    + ("enabled" if entry.get("enabled") else "disabled")
                    + "\t"
                    + entry["name"]
                )
            return
        ident = identity(args.id)
        if ident not in entries:
            raise ValueError("Plugin is not installed: " + ident)
        entry = entries[ident]
        if args.action == "info":
            print(entry.get("compatibility", "Portable Workstation plugin"))
            print(
                "Missing programs: "
                + (
                    ", ".join(
                        p for p in entry.get("requires", []) if not shutil.which(p)
                    )
                    or "none"
                )
            )
        elif args.action == "build":
            prepare(entry, force=True, source=True)
        elif args.action in ("enable", "disable"):
            activate(entries, ident, args.action == "enable")
        elif args.action == "open":
            if not entry.get("enabled"):
                raise ValueError("Plugin is disabled")
            actions = entry.get("actions", [])
            if not actions:
                raise ValueError("This plugin has no menu action")
            if not 0 <= args.action_index < len(actions):
                raise ValueError("Invalid action index")
            command = [
                a.replace("{plugin}", entry["path"])
                for a in actions[args.action_index]["argv"]
            ]
            # Do not hold the management lock while an interactive plugin runs.
            fcntl.flock(lock, fcntl.LOCK_UN)
            execute(command)
        elif args.action == "update":
            update(entries, ident)
        elif args.action == "remove":
            activate(entries, ident, False)
            for binary in entry.get("requires", []):
                target = HOME / ".local/bin" / binary
                if target.is_symlink() and target.resolve().is_relative_to(
                    Path(entry["path"])
                ):
                    target.unlink()
            shutil.rmtree(entry["path"])
            del entries[ident]
            write(STATE, entries)
            print("Removed " + entry["name"])
