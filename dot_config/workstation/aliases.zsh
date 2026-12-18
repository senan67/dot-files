alias wsm='ws settings'
alias wkeys='ws shortcuts'
alias wref='ws commands'
alias services='systemctl --failed'
alias userlogs='journalctl --user -b -p warning'
alias bootlogs='journalctl -b -p err'
alias sockets='ss -lnt'
alias disks='lsblk -f'
alias storage='df -hT'
alias routes='ip -brief address'
alias pressure='cat /proc/pressure/*'
alias gitgraph='git log --graph --oneline --decorate -35'
alias changes='git diff --stat'
alias reviews='gh pr status'
alias workflows='gh run list'
alias pytests='python3 -m pytest -q'
alias gotests='go test ./...'
alias jscripts='npm run'
alias containers='docker ps'
alias composeps='docker compose ps'
alias dstats='docker stats --no-stream'
alias kctx='kubectl config get-contexts'
alias kpods='kubectl get pods -A'
alias kevents='kubectl get events -A --sort-by=.metadata.creationTimestamp'
alias knodes='kubectl top nodes'
alias tfcheck='terraform validate'
alias tfstyle='terraform fmt -check -recursive'
alias inventory='ansible-inventory --graph'
alias awsidentity='aws sts get-caller-identity'
alias gcpcontext='gcloud config configurations list'
alias azcontext='az account show'
alias labfirewall='ufw status verbose'
alias labupdates='apt list --upgradable'
alias labunits='systemd-analyze security --no-pager'
alias aimodels='ollama list'
alias airunning='ollama ps'
alias pytorchinfo='python3 -m torch.utils.collect_env'
alias filesui='spf'
alias gitui='lazygit'
alias dockerui='lazydocker'
alias projectjump='zi'
alias historysearch='fc -rl 1 | fzf'
alias projects='ws projects'
alias wk='ws kubernetes'
alias wd='ws devops'
alias wai='ws ai'
alias wtools='ws toolhelp'
alias fprocess='ps -eo pid,comm,%cpu,%mem --sort=-%cpu | fzf'
alias ffiles='fdfind --type f --hidden --exclude .git | fzf --preview "batcat --color=always --line-range=:120 {}"'
alias worktrees='git worktree list'
alias reviewdiff='git diff | delta'

autoload -Uz add-zsh-hook
_workstation_palette() {
    local palette=$HOME/.config/workstation/prompt.zsh
    [[ -r $palette ]] || return
    zmodload zsh/stat
    local -a stamp
    zstat -A stamp +inode "$palette" || return
    [[ $stamp[1] != ${_ws_palette_inode:-} ]] || return
    typeset -g _ws_palette_inode=$stamp[1]
    source "$palette"
    if (( $+functions[p10k] )); then p10k reload; fi
}
add-zsh-hook precmd _workstation_palette

# Follow the profile selected in the launcher at the next shell prompt.
_workstation_profile() {
    local file="$HOME/.local/state/workstation/profile" current=daily
    if [[ -r $file ]]; then read -r current < "$file"; fi
    [[ $current == [a-z]* && $current != *[^a-z]* ]] || return 0
    export WS_PROFILE="$current"
    local folder="$HOME/.local/share/workstation/profiles"
    if [[ ${_ws_profile_path:-} != "$folder/$current/bin" ]]; then
        if [[ -n ${_ws_profile_path:-} ]]; then path=("${(@)path:#$_ws_profile_path}"); fi
        typeset -g _ws_profile_path="$folder/$current/bin"
        if [[ -d $_ws_profile_path ]]; then path=("$_ws_profile_path" "${path[@]}"); fi
    fi
    return 0
}
_workstation_profile
add-zsh-hook precmd _workstation_profile
