"""The all-in-one download (1.25.11): every file of the repository (the kit and the dev kit) with the kits installed
as tabs, as one zip. It used to be a script kept outside the repository; it is here now, so anyone can make it.

    python outils/tout_en_un.py OUT_FOLDER          writes OUT_FOLDER/Atelier_primordial_<version>.zip

Which kits, in which order, and the tabs open at the first start: devkit/kits/tout_en_un.json. Each kit's file goes
into primordial/ajouts/ with a _kit.json that names them. The sealed engine goes in as it is: no zip is made if its
SHA-256 is not the sealed one. Nothing is written over. Prints the zip's name, file count, size and SHA-256 as JSON.
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
ENGINE_SHA = '286c84e6f444d9f42d0dd2628f9b40ebafc67df948b32caf10704f0a6475cd67'


def files():
    git = lambda *a: subprocess.run(['git', '-C', str(KIT), *a], capture_output=True, text=True, check=True).stdout.splitlines()
    out = sorted(set(git('ls-files')) | set(git('ls-files', '--others', '--exclude-standard')))
    return [f for f in out if '__pycache__' not in f and f != 'config.json' and not f.startswith('primordial/ajouts/_kit.json') and (KIT / f).is_file()]


def build(out_folder, when=None):
    """Make the zip. Returns dict(zip, path, files, mb, sha256)."""
    sys.path.insert(0, str(KIT))
    from primordial import VERSION
    eng = (KIT / 'primordial' / 'univers3d.py').read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(eng).hexdigest() != ENGINE_SHA:
        raise SystemExit('primordial/univers3d.py is not the sealed engine: no zip is made')
    spec = json.loads((KIT / 'devkit' / 'kits' / 'tout_en_un.json').read_text(encoding='utf-8'))
    missing = [k for k in spec['kits'] if not (KIT / 'devkit' / 'kits' / k / f'{k}.py').exists()]
    if missing:
        raise SystemExit(f'kits named in devkit/kits/tout_en_un.json but not there: {", ".join(missing)}')
    top = f'Atelier_primordial_{VERSION}'
    out = Path(out_folder) / f'{top}.zip'
    if out.exists():
        raise SystemExit(f'{out} exists: nothing is written over')
    out.parent.mkdir(parents=True, exist_ok=True)
    meta = dict(nom='tout_en_un', version=VERSION, depart=spec['depart'], ajouts=[f'primordial/ajouts/{k}.py' for k in spec['kits']])
    extra = [(f'primordial/ajouts/{k}.py', (KIT / 'devkit' / 'kits' / k / f'{k}.py').read_bytes()) for k in spec['kits']]
    extra.append(('primordial/ajouts/_kit.json', (json.dumps(meta, ensure_ascii=False, indent=1) + '\n').encode()))
    stamp = tuple((when or datetime.date.today()).timetuple()[:3]) + (0, 0, 0)
    names = files()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in names:
            info = zipfile.ZipInfo(f'{top}/{f}', date_time=stamp)
            info.external_attr = (os.stat(KIT / f).st_mode & 0o777 | 0o100000) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, (KIT / f).read_bytes())
        for f, data in extra:
            info = zipfile.ZipInfo(f'{top}/{f}', date_time=stamp)
            info.external_attr = (0o644 | 0o100000) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    return dict(zip=out.name, path=str(out), files=len(names) + len(extra), mb=round(out.stat().st_size / 1e6, 1),
                sha256=hashlib.sha256(out.read_bytes()).hexdigest())


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    r = build(argv[0])
    print(json.dumps({k: v for k, v in r.items() if k != 'path'}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
