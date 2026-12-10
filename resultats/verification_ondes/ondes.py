import sys, json, time
from pathlib import Path
sys.path.insert(0, '/home/claude/atelier')
import numpy as np
from primordial import corps, univers3d as U
from primordial.corps import separation
from primordial.app import vivant
part = int(sys.argv[1])
presets = vivant.presets()
jobs = [(i, k) for i in range(9) for k in range(3)][part::2]
done = set()
for f in Path('.').glob('resultats_*.jsonl'):
    for line in f.read_text().splitlines():
        r = json.loads(line); done.add((r['preset'] - 1, r['graine']))
jobs = [j for j in jobs if j not in done]
with open(f'resultats_{part}.jsonl', 'a') as out:
    for i, k in jobs:
        name, s = presets[i]
        s = dict(s); s['seed'] = int(s['seed']) + 7919 * k
        u = U.Universe(s, n=40)
        b = corps.Bodies(every=5)
        t0 = time.time()
        for t in range(800):
            u.step()
            if t % 5 == 0:
                b.look(u)
        done = b.motifs.finish(u, u.G.shape, u.closed)
        rows = []
        for tr in done:
            m, pts = tr['mesures'], tr['points']
            disp = sum((separation(a['c'], c['c'], u.G.shape, u.closed) for a, c in zip(pts, pts[1:])), np.zeros(3))
            vm = float(np.linalg.norm(disp)) / max(m['duree'], 1)
            vf = float(np.linalg.norm(np.mean([p['flux'] for p in pts], axis=0)))
            rows.append(dict(rapport=vm / max(vf, 1e-9), vm=vm * 100, vf=vf * 100, courant=m['courant'], traverse=m['traverse'],
                             parcours=m['parcours'], a_travers=m['a_travers'], duree=m['duree'], cases=m['cases']))
        sm = b.motifs.summary()
        out.write(json.dumps(dict(monde=name, preset=i + 1, graine=k, vus=sm['vus'], organites=rows, secondes=round(time.time() - t0))) + '\n')
        out.flush()
        print(name, k, len(rows), 'organites', round(time.time() - t0), 's', flush=True)
