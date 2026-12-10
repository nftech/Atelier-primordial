"""Check that the engine files of this kit are the ones Study 6 sealed before its first world.

    python verifier.py

Study 6 was run on Windows; its seal holds the fingerprints of the files with Windows line endings (CRLF).
Each file is checked as it is and with CRLF line endings; one of the two must match.

Since 1.22.0 the engine (primordial/univers3d.py) carries two more lines: fungi that pass food along their body,
for Study 8. They act only when a world switches `champignons.transit` on, which no world of Study 6 does. The
sealed engine is kept unchanged in sceaux/etude6/univers3d.py: this script checks it against the seal, then checks
that the engine in use is that sealed file plus exactly those two lines, and nothing else.
"""
import difflib
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEALED_ENGINE = ROOT / 'sceaux' / 'etude6' / 'univers3d.py'
HOOK = ["            if (self.settings.get('champignons') or {}).get('transit'):             # fungi pass food along their body (1.22.0)",
        "                lumiere.transit(self)"]


def fits(want, data):
    lf = data.replace(b'\r\n', b'\n')
    return want in (hashlib.sha256(lf).hexdigest(), hashlib.sha256(lf.replace(b'\n', b'\r\n')).hexdigest())


ok = True
for line in (ROOT / 'SCEAU_ETUDE_6.txt').read_text(encoding='utf-8').splitlines()[1:]:
    parts = line.split()
    if len(parts) != 2:
        continue
    want, name = parts
    if name == 'primordial/univers3d.py':
        match = fits(want, SEALED_ENGINE.read_bytes())
        print(f'{"same" if match else "DIFFERENT":9} {name}  (the sealed copy, sceaux/etude6/univers3d.py)')
        ok &= match
        old = SEALED_ENGINE.read_text(encoding='utf-8').replace('\r\n', '\n').splitlines()
        new = (ROOT / name).read_text(encoding='utf-8').replace('\r\n', '\n').splitlines()
        added = [l[1:] for l in difflib.unified_diff(old, new, lineterm='', n=0) if l.startswith('+') and not l.startswith('+++')]
        removed = [l for l in difflib.unified_diff(old, new, lineterm='', n=0) if l.startswith('-') and not l.startswith('---')]
        same = added == HOOK and not removed
        print(f'{"same" if same else "DIFFERENT":9} {name}  (the engine in use: the sealed file plus the two lines of 1.22.0)')
        ok &= same
        continue
    path = ROOT / ('primordial/data/etude6_cle.json' if name == 'sealed/cle.json' else name)
    match = fits(want, path.read_bytes())
    ok &= match
    print(f'{"same" if match else "DIFFERENT":9} {name}')
print('\nAll the sealed files are the ones Study 6 ran.' if ok else '\nSome files differ from the seal.')
