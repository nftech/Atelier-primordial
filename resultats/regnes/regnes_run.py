import sys, json, time
from pathlib import Path
sys.path.insert(0, '/home/claude/atelier')
from primordial import regnes as R
from primordial.app import vivant
part = int(sys.argv[1])
pres = vivant.presets()
out = Path(f'/home/claude/shots/planeurs/regnes_{part}.jsonl')
done = set()
for f in Path('/home/claude/shots/planeurs').glob('regnes_*.jsonl'):
    for l in f.read_text().splitlines():
        r = json.loads(l); done.add((r['preset'], r['graine']))
jobs = [(i, g) for i in range(9) for g in (1, 2) if (i + 1, g) not in done][part::2]
for i, g in jobs:
    name, s = pres[i]
    t0 = time.time()
    rows = R.compare(dict(s), n=32, steps=1200, seed=g)
    with open(out, 'a') as f:
        f.write(json.dumps(dict(monde=name, preset=i + 1, graine=g, lignes=rows, secondes=round(time.time() - t0)), default=float) + '\n')
    print(name, g, round(time.time() - t0), 's', flush=True)
