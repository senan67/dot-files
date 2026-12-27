"""Restore Workstation application and window shortcuts before Plasma starts.

This module stages ordinary KDE command-shortcut desktop entries and KConfig
settings. Call apply() from Plasma's early environment script, before KGlobalAccel
loads its settings; writing a running daemon's configuration does not reload it.
"""
from __future__ import annotations

import configparser
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import tempfile
import uuid

VERSION = 1


def key_sequence(value: str) -> str:
    """Translate a Sway keysym chord into the equivalent Qt shortcut text."""
    names = {'$mod': 'Meta', 'space': 'Space', 'Return': 'Return', 'comma': ',',
             'period': '.', 'slash': '/', 'minus': '-', 'equal': '=',
             'Left': 'Left', 'Right': 'Right', 'Up': 'Up', 'Down': 'Down'}
    parts = [names.get(part, part.upper() if len(part) == 1 else part)
             for part in value.split('+')]
    modifiers = [m for m in ('Meta', 'Ctrl', 'Alt', 'Shift') if m in parts]
    keys = [p for p in parts if p not in modifiers]
    return '+'.join(modifiers + keys)


def command_shortcuts(home: Path, sway: str) -> list[dict[str, str]]:
    """Keep configured app/webapp launch commands and portable Workstation menus."""
    commands: dict[str, str] = {
        'Meta+Return': '/usr/bin/ghostty',
        'Meta+Alt+Return': '/usr/bin/ghostty -e tmux new-session -A -s main',
        'Meta+Space': str(home / '.local/bin/ws') + ' menu',
    }
    for line in sway.splitlines():
        match = re.match(r'^bindsym\s+(?:--\S+\s+)*(\S+)\s+exec\s+(.+)$', line)
        if not match:
            continue
        chord, command = match.groups()
        if command.startswith('~/.local/bin/ws-launch --new '):
            commands[key_sequence(chord)] = command.replace('~/', str(home) + '/')
    result = []
    for chord, command in sorted(commands.items()):
        identity = hashlib.sha256(chord.encode()).hexdigest()[:12]
        name = 'Workstation ' + chord
        # Desktop Exec arguments have their own quoting rules; use a shell only
        # for trusted commands copied from the user's Workstation configuration.
        shell = '/bin/sh -c "' + command.replace('%', '%%').replace('\\', '\\\\').replace('"', '\\"').replace('`', '\\`').replace('$', '\\$') + '"'
        result.append({'id': 'workstation-shortcut-' + identity + '.desktop',
                       'key': chord, 'name': name, 'exec': shell})
    return result


def native_shortcuts() -> dict[tuple[str, str], str]:
    result = {
        ('kwin', 'Window Close'): 'Meta+W\\tMeta+Q\\tAlt+F4',
        ('kwin', 'Window Fullscreen'): 'Meta+F\\tMeta+Ctrl+F',
        ('kwin', 'Window Maximize'): 'Meta+Alt+F',
        ('kwin', 'Window Minimize'): 'Meta+M',
        ('kwin', 'Switch to Next Desktop'): 'Meta+Tab',
        ('kwin', 'Switch to Previous Desktop'): 'Meta+Shift+Tab',
        ('kwin', 'Show Desktop'): 'Meta+Alt+D',
        ('ksmserver', 'Lock Session'): 'Meta+Ctrl+L\\tMeta+L',
    }
    for direction in ('Left', 'Right', 'Up', 'Down'):
        result['kwin', 'Switch Window ' + direction] = 'Meta+' + direction
    for number in range(1, 11):
        key = str(number % 10)
        result['kwin', f'Switch to Desktop {number}'] = 'Meta+' + key
        result['kwin', f'Window to Desktop {number}'] = 'Meta+Shift+' + key
    return result


