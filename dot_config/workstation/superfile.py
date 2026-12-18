"""Generate all interface colors by role, independent of upstream defaults."""

import json


def render(
    bg,
    surface,
    fg,
    accent,
    secondary,
    border,
    selection,
    red,
    green,
    accent_text,
    light,
):
    colors = {
        "code_syntax_highlight": "github" if light else "monokai",
        "gradient_color": [accent, secondary],
        "directory_icon_color": accent,
        "file_panel_top_directory_icon": accent,
        "file_panel_top_path": secondary,
        "sidebar_title": accent,
        "sidebar_divider": border,
        "modal_cancel_fg": bg,
        "modal_cancel_bg": red,
        "modal_confirm_fg": accent_text,
        "modal_confirm_bg": accent,
        "help_menu_hotkey": accent,
        "help_menu_title": secondary,
        "cursor": accent,
        "correct": green,
        "error": red,
        "hint": secondary,
        "cancel": red,
    }
    for panel in ("full_screen", "file_panel", "footer", "sidebar", "modal"):
        colors[panel + "_fg"] = fg
        colors[panel + "_bg"] = surface if panel in ("sidebar", "modal") else bg
        if panel != "full_screen":
            colors[panel + "_border_active"] = accent
        if panel in ("file_panel", "footer", "sidebar"):
            colors[panel + "_border"] = border
        if panel in ("file_panel", "sidebar"):
            colors[panel + "_item_selected_fg"] = fg
            colors[panel + "_item_selected_bg"] = selection
    return "".join(f"{key} = {json.dumps(value)}\n" for key, value in colors.items())
