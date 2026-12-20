#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

usage() {
  cat <<'EOF'
Usage: ./install.sh [--packages | --check | --help]

  (no option)  Check and apply dotfiles, backing up existing files.
  --packages   Install Ubuntu packages first, then apply dotfiles.
  --check      Check the source without changing your desktop.

Run as your normal user. See README.md for fresh Ubuntu setup.
EOF
}

if (($# > 1)); then
  usage >&2
  exit 2
fi

case "${1:-}" in
  --help | -h)
    usage
    exit 0
    ;;
  --check)
    exec scripts/check --offline
    ;;
  --packages | "") ;;
  *)
    usage >&2
    exit 2
    ;;
esac

if ((EUID == 0)); then
  echo 'Run as your normal user, without sudo.' >&2
  exit 1
fi

if [[ ${1:-} == --packages ]]; then
  . /etc/os-release
  if [[ ${ID:-} != ubuntu || ${VERSION_ID:-} != 26.04 ]]; then
    echo 'Package installation currently requires Ubuntu 26.04.' >&2
    exit 1
  fi
fi

scripts/setup-webapps

if [[ ${1:-} == --packages ]]; then
  scripts/provision --apply
fi

for command in python3 zsh desktop-file-validate; do
  if ! command -v "$command" >/dev/null; then
    echo "Missing $command. Run ./install.sh --packages first." >&2
    exit 1
  fi
done

# Copy the managed files without requiring an active Sway display.
scripts/install --offline
echo
echo 'Dotfiles applied. Existing files are backed up in ~/.local/state/workstation-backups/.'
echo 'Fresh setup: log into Sway, then run scripts/bootstrap once.'
echo 'Existing desktop: reopen the launcher and reload Sway for shortcut changes.'
