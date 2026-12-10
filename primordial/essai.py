"""A short check that the kit runs as it should: Study 6 in miniature (cubes of 16, 40 steps), seeds of Study 6.

    python -m primordial essai [FOLDER]

It plays the 72 small worlds (a few minutes), then the measures and the tests, and compares the fingerprint of
its measures with the one obtained when the kit was made. Same fingerprint: the engine computes as it did.
A different fingerprint can come from another processor or library (the last digits of the FFT); then compare the
numbers in ESSAI_ATTENDU.json, which should agree to a few decimals.
"""
import json
import sys
import tempfile
from pathlib import Path

from . import etude_crispr as E
from . import etude_crispr6 as S6

EXPECTED = Path(__file__).resolve().parent / 'data' / 'essai_attendu.json'


def main(argv):
    E.SIZE, E.STEPS = 16, 40
    folder = Path(argv[0]) if argv else Path(tempfile.mkdtemp(prefix='essai_atelier_')) / 'essai'
    S6.tout(folder)
    sha = S6.sha256(folder / 'mesures.json')
    r = json.loads((folder / 'resultats.json').read_text(encoding='utf-8'))
    got = {n: round(t['difference_moyenne'], 6) for n, t in r['confirmatoire'].items()}
    print(f'\nMeasures fingerprint: {sha}')
    if EXPECTED.exists():
        want = json.loads(EXPECTED.read_text(encoding='utf-8'))
        same = sha in (want['mesures_sha256'], want.get('mesures_sha256_avec_scipy'))
        if sha == want.get('mesures_sha256_avec_scipy'):
            print('(SciPy is installed: its Fourier transform was used. Study 6 was run with NumPy\'s.)')
        print('Same fingerprint as when the kit was made: the engine computes as it did.' if same else
              'Different fingerprint. Mean differences, yours then expected:')
        if not same:
            for n in got:
                print(f'  {n}: {got[n]}  /  {want["differences_moyennes"][n]}')
    return dict(mesures_sha256=sha, differences_moyennes=got)


if __name__ == '__main__':
    main(sys.argv[1:])
