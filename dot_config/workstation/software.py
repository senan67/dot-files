"""Graphical software actions. Revalidate the selected package before changing it."""

import os
import re
import subprocess as sp
from pathlib import Path


def read(argv):
    return sp.check_output(
        argv,
        text=True,
        stderr=sp.DEVNULL,
        timeout=60 if "-s" in argv else 4,
        env=dict(os.environ, LC_ALL="C.UTF-8"),
    )


def inventory(kind):
    if kind == "APT":
        fmt = "${db:Status-Abbrev}\\t${binary:Package}\\t${Essential}\\t${Protected}\\t${Priority}\\n"
        for line in read(["dpkg-query", "-W", "-f=" + fmt]).splitlines():
            state, name, essential, protected, priority = line.split("\t")
            if (
                state[1:2] != "i"
                or "yes" in (essential, protected)
                or priority == "required"
            ):
                continue
            if re.fullmatch(r"[a-z0-9][a-z0-9.+-]*(?::[a-z0-9-]+)?", name):
                yield name, name
    elif kind == "Ubuntu apps":
        from gi.repository import GioUnix

        available = dict(inventory("APT"))
        for line in read(
            ["dpkg-query", "-S", "/usr/share/applications/*.desktop"]
        ).splitlines():
            name, _, file = line.partition(": ")
            if name not in available:
                continue
            try:
                entry = GioUnix.DesktopAppInfo.new_from_filename(file)
            except TypeError:
                continue
            if entry and entry.should_show():
                yield name, entry.get_display_name() + "  ·  " + name
    elif kind == "Flatpak":
        for line in read(
            ["flatpak", "list", "--app", "--columns=application,name,installation"]
        ).splitlines():
            ident, label, scope = line.split("\t")
            if scope in ("user", "system") and re.fullmatch(r"[\w.-]+", ident):
                yield scope + ":" + ident, f"{label}  {ident}  ({scope})"
    elif kind == "Snap":
        # Read the installed mounts without starting snapd or blocking the menu.
        for mount in sorted(Path("/snap").glob("*/current")):
            name = mount.parent.name
            if mount.exists() and re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name):
                yield name, name


def available(kind, fonts=False):
    if kind == "APT":
        fmt = "${db:Status-Abbrev}\\t${Package}\\n"
        existing = {
            line.split("\t")[1]
            for line in read(["dpkg-query", "-W", "-f=" + fmt]).splitlines()
            if line[1:2] == "i"
        }
        for name in read(
            ["apt-cache", "pkgnames"] + (["fonts-"] if fonts else [])
        ).splitlines():
            if (
                name not in existing
                and name != "spotifast"
                and re.fullmatch("[a-z0-9][a-z0-9.+-]+", name)
            ):
                yield name, name
    elif kind == "Flatpak":
        installed = {key.split(":")[1] for key, _ in inventory(kind)}
        for scope in ("user", "system"):
            for row in read(
                [
                    "flatpak",
                    "remote-ls",
                    "--cached",
                    "--app",
                    "--" + scope,
                    "--columns=application,name,origin",
                ]
            ).splitlines():
                ident, label, remote = row.split("\t")
                if (
                    ident not in installed
                    and re.fullmatch(r"[\w.-]+", ident)
                    and re.fullmatch(r"[\w][\w.-]*", remote)
                ):
                    yield f"{scope}:{remote}:{ident}", label + "  ·  " + ident
                    installed.add(ident)


def rows(kind, action="Remove", fonts=False):
    try:
        packages = available(kind, fonts) if action == "Install" else inventory(kind)
        if fonts:
            packages = ((k, v) for k, v in packages if k.startswith("fonts-"))
        manager = "APT" if kind == "Ubuntu apps" else kind
        result = [
            (label + "\t" + action, "", ("manage", manager, action, ident))
            for ident, label in sorted(packages, key=lambda row: row[1].casefold())
        ]
        return result, None
    except (OSError, sp.SubprocessError, ValueError):
        return [("Package list unavailable", "", "Software")], None


