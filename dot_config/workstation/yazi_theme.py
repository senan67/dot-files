"""Render Yazi's theme.toml from a Workstation palette."""


def render(palette):
    """Return Yazi theme TOML using the active semantic palette colors."""
    p = palette
    return f'''[manager]
cwd = {{ fg = "{p['accent']}", bold = true }}
hovered = {{ fg = "{p['fg']}", bg = "{p['surface']}", bold = true }}
preview_hovered = {{ fg = "{p['fg']}", bg = "{p['surface']}" }}
find_keyword = {{ fg = "{p['yellow']}", bold = true }}
find_position = {{ fg = "{p['secondary']}", bg = "{p['surface']}", bold = true }}
marker_copied = {{ fg = "{p['green']}", bg = "{p['green']}" }}
marker_cut = {{ fg = "{p['red']}", bg = "{p['red']}" }}
marker_marked = {{ fg = "{p['accent']}", bg = "{p['accent']}" }}
marker_selected = {{ fg = "{p['secondary']}", bg = "{p['secondary']}" }}

[status]
overall = {{ fg = "{p['muted']}", bg = "{p['surface']}" }}
perm_type = {{ fg = "{p['accent']}" }}
perm_read = {{ fg = "{p['green']}" }}
perm_write = {{ fg = "{p['yellow']}" }}
perm_exec = {{ fg = "{p['red']}" }}
perm_sep = {{ fg = "{p['muted']}" }}

[mode]
normal_main = {{ fg = "{p['fg']}", bg = "{p['accent']}", bold = true }}
normal_alt = {{ fg = "{p['muted']}", bg = "{p['surface']}" }}
select_main = {{ fg = "{p['fg']}", bg = "{p['green']}", bold = true }}
select_alt = {{ fg = "{p['muted']}", bg = "{p['surface']}" }}
unset_main = {{ fg = "{p['fg']}", bg = "{p['red']}", bold = true }}
unset_alt = {{ fg = "{p['muted']}", bg = "{p['surface']}" }}

[select]
border = {{ fg = "{p['accent']}" }}
active = {{ fg = "{p['fg']}", bg = "{p['surface']}", bold = true }}
inactive = {{ fg = "{p['muted']}" }}

[input]
border = {{ fg = "{p['accent']}" }}
title = {{ fg = "{p['accent']}", bold = true }}
value = {{ fg = "{p['fg']}" }}
selected = {{ fg = "{p['fg']}", bg = "{p['surface']}" }}

[completion]
border = {{ fg = "{p['accent']}" }}
active = {{ fg = "{p['fg']}", bg = "{p['surface']}" }}
inactive = {{ fg = "{p['muted']}" }}

[which]
cols = 3
mask = {{ bg = "{p['surface']}" }}
cand = {{ fg = "{p['accent']}" }}
rest = {{ fg = "{p['muted']}" }}
desc = {{ fg = "{p['fg']}" }}
separator = "  "
separator_style = {{ fg = "{p['muted']}" }}

[help]
on = {{ fg = "{p['green']}" }}
run = {{ fg = "{p['accent']}" }}
desc = {{ fg = "{p['muted']}" }}
hovered = {{ fg = "{p['fg']}", bg = "{p['surface']}" }}
footer = {{ fg = "{p['muted']}" }}
'''
