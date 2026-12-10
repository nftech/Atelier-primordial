"""The guided search of PROTOCOLE_RECHERCHE_2.md (IMGEP, after the paper's Algorithm 1).
Use: python -m primordial.explore OUT_DIR [ROUNDS] [BOOTSTRAP_ROUNDS]
Every trial is kept: OUT_DIR/trials.jsonl (measures), reglages.json (settings), thumbs/ (final states)."""
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np

from . import univers as U
from .univers3d import to_json

SIZE, STEPS, EVERY, BATCH, WORKERS = 64, 500, 10, 16, 2
GOAL = ('log_ea', 'mp4', 'h_coarse', 'h_fine')


def measure(settings, size=SIZE, steps=STEPS, every=EVERY, tiles=1):
    """Run the settings together; return one dict of measures per universe, and the final pictures."""
    u = U.Universes(settings, size=size, tiles=tiles)
    m0 = u.mass()
    frames = [[u.matter_rgb(b)] for b in range(u.B)]
    for t in range(1, steps + 1):
        u.step()
        if t % every == 0:
            u.sample_activity()
            for b in range(u.B):
                frames[b].append(u.matter_rgb(b))
    rows, pics = [], []
    hc, hf, rules = u.entropy(4), u.entropy(size // 2), u.living_rules()
    for b in range(u.B):
        size_mp4 = U.mp4_size(frames[b])
        rows.append(dict(ea=float(u.ea[b]), log_ea=float(np.log10(u.ea[b] + 1e-9)),
                         mp4=size_mp4 if size_mp4 is not None else U.zlib_size(frames[b]), mp4_real=size_mp4 is not None,
                         h_coarse=float(hc[b]), h_fine=float(hf[b]), rules=int(rules[b]),
                         rules_total=int((u.owner == b).sum()), mass_drift=float(abs(u.mass()[b] - m0[b]) / m0[b]),
                         peak=float(u.A[b].max())))
        pics.append((u.rule_rgb(b), u.matter_rgb(b)))
    return rows, pics


def choose(rng, done, settings):
    """One new trial's settings: a random goal, the closest past trial, a neighbour of its settings."""
    pts = np.array([[r[k] for k in GOAL] for r in done])
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    span = np.where(hi > lo, hi - lo, 1)
    goal = rng.uniform(-.1, 1.1, len(GOAL))
    parent = int((((pts - lo) / span - goal) ** 2).sum(axis=1).argmin())
    return U.mutate(rng, settings[parent]), parent, [float(x) for x in goal]


def main(argv):
    out = argv[0]
    rounds = int(argv[1]) if len(argv) > 1 else 12
    boot = int(argv[2]) if len(argv) > 2 else 3
    os.makedirs(os.path.join(out, 'thumbs'), exist_ok=True)
    from PIL import Image                                   # only for the thumbnails
    rng = np.random.default_rng(20261201)
    done, settings = [], []
    t0 = time.time()
    with mp.Pool(WORKERS) as pool, open(os.path.join(out, 'trials.jsonl'), 'a', encoding='utf-8') as f:
        for rnd in range(rounds):
            batches, meta = [], []
            for _ in range(WORKERS):
                batch = []
                for _ in range(BATCH):
                    if rnd < boot:
                        s, parent, goal = U.draw(rng), -1, None
                    else:
                        s, parent, goal = choose(rng, done, settings)
                    batch.append(s)
                    meta.append((parent, goal))
                batches.append(batch)
            results = pool.map(measure, batches)
            flat = [(s, r, p) for batch, (rows, pics) in zip(batches, results) for s, r, p in zip(batch, rows, pics)]
            for (s, r, (rule, matter)), (parent, goal) in zip(flat, meta):
                r.update(trial=len(done), round=rnd, parent=parent, goal=goal)
                Image.fromarray(np.concatenate([rule, matter], axis=1)).save(os.path.join(out, 'thumbs', f"{r['trial']:04d}.png"))
                f.write(json.dumps(r) + '\n')
                done.append(r)
                settings.append(s)
            f.flush()
            with open(os.path.join(out, 'reglages.json'), 'w', encoding='utf-8') as g:
                json.dump([to_json(s) for s in settings], g)
            print('round', rnd, 'trials', len(done), round(time.time() - t0), 's', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
