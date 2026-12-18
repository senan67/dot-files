"""Per-user Nerd Font installation. Only managed font directories are replaced."""

import hashlib
import json
import shutil
import subprocess as sp
import tempfile
import zipfile
from pathlib import Path

import fonts

ROOT = Path.home() / ".local/share/fonts"
CATALOG = {
    "FiraCode": "Fira Code",
    "VictorMono": "Victor Mono",
    "CascadiaCode": "Caskaydia Cove",
    "JetBrainsMono": "JetBrains Mono",
    "Hack": "Hack",
    "Iosevka": "Iosevka",
    "SourceCodePro": "Sauce Code Pro",
    "Meslo": "Meslo",
    "UbuntuMono": "Ubuntu Mono",
    "RobotoMono": "Roboto Mono",
    "Inconsolata": "Inconsolata",
    "Mononoki": "Mononoki",
    "SpaceMono": "Space Mono",
    "CommitMono": "Commit Mono",
    "ZedMono": "Zed Mono",
    "GeistMono": "Geist Mono",
    "FiraMono": "Fira Mono",
    "DejaVuSansMono": "DejaVu Sans Mono",
}
LEGACY = {"JetBrainsMono": "JetBrainsMono", "Meslo": "MesloLGS"}


def location(key):
    if key not in CATALOG:
        raise ValueError("Unknown font")
    path = ROOT / ("ws-" + key)
    if not path.exists() and key in LEGACY and (ROOT / LEGACY[key]).is_dir():
        path = ROOT / LEGACY[key]
    if path.is_symlink():
        raise ValueError("Linked font directory")
    return path


def families(folder):
    result = []
    for f in sorted(
        folder.glob("*.ttf"), key=lambda f: ("Regular" not in f.name, len(f.name))
    ):
        if f.is_symlink():
            continue
        family = sp.check_output(
            ["fc-scan", "-f", "%{family[0]}", str(f)], text=True, timeout=5
        ).strip()
        if fonts.valid(family) and family not in result:
            result.append(family)
    return result


def fetch(key, dest):
    base = "https://api.github.com/repos/ryanoasis/nerd-fonts/releases/latest"
    curl = [
        "curl",
        "-fsSL",
        "--proto",
        "=https",
        "--proto-redir",
        "=https",
        "--connect-timeout",
        "10",
        "--max-time",
        "150",
    ]
    assets = json.loads(sp.check_output(curl + ["--max-filesize", "4000000", base]))[
        "assets"
    ]
    asset = next((a for a in assets if a["name"] == key + ".zip"), None)
    if not asset or not asset["browser_download_url"].startswith(
        "https://github.com/ryanoasis/nerd-fonts/releases/download/"
    ):
        raise ValueError("Font release unavailable")
    sp.run(
        curl
        + [
            "--max-filesize",
            "209715200",
            "-o",
            str(dest),
            asset["browser_download_url"],
        ],
        check=True,
    )
    with dest.open("rb") as f:
        digest = "sha256:" + hashlib.file_digest(f, "sha256").hexdigest()
    if digest != asset.get("digest"):
        raise ValueError("Font checksum unavailable or incorrect")


def unpack(archive, stage):
    with zipfile.ZipFile(archive) as src:
        total = 0
        for member in src.infolist():
            name = Path(member.filename).name
            if not name.lower().endswith(".ttf") and not name.upper().startswith(
                ("LICENSE", "OFL")
            ):
                continue
            total += member.file_size
            if total > 650 * 1024 * 1024:
                raise ValueError("Font archive too large")
            with src.open(member) as incoming, (stage / name).open("xb") as out:
                shutil.copyfileobj(incoming, out)
    names = families(stage)
    if not names:
        raise ValueError("No usable font files")
    return names


def refresh():
    sp.run(["fc-cache", "-f", str(ROOT)], check=True, timeout=60)


def change(action, key):
    path = location(key)
    if action not in ("Install", "Remove", "Update"):
        raise ValueError(action)
    if path.exists() != (action != "Install"):
        raise ValueError("Font list changed. Reopen Fonts.")
    ROOT.mkdir(exist_ok=True, parents=True)
    old = fonts.current()
    existing = families(path) if path.exists() else []
    if path.exists() and (
        not existing
        or any(
            f.is_dir()
            or f.is_symlink()
            or f.suffix.lower() not in (".ttf", ".md", ".txt")
            and not f.name.upper().startswith(("LICENSE", "OFL"))
            for f in path.iterdir()
        )
    ):
        raise ValueError("Mixed files in font directory. No changes made.")
    with tempfile.TemporaryDirectory(dir=ROOT.parent, prefix=".ws-font-") as td:
        temp = Path(td)
        stage = temp / "new"
        backup = temp / "old"
        if action != "Remove":
            stage.mkdir()
            fetch(key, temp / "font.zip")
            names = unpack(temp / "font.zip", stage)
        if path.exists():
            # Keep the old files outside fontconfig's scan path until the new family works.
            backup = ROOT.parent / (".ws-font-backup-" + temp.name)
            path.rename(backup)
        try:
            if action != "Remove":
                stage.rename(path)
            refresh()
            if action == "Install" or old in existing:
                available = fonts.families()
                if action == "Remove":
                    match = next(
                        (
                            n
                            for n in [
                                fonts.DEFAULT,
                                "CaskaydiaMono Nerd Font",
                                "DejaVu Sans Mono",
                                *available,
                            ]
                            if n in available and n not in existing
                        ),
                        None,
                    )
                else:
                    match = (
                        old
                        if old in names
                        else next((n for n in names if n in available), None)
                    )
                if not match:
                    raise ValueError("Fontconfig could not select this font")
                fonts.apply(match)
        except Exception:
            if path.exists():
                path.rename(stage)
            if backup.exists():
                backup.rename(path)
            refresh()
            raise
        if backup.exists():
            # Keep removed or replaced fonts recoverable without a second prompt.
            from gi.repository import Gio, GLib

            try:
                Gio.File.new_for_path(str(backup)).trash(None)
            except GLib.Error:
                return "Previous files saved in " + str(backup)
    return (
        CATALOG[key]
        + " • "
        + {
            "Remove": "Removed",
            "Install": "Installed and applied",
            "Update": "Updated",
        }[action]
    )


def rows(action):
    result = []
    for key, label in sorted(CATALOG.items(), key=lambda pair: pair[1]):
        if location(key).is_dir() == (action != "Install"):
            result.append(
                (
                    label + " Nerd Font\t" + action,
                    "",
                    ("manage", "Nerd Font", action, key),
                )
            )
    return result, None
