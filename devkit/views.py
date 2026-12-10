"""Pictures of the models side by side, from the same start, over time.

    python views.py            (writes views/*.png and views/*.mp4 if ffmpeg is installed)
    python views.py --kit PATH_TO_THE_ATELIER_KIT     (adds the Atelier's four versions in 3D)

1D: one picture per model, space from left to right and time going down (a space-time diagram).
2D: each model at several moments.
3D: each model seen from above (matter summed over the depth). For the Atelier, each colour is a rule.
"""
import argparse
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import compare as C

OUT = Path('views')
BG, INK, SOFT = (250, 249, 246), (25, 28, 34), (110, 116, 128)


def font(size):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def magma(x):
    """A dark-to-bright colour scale that reads in grey too: 0 = background, 1 = densest."""
    stops = np.array([[250, 249, 246], [252, 210, 140], [240, 120, 80], [160, 40, 110], [60, 15, 90], [10, 5, 30]], float)
    x = np.clip(x, 0, 1) * (len(stops) - 1)
    i = np.minimum(x.astype(int), len(stops) - 2); f = (x - i)[..., None]
    return (stops[i] * (1 - f) + stops[i + 1] * f).astype(np.uint8)


def shade(a):
    """Matter to colour, each picture scaled to its own densest point (so shapes read, not absolute amounts)."""
    top = np.percentile(a, 99.5) if a.max() > 0 else 1
    return magma(a / (top + 1e-12))


PALETTE = np.array([[0, 114, 178], [230, 159, 0], [0, 158, 115], [204, 121, 167], [86, 180, 233], [213, 94, 0],
                    [140, 109, 31], [100, 100, 100], [170, 68, 153], [68, 170, 119], [221, 204, 119], [51, 34, 136]], float)


def by_rule(u):
    """The Atelier seen from above: each column coloured by the rule that holds the most matter in it, darker where there is more."""
    m = u.A.sum(axis=0); g = u.G
    n = len(u.P)
    load = np.zeros((n,) + m.shape[:2])
    for r in np.unique(g):
        load[r] = (m * (g == r)).sum(axis=2)
    top = load.argmax(axis=0); tot = m.sum(axis=2)
    col = PALETTE[top % len(PALETTE)]
    k = np.clip(tot / (np.percentile(tot, 99.5) + 1e-12), 0, 1)[..., None]
    return (np.array(BG, float) * (1 - k) + col * k).astype(np.uint8)


LABELS = {'lenia': 'Lenia', 'asymptotic': 'Asymptotic Lenia', 'flow': 'Flow-Lenia', 'mace': 'MaCE', 'atelier': 'Atelier: no CRISPR',
          'atelier_crispr': 'Atelier: CRISPR', 'atelier_crispr_no_births': 'Atelier: CRISPR,\nno births', 'atelier_random_births': 'Atelier: random\nbirths'}


