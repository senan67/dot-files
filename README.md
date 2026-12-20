# Ubuntu Workstation

This folder sets up a dark Ubuntu desktop. It installs Sway, the apps in `packages.apt`, an isolated web-app runtime, and matching fonts and colors.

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

3. Choose web-app shortcuts when prompted, or press Enter to skip them. This saves only the selected app names; browser sign-in happens later.
4. When setup finishes, log out. Choose **Sway** on the login screen and sign in.
5. Open Terminal and run the one-time desktop setup:

   ```sh
   scripts/bootstrap
   ```

6. Open the shortcuts you chose and sign in to each site. If you use Docker, log out and back in once more so the new `docker` group membership takes effect.

`--packages` uses `sudo` for APT and Snap. It installs Ubuntu packages, Chromium, two Go command-line apps, and JetBrains Mono Nerd Font. It also adds signed package sources from Microsoft (VS Code), Docker, Kubernetes, and HashiCorp (Terraform). The exact package lists are in [`packages.apt`](packages.apt) and [`packages.external`](packages.external).

The install backs up replaced settings in `~/.local/state/workstation-backups/`. The desktop bootstrap applies the selected theme, refreshes desktop entries and MIME defaults, starts the workstation session, and runs diagnostics. Web apps open in separate browser windows with a shared Chromium profile. The workstation palette applies to every HTTP and HTTPS page and is pushed to open tabs when changed. A user-session watcher refreshes themed app icons when desktop entries are installed or updated. Passwords are not collected or stored.

To choose a different set of web apps later, remove `~/.local/state/workstation/webapps.json` and run `./install.sh` again. The setup prompt will appear again.

To add another site without rerunning the installer, use `ws webapp add <key> <name> <https-url>`, for example `ws webapp add proton-mail 'Proton Mail' https://mail.proton.me/`. The command validates the URL, registers the origin for the theme extension, creates a launcher shortcut, and regenerates the active theme stylesheets. Remove an entry with `ws webapp remove <key>`. Web apps use the shared Chromium profile; sign in through the site.

## What gets installed

The package lists are in `packages.apt` and `packages.external`. They include the desktop, web-app runtime, VS Code, Ghostty, developer tools, screenshot tools, and JetBrains Mono Nerd Font. The web app choices include Gmail, Outlook, GitHub, ChatGPT, Claude, Gemini, Calendar, and other sites.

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
