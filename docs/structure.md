# Code map

There is one README: [`README.md`](../README.md). It starts here, gives the install steps, and links to these help pages.

The project has three main places for code:

| Folder           | What lives there                                          |
| ---------------- | --------------------------------------------------------- |
| `dot_config/`    | Settings for Sway, the bar, menus, apps, and themes       |
| `dot_local/bin/` | Small commands a person can run, like `ws` and `ws-theme` |
| `scripts/`       | Install, update, format, and check the files              |

The fresh install has two steps: `./install.sh --packages` installs apps and copies settings. After choosing Sway at the login screen, `scripts/bootstrap` starts the desktop services and applies the first theme.

## The main pieces

```text
Super key
  └── dot_config/sway/config
        └── ws
              ├── ws-center     opens the Workstation menu
              ├── ws-theme      changes colors and backgrounds
              ├── ws-capture    takes pictures and records the screen
              └── ws-*          small tools for one job

Workstation menu
  ├── dot_config/workstation/pages.py       menu words and pages
  ├── dot_config/workstation/panel.py       draws the menu
  └── dot_config/workstation/controls.py    names keys in the menu
```

The shortcut page is made from the Sway config. Run `scripts/shortcuts-doc` after changing a key. `scripts/check --offline` checks that the page is current.

## Make a change

1. Edit the source file in this project.
2. Run `scripts/check --offline`.
3. Run `./install.sh` to copy the change into your home folder.
4. Reopen the menu or reload Sway, depending on what you changed.

`./install.sh` saves a backup before it copies files. See the [README](../README.md) to install or restore a backup.
