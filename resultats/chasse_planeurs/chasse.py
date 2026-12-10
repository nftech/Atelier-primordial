import sys, json, time
from pathlib import Path
sys.path.insert(0, '/home/claude/atelier')
import numpy as np
from primordial import corps, univers3d as U
from primordial.app import vivant
part = int(sys.argv[1])
pres = vivant.presets()
out = Path(f'/home/claude/shots/planeurs/chasse_{part}.jsonl')
done = set()
for f in Path('/home/claude/shots/planeurs').glob('chasse_*.jsonl'):
    for l in f.read_text().splitlines():
        r = json.loads(l); done.add((r['preset'], r['graine']))
jobs = [(i, k) for i in range(9) for k in range(3) if (i + 1, k) not in done][part::2]
for i, k in jobs:
    name, s = pres[i]
    s = dict(s); s['seed'] = int(s['seed']) + 7919 * k
    for key in ('gravite', 'moteur'):
        s.pop(key, None)
    u = U.Universe(s, n=40)
    b = corps.Bodies(every=20)
    t0 = time.time()
    for t in range(1200):
        u.step()
        if u.tick % 20 == 0:
            b.look(u)
    found = [{k2: v for k2, v in m.items()} for m in b.planeurs.found]
    best = b.planeurs.movers(u.G.shape, u.closed, least=600)[:3]
    with open(out, 'a') as f:
        f.write(json.dumps(dict(monde=name, preset=i + 1, graine=k, avancent=found, meilleurs=best, corps=b.count,
                                secondes=round(time.time() - t0)), default=float) + '\n')
    print(name, k, len(found), 'qui avancent', round(time.time() - t0), 's', flush=True)
