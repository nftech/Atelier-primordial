"""Give each model a fair chance: try a grid of settings and keep the one that makes separate bodies.

    python tune.py           (writes views/tuning_*.png and tuned.json)

The two settings tried are the ones every model shares: what amount of matter a cell likes best (mu) and how
picky it is (sigma). For each model, a 5 x 5 grid is run from the same start, and each result is scored:

    good = a few separate bodies (1 to 12), holding most of the matter, not filling the world.

This is a simple, stated rule, not the authors' own way of choosing settings.
"""
import json
from pathlib import Path

import numpy as np

import compare as C
import views as V

MUS = [0.10, 0.15, 0.20, 0.26, 0.32]
SIGMAS = [0.010, 0.017, 0.028, 0.045, 0.07]
SIZE, STEPS = 64, 250


def score(a):
    """How much the world looks like separate bodies: 0 (no) to about 1 (yes)."""
    if a.sum() <= 0 or not np.isfinite(a).all():
        return 0.0, 0
    n, biggest = C.bodies(a)
    solid = (a > 2 * a.mean()).mean()                  # share of the world covered by bodies
    held = a[a > 2 * a.mean()].sum() / a.sum()         # share of the matter inside bodies
    if not 1 <= n <= 12 or solid > 0.35:
        return 0.0, n
    return float(held * (1 - solid)), n


def tune(cls, start):
    grid, best = [], (-1, None)
    for mu in MUS:
        row = []
        for sg in SIGMAS:
            m = cls(start, likes=dict(mu=mu, sigma=sg))
            for _ in range(STEPS):
                m.step()
            a = m.field(); s, n = score(a)
            row.append((V.shade(a), s, n))
            if s > best[0]:
                best = (s, dict(mu=mu, sigma=sg))
        grid.append(row)
    return grid, best


def picture(name, grid, best, path):
    from PIL import Image, ImageDraw
    cell, lw = 120, 90
    W, H = lw + len(SIGMAS) * (cell + 6) + 20, 120 + len(MUS) * (cell + 6) + 40
    im = Image.new('RGB', (W, H), V.BG); d = ImageDraw.Draw(im)
    d.text((20, 16), f'{V.LABELS[name]}: 25 settings, step {STEPS}', font=V.font(22), fill=V.INK)
    d.text((lw, 56), 'how picky a cell is (sigma) →', font=V.font(14), fill=V.SOFT)
    for j, sg in enumerate(SIGMAS):
        d.text((lw + j * (cell + 6), 80), f'{sg}', font=V.font(14), fill=V.SOFT)
    for i, mu in enumerate(MUS):
        y = 104 + i * (cell + 6)
        d.text((20, y + cell // 2 - 8), f'mu {mu}', font=V.font(14), fill=V.SOFT)
        for j, sg in enumerate(SIGMAS):
            a, s, n = grid[i][j]
            x = lw + j * (cell + 6)
            im.paste(Image.fromarray(a).resize((cell, cell), Image.NEAREST), (x, y))
            if best[1] == dict(mu=mu, sigma=sg):
                d.rectangle([x - 3, y - 3, x + cell + 2, y + cell + 2], outline=(0, 158, 115), width=4)
    d.text((20, H - 30), 'Green frame: the setting kept (a few separate bodies holding most of the matter).', font=V.font(14), fill=V.SOFT)
    im.save(path)


if __name__ == '__main__':
    V.OUT.mkdir(exist_ok=True)
    start = C.first_world((SIZE, SIZE), 1)
    kept = {}
    for cls in C.MODELS:
        grid, best = tune(cls, start)
        picture(cls.name, grid, best, V.OUT / f'tuning_{cls.name}.png')
        if best[0] <= 0 and cls.name == 'lenia':                                     # nothing separate from this start: use its published creature
            best = (0.0, dict(mu=0.15, sigma=0.015))
            kept[cls.name] = dict(likes=best[1], score=None, note='no setting gave separate bodies from this start; Orbium\'s published settings are kept, with Orbium as the start')
        else:
            kept[cls.name] = dict(likes=best[1], score=round(best[0], 3))
        print(f'{cls.name:11s} kept {best[1]}  score {best[0]:.2f}')
    Path('tuned.json').write_text(json.dumps(kept, indent=1), encoding='utf-8')
    # the four models with their kept settings, side by side over time (Lenia starts from Orbium)
    import replicate as R
    times = [0, 20, 50, 100, 200, 300]
    snaps = {}
    for cls in C.MODELS:
        st = start
        if cls.name == 'lenia':
            st = np.zeros((SIZE, SIZE)); st[10:30, 10:30] = R.ORBIUM
        m = cls(st, likes=kept[cls.name]['likes'], **({'ring': dict(radius=13)} if cls.name == 'lenia' else {}))
        snaps[cls.name] = []
        for t in range(times[-1] + 1):
            if t in times:
                snaps[cls.name].append(V.shade(m.field()))
            m.step()
    V.sheet([c.name for c in C.MODELS], [f'step {t}' for t in times], [snaps[c.name] for c in C.MODELS],
            '2D, each model with its kept settings, over time',
            'Lenia starts from Orbium (its published creature). The three others start from the same three blobs.',
            V.OUT / 'tuned_2d_over_time.png')
