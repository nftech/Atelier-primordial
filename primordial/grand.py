"""Replay chosen universes large and long, and keep a film of each.
Use: python -m primordial.grand SEARCH_DIR OUT_DIR SIZE STEPS TRIAL [TRIAL ...]
The start is the small start repeated side by side (the paper's way to scale up)."""
import json
import os
import sys
import time

import numpy as np

from . import univers as U


def film(settings, out, name, size=256, steps=3000, every=20, base=64, zoom=2):
    from PIL import Image
    u = U.Universes([settings], size=size, tiles=size // base)
    m0 = float(u.mass()[0])
    frames, t0 = [u.rule_rgb(0)], time.time()
    for t in range(1, steps + 1):
        u.step()
        if t % 10 == 0:
            u.sample_activity()
        if t % every == 0:
            frames.append(u.rule_rgb(0))
    ims = [Image.fromarray(f).resize((size * zoom, size * zoom), Image.NEAREST) for f in frames]
    path = os.path.join(out, name + '.gif')
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=60, loop=0, optimize=False)
    Image.fromarray(np.concatenate([u.rule_rgb(0), u.matter_rgb(0)], axis=1)).resize((size * 2 * zoom, size * zoom), Image.NEAREST).save(os.path.join(out, name + '_fin.png'))
    facts = dict(name=name, size=size, steps=steps, seconds=round(time.time() - t0), ea=float(u.ea[0]),
                 rules_living=int(u.living_rules()[0]), rules_total=int(len(u.P)),
                 mass_drift=abs(float(u.mass()[0]) - m0) / m0, h_coarse=float(u.entropy(4)[0]), h_fine=float(u.entropy(size // 2)[0]),
                 peak=float(u.A.max()))
    with open(os.path.join(out, name + '.json'), 'w', encoding='utf-8') as f:
        json.dump(facts, f, indent=1)
    return facts


def main(argv):
    search, out, size, steps = argv[0], argv[1], int(argv[2]), int(argv[3])
    os.makedirs(out, exist_ok=True)
    from .univers3d import from_json
    with open(os.path.join(search, 'reglages.json'), encoding='utf-8') as f:
        settings = [from_json(s) for s in json.load(f)]
    for trial in map(int, argv[4:]):
        print(film(settings[trial], out, f'univers_{trial:04d}', size, steps), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
