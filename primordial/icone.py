"""The Atelier's icon (1.22.0): a voxel world in its cube, by the author.

apply(app) puts it on every window before the first one is built; on Windows it also gives the process its own
taskbar identity, so the taskbar shows this icon and not Python's. shortcut() puts a shortcut with the icon on the
desktop, when the person asks for it from the launcher (File menu): a .lnk on Windows, a .desktop file on Linux.
Nothing is written anywhere else, and nothing at all without that click."""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
PNG = HERE / 'data' / 'icone' / 'atelier_primordial.png'
ICO = HERE / 'data' / 'icone' / 'atelier_primordial.ico'
APP_ID = 'nftech.AtelierPrimordial'
NAME = 'Atelier primordial'


def apply(app):
    """The icon of every window of this process. Never fails: without it, the windows keep the system's icon."""
    if sys.platform == 'win32':
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except (AttributeError, OSError):
            pass
    try:
        from PySide6.QtGui import QIcon
        if PNG.exists():
            app.setWindowIcon(QIcon(str(ICO if sys.platform == 'win32' and ICO.exists() else PNG)))
    except ImportError:
        pass


def windows_command():
    """The PowerShell lines that make the Windows shortcut, and the paths they read (given apart, never inside the
    script, so a folder name with quotes or spaces cannot change what runs)."""
    script = ("$d = [Environment]::GetFolderPath('Desktop'); $p = Join-Path $d ($env:AP_NAME + '.lnk'); "
              "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($p); "
              "$s.TargetPath = $env:AP_TARGET; $s.WorkingDirectory = $env:AP_DIR; $s.IconLocation = $env:AP_ICON + ',0'; "
              "$s.Description = $env:AP_NAME; $s.Save(); Write-Output $p")
    env = dict(AP_NAME=NAME, AP_TARGET=str(KIT / f'{NAME}.cmd'), AP_DIR=str(KIT), AP_ICON=str(ICO))
    return ['powershell', '-NoProfile', '-NonInteractive', '-Command', script], env


def desktop_entry():
    """The Linux .desktop text: opens the launcher through atelier-primordial.sh, with the icon."""
    sh = KIT / 'atelier-primordial.sh'
    quoted = '"' + str(sh).replace('\\', '\\\\').replace('"', '\\"').replace('`', '\\`').replace('$', '\\$') + '"'
    return ('[Desktop Entry]\n'
            'Type=Application\n'
            f'Name={NAME}\n'
            'Comment=A 3D artificial-life lab (Rouxel Lenia+), with the models of other researchers\n'
            f'Exec={quoted}\n'
            f'Path={KIT}\n'
            f'Icon={PNG}\n'
            'Terminal=false\n'
            'Categories=Science;Education;\n')


def linux_desktop(home=None):
    """The folder the person sees as their desktop (XDG), or None."""
    home = Path(home or Path.home())
    try:
        out = subprocess.run(['xdg-user-dir', 'DESKTOP'], capture_output=True, text=True, timeout=5,
                             env={**os.environ, 'HOME': str(home)}).stdout.strip()
        if out and Path(out) != home and Path(out).is_dir():
            return Path(out)
    except (OSError, subprocess.SubprocessError):
        pass
    for name in ('Desktop', 'Bureau'):
        if (home / name).is_dir():
            return home / name
    return None


def shortcut(home=None):
    """Make the desktop shortcut. Returns (paths written, None) or ([], the reason it could not)."""
    if sys.platform == 'win32':
        argv, env = windows_command()
        try:
            out = subprocess.run(argv, capture_output=True, text=True, timeout=60, env={**os.environ, **env},
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except (OSError, subprocess.SubprocessError) as e:
            return [], str(e)
        made = out.stdout.strip().splitlines()
        if out.returncode or not made:
            return [], (out.stderr.strip() or f'PowerShell: {out.returncode}')
        return [Path(made[-1])], None
    if sys.platform.startswith('linux'):
        home = Path(home or Path.home())
        text = desktop_entry()
        written = []
        apps = home / '.local' / 'share' / 'applications'
        desk = linux_desktop(home)
        for folder in (apps, desk):
            if folder is None:
                continue
            folder.mkdir(parents=True, exist_ok=True)
            p = folder / 'atelier-primordial.desktop'
            p.write_text(text, encoding='utf-8')
            p.chmod(0o755)
            written.append(p)
        return written, None
    return [], 'macOS'
