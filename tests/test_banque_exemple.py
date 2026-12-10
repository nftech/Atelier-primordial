"""The example bank shipped with the kit (primordial/data/banque_exemple, 1.22.0): its files are the ones listed,
each species loads with its body and its physics, and it can be planted and grown."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from primordial import especes as E, univers3d as U   # noqa: E402

BANK = E.EXAMPLE_BANK


@unittest.skipUnless(BANK.exists(), 'no example bank in this kit')
class ExampleBank(unittest.TestCase):
    def test_every_file_is_the_one_listed(self):
        listed = {}
        for line in (BANK / 'EMPREINTES.txt').read_text(encoding='utf-8').splitlines():
            digest, name = line.split('  ', 1)
            listed[name] = digest
        files = {p.relative_to(BANK).as_posix() for p in BANK.rglob('*') if p.is_file() and p.name != 'EMPREINTES.txt'}
        self.assertEqual(files, set(listed))
        for name, digest in listed.items():
            self.assertEqual(hashlib.sha256((BANK / name).read_bytes()).hexdigest(), digest, name)

    def test_entries_load_with_body_physics_and_catalogue(self):
        entries = E.load_bank(BANK)
        cat = json.loads((BANK / 'catalogue.json').read_text(encoding='utf-8'))
        kept = [r for r in cat['lignes'] if r['dans_la_banque']]
        self.assertEqual(len(entries), len(kept))
        self.assertGreaterEqual(len(entries), 10)
        for e in entries:
            body = E.bank_body(e)
            self.assertIsNotNone(body, e['nom'])
            self.assertGreater(float(body.sum()), 0)
            self.assertEqual(E.fingerprint(e['physique']), e['empreinte'])
            text = json.dumps(e)
            for private in ('C:\\\\Users', '/home/', '/Users/', 'sebas'):         # no path or name from a computer
                self.assertNotIn(private, text.replace(e['fichier'], '').replace(e.get('corps_chemin') or '', ''))

    def test_the_user_sees_it_beside_their_own_bank(self):
        with tempfile.TemporaryDirectory() as d:
            both = E.load_banks(Path(d) / 'banque')
            self.assertEqual(len(both), len(E.load_bank(BANK)))
            self.assertTrue(all(e.get('exemple') for e in both))

    def test_a_species_grows_in_its_own_physics(self):
        e = E.load_bank(BANK)[0]
        s = U.from_json(dict(e['physique'], P=[e['P']], Q=[e['Q']], seed=1))
        u = U.Universe(s, n=24)
        u.A[:] = 0
        u.G[:] = 0
        rule, added = u.plant(e['P'], e['Q'], (12, 12, 12), E.bank_body(e))
        self.assertGreater(added, 0)
        for _ in range(5):
            u.step()
        self.assertTrue(np.isfinite(u.A).all())
        self.assertGreater(float(u.A[:, u.G == rule].sum()), 0)


if __name__ == '__main__':
    unittest.main()
