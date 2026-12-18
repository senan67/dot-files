"""Generate tool-specific themes without replacing unrelated preferences."""

import json

import tomllib


def encoded(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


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


def files(home, palette):
    p = dict(palette)
    p.update(
        selection=mix(p["bg"], p["accent"], 0.3),
        added=mix(p["bg"], p["green"], 0.15),
        removed=mix(p["bg"], p["red"], 0.15),
    )
    config = home / ".config"
    result = {}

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
    import re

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