def plan(kind, action, ident):
    auth = (
        ["/usr/bin/sudo.ws", "-A", "--"]
        if Path("/usr/bin/sudo.ws").exists()
        else ["/usr/bin/pkexec", "--disable-internal-agent"]
    )
    if (kind, action, ident) == ("APT", "Replace", "spotifast"):
        args = [
            "/usr/bin/apt-get",
            "-y",
            "--no-auto-remove",
            "install",
            "cliamp",
            "spotifast-",
        ]
        preview = read([args[0], "-s", *args[1:]])
        changes = [
            tuple(row.split()[:2])
            for row in preview.splitlines()
            if row.startswith(("Remv ", "Inst ", "Purg "))
        ]
        if ("Remv", "spotifast") not in changes or set(changes) - {
            ("Remv", "spotifast"),
            ("Inst", "cliamp"),
        }:
            raise ValueError("Package list changed. Reopen Music.")
        return auth + args
    if action not in ("Install", "Update", "Remove", "Refresh"):
        raise ValueError("Unknown action")
    if action == "Refresh" and kind == "APT" and ident == "lists":
        return auth + ["/usr/bin/apt-get", "--error-on=any", "update"]
    if action == "Refresh":
        raise ValueError("Invalid refresh")
    if ident == "*" and action == "Update":
        if kind == "APT":
            return auth + [
                "/usr/bin/apt-get",
                "-y",
                "--no-remove",
                "-o",
                "Dpkg::Options::=--force-confold",
                "upgrade",
            ]
        if kind == "Flatpak":
            return ["/usr/bin/flatpak", "update", "--noninteractive", "-y"]
        if kind == "Snap":
            return auth + ["/usr/bin/snap", "refresh"]
    if kind == "Snap" and action == "Install":
        if not re.fullmatch("[a-z0-9][a-z0-9-]{0,38}[a-z0-9]", ident):
            raise ValueError("Enter a valid Snap name")
        return auth + ["/usr/bin/snap", "install", ident]
    choices = available(kind) if action == "Install" else inventory(kind)
    if not any(key == ident for key, _ in choices):
        raise ValueError("Package list changed. Reopen the list.")
    if kind == "APT":
        args = ["/usr/bin/apt-get", "-y", "-o", "Dpkg::Options::=--force-confold"]
        if action == "Remove":
            # Do not silently accept a transaction that also removes another package.
            args += ["--no-auto-remove", "remove", ident]
            simulation = read([args[0], "-s", *args[1:]])
            removed = [
                line.split()[1]
                for line in simulation.splitlines()
                if line.startswith("Remv ")
            ]
            if (
                len(removed) != 1
                or removed[0].split(":")[0] != ident.split(":")[0]
                or re.search("(?m)^(Inst|Purg) ", simulation)
            ):
                raise ValueError(
                    "Other packages would change. Use Software Center to review dependencies."
                )
        else:
            args += ["--no-remove"]
            if action == "Update":
                args.append("--only-upgrade")
            args += ["install", ident]
        return auth + args
    if kind == "Flatpak":
        scope, *refs = ident.split(":")
        return [
            "/usr/bin/flatpak",
            {"Install": "install", "Update": "update", "Remove": "uninstall"}[action],
            "--" + scope,
            "--app",
            "--noninteractive",
            "-y",
            *refs,
        ]
    if kind == "Snap":
        return auth + [
            "/usr/bin/snap",
            "refresh" if action == "Update" else "remove",
            ident,
        ]
    raise ValueError("Unknown source")


def notify(text):
    sp.run(
        ["notify-send", "--app-name=Workstation", "--", "Workstation", text],
        check=False,
    )


def package_lock():
    import fcntl

    # Return the open file so manage() can hold the lock for the whole operation.
    lock = open(Path(os.environ["XDG_RUNTIME_DIR"]) / "ws-software.lock", "a+")  # noqa: SIM115
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.seek(0)
        operation = lock.read(160).strip()
        lock.close()
        raise BlockingIOError(
            (operation or "Software update") + " is still in progress."
        )
    return lock


def manage(kind, action, ident):
    try:
        lock = package_lock()
    except BlockingIOError as error:
        return notify(str(error))
    label = kind if ident in ("*", "lists") else ident.split(":")[-1]
    lock.truncate(0)
    lock.write(
        label
        + " "
        + {
            "Install": "installation",
            "Remove": "removal",
            "Update": "update",
            "Refresh": "refresh",
            "Replace": "replacement",
        }[action]
    )
    lock.flush()
    env = dict(
        os.environ,
        SUDO_ASKPASS=str(Path.home() / ".local/bin/ws-askpass"),
        WS_PACKAGE_ACTION=action + " " + label,
    )
    try:
        if kind == "Nerd Font":
            from font_store import change

            message = change(action, ident)
        else:
            command = plan(kind, action, ident)
            result = sp.run(
                command,
                check=False,
                env=env,
                stdin=sp.DEVNULL,
                stdout=sp.PIPE,
                stderr=sp.STDOUT,
                text=True,
                errors="replace",
            )
            if result.returncode:
                if (
                    result.returncode == 126
                    or "no password was provided" in result.stdout
                ):
                    return
                raise ValueError(
                    result.stdout.strip()[-360:]
                    or "Authorization or package operation failed"
                )
            if action == "Remove" and any(key == ident for key, _ in inventory(kind)):
                raise ValueError(label + " is still installed (" + kind + ").")
            if action == "Replace":
                installed = dict(inventory("APT"))
                if ident in installed or "cliamp" not in installed:
                    raise ValueError("Could not verify the switch to Cliamp.")
                sp.run(
                    ["pkill", "-TERM", "-u", str(os.getuid()), "-x", "spotifast"],
                    check=False,
                )
            message = (
                {
                    "Replace": "Replaced with Cliamp",
                    "Refresh": "Refreshed",
                    "Remove": "Removed",
                    "Update": "Updated",
                    "Install": "Installed",
                }[action]
                + " • "
                + label
            )
    except (OSError, ValueError, sp.SubprocessError, TimeoutError) as exc:
        from html import escape

        error = "Could not complete " + action.lower() + " • " + escape(str(exc)[:380])
        if sp.run(
            ["/usr/bin/zenity", "--error", "--title=Workstation", "--text=" + error],
            check=False,
        ).returncode:
            notify(error)
        return
    finally:
        lock.close()
    notify(message)
    if kind == "APT" and ident.startswith("fonts-"):
        import fonts

        if action == "Install":
            sp.Popen([str(Path.home() / ".local/bin/ws-center"), "apply-font"])
        elif action == "Remove" and fonts.current() not in fonts.families():
            available = fonts.families()
            if available:
                fonts.apply(
                    fonts.DEFAULT if fonts.DEFAULT in available else available[0]
                )
