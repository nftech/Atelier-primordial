"""Set the Atelier's version everywhere it is written (1.25.11), instead of by hand.

    python outils/version.py 1.25.12              show what would change
    python outils/version.py 1.25.12 --ecrire     write it (a test build)
    python outils/version.py 1.25.12 --ecrire --publiee   also the Zenodo and citation files (a version to publish)

A test build: primordial/__init__.py (VERSION), the two titles of README.md, the line « Pour commencer aujourd'hui »
of LISEZ_MOI.md, the testers' note (NOTE_TESTEURS_<version>.md, renamed from the newest one, its title too) and the
note named in devkit/kit.json. A version to publish, in addition: CITATION.cff (version, date-released) and
.zenodo.json (title and version). The text of what is new is yours to write: README.md « New in … », LISEZ_MOI.md.
Nothing else is touched; run outils/avant_publication.py next.
"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
VERSION_RE = re.compile(r'^\d+\.\d+\.\d+$')


def current():
    return re.search(r"VERSION = '([^']+)'", (KIT / 'primordial' / '__init__.py').read_text(encoding='utf-8')).group(1)


def newest_note():
    notes = sorted(KIT.glob('NOTE_TESTEURS_*.md'), key=lambda p: [int(x) for x in re.findall(r'\d+', p.stem)])
    return notes[-1] if notes else None


def changes(new, published=False, today=None):
    """[(file, old text, new text)] for every place the version is written. Each old text occurs exactly once."""
    old = current()
    today = today or datetime.date.today().isoformat()
    out = [('primordial/__init__.py', f"VERSION = '{old}'", f"VERSION = '{new}'")]
    readme = (KIT / 'README.md').read_text(encoding='utf-8')
    for m in re.finditer(r"^# Atelier primordial (\d+\.\d+\.\d+)( ?: )", readme, re.M):
        out.append(('README.md', m.group(0), f'# Atelier primordial {new}{m.group(2)}'))
    lisez = (KIT / 'LISEZ_MOI.md').read_text(encoding='utf-8')
    m = re.search(r"\*\*Pour commencer aujourd'hui \((\d+\.\d+\.\d+)\)\*\*", lisez)
    if m:
        out.append(('LISEZ_MOI.md', m.group(0), f"**Pour commencer aujourd'hui ({new})**"))
    note = newest_note()
    if note is not None:
        first = note.read_text(encoding='utf-8').splitlines()[0]
        m = re.match(r'# Atelier primordial (\d+\.\d+\.\d+)', first)
        if m:
            out.append((note.name, first, first.replace(m.group(1), new, 1)))
        out.append(('devkit/kit.json', f'"note": "{note.name}"', f'"note": "NOTE_TESTEURS_{new}.md"'))
    if published:
        cff = (KIT / 'CITATION.cff').read_text(encoding='utf-8')
        out.append(('CITATION.cff', re.search(r'^version: "[^"]*"', cff, re.M).group(0), f'version: "{new}"'))
        out.append(('CITATION.cff', re.search(r'^date-released: "[^"]*"', cff, re.M).group(0), f'date-released: "{today}"'))
        z = json.loads((KIT / '.zenodo.json').read_text(encoding='utf-8'))
        raw = (KIT / '.zenodo.json').read_text(encoding='utf-8')
        out.append(('.zenodo.json', f'"version": "{z["version"]}"', f'"version": "{new}"'))
        t = re.match(r'Atelier primordial (\d+\.\d+\.\d+)', z['title'])
        if t:
            old_title = json.dumps(z['title'], ensure_ascii=False)
            if old_title in raw:
                out.append(('.zenodo.json', old_title, json.dumps(z['title'].replace(t.group(1), new, 1), ensure_ascii=False)))
    return out


def apply(new, published=False, today=None):
    """Write the changes, rename the testers' note. Returns the list of files changed."""
    note = newest_note()
    todo = changes(new, published, today)
    if note is not None and note.name != f'NOTE_TESTEURS_{new}.md':
        target = KIT / f'NOTE_TESTEURS_{new}.md'
        if target.exists():
            sys.exit(f'{target.name} exists already: nothing is written over')
        try:
            subprocess.run(['git', '-C', str(KIT), 'mv', note.name, target.name], check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError):
            note.rename(target)
        todo = [(target.name if f == note.name else f, a, b) for f, a, b in todo]
    done = []
    for f, a, b in todo:
        p = KIT / f
        s = p.read_text(encoding='utf-8')
        if s.count(a) != 1:
            sys.exit(f'{f}: « {a[:60]} » is there {s.count(a)} times, not once: nothing more is written')
        p.write_text(s.replace(a, b), encoding='utf-8')
        done.append(f)
    return sorted(set(done))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    args = [a for a in argv if not a.startswith('--')]
    if len(args) != 1 or not VERSION_RE.match(args[0]):
        print(__doc__)
        return 2
    new, published = args[0], '--publiee' in argv
    if '--ecrire' not in argv:
        print(f'{current()} -> {new}' + (' (to publish)' if published else ' (a test build)'))
        for f, a, b in changes(new, published):
            print(f'  {f}: {a[:70]}  ->  {b[:70]}')
        print('Nothing written: add --ecrire.')
        return 0
    for f in apply(new, published):
        print('written:', f)
    return 0


if __name__ == '__main__':
    sys.exit(main())
