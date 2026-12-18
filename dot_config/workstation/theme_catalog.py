"""One validated color catalog for the chooser and every theme renderer."""

import json
import re


def catalog(cfg):
    fields = ("bg", "surface", "accent", "secondary", "fg")
    palettes = json.loads((cfg / "palettes.json").read_text())
    for path in sorted((cfg / "community").glob("*.json")):
        rgb = json.loads(path.read_text())
        if path.stem in palettes or not isinstance(rgb, list) or len(rgb) != 5:
            raise ValueError(f"Invalid or duplicate theme: {path}")
        palettes[path.stem] = dict(zip(fields, ("#" + v for v in rgb)))
    for name, values in palettes.items():
        if not re.fullmatch(r"[\w .-]{1,64}", name) or name in (".", ".."):
            raise ValueError(f"Invalid theme name: {name}")
        path = cfg / "overrides" / (name + ".json")
        if path.is_file():
            override = json.loads(path.read_text())
            if not isinstance(override, dict) or set(override) - set(fields):
                raise ValueError(f"Invalid theme overrides: {path}")
            values.update(override)
        if not all(re.fullmatch("#[a-fA-F0-9]{6}", values[k]) for k in fields):
            raise ValueError(f"Invalid color in {name}")
    return {name: [values[k] for k in fields] for name, values in palettes.items()}
