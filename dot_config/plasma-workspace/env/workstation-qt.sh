# Plasma sources this before starting its compositor and session services.
# KWin must not load GTK integration while it is creating the Wayland display.
export QT_QPA_PLATFORMTHEME=kde

# Restore application and window shortcuts before KGlobalAccel reads them.
if [ -x "$HOME/.local/bin/ws-plasma-shortcuts" ]; then
    "$HOME/.local/bin/ws-plasma-shortcuts" || printf '%s\n' 'Workstation shortcut migration failed; inspect the session log.' >&2
fi
