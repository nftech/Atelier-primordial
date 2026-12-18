"""Study 9: builds etude9_donnees.npz from the owner's saved worlds (the bank of 2 December 2026). Run once, by Claude,
before the seal; the result is sealed with the protocol. Shipped so anyone holding the same worlds can rebuild it.

  python preparer_etude9.py BANK_SRC BANK_OUT SCREEN_DIR OUT.npz

Read-only on the bank. Nothing in it is run: only its JSON and arrays are read.
"""
import json
import sys
from pathlib import Path

import numpy as np

SPHERES = 'mondes/2026-12-02_04h39m10_Sph#U00e8res'
ZELAIX_W = '53e6ac8e-2026-12-02_06h09m46_Hasard_891851100'
LONG_W = '2026-12-02_05h23m34_Hasard_889083785/2026-12-02_05h23m34_Hasard_889083785'
HELUS, ZELAIX, CHLO = 3, 1060, 4562
THR = .1


def world(src, d):
    W = Path(src) / d
    rules = json.loads((W / 'regles.json').read_text(encoding='utf-8'))
    start = json.loads((W / 'reglages.json').read_text(encoding='utf-8'))
    z = np.load(W / 'etat_final.npz')
    return rules, start, z['A'].astype(np.float64), z['G'].astype(np.int64)


def present(A, G):
    return sorted(int(g) for g in np.unique(G[A.sum(0) > 1e-9]))


def chain(parent, i):
    out = [i]
    while parent[i] >= 0:
        i = int(parent[i]); out.append(i)
    return out


def main(src, out_bank, screen, dest):
    meta, arrays = {}, {}
    # H1: Helus violacula and the other rules present at the end of its world
    rules, _, A, G = world(src, SPHERES)
    R = rules['regles']
    helus_body = np.load(sorted(Path(out_bank).glob('Helus_violacula__*_corps.npz'))[0])['corps'].astype(np.float64)
    meta['H1'] = dict(monde='Sphères (2026-12-02 04h39m10)', espece='Helus violacula', regle=HELUS,
                      physique=rules['reglages_a_la_fin'], temoins_possibles=[g for g in present(A, G) if g != HELUS],
                      parent=None)
    arrays['H1_P'] = np.array([r['P'] for r in R]); arrays['H1_Q'] = np.array([r['Q'] for r in R])
    arrays['H1_corps'] = helus_body
    # H2: Zelaix violacifera (rule 1060) and the rules present at the end of its world; its parent is always a control
    rules, _, A, G = world(src, ZELAIX_W)
    R = rules['regles']
    zel_body = np.load(sorted(Path(screen).glob(f'*__{ZELAIX}_body.npy'))[0]).astype(np.float64)
    par = int(R[ZELAIX]['parent'])
    meta['H2'] = dict(monde='Hasard 891851100 (2026-12-02 06h09m46)', espece='Zelaix violacifera', regle=ZELAIX,
                      physique=rules['reglages_a_la_fin'], temoins_possibles=[g for g in present(A, G) if g != ZELAIX],
                      parent=par)
    arrays['H2_P'] = np.array([r['P'] for r in R]); arrays['H2_Q'] = np.array([r['Q'] for r in R])
    arrays['H2_corps'] = zel_body
    # H3: the long world's final state; chlorella, the blue group and the other greens (as in the pre-study)
    rules, start, A, G = world(src, LONG_W)
    R = rules['regles']
    parent = np.array([r['parent'] for r in R])
    blue_root = chain(parent, 4599)[::-1][10]
    green_root = 1054
    here = present(A, G)
    blue = [g for g in here if blue_root in chain(parent, g)]
    green = [g for g in here if green_root in chain(parent, g)]
    meta['H3'] = dict(monde='Hasard 889083785 (2026-12-02 05h23m34), final state', chlorella=CHLO,
                      bleus=blue, autres_verts=[g for g in green if g != CHLO], physique=rules['reglages_a_la_fin'])
    arrays['H3_A'], arrays['H3_G'] = A, G
    arrays['H3_P'] = np.array([r['P'] for r in R]); arrays['H3_Q'] = np.array([r['Q'] for r in R])
    arrays['H3_parent'] = parent
    # H4: new worlds with the start settings of the same world (same physics, same four founders, new seeds)
    meta['H4'] = dict(monde='Hasard 889083785, start settings', reglages=start['reglages'], cote=int(start['cote']))
    arrays['meta'] = np.array(json.dumps(meta, ensure_ascii=False))
    np.savez_compressed(dest, **arrays)
    print('written', dest)
    for h in ('H1', 'H2'):
        m = meta[h]
        print(h, m['espece'], 'rule', m['regle'], 'possible controls', len(m['temoins_possibles']), 'parent', m['parent'])
    print('H3 blue', blue, 'other greens', meta['H3']['autres_verts'])


if __name__ == '__main__':
    main(*sys.argv[1:5])
