import sys, time, json
sys.path.insert(0, '/home/claude/atelier')
import numpy as np
from types import SimpleNamespace
from primordial import lenia, corps, planeurs as PZ
steps = int(sys.argv[1]); every = 10; warm = 200
sides = {x['code']: x['side'] for x in json.load(open('/home/claude/atelier/resultats/lenia_chan_3d_80_pas.json'))}
out = []
for cr in lenia.catalogue(3):
    side = int(sides.get(cr.code, 999))
    if side > 80:
        continue
    w = lenia.World(cr, (side,) * 3)
    pz = PZ.Planeurs(window=steps)
    t0 = time.time()
    for t in range(warm + steps + 1):
        if t >= warm and t % every == 0:
            A = w.A
            lab = corps.label(A > corps.THR, (0, 0, 0))
            sizes = np.bincount(lab.ravel()); sizes[0] = 0
            if sizes.max() == 0:
                break
            k = int(sizes.argmax())
            lab = np.where(lab == k, 1, 0)
            u = SimpleNamespace(tick=t, settings={}, F=None, H=None)
            pz.look(u, lab, {1: 'c'}, A, {'c': corps.centre_walls(lab == 1, (0, 0, 0))})
        w.step()
    m = pz.movers((side,) * 3, least=steps // 2)
    m = m[0] if m else None
    out.append(dict(code=cr.code, nom=cr.name, cote=side, A1=bool(pz.found), rayons=None if m is None else round(m['rayons_par_fenetre'], 2),
                    droit=None if m is None else round(m['droit'], 2), stable=None if m is None else m['matiere_stable'], s=round(time.time() - t0)))
    print(out[-1], flush=True)
json.dump(out, open(f'chan_{steps}.json', 'w'), ensure_ascii=False, indent=1)
