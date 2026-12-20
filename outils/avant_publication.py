"""Before publishing (1.25.11): every check that a version is whole and says the same thing everywhere, in one go.

    python outils/avant_publication.py                       a test build
    python outils/avant_publication.py --publiee             a version to publish (stricter)
    python outils/avant_publication.py --zip FILE.zip [--publiee]   and the zip you are about to hand out

It checks: the sealed engine; every file against EMPREINTES.txt; the French and English words cover every text of
the window; the version is the same in the code, the README titles, LISEZ_MOI.md, the testers' note and
devkit/kit.json; every kit of the all-in-one is there with its note. With --publiee also: CITATION.cff and
.zenodo.json carry this version, .zenodo.json is valid, the newest « New in » of the README does not call it a test
build, and nothing is left uncommitted. With --zip: the zip's top folder, its code's version, its .zenodo.json and
its README say this version too (the zip attached to the GitHub release of 1.25.7 was the test build: this catches
that). Prints one line per check, then « ready » or the list of what to fix; exits 1 if anything fails.
"""
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
ENGINE_SHA = '286c84e6f444d9f42d0dd2628f9b40ebafc67df948b32caf10704f0a6475cd67'
TEST_WORDS = ('a test build', "version d'essai", 'being tested', 'not on the website')


def version():
    return re.search(r"VERSION = '([^']+)'", (KIT / 'primordial' / '__init__.py').read_text(encoding='utf-8')).group(1)


def newest_new(readme):
    """The heading of the newest « New in … » section of the English README."""
    m = re.search(r'^## New in [^\n]*', readme, re.M)
    return m.group(0) if m else ''


def checks(published=False, zip_path=None):
    """[(name, ok, detail)]."""
    import hashlib
    v = version()
    out = []
    eng = (KIT / 'primordial' / 'univers3d.py').read_bytes().replace(b'\r\n', b'\n')
    out.append(('the sealed engine', hashlib.sha256(eng).hexdigest() == ENGINE_SHA, 'primordial/univers3d.py'))
    sys.path.insert(0, str(KIT / 'outils'))
    import empreintes
    try:
        bad = empreintes.check(KIT)
        ok = not bad
    except SystemExit as e:
        ok, bad = False, str(e)
    except Exception as e:
        ok, bad = False, f'{type(e).__name__}: {e}'
    out.append(('every file as listed in EMPREINTES.txt', ok, '' if ok else f'{bad}'[:300] + ' (python outils/empreintes.py)'))
    fr = json.loads((KIT / 'langs' / 'fr' / 'strings.json').read_text(encoding='utf-8'))
    en = json.loads((KIT / 'langs' / 'en' / 'strings.json').read_text(encoding='utf-8'))
    out.append(('French and English give the same texts', set(fr) == set(en), ', '.join(sorted(set(fr) ^ set(en)))[:300]))
    readme = (KIT / 'README.md').read_text(encoding='utf-8')
    titles = re.findall(r'^# Atelier primordial (\d+\.\d+\.\d+) ?:', readme, re.M)
    out.append((f'README titles say {v}', titles and all(t == v for t in titles), ', '.join(titles)))
    out.append((f"LISEZ_MOI.md says {v}", f"aujourd'hui ({v})" in (KIT / 'LISEZ_MOI.md').read_text(encoding='utf-8'), ''))
    note = KIT / f'NOTE_TESTEURS_{v}.md'
    out.append((f'the testers\' note NOTE_TESTEURS_{v}.md', note.exists() and note.read_text(encoding='utf-8').startswith(f'# Atelier primordial {v} '), ''))
    others = [p.name for p in KIT.glob('NOTE_TESTEURS_*.md') if p != note]
    out.append(('one testers\' note only', not others, ', '.join(others)))
    kj = json.loads((KIT / 'devkit' / 'kit.json').read_text(encoding='utf-8'))
    out.append(('devkit/kit.json names that note', kj.get('note') == note.name, kj.get('note', '')))
    spec = json.loads((KIT / 'devkit' / 'kits' / 'tout_en_un.json').read_text(encoding='utf-8'))
    lacking = [k for k in spec['kits'] if not (KIT / 'devkit' / 'kits' / k / f'{k}.py').exists() or not list((KIT / 'devkit' / 'kits' / k).glob('LISEZ_MOI_*.md'))]
    out.append(('every kit of the all-in-one, with its note', not lacking, ', '.join(lacking)))
    sys.path.insert(0, str(KIT / 'outils'))
    import devkit_manifeste as DM
    old = (KIT / 'devkit' / 'MANIFEST.sha256').read_text(encoding='utf-8').splitlines() if (KIT / 'devkit' / 'MANIFEST.sha256').exists() else []
    stale = sorted(set(DM.lines()) ^ set(old))
    out.append(('the dev kit as listed in devkit/MANIFEST.sha256', not stale, f'{len(stale)} lines differ (python outils/devkit_manifeste.py)'))
    if published:
        cff = (KIT / 'CITATION.cff').read_text(encoding='utf-8')
        out.append((f'CITATION.cff says {v}', f'version: "{v}"' in cff, ''))
        try:
            z = json.loads((KIT / '.zenodo.json').read_text(encoding='utf-8'))
            zok = z.get('version') == v and z.get('title', '').startswith(f'Atelier primordial {v}') and z.get('upload_type') and z.get('creators')
            out.append((f'.zenodo.json is valid and says {v}', bool(zok), f"{z.get('version')} · {z.get('title', '')[:50]}"))
        except ValueError as e:
            out.append(('.zenodo.json is valid', False, str(e)))
        head = newest_new(readme)
        out.append(('the newest « New in » names this version and not as a test build', v in head and not any(w in head.lower() for w in TEST_WORDS), head[:120]))
        dirty = subprocess.run(['git', '-C', str(KIT), 'status', '--porcelain'], capture_output=True, text=True).stdout.strip()
        out.append(('everything committed', not dirty, dirty.replace('\n', ' ')[:200]))
    if zip_path:
        try:
            with zipfile.ZipFile(zip_path) as z:
                names = z.namelist()
                top = names[0].split('/')[0]
                read = lambda f: z.read(f'{top}/{f}').decode('utf-8')
                zv = re.search(r"VERSION = '([^']+)'", read('primordial/__init__.py')).group(1)
                out.append((f'the zip is Atelier_primordial_{v}', top == f'Atelier_primordial_{v}', top))
                out.append((f'the zip\'s code says {v}', zv == v, zv))
                same = read('README.md') == readme
                out.append(('the zip\'s README is this one', same, '' if same else 'the zip was made before the last changes: make it again'))
                if published:
                    zz = json.loads(read('.zenodo.json'))
                    out.append((f'the zip\'s .zenodo.json says {v}', zz.get('version') == v, zz.get('version', '')))
        except (OSError, KeyError, zipfile.BadZipFile, AttributeError, IndexError) as e:
            out.append(('the zip can be read', False, f'{type(e).__name__}: {e}'))
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    published = '--publiee' in argv
    zip_path = argv[argv.index('--zip') + 1] if '--zip' in argv and argv.index('--zip') + 1 < len(argv) else None
    res = checks(published, zip_path)
    for name, ok, detail in res:
        print(('ok    ' if ok else 'FAIL  ') + name + (f'  ({detail})' if detail and not ok else ''))
    bad = [r for r in res if not r[1]]
    print(f'{version()}: ' + ('ready' + (' to publish' if published else ' as a test build') if not bad else f'{len(bad)} to fix'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
