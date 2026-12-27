"""Generate tool-specific themes without replacing unrelated preferences."""

import json
import re
import os
from pathlib import Path
import signal

import tomllib


def encoded(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def select_btop_theme(raw):
    """Select the generated btop theme even when btop supplied no config key."""
    updated, count = re.subn(
        r"(?m)^([ \t]*color_theme[ \t]*=[ \t]*)[^\n]*$",
        r'\1"workstation"',
        raw,
    )
    if count:
        return updated
    return raw.rstrip() + '\n\ncolor_theme = "workstation"\n'


def superfile_config(raw):
    """Set Superfile theme options at TOML root, before any table headers."""
    lines = raw.splitlines()
    section = ""
    cleaned = []
    for line in lines:
        stripped = line.strip()
        header = re.match(r"^\[([^]]+)\]$", stripped)
        if header:
            section = header.group(1)
        key = re.match(r"^(theme|transparent_background)\s*=", stripped)
        if key and section == "":
            continue
        # Earlier Workstation versions appended the root theme after
        # [open_with], where TOML treats it as an unrelated file rule.
        if (
            key
            and key.group(1) == "theme"
            and section == "open_with"
            and stripped == 'theme = "workstation"'
        ):
            continue
        cleaned.append(line)

    insertion = next(
        (i for i, line in enumerate(cleaned) if re.match(r"^\s*\[", line)),
        len(cleaned),
    )
    before = cleaned[:insertion]
    after = cleaned[insertion:]
    while before and not before[-1].strip():
        before.pop()
    root_settings = ['theme = "workstation"', "transparent_background = true"]
    result = before + root_settings
    if after:
        result.extend([""] + after)
    return "\n".join(result).rstrip() + "\n"


def mix(a, b, t):
    return "#" + "".join(
        f"{round(x + (y - x) * t):02x}"
        for x, y in zip(bytes.fromhex(a[1:]), bytes.fromhex(b[1:]))
    )


def roles(p, groups):
    return {key: p[role] for role, names in groups.items() for key in names.split()}


def pi_theme(p):
    colors = roles(
        p,
        {
            "accent": "accent border borderAccent customMessageLabel mdLink mdCode mdListBullet syntaxKeyword syntaxType thinkingMedium thinkingHigh scrollbarThumb",
            "secondary": "mdHeading syntaxFunction syntaxNumber thinkingXhigh thinkingMax bashMode",
            "green": "success toolDiffAdded syntaxString mdCodeBlock",
            "red": "error toolDiffRemoved",
            "yellow": "warning",
            "fg": "text userMessageText customMessageText toolTitle toolOutput syntaxVariable syntaxOperator syntaxPunctuation searchMatchText",
            "muted": "borderMuted muted dim thinkingText mdLinkUrl mdCodeBlockBorder mdQuote mdQuoteBorder mdHr toolDiffContext syntaxComment thinkingOff thinkingMinimal thinkingLow",
            "surface": "scrollbarTrack customMessageBg toolPendingBg",
            "selection": "selectedBg userMessageBg searchMatchBg",
            "added": "toolSuccessBg",
            "removed": "toolErrorBg",
        },
    )
    return {
        "name": "workstation",
        "appearance": "light" if p["light"] else "dark",
        "colors": colors,
        "export": {"pageBg": p["bg"], "cardBg": p["surface"], "infoBg": p["selection"]},
    }


def opencode_theme(p):
    theme = roles(
        p,
        {
            "bg": "background",
            "surface": "backgroundPanel backgroundElement diffContextBg diffLineNumberBg",
            "accent": "primary accent info borderActive markdownHeading markdownLink markdownCode syntaxFunction syntaxType syntaxKeyword",
            "secondary": "secondary markdownLinkText markdownListItem markdownListEnumeration syntaxNumber",
            "fg": "text diffContext markdownText markdownStrong markdownCodeBlock syntaxVariable syntaxOperator syntaxPunctuation",
            "muted": "textMuted border borderSubtle diffHunkHeader diffLineNumber markdownBlockQuote markdownEmph markdownHorizontalRule syntaxComment",
            "red": "error diffRemoved diffRemovedHighlight",
            "green": "success diffAdded diffAddedHighlight syntaxString",
            "yellow": "warning",
            "added": "diffAddedBg diffAddedLineNumberBg",
            "removed": "diffRemovedBg diffRemovedLineNumberBg",
        },
    )
    return {"$schema": "https://opencode.ai/theme.json", "theme": theme}


def github_cli_config(file):
    """Enable gh's truecolor label rendering; other terminal colors use Ghostty."""
    if file.is_symlink():
        return None
    try:
        raw = file.read_text() if file.exists() else ""
    except OSError:
        return None
    updated, count = re.subn(
        r"(?m)^([ \t]*color_labels:[ \t]*)(?:enabled|disabled|true|false)([ \t]*(?:#.*)?)$",
        r"\1enabled\2",
        raw,
    )
    if not count:
        updated = raw.rstrip() + ("\n" if raw.strip() else "") + "color_labels: enabled\n"
    return updated if updated != raw else None


def reload_ghui(processes=Path("/proc"), send=os.kill):
    """Request an in-place theme refresh from running ghui instances."""
    refreshed = 0
    for proc in processes.glob("[0-9]*"):
        try:
            if proc.stat().st_uid != os.getuid():
                continue
            if (proc / "exe").resolve().name != "ghui":
                continue
            mask = int((proc / "status").read_text().split("SigCgt:")[1].split()[0], 16)
            if mask & (1 << (signal.SIGUSR2 - 1)):
                send(int(proc.name), signal.SIGUSR2)
                refreshed += 1
        except (OSError, IndexError, ProcessLookupError):
            continue
    return refreshed


def files(home, palette):
    p = dict(palette)
    p.update(
        selection=mix(p["bg"], p["accent"], 0.3),
        added=mix(p["bg"], p["green"], 0.15),
        removed=mix(p["bg"], p["red"], 0.15),
    )
    config = home / ".config"
    result = {}

    # gh uses the terminal's active palette for its UI. This enables its own
    # truecolor label badges without replacing host, protocol, aliases, or auth.
    gh_config = config / "gh/config.yml"
    gh_updated = github_cli_config(gh_config)
    if gh_updated is not None:
        result[gh_config] = gh_updated

    # ghui has a first-class system theme backed by terminal colors. Let it
    # follow palette changes and reload its live TUI when the config changes.
    ghui_config = config / "ghui/config.json"
    if not ghui_config.is_symlink():
        try:
            ghui = json.loads(ghui_config.read_text()) if ghui_config.exists() else {}
        except (OSError, ValueError):
            ghui = None
        if isinstance(ghui, dict):
            updated = dict(ghui, theme="system", systemThemeAutoReload=True)
            if updated != ghui:
                result[ghui_config] = encoded(updated)

    # K9s ignores Ghostty's colors once a UI skin is selected, so render a
    # real per-palette skin and select it as the global fallback.
    from k9s_theme import render as render_k9s, select_skin

    result[config / "k9s/skins/workstation.yaml"] = render_k9s(p)
    k9s_configs = (config / "k9s/config.yaml", config / "k9s/config.yml")
    k9s_config = next((file for file in k9s_configs if file.exists()), k9s_configs[0])
    if not k9s_config.is_symlink():
        try:
            raw = k9s_config.read_text() if k9s_config.exists() else ""
        except OSError:
            raw = None
        if raw is not None:
            updated = select_skin(raw)
            if updated != raw:
                result[k9s_config] = updated

    def preference(file, theme):
        if file.is_symlink():
            return
        try:
            data = json.loads(file.read_text()) if file.exists() else {}
        except (ValueError, OSError):
            return
        if isinstance(data, dict) and data.get("theme") != theme:
            data["theme"] = theme
            result[file] = encoded(data)

    pi = home / ".pi/agent"
    if pi.is_dir():
        result[pi / "themes/workstation.json"] = encoded(pi_theme(p))
        preference(pi / "settings.json", "workstation")
    claude = home / ".claude"
    if claude.is_dir():
        base = "light" if p["light"] else "dark"
        result[claude / "themes/workstation.json"] = encoded(
            {
                "name": "Workstation",
                "base": base,
                "overrides": {
                    "claude": p["accent"],
                    "error": p["red"],
                    "success": p["green"],
                    "warning": p["yellow"],
                    "text": p["fg"],
                    "inactive": p["muted"],
                    "suggestion": p["secondary"],
                },
            }
        )
        preference(claude / "settings.json", "custom:workstation")
    oc = config / "opencode"
    if oc.is_dir():
        result[oc / "themes/workstation.json"] = encoded(opencode_theme(p))
        if not (oc / "tui.jsonc").exists():
            preference(oc / "tui.json", "workstation")
    herdr = config / "herdr/config.toml"
    if herdr.exists():
        raw = herdr.read_text()
        if "[theme]" not in raw and "theme" not in tomllib.loads(raw):
            result[herdr] = raw.rstrip() + '\n\n[theme]\nname = "terminal"\n'
    # Cliamp follows Ghostty's active palette through its terminal theme.
    cliamp = config / "cliamp/config.toml"
    raw = cliamp.read_text() if cliamp.exists() else ""
    heading = raw.find("\n[")
    top, rest = (raw[:heading], raw[heading:]) if heading >= 0 else (raw, "")
    if not raw.lstrip().startswith("["):
        theme = 'theme = "Default - Terminal colors"'
        top = (
            re.sub(r"(?m)^theme\s*=.*$", theme, top)
            if re.search(r"(?m)^theme\s*=", top)
            else top.rstrip() + "\n" + theme + "\n"
        )
        result[cliamp] = top + rest
    return result
