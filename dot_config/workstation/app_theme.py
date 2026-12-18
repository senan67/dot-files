"""Sync native application chrome without changing document or slide palettes."""

import json
import os
import re
import tempfile
from pathlib import Path

import tomllib


def updates(config, light):
    scheme = "light" if light else "dark"
    fields = {
        "deckcraft": {"brightness": scheme},
        "wordcraft": {"theme": scheme},
        "gridcraft": {"dark": not light, "systemTheme": False},
    }
    for app, settings in fields.items():
        path = config / app / "ui.json"
        if not path.is_file() or path.is_symlink():
            continue
        original = path.read_text()
        values = json.loads(original)
        if not settings.keys() <= values.keys():
            continue
        if any(values[k] != v for k, v in settings.items()):
            values.update(settings)
            yield (
                path,
                original,
                json.dumps(values, indent=2, ensure_ascii=False) + "\n",
            )
    path = config / "PdfCraft/config.toml"
    if path.is_file() and not path.is_symlink():
        original = path.read_text()
        update = re.sub(
            r'(?m)^(theme\s*=\s*)"(?:light|dark|system)"',
            lambda m: m[1] + f'"{scheme}"',
            original,
            count=1,
        )
        if update != original:
            tomllib.loads(update)
            yield path, original, update


def sync(config):
    light = json.loads((config / "workstation/active.json").read_text())["light"]
    for path, before, after in updates(config, light):
        with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as tmp:
            tmp.write(after)
        if path.read_text() == before:
            os.replace(tmp.name, path)
        else:
            os.unlink(tmp.name)


if __name__ == "__main__":
    sync(Path.home() / ".config")
