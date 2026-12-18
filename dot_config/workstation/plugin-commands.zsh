# Load once even when the active palette sources prompt settings again.
(( ${+WS_PLUGIN_COMMANDS_LOADED} )) && return
typeset -g WS_PLUGIN_COMMANDS_LOADED=1
# Accept a copied plugin command even when its original launcher is unavailable.
if (( $+functions[command_not_found_handler] && ! $+functions[_ws_previous_not_found] )); then
    functions -c command_not_found_handler _ws_previous_not_found
fi
command_not_found_handler() {
    if (( $# >= 3 )) && [[ $2 == plugin && $3 == (add|enable|disable|remove|update|list) ]]; then
        command ws plugin "${@:3}"
    elif (( $+functions[_ws_previous_not_found] )); then
        _ws_previous_not_found "$@"
    else
        print -u2 -- "Command not found: $1"
        return 127
    fi
}
