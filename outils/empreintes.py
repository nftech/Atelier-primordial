"""Write EMPREINTES.txt: the SHA-256 of every file of a kit, for its deposit (1.25.5).

    python outils/empreintes.py [FOLDER]        (default: the kit this file is in)

One line per file, sorted, `<sha256>  <path>`, after a title line; EMPREINTES.txt itself and caches are left out.
Once the kit is deposited on Zenodo, that record dates the list: anyone can then check that a copy is the one deposited
(python outils/empreintes.py --check). The engine's own seal is checked by verifier.py, as before.
"""
import hashlib
import sys
from pathlib import Path

SKIP = {'__pycache__', '.git', '.pytest_cache'}


def files(root):
    """The kit's files. In a git repository, the files git tracks (and new ones not ignored): what the GitHub release,
    and so the Zenodo archive, holds. Elsewhere (an unpacked zip), every file but caches."""
    root = Path(root)
    if (root / '.git').exists():
        import subprocess
        git = lambda *a: subprocess.run(['git', '-C', str(root), *a], capture_output=True, text=True, check=True).stdout.splitlines()  # noqa: E731
        names = sorted(set(git('ls-files')) | set(git('ls-files', '--others', '--exclude-standard')))
        for n in names:
            p = root / n
            if p.is_file() and p.name != 'EMPREINTES.txt':
                yield p
        return
    for p in sorted(root.rglob('*')):
        if p.is_file() and p.name != 'EMPREINTES.txt' and not SKIP & set(p.relative_to(root).parts) and p.suffix != '.pyc':
            yield p


def write(root, version):
    root = Path(root)
    lines = [f'SHA-256 of every file of the Atelier primordial {version}.']
    lines += [f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}' for p in files(root)]
    (root / 'EMPREINTES.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return len(lines) - 1


def check(root):
    """The files that differ from the list, or are missing, or are not in it."""
    root = Path(root)
    listed = {}
    for line in (root / 'EMPREINTES.txt').read_text(encoding='utf-8').splitlines()[1:]:
        digest, name = line.split('  ', 1)
        listed[name] = digest
    here = {p.relative_to(root).as_posix(): p for p in files(root)}
    bad = [n for n, d in listed.items() if n not in here or hashlib.sha256(here[n].read_bytes()).hexdigest() != d]
    return sorted(bad + [n for n in here if n not in listed])


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    root = Path(args[0]) if args else Path(__file__).resolve().parent.parent
    if '--check' in sys.argv:
        bad = check(root)
        print('Every file is the one listed.' if not bad else f'{len(bad)} file(s) differ from the list: ' + ', '.join(bad[:20]))
        sys.exit(1 if bad else 0)
    sys.path.insert(0, str(root))
    from primordial import VERSION
    print(write(root, VERSION), 'files listed in', root / 'EMPREINTES.txt')
