"""devkit/MANIFEST.sha256 written again (1.25.13): the SHA-256 of every file of the dev kit, as listed by git.

    python outils/devkit_manifeste.py            write it
    python outils/devkit_manifeste.py --check    say what differs, exit 1 if anything does
"""
import hashlib
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
DEV = KIT / 'devkit'


def files():
    out = subprocess.run(['git', '-C', str(KIT), 'ls-files', 'devkit'], capture_output=True, text=True, check=True).stdout.splitlines()
    out += subprocess.run(['git', '-C', str(KIT), 'ls-files', '--others', '--exclude-standard', 'devkit'], capture_output=True, text=True,
                          check=True).stdout.splitlines()
    return sorted({f[len('devkit/'):] for f in out if '__pycache__' not in f and f != 'devkit/MANIFEST.sha256' and (KIT / f).is_file()})


def lines():
    return [f"{hashlib.sha256((DEV / f).read_bytes()).hexdigest()}  {f}" for f in files()]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    now = lines()
    target = DEV / 'MANIFEST.sha256'
    if '--check' in argv:
        old = target.read_text(encoding='utf-8').splitlines() if target.exists() else []
        diff = sorted(set(now) ^ set(old))
        for d in diff[:40]:
            print(d)
        print('the dev kit is as listed' if not diff else f'{len(diff)} lines differ')
        return 1 if diff else 0
    target.write_text('\n'.join(now) + '\n', encoding='utf-8')
    print(f'{len(now)} files listed in {target}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
