if (( ! $${+FZF_DEFAULT_OPTS_BASE} )); then
    typeset -g FZF_DEFAULT_OPTS_BASE="$${FZF_DEFAULT_OPTS:-}"
fi
typeset -g POWERLEVEL9K_DIR_FOREGROUND='$accent'
typeset -g POWERLEVEL9K_VCS_CLEAN_FOREGROUND='$secondary'
typeset -g POWERLEVEL9K_TIME_FOREGROUND='$fg'
# bat's base16 theme reads the active terminal ANSI colors, so syntax
# highlighting follows the Workstation palette instead of a fixed theme.
export BAT_THEME='base16'
export FZF_DEFAULT_OPTS="$${FZF_DEFAULT_OPTS_BASE:-} --color=bg:$bg,fg:$fg,bg+:$surface,fg+:$fg,hl:$accent,hl+:$secondary,pointer:$accent,prompt:$accent,info:$muted"
export EZA_COLORS='di=1;34:ln=36:ex=32:or=31:ur=33:uw=32:ux=36'
# Pick up a newly written palette on the next prompt.
autoload -Uz add-zsh-hook
zmodload zsh/stat
_ws_refresh_palette() {
    local file="$$HOME/.config/workstation/prompt.zsh"
    local -A wsinfo
    [[ -r $$file ]] && zstat -H wsinfo -- "$$file" || return 0
    local previous="$${WS_PROMPT_INODE:-}"
    if [[ $${WS_PROMPT_INODE:-} != $${wsinfo[inode]} ]]; then
        typeset -g WS_PROMPT_INODE=$${wsinfo[inode]}
        source "$$file"
        if [[ -n $$previous ]] && (( $$+functions[p10k] )); then p10k reload; fi
    fi
    return 0
}
add-zsh-hook precmd _ws_refresh_palette


# Use a single initial prompt without a temporary startup screen.
typeset -g POWERLEVEL9K_INSTANT_PROMPT=off

# Repository plugin commands
[[ ! -r $$HOME/.config/workstation/plugin-commands.zsh ]] || source $$HOME/.config/workstation/plugin-commands.zsh
