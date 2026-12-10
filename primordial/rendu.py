"""How pictures look: background, lines, colours. Set in the launcher (Settings), used by the window, the pictures
it keeps and the web pages. The jar draws its own picture (black background, dark lines); this only restyles it.

Settings (config.json, key "rendu"):
  fond      'clair' (light background, as in the paper's figures) or 'sombre' (the jar's black)
  traits    0 to 1: how dark the lines between colours are (0: no line, 1: the jar's black line)
  couleurs  0.4 to 1.2: how strong the colours are (1: as drawn)
  qualite   the jar's shading for kept pictures: 'fin', 'tres_fin' or 'minutieux'
"""
import numpy as np

from .langues import settings

DEFAULT = dict(fond='clair', traits=0.35, couleurs=0.85, qualite='fin')
LIGHT = np.array([246, 244, 238], float)


def current():
    r = dict(DEFAULT)
    r.update({k: v for k, v in (settings().get('rendu') or {}).items() if k in DEFAULT})
    return r


def _grow(m, k=1):
    """A mask grown by k pixels (3 x 3 steps), NumPy only."""
    for _ in range(k):
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        m = g
    return m


def _shrink(m, k=1):
    return ~_grow(~m, k)


def _outside(dark):
    """The dark pixels joined to the picture's edge through dark pixels: the background, not the lines."""
    seed = np.zeros_like(dark)
    seed[0], seed[-1], seed[:, 0], seed[:, -1] = dark[0], dark[-1], dark[:, 0], dark[:, -1]
    while True:
        nxt = _grow(seed) & dark
        if (nxt == seed).all():
            return seed
        seed = nxt


def _fill(b, holes, rounds=4):
    """Paint the hole pixels with the mean colour of their painted neighbours, a ring at a time."""
    known = ~holes
    for _ in range(rounds):
        acc = np.zeros_like(b); cnt = np.zeros(b.shape[:2])
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = np.roll(known, (dy, dx), (0, 1)); v = np.roll(b, (dy, dx), (0, 1))
            acc += v * k[..., None]; cnt += k
        new = holes & ~known & (cnt > 0)
        b[new] = acc[new] / cnt[new][:, None]
        known = known | new
    return b


def apply(a, r=None):
    """A jar picture (H, W, 3, uint8, black background) restyled by the settings r (or the current ones)."""
    r = r or current()
    a = np.asarray(a).astype(float)
    s = a.sum(2)
    dark = s < 14
    sat = a.max(2) - a.min(2)
    open_dark = _grow(_shrink(dark, 2), 2) & dark                   # thin dark lines (borders) are not background
    glass = (sat < 12) & (s < 330) & ~dark                          # the jar's grey edges: background reaches across them
    bg = _outside(open_dark | glass) & open_dark
    ink = (s < 70) & ~_grow(bg, 2)
    b = _fill(a.copy(), ink | bg)
    b[bg] = 0
    b[ink] = b[ink] * (1 - 0.92 * float(r['traits'])) + a[ink] * 0  # the line: the neighbour's colour, darkened
    h = b / 255.0
    l = (h.max(2, keepdims=True) + h.min(2, keepdims=True)) / 2
    keep = float(r['couleurs'])
    if r['fond'] != 'clair':
        o = np.clip(l + (h - l) * keep, 0, 1) * 255
        o[bg] = 0
        return o.clip(0, 255).astype(np.uint8)
    o = np.clip((l + (h - l) * keep) * 1.18 + 0.03, 0, 1) * 255
    near = _grow(bg, 2) & ~bg                                     # the antialiased rim: blended into the light background
    filled = _fill(b.copy(), near | bg, rounds=3)
    alpha = np.ones(s.shape)
    alpha[bg] = 0
    alpha[near] = np.clip((s[near] - 14) / np.maximum(filled.sum(2)[near] - 14, 1), 0, 1)
    o[near] = np.clip((l[near] + (filled[near] / 255.0 - l[near]) * keep) * 1.18 + 0.03, 0, 1) * 255
    floor = ~bg & ~near & (sat < 16) & (s < 160) & (s > 40) & (a[..., 2] >= a[..., 0])
    floor = _grow(_shrink(floor, 2), 2) & floor
    o[floor] = LIGHT * 0.82
    al = alpha[..., None]
    return (o * al + LIGHT * (1 - al)).clip(0, 255).astype(np.uint8)
