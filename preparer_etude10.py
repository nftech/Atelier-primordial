"""Study 10: builds etude10_donnees.npz. Run once, by Claude, before the seal; the result is sealed with the protocol.

  python preparer_etude10.py ETUDE9_DATA.npz OUT.npz

It takes from Study 9's sealed data file (doi:10.5281/zenodo.25151557) the physics of world Spheres, the numbers of
rule 5 (Riliara chlorensis) and the body whose size and matter Study 9's balls copied. It re-draws, with the kit's own
generator and the seed of the exploration of 14 December 2026 (20261214), the settings of the two one-channel worlds
A001 and A016. Nothing is run.
"""
import json
import sys

import numpy as np

sys.path.insert(0, '.')
from primordial import univers3d as U                               # noqa: E402

EXPLORATION_SEED = 20261214
NEAR = ('A001', 'A016')


def one_channel_draws():
    rng = np.random.default_rng(EXPLORATION_SEED)
    out = {}
    for i in range(120):
        s = U.draw(rng, k=9, channels=1, genomes=1)
        if f'A{i:03d}' in NEAR:
            out[f'A{i:03d}'] = U.to_json(s)
    return out


def main(src, dest):
    z = np.load(src)
    m9 = json.loads(str(z['meta']))
    ph = m9['H1']['physique']
    riliara = dict(ph, P=[z['H1_P'][5].tolist()], Q=[z['H1_Q'][5].tolist()])
    rewired = dict(riliara, c0=[0] * 9, c1=[0] * 9)
    meta = dict(riliara=riliara, riliara_une_voie=rewired, voisins=one_channel_draws(),
                origine='Study 9 data (etude9_donnees.npz, sha256 b7971f90...) and the exploration of 14 December 2026')
    np.savez_compressed(dest, meta=np.array(json.dumps(meta)), corps_boule=z['H1_corps'])
    print('written', dest, 'one-channel worlds:', list(meta['voisins']))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
