"""Build thumbnail choices from the selected theme and local image collections."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image

home = Path.home()
state = home / ".local/state/workstation"
state.mkdir(exist_ok=True, parents=True)
import json

from background import SHARED_WALLPAPERS, bundled, collections, shared_themed, themed


def refresh():
    global items, paths
    theme = (state / "current-theme").read_text().strip()
    prefs = state / "backgrounds.json"
    choice = (
        json.loads(prefs.read_text()).get(theme, "auto") if prefs.exists() else "auto"
    )
    current = collections(home, theme)[0]
    folder = home / "Pictures/Wallpapers/Themes" / theme
    packaged = home / ".config/workstation/wallpapers" / theme
    shared = SHARED_WALLPAPERS / "Themes" / theme
    if not shared.is_dir():
        shared = Path(__file__).resolve().parents[2] / "wallpapers" / "Themes" / theme
    # Keep the chooser scoped to this palette's wallpaper folder. Searching
    # current.parent also walks every sibling theme and floods the gallery.
    roots = [folder, current, packaged, shared]
    matches = themed(home, theme) + bundled(home, theme) + shared_themed(theme)
    if matches and "--next" in sys.argv:
        roots = [folder, current, packaged, shared]
    if matches and choice == "auto":
        choice = str(matches[0])
    items = [("󰸉   Theme default", ""), ("󰏘   Solid color", "")]
    paths = ["auto", "solid"]
    seen = set()
    for root in roots:
        for p in sorted(root.rglob("*")):
            if (
                p.suffix.lower() not in (".jpg", ".png", ".jpeg", ".webp")
                or not p.is_file()
            ):
                continue
            if p.stem.lower() == "omabuntu":
                continue
            label = (
                p.stem.lstrip("0123456789-")
                .replace("-", " ")
                .replace("_", " ")
                .strip()
                .capitalize()
                or p.stem
            )
            if p.parent == folder:
                label = theme + " · " + p.stem
            elif p.parent != root:
                label = p.parent.name + " · " + p.stem
            identity = p.resolve()
            if identity in seen:
                continue
            key = hashlib.sha256(os.fsencode(p)).hexdigest()[:20]
            icon = state / f"landscape-{key}.png"
            try:
                if not icon.exists() or p.stat().st_mtime > icon.stat().st_mtime:
                    with Image.open(p) as im:
                        im.draft("RGB", (320, 180))
                        im.thumbnail((320, 180), reducing_gap=2)
                        im.save(icon)
            except (OSError, Image.DecompressionBombError):
                continue
            seen.add(identity)
            paths.append(str(p))
            items.append((label.replace("\n", " "), str(icon)))
    if choice in paths:
        i = paths.index(choice)
        items[i] = (items[i][0] + "\tActive", items[i][1])


from panel import pick


def change(index):
    if not 0 <= index < len(paths):
        raise SystemExit(1)
    file = state / "backgrounds.json"
    prefs = json.loads(file.read_text()) if file.exists() else {}
    previous = prefs.copy()
    selected = (state / "current-theme").read_text().strip()
    if index >= 2 and "--match" in sys.argv:
        from background import closest

        selected = closest(
            paths[index],
            json.loads((home / ".config/workstation/palettes.json").read_text()),
        )
    prefs[selected] = paths[index]

    def update(values):
        tmp = file.with_suffix(".tmp")
        tmp.write_text(json.dumps(values))
        os.replace(tmp, file)

    update(prefs)
    try:
        subprocess.run([home / ".local/bin/ws-theme", selected], check=True)
    except Exception:
        update(previous)
        raise


if __name__ == "__main__":
    refresh()
    if "--next" in sys.argv:
        current = next(
            (i for i, row in enumerate(items) if row[0].endswith("\tActive")), 0
        )
        change(
            current + 1 if 2 <= current < len(paths) - 1 else 2 if len(paths) > 2 else 0
        )
    else:
        pick("Wallpaper", items, apply=change)
