# Ubuntu Workstation

This folder sets up a dark Ubuntu desktop. It installs Sway, the apps in `packages.apt`, Chromium, and matching fonts and colors.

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

The install backs up settings it replaces in `~/.local/state/workstation-backups/`. Packages come from Ubuntu or the app maker's signed package source. Chromium comes from Ubuntu's Snap Store.

## What gets installed

The package lists are in `packages.apt` and `packages.external`. They include the desktop, Chromium, VS Code, Ghostty, developer tools, screenshot tools, and JetBrains Mono Nerd Font. The web app choices include Gmail, Outlook, Proton Mail, GitHub, ChatGPT, Claude, Gemini, and other sites.

## Everyday keys

| Key | What it does |
| --- | --- |
| `Super + Space` | Find an app or setting |
| `Super + Alt + Space` | Find installed apps |
| `Super + K` | Find a shortcut |
| `Super + D` | Show or hide the window dock |
| `Super + Shift + B` | Open Chromium |
| `Super + Shift + Alt + B` | Open a private Chromium window |
| `Super + W` or `Super + Q` | Close the focused window |
| Brightness keys | Make the screen brighter or dimmer |

Search **Fonts** in the menu to change the font family and size. The setting updates the desktop, menus, terminal, editor, and Chromium profiles. Websites can still choose their own font style. Use Chromium's zoom keys (`Ctrl + +` and `Ctrl + -`) for a particular site.

For more help, read [the short guide](docs/guide.md) or [all shortcuts](docs/shortcuts.md).
