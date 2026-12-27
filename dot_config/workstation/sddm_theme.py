"""Render the shared SDDM login theme from the active workstation palette."""

import json
import os
import pwd
import tempfile
from pathlib import Path


def render(home, name, bg, surface, accent, secondary, fg, image, template=None):
    home = Path(home)
    template_path = (
        Path(template)
        if template
        else home / ".config/workstation/sddm/Main.qml"
    )
    template = template_path.read_text()
    user = pwd.getpwuid(os.getuid()).pw_name
    preference = home / ".local/state/workstation/preferred-session"
    session = preference.read_text().strip() if preference.is_file() else "sway.desktop"
    if session != "sway.desktop":
        session = "sway.desktop"
    substitutions = {
        '"@session@"': json.dumps(session),
        "@bg@": bg,
        "@fg@": fg,
        "@surface@": surface,
        "@accent@": accent,
        "@base@": bg[1:],
        '"@user@"': json.dumps(user),
        "@wallpaperVisible@": "true" if image else "false",
    }
    for token, value in substitutions.items():
        template = template.replace(token, value)
    files = {"Main.qml": template.encode()}
    if image:
        wallpaper = home / ".cache/workstation/walls" / image
        files["wall.jpg"] = wallpaper.read_bytes()
    return files


def write_shared(home, name, bg, surface, accent, secondary, fg, image):
    target = Path(
        os.environ.get(
            "WORKSTATION_SDDM_THEME_DIR", "/var/lib/workstation-theme/workstation"
        )
    )
    if not target.is_dir():
        return False
    outputs = render(home, name, bg, surface, accent, secondary, fg, image)
    wallpaper = target / "wall.jpg"
    paths = {target / filename for filename in outputs} | {wallpaper}
    originals = {path: path.read_bytes() if path.is_file() else None for path in paths}
    try:
        for path, data in ((target / filename, data) for filename, data in outputs.items()):
            with tempfile.NamedTemporaryFile(dir=target, delete=False) as staged:
                staged.write(data)
                staged.flush()
                os.fchmod(staged.fileno(), 0o640)
            os.replace(staged.name, path)
        if "wall.jpg" not in outputs:
            wallpaper.unlink(missing_ok=True)
    except BaseException:
        for path, data in originals.items():
            if data is None:
                path.unlink(missing_ok=True)
            else:
                with tempfile.NamedTemporaryFile(dir=target, delete=False) as staged:
                    staged.write(data)
                    staged.flush()
                    os.fchmod(staged.fileno(), 0o640)
                os.replace(staged.name, path)
        raise
    return True
