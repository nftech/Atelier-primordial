"""Is a uniform bath stable on its own? Wrapped box 24, no body, density D in one channel (others empty), noise 1e-3.
Growth rate per 100 steps of the relative spread between steps 100 and 400: below 1 the bath stays smooth, above 1 it
condenses into lumps by itself. One line per (physics, channel, D) in bath.jsonl.  python bath_test.py CODE ..."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, '/tmp/kitfull')
from primordial import univers3d as U
from primordial.bases import universe
KEY = json.load(open('/tmp/e10open/res/sealed/cle.json'))['cle']; OUT = Path(__file__).parent / 'bath.jsonl'
for code in sys.argv[1:]:
    s = U.from_json(dict(KEY[code]['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
    for c in (0, 1, 2):
        for D in (0.01, 0.02, 0.03, 0.04, 0.08, 0.2):
            done = {(j['code'], j['channel'], j['D']) for j in map(json.loads, OUT.read_text().splitlines())} if OUT.exists() else set()
            if (code, c, D) in done: continue
            u = universe(s, n=24); rng = np.random.default_rng(1)
            u.A[:] = 0; u.A[c] = D * (1 + 1e-3 * rng.standard_normal((24,) * 3)); u.G[:] = 0
            sd = []
            for t in range(401):
                if t % 100 == 0: sd.append(float(u.A[c].std() / u.A[c].mean()))
                if t < 400: u.step()
            rate = (sd[4] / sd[1]) ** (1 / 3)
            r = dict(code=code, channel=c, D=D, spread=sd, growth_per_100=round(rate, 3), condenses=bool(rate > 1.05 or sd[4] > 1e-2),
                     max_over_mean=round(float(u.A[c].max() / u.A[c].mean()), 3))
            with open(OUT, 'a') as f: f.write(json.dumps(r) + '\n')
            print(code, c, D, r['growth_per_100'], r['condenses'], r['max_over_mean'], flush=True)
