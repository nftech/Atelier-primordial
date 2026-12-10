"""Every model, yours included, shown the same three ways: its world in 3D squashed to 2D and to 1D.

    python project.py --kit PATH_TO_THE_ATELIER_KIT

Think of a shadow. A 3D world seen from above, with all its depth added up, gives a 2D picture.
Squash it again onto one line and you get 1D: stack those lines over time and you see the whole history.
This does not run the models in 2D or 1D: it shows their 3D worlds from fewer directions.

Each model uses the settings kept by tune.py (tuned.json).
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import compare as C
import views as V

SIZE, STEPS, TIMES = 32, 200, [0, 25, 50, 100, 200]


def runs(kit):
    tuned = json.loads(Path('tuned.json').read_text(encoding='utf-8')) if Path('tuned.json').exists() else {}
    start = C.first_world((SIZE,) * 3, 1)
    classes = list(C.MODELS) + ([C.atelier(kit, 1, arm, 0) for arm in ('S', 'C', 'M', 'T')] if kit else [])
    out = {}
    for cls in classes:
        likes = tuned.get(cls.name, {}).get('likes')
        m = cls(start, likes=likes) if likes else cls(start)
        flat, line = [], []
        for t in range(STEPS + 1):
            a = m.field()
            if t in TIMES:
                flat.append(V.by_rule(m.u) if hasattr(m, 'u') else V.shade(a.sum(axis=2)))
            line.append(a.sum(axis=(1, 2)))                                          # squashed onto the first axis
            if t < STEPS:
                m.step()
        if hasattr(m, 'finish'):
            m.finish()
        L = np.array(line)
        L = L / (L.max(axis=1, keepdims=True) + 1e-12)                              # each moment scaled to itself: shapes stay readable as matter fades
        out[cls.name] = (flat, V.magma(L))
        print('done', cls.name)
    return out


if __name__ == '__main__':
    g = argparse.ArgumentParser(); g.add_argument('--kit'); a = g.parse_args()
    V.OUT.mkdir(exist_ok=True)
    r = runs(a.kit)
    names = list(r)
    V.sheet(names, [f'step {t}' for t in TIMES], [r[n][0] for n in names],
            f'2D: each 3D world ({SIZE}³) seen from above, depth added up',
            'Same start for the published models (the Atelier makes its own). Atelier: each colour is the rule holding the most matter.',
            V.OUT / 'project_2d_from_above.png')
    cols, cw, ch = 4, 230, 300
    rows = (len(names) + cols - 1) // cols
    im = Image.new('RGB', (cols * (cw + 20) + 20, 70 + rows * (ch + 50) + 30), V.BG); d = ImageDraw.Draw(im)
    d.text((20, 18), f'1D: each 3D world squashed onto one line, time going down ({STEPS} steps)', font=V.font(22), fill=V.INK)
    for k, n in enumerate(names):
        x, y = 20 + (k % cols) * (cw + 20), 70 + (k // cols) * (ch + 50)
        d.multiline_text((x, y), V.LABELS[n].replace('\n', ' '), font=V.font(15), fill=V.INK)
        im.paste(Image.fromarray(r[n][1]).resize((cw, ch), Image.NEAREST), (x, y + 26))
    d.text((20, im.size[1] - 28), 'Each moment (row) is scaled to itself. A slanting line is matter moving along that axis. Straight down: it stays put. Blank: no matter left.', font=V.font(14), fill=V.SOFT)
    im.save(V.OUT / 'project_1d_space_time.png')
    print('written in', V.OUT)
