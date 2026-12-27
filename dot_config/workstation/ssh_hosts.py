"""List concrete SSH host aliases without inspecting credentials or keys."""

import glob
import shlex
from pathlib import Path


def aliases(config=None):
    """Return configured Host aliases from ~/.ssh/config and safe Includes.

    Wildcards and negated patterns are omitted because they cannot be selected
    as concrete SSH destinations. Only config text is read; key paths and key
    contents are never opened.
    """
    config = Path(config or Path.home() / ".ssh/config").expanduser()
    root = config.parent.resolve()
    pending = [config]
    seen = set()
    result = set()
    while pending:
        file = pending.pop()
        try:
            resolved = file.resolve(strict=True)
            resolved.relative_to(root)
        except (OSError, ValueError):
            continue
        if resolved in seen or not resolved.is_file():
            continue
        seen.add(resolved)
        try:
            lines = resolved.read_text(errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                words = shlex.split(line, comments=True)
            except ValueError:
                continue
            if not words:
                continue
            directive, values = words[0].casefold(), words[1:]
            if directive == "host":
                for value in values:
                    if value.startswith("!") or any(char in value for char in "*?!"):
                        continue
                    if all(char.isalnum() or char in "_.-" for char in value):
                        result.add(value)
            elif directive == "include":
                for value in values:
                    pattern = Path(value.replace("~", str(root.parent), 1))
                    if not pattern.is_absolute():
                        pattern = root / pattern
                    for item in glob.glob(str(pattern)):
                        included = Path(item)
                        try:
                            included.resolve().relative_to(root)
                        except (OSError, ValueError):
                            continue
                        pending.append(included)
    return sorted(result, key=str.casefold)