def plan(home: Path, config: Path) -> dict[Path, str]:
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    path = config / 'kglobalshortcutsrc'
    parser.read(path)
    launchers = command_shortcuts(home, (config / 'sway/config').read_text())
    native = native_shortcuts()
    reserved = {key for value in native.values() for key in value.split('\\t')}
    reserved.update(row['key'] for row in launchers)
    # Release the old Plasma action occupying a restored Workstation chord;
    # keep its other active shortcuts, defaults, descriptions, and settings.
    for group in parser.sections():
        for action, value in list(parser[group].items()):
            if action.startswith('_') or value.count(',') < 2:
                continue
            active, default, title = value.split(',', 2)
            keys = active.split('\\t')
            kept = [key for key in keys if key not in reserved]
            if kept != keys:
                parser[group][action] = (('\\t'.join(kept) or 'none') + ',' + default + ',' + title)
    for (group, action), active in native.items():
        if not parser.has_section(group): parser.add_section(group)
        previous = parser[group].get(action, ',,' + action).split(',', 2)
        parser[group][action] = active + ',' + previous[1] + ',' + previous[2]
    output: dict[Path, str] = {}
    for row in launchers:
        group = 'services][' + row['id']
        if not parser.has_section(group): parser.add_section(group)
        parser[group]['_launch'] = row['key'] + ',' + row['key'] + ',' + row['name']
        output[home / '.local/share/kglobalaccel' / row['id']] = (
            '[Desktop Entry]\nType=Application\nName=' + row['name'] + '\n'
            'Exec=' + row['exec'] + '\nIcon=preferences-desktop-keyboard-shortcuts\n'
            'X-KDE-GlobalAccel-CommandShortcut=true\nX-KDE-Shortcuts=' + row['key'] + '\n'
            'NoDisplay=true\nTerminal=false\nStartupNotify=true\n')
    buffer = io.StringIO(); parser.write(buffer, space_around_delimiters=False)
    output[path] = buffer.getvalue()
    desktops = configparser.ConfigParser(interpolation=None, strict=False)
    desktops.optionxform = str
    desktops.read(config / 'kwinrc')
    if not desktops.has_section('Desktops'): desktops.add_section('Desktops')
    try:
        count = max(10, int(desktops['Desktops'].get('Number', '1')))
    except ValueError:
        count = 10
    desktops['Desktops']['Number'] = str(count)
    desktops['Desktops'].setdefault('Rows', '1')
    for number in range(1, count + 1):
        desktops['Desktops'].setdefault(
            f'Id_{number}',
            str(uuid.uuid5(uuid.NAMESPACE_URL, f'workstation:{home}:desktop:{number}')),
        )
    buffer = io.StringIO(); desktops.write(buffer, space_around_delimiters=False)
    output[config / 'kwinrc'] = buffer.getvalue()
    return output


def apply(home: Path | None = None) -> int:
    home = home or Path.home()
    config = Path(os.environ.get('XDG_CONFIG_HOME', str(home / '.config')))
    state = home / '.local/state/workstation'
    state.mkdir(parents=True, exist_ok=True)
    # Apply once per Workstation binding revision, preserving later user changes.
    signature = hashlib.sha256(Path(__file__).read_bytes() + (str(VERSION) + (config / 'sway/config').read_text()).encode()).hexdigest()
    marker = state / 'plasma-shortcuts-version'
    if marker.is_file() and marker.read_text().strip() == signature:
        return 0
    files = plan(home, config)
    changed = {p: text for p, text in files.items()
               if not p.is_file() or p.read_text() != text}
    if changed:
        backups = home / '.local/state/workstation-backups'
        backups.mkdir(parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix='plasma-shortcuts-', dir=backups))
        for path, content in changed.items():
            if path.is_symlink(): raise RuntimeError(f'Refusing symlink {path}')
            if path.exists():
                target = backup / path.relative_to(home)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, temporary = tempfile.mkstemp(dir=path.parent)
            try:
                with os.fdopen(fd, 'w') as stream: stream.write(content)
                os.replace(temporary, path)
            finally:
                Path(temporary).unlink(missing_ok=True)
    marker.write_text(signature + '\n')
    return len(changed)
