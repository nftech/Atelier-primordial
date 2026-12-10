"""Used by Atelier primordial.cmd. Without argument: prints this Python's path when it suits
(3.12 or later, 64 bits), prints nothing otherwise. With --modules: exit code 0
when the lab's libraries are there, at least at the versions requirements.txt asks for,
and the lab itself can be imported; else names what is missing or too old.
With --film LOG (1.12.0): when PySide6's video part (QtMultimedia, in PySide6_Addons) is missing, installs it once,
at the version of the PySide6 already there, writing pip's output to LOG; never fails: without it, the films keep
their pictures. The file .film_essaye, created on the first try, keeps it from trying again at every launch."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRIED = '.film_essaye'


def _numbers(version):
    """'2.5.5' -> (2, 5, 5); stops at the first part that is not a plain number ('6.12.1rc1' -> (6, 12))."""
    out = []
    for part in version.split('.'):
        if not part.isdigit():
            break
        out.append(int(part))
    return tuple(out)


def too_old(requirements, installed):
    """The lines 'name>=version' of requirements.txt that the installed versions do not meet.
    installed: a function name -> version string, or None when the package is absent."""
    out = []
    for line in Path(requirements).read_text(encoding='utf-8').splitlines():
        line = line.split('#')[0].strip()
        if '>=' not in line:
            continue
        name, low = (x.strip() for x in line.split('>=', 1))
        have = installed(name)
        if have is not None and _numbers(have) < _numbers(low):
            out.append(f'{name} {have} (il faut {low} ou plus)')
    return out


def _installed(name):
    from importlib import metadata
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


NEEDED_GB = 1.5                                                   # numpy + PySide6, unpacked, with pip's temporary files


def free_space(path=ROOT):
    """Free space where the lab is, in GB."""
    import shutil
    return shutil.disk_usage(path).free / 1e9


def has_video():
    try:
        import PySide6.QtMultimedia  # noqa: F401
        return True
    except Exception:
        return False


def addons_spec(installed=None):
    """What pip must install for the video part: PySide6_Addons at the version of the PySide6 already there."""
    installed = installed or _installed
    have = installed('PySide6_Essentials') or installed('PySide6')
    return f'PySide6_Addons=={have}' if have else 'PySide6_Addons'


def film(log, root=ROOT, video=has_video, run=subprocess.run):
    """Adds the video part once. Returns what it did: 'deja', 'essaye', or 'ajoute' / 'echec'."""
    if video():
        return 'deja'
    try:
        with open(Path(root) / TRIED, 'x', encoding='utf-8') as f:
            f.write('PySide6_Addons essaye une fois par Atelier primordial.cmd pour les films mp4. Effacez ce fichier pour reessayer.\n')
    except FileExistsError:
        return 'essaye'
    print(' Ajout de la partie video de PySide6, pour les films en mp4. Une seule fois, quelques minutes...', flush=True)
    with open(log, 'a', encoding='utf-8', errors='replace') as out:
        run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', addons_spec()],
            stdout=out, stderr=subprocess.STDOUT)
    check = run([sys.executable, '-c', 'import PySide6.QtMultimedia'], capture_output=True)
    return 'ajoute' if check.returncode == 0 else 'echec'


def main():
    for stream in (sys.stdout, sys.stderr):          # a Windows console may not hold every character
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(errors='replace')
    if '--journal' in sys.argv:                                   # the end of installation.log, in the window
        i = sys.argv.index('--journal')
        try:
            lines = Path(sys.argv[i + 1]).read_text(encoding='utf-8', errors='replace').splitlines()
        except (OSError, IndexError):
            return 0
        for line in lines[-25:]:
            print('  ' + line.encode('ascii', 'replace').decode('ascii'))
        return 0
    if '--place' in sys.argv:                                     # 1.18.2: a full disk said plainly, before pip tries
        free = free_space()
        if free < NEEDED_GB:
            print(f' Disque plein : il reste {free:.1f} Go la ou est l atelier, il en faut environ {NEEDED_GB} pour les bibliotheques.')
            print(' Faites de la place (les dossiers .venv des anciennes versions, les vieux zips), puis double-cliquez a nouveau.')
            return 1
        return 0
    if '--film' in sys.argv:
        i = sys.argv.index('--film')
        log = sys.argv[i + 1] if len(sys.argv) > i + 1 else str(ROOT / 'installation.log')
        done = film(log)
        print({'deja': 'Partie video : presente', 'essaye': 'Partie video : absente, deja essayee (effacer .film_essaye pour reessayer)',
               'ajoute': 'Partie video : ajoutee', 'echec': 'Partie video : echec, les films gardent leurs images'}[done])
        return 0
    if '--modules' not in sys.argv:
        if sys.version_info[:2] >= (3, 12) and sys.maxsize > 2 ** 32:
            print(sys.executable)
            return 0
        return 1
    sys.path.insert(0, str(ROOT))
    missing = []
    for name, package in (('numpy', 'numpy'), ('PySide6.QtOpenGLWidgets', 'PySide6'), ('primordial.app.window', 'atelier')):
        try:
            __import__(name)
        except Exception as e:
            missing.append(f'{package} ({type(e).__name__}: {e})')
    missing += too_old(ROOT / 'requirements.txt', _installed)
    if missing:
        print('Manque ou trop ancien : ' + ' ; '.join(missing))
        return 1
    import numpy
    import PySide6
    print(f'Python {sys.version.split()[0]} - numpy {numpy.__version__} - PySide6 {PySide6.__version__}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
