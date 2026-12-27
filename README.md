# Ubuntu Workstation

This folder sets up a dark Ubuntu desktop with Sway as its desktop session. It installs the apps in `packages.apt`, an isolated web-app runtime, and matching fonts and colors. The package install configures SDDM with the Workstation login theme; its colors and wallpaper follow the selected workstation theme. SDDM offers the Sway session.

## Install on a new computer

This installer currently supports Ubuntu 26.04. Run it from this folder as your normal user. Do not start it with `sudo`.

1. Preview the source checks:

   ```sh
   ./install.sh --check
   ```

2. Install packages and apply the dotfiles:

   ```sh
   ./install.sh --packages
   ```

3. Choose web-app shortcuts in the multi-select picker (Tab toggles, Enter confirms), or press Escape to skip them. This saves only the selected app names; browser sign-in happens later.
4. When setup finishes, log out, choose **Sway** on the login screen, and sign in. Its bar, dock, notifications, controls, and default theme start automatically.
5. The optional Sway diagnostics/bootstrap command is:

   ```sh
   scripts/bootstrap
   ```

6. Open the shortcuts you chose and sign in to each site. If you use Docker, log out and back in once more so the new `docker` group membership takes effect.
7. If `install.sh` ran while you were still in GNOME, sign into Sway and run `scripts/workstation-login remove-gnome`. It removes GNOME Shell, GNOME Session, GDM, and the Ubuntu desktop metapackage while keeping shared GNOME libraries used by applications. When the installer runs from Sway, it performs this removal automatically.

`--packages` uses `sudo` for APT and Snap. It installs Ubuntu packages, Chromium, two Go command-line apps, and JetBrains Mono Nerd Font. It also adds signed package sources from Microsoft (VS Code), Docker, Kubernetes, and HashiCorp (Terraform). The exact package lists are in [`packages.apt`](packages.apt) and [`packages.external`](packages.external).

The install backs up replaced settings in `~/.local/state/workstation-backups/`. The desktop bootstrap applies the selected theme, refreshes desktop entries and MIME defaults, starts the workstation session, and runs diagnostics. Web apps open in separate browser windows with a shared Chromium profile, so they share sign-ins. Chromium follows the active desktop dark or light preference; sites that support the browser preference update natively, without injected page CSS. The shell, terminal palettes, and app icons follow the selected Workstation palette. The session reapplies desktop and terminal settings at startup, and a user-session watcher refreshes themed app icons when desktop entries are installed or updated. Passwords are not collected or stored.

Wallpaper choices stay per user, and the complete wallpaper library is bundled in this repository under [`wallpapers/`](wallpapers/). `./install.sh` installs it once into `/usr/local/share/workstation/wallpapers`; it requests sudo for that shared copy and skips the copy for later users. Every user gets the same theme wallpapers and gallery, while keeping their own selected wallpaper. The collection is about 1 GB, so cloning and pushing this repository transfers a large set of image assets.

To choose a different set of web apps later, remove `~/.local/state/workstation/webapps.json` and run `./install.sh` again. The setup prompt will appear again.

To add another site without rerunning the installer, use `ws webapp add <key> <name> <https-url>`, for example `ws webapp add proton-mail 'Proton Mail' https://mail.proton.me/`. The command validates the URL, creates a launcher shortcut, and refreshes the active palette icons. Remove an entry with `ws webapp remove <key>`. Web apps use the shared Chromium profile; sign in through the site.

## What gets installed

The package lists are in `packages.apt` and `packages.external`. They include the desktop, web-app runtime, VS Code, Ghostty, developer tools, screenshot tools, and JetBrains Mono Nerd Font. The web app choices include Gmail, Outlook, GitHub, ChatGPT, Claude, Gemini, Calendar, Discord, Zoom, Google Meet, Microsoft Teams, and other sites.

### Full workstation inventory

- **Desktop:** Sway, SwayFX build option, SDDM, Waybar, Fuzzel, dock, notifications, OSD, screen locking, display profiles, portals, GTK settings, wallpaper tools, and theme palettes.
- **Terminal and shell:** Ghostty, Zsh, tmux, workstation aliases, shell prompt palette integration, and shared terminal colors. `fzf`, `ripgrep` (`rg`), and `bat` are installed with the package set.
- **Editors and source control:** Neovim, VS Code, Git, GitHub CLI, lazygit, OpenSSH client, and editor theme integration.
- **Containers and infrastructure:** Docker Engine, containerd, Buildx, Compose, kubectl, Terraform, Ansible, and lazydocker.
- **Developer utilities:** Node.js/npm, Go, Python, fzf, zoxide, btop, Superfile, ShellCheck, and JSON tooling.
- **Media, capture, and hardware:** Chromium, web-app shortcuts, screenshots and screen recording, audio controls, Bluetooth, brightness, power profiles, file viewers, and removable-drive handling.

The `scripts/profile` inventory also describes optional developer, DevOps, Kubernetes, SRE, security, AI, and server profiles. A listed profile command is not necessarily installed by `./install.sh --packages`; check `packages.apt` and `packages.external` for the actual fresh-install set. Herdr, Rex, mise, Oh My Zsh, Zinit, and Oh My Posh still need explicit fresh-install packaging. Powerlevel10k is present in the current user's home but its theme files are not yet part of the repository setup. Starship is also not configured by the repository. The shell prompt should select one prompt engine at a time.

Sway itself has no compositor workspace transitions. To build the separate SwayFX session with 250 ms workspace and window animations, run `scripts/workstation-swayfx-build` after setup, then select **Workstation SwayFX** at the SDDM login screen. The original Sway session stays available.

## Everyday keys

| Key | What it does |
| --- | --- |
| `Super + Space` | Find an app or setting |
| `Super + Alt + Space` | Find installed apps |
| `Super + K` | Find a shortcut |
| `Super + D` | Show or hide the window dock |
| `Super + W` or `Super + Q` | Close the focused window |
| Brightness keys | Make the screen brighter or dimmer |

Search **Fonts** in the menu to change the font family and size. The setting updates the desktop, menus, terminal, editor, and web-app profiles. Websites can still choose their own font style.

For more help, read [the short guide](docs/guide.md) or [all shortcuts](docs/shortcuts.md).