def sheet(rows, cols, cells, title, note, path, cell=150, label_w=200):
    """rows: model names; cols: column titles; cells[r][c]: an RGB array."""
    W = label_w + len(cols) * (cell + 8) + 20; H = 90 + len(rows) * (cell + 8) + 50
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    d.text((20, 18), title, font=font(24), fill=INK)
    for j, c in enumerate(cols):
        d.text((label_w + j * (cell + 8) + 4, 60), c, font=font(15), fill=SOFT)
    for i, r in enumerate(rows):
        y = 85 + i * (cell + 8)
        d.multiline_text((20, y + cell // 2 - 18), LABELS.get(r, r), font=font(17), fill=INK, spacing=4)
        for j in range(len(cols)):
            a = cells[i][j]
            if a is None:
                continue
            p = Image.fromarray(a).resize((cell, cell), Image.NEAREST)
            im.paste(p, (label_w + j * (cell + 8), y))
    d.text((20, H - 36), note, font=font(14), fill=SOFT)
    im.save(path)
    return im


def run2d(size, steps, times):
    start = C.first_world((size, size), 1)
    models = [cls(start) for cls in C.MODELS]
    snaps = {m.name: [] for m in models}; film = []
    for t in range(steps + 1):
        if t in times:
            for m in models:
                snaps[m.name].append(shade(m.field()))
        if t % 2 == 0:
            film.append([shade(m.field()) for m in models])
        for m in models:
            m.step()
    return [m.name for m in models], snaps, film


def run1d(size, steps):
    start = C.first_world((size,), 1)
    out = {}
    for cls in C.MODELS:
        m = cls(start); rows = []
        for _ in range(steps):
            rows.append(m.field().copy()); m.step()
        out[m.name] = shade(np.array(rows))
    return out


def run3d(size, steps, times, kit):
    start = C.first_world((size,) * 3, 1)
    classes = list(C.MODELS) + ([C.atelier(kit, 1, arm, 0) for arm in ('S', 'C', 'M', 'T')] if kit else [])
    snaps = {cls.name: [] for cls in classes}
    for cls in classes:
        m = cls(start)                                                              # one at a time: the random-births version needs CRISPR's record
        for t in range(steps + 1):
            if t in times:
                snaps[m.name].append(by_rule(m.u) if hasattr(m, 'u') else shade(m.field().sum(axis=2)))
            if t < steps:
                m.step()
        if hasattr(m, 'finish'):
            m.finish()
    return [c.name for c in classes], snaps


def film2d(names, frames, path, cell=240):
    if not shutil.which('ffmpeg'):
        return False
    W = len(names) * (cell + 10) + 10; H = cell + 60
    W += W % 2; H += H % 2
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '15', '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', str(path)], stdin=subprocess.PIPE)
    for k, row in enumerate(frames):
        im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
        for j, (n, a) in enumerate(zip(names, row)):
            im.paste(Image.fromarray(a).resize((cell, cell), Image.NEAREST), (10 + j * (cell + 10), 40))
            d.text((10 + j * (cell + 10), 10), LABELS.get(n, n), font=font(18), fill=INK)
        d.text((W - 120, 10), f'step {2 * k}', font=font(16), fill=SOFT)
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
    return True


if __name__ == '__main__':
    g = argparse.ArgumentParser(); g.add_argument('--kit'); g.add_argument('--steps3d', type=int, default=200); a = g.parse_args()
    OUT.mkdir(exist_ok=True)
    times = [0, 20, 50, 100, 200, 300]
    names, snaps, film = run2d(96, 300, times)
    sheet(names, [f'step {t}' for t in times], [snaps[n] for n in names], '2D: the same start, four models, over time',
          'Each picture is scaled to its own densest point. Lenia and asymptotic Lenia create matter; Flow-Lenia and MaCE only move it.',
          OUT / 'view_2d_over_time.png')
    film2d(names, film, OUT / 'film_2d_side_by_side.mp4')
    st = run1d(256, 300)
    rows = list(st)
    im = Image.new('RGB', (len(rows) * 276 + 20, 420), BG); d = ImageDraw.Draw(im)
    d.text((20, 18), '1D: space from left to right, time going down (300 steps)', font=font(22), fill=INK)
    for j, n in enumerate(rows):
        im.paste(Image.fromarray(st[n]).resize((256, 300), Image.NEAREST), (20 + j * 276, 80))
        d.text((20 + j * 276, 56), LABELS.get(n, n), font=font(17), fill=INK)
    d.text((20, 392), 'A line that slants is matter moving. A line that stays straight down is matter staying put.', font=font(14), fill=SOFT)
    im.save(OUT / 'view_1d_space_time.png')
    t3 = [0, 25, 50, 100, a.steps3d]
    names3, snaps3 = run3d(24, a.steps3d, t3, a.kit)
    sheet(names3, [f'step {t}' for t in t3], [snaps3[n] for n in names3], '3D, seen from above: the same start (the Atelier makes its own)',
          'Matter summed over the depth. For the Atelier, each colour is the rule holding the most matter in that column.',
          OUT / 'view_3d_from_above.png')
    print('written in', OUT)
