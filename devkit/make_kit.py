"""Make a kit (dev kit 1.2): the Atelier primordial plus your own tools, as one zip to hand to someone.

    python devkit/make_kit.py devkit/kit.json OUT.zip

kit.json (see devkit/kit.json):
  nom        the kit's name; the zip's top folder is Atelier_primordial_<version>_<nom>
  ajouts     tool files to add (paths from the kit's folder), each copied into primordial/ajouts/ (see
             devkit/nouvel_outil/exemple_outil.py for the contract)
  depart     the tools open at start, in order (keys of the window, or of your tools)
  note       optional: a text file put at the top of the zip, for the people you hand it to
Every file of the kit goes in (tracked by git, or new and not ignored), without the dev kit, caches or your settings
(config.json). The sealed engine goes in as it is: this script refuses to run if its SHA-256 is not the sealed one.
Nothing is written over. Prints the zip's name, its file count, size and SHA-256 as JSON."""
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
ENGINE_SHA = '286c84e6f444d9f42d0dd2628f9b40ebafc67df948b32caf10704f0a6475cd67'
NAME = re.compile(r'^[A-Za-z0-9_]+$')


def kit_files():
    try:
        git = lambda *a: subprocess.run(['git', '-C', str(KIT), *a], capture_output=True, text=True, check=True).stdout.splitlines()
        files = set(git('ls-files')) | set(git('ls-files', '--others', '--exclude-standard'))
    except (OSError, subprocess.CalledProcessError):                   # no git: every file under the kit
        files = {str(p.relative_to(KIT)).replace(os.sep, '/') for p in KIT.rglob('*') if p.is_file()}
    skip = ('devkit/', '.git/', '.venv/', '.pytest_cache/', 'mondes/', 'films/')
    return sorted(f for f in files if not f.startswith(skip) and '__pycache__' not in f and f != 'config.json'
                  and not f.startswith('primordial/ajouts/_kit.json') and (KIT / f).is_file())


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print(__doc__)
        return 2
    spec, out = json.loads(Path(argv[0]).read_text(encoding='utf-8')), Path(argv[1])
    if out.exists():
        sys.exit(f'{out} exists: nothing is written over')
    eng = (KIT / 'primordial' / 'univers3d.py').read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(eng).hexdigest() != ENGINE_SHA:
        sys.exit('primordial/univers3d.py is not the sealed engine: no kit is made')
    nom = str(spec.get('nom', 'kit'))
    if not NAME.match(nom):
        sys.exit('nom: letters, digits and _ only')
    from primordial import VERSION
    top = f'Atelier_primordial_{VERSION}_{nom}'
    adds = []
    for a in spec.get('ajouts', []):
        p = (KIT / a).resolve()
        if not p.is_file() or p.suffix != '.py' or not NAME.match(p.stem) or p.stem.startswith('_'):
            sys.exit(f'ajouts: {a} is not a .py file with a plain name')
        text = p.read_text(encoding='utf-8')
        if 'TOOL' not in text or 'def make(' not in text:
            sys.exit(f'ajouts: {a} has no TOOL or no make(main)')
        adds.append((f'primordial/ajouts/{p.stem}.py', p.read_bytes()))
    files = kit_files()
    names = {f for f, _ in adds}
    if names & set(files):
        sys.exit(f'ajouts: a tool of that name is already in the kit: {sorted(names & set(files))}')
    meta = dict(format='kit/1', nom=nom, version=VERSION, depart=[str(k) for k in spec.get('depart', [])],
                ajouts=[f for f, _ in adds])
    extra = adds + [('primordial/ajouts/_kit.json', (json.dumps(meta, ensure_ascii=False, indent=1) + '\n').encode())]
    if spec.get('note'):
        n = Path(spec['note'])
        n = n if n.is_absolute() else KIT / n
        if n.name not in files:                                # a note already in the kit goes in once
            extra.append((n.name, n.read_bytes()))
    with zipfile.ZipFile(out, 'x', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        def put(name, data, mode=0o644):
            info = zipfile.ZipInfo(f'{top}/{name}', date_time=(2026, 12, 18, 0, 0, 0))
            info.external_attr = (mode | 0o100000) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
        for f in files:
            p = KIT / f
            put(f, p.read_bytes(), os.stat(p).st_mode & 0o777)
        for name, data in extra:
            put(name, data)
    h = hashlib.sha256(out.read_bytes()).hexdigest()
    print(json.dumps(dict(zip=out.name, top=top, files=len(files) + len(extra), bytes=out.stat().st_size, sha256=h,
                          ajouts=meta['ajouts'], depart=meta['depart'])))
    return 0


if __name__ == '__main__':
    sys.path.insert(0, str(KIT))
    sys.exit(main())
