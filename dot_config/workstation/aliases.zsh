alias wsm='ws settings'
alias wkeys='ws shortcuts'
alias wref='ws commands'
aliashelp() {
    if (( $+commands[ws] )); then
        ws commands
    elif (( $+commands[fzf] )); then
        alias | fzf --height=90% --prompt='Search aliases > ' --header='Zsh | Shortcut and Full Command Reference'
    else
        alias
    fi
}
alias services='systemctl --failed'
alias userlogs='journalctl --user -b -p warning'
alias bootlogs='journalctl -b -p err'
alias sockets='ss -lnt'
alias disks='lsblk -f'
alias storage='df -hT'
alias routes='ip route'
alias ifaces='ip -brief address'
alias pressure='cat /proc/pressure/*'
alias ll='ls -lah --group-directories-first'
alias la='ls -A'
alias l='ls -CF'
alias mem='free -h'
alias ports='ss -tulpn'
alias connections='ss -tuna'
alias mounts='findmnt'
alias diskuse='du -h --max-depth=1 .'
alias journalfollow='journalctl -f'
alias todaylogs='journalctl --since today'
alias kernelerrors='journalctl -k -b -p err'
alias journalerr='journalctl -b -p err'
alias topcpu='ps -eo pid,comm,%cpu,%mem --sort=-%cpu | head -n 16'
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
alias reviewdiff='git diff | delta --syntax-theme=ansi'
alias glog='git log --oneline --decorate -20'
alias gdiff='git diff'
alias ghprs='gh pr list'
alias ghissues='gh issue list'
alias dockerpsa='docker ps -a'
alias dockerimages='docker images'
alias dockerlogs='docker logs --tail=100'
alias composeconfig='docker compose config'
alias kctxcurrent='kubectl config current-context'
alias kget='kubectl get'
alias kdescribe='kubectl describe'
alias klogs='kubectl logs --tail=100'
alias kservices='kubectl get services -A'
alias tfworkspace='terraform workspace show'
alias tfproviders='terraform providers'
alias ansiblehosts='ansible-inventory --list'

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
