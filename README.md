# Ubuntu Workstation

This folder sets up a dark Ubuntu desktop. It installs Sway, the apps in `packages.apt`, an isolated web-app runtime, and matching fonts and colors.

## Set up a new Ubuntu computer

1. Open this folder in Terminal.
2. Run:

   ```sh
   ./install.sh --packages
   ```

3. Type the numbers of the web apps you want. Press Enter to skip them. This only makes shortcuts; it never asks for or stores passwords.
4. When setup finishes, log out. Choose **Sway** on the login screen and sign in.
5. Open Terminal and run `scripts/bootstrap` once.
6. Open the shortcuts you chose and sign in to each site there. GitHub CLI sign-in uses `gh auth login` if you need it.

To choose different web apps later, remove `~/.local/state/workstation/webapps.json`, then run `./install.sh` again.

The install backs up settings it replaces in `~/.local/state/workstation-backups/`. Packages come from Ubuntu or the app maker's signed package source. Web apps open in their own windows and profiles.

## What gets installed

The package lists are in `packages.apt` and `packages.external`. They include the desktop, web-app runtime, VS Code, Ghostty, developer tools, screenshot tools, and JetBrains Mono Nerd Font. The web app choices include Gmail, Outlook, Proton Mail, GitHub, ChatGPT, Claude, Gemini, Calendar, and other sites.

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
