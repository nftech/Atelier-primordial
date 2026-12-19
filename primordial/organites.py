"""Inside the bodies (1.25.7): hollow bodies, membranes, organelles, and the moments a curve turns. PROPOSALS of
words and of thresholds, to look with; none is a finding, and nothing here is declared alive.

For each body (a connected piece of matter above a threshold, walls wrapping: corps.label):
  hollow      it encloses empty space: filling its holes adds at least `hollow` of its cells (a candidate vesicle);
  membrane    one channel dominates its surface (70 % of the surface cells or more) and another its inside: an
              outside made of something else than the inside;
  organelles  pieces inside it where one channel dominates, that do not touch its surface, of 8 cells or more and at
              most 40 % of the body: something distinct, enclosed, smaller than its host.
A drawing of 19 December 2026 gave the picture: a yellow outline, a purple lattice inside, a small green piece.

Inflexions: on any series (the number of bodies, of organelles, the largest body), the looks where the smoothed
slope changes sign with some strength: a rise that starts to fall, a fall that starts to rise. Counted online, look
after look, so a run can mark them as it goes.
"""
import numpy as np

MIN_CELLS, HOLLOW, SURFACE_SHARE, ORG_MIN, ORG_SHARE = 30, .15, .7, 8, .4          # PROPOSALS


def inside(T, A=None, thr=.1, min_cells=MIN_CELLS):
    """(labels, bodies): bodies is a list of dict(label, cells, holes, hollow, membrane, organelles). T the matter
    (n, n, n); A the channels (C, n, n, n), without which membranes and organelles are not looked for."""
    from scipy import ndimage
    from . import corps
    top = float(T.max())
    lab = corps.label(T > thr * top) if top > 0 else np.zeros(T.shape, np.int32)
    out = []
    for k, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        piece = lab[sl] == k
        cells = int(piece.sum())
        if cells < min_cells:
            continue
        holes = int(ndimage.binary_fill_holes(piece).sum()) - cells
        b = dict(label=k, cells=cells, holes=holes, hollow=holes >= HOLLOW * cells, membrane=False, organelles=0)
        if A is not None and A.shape[0] > 1:
            surface = piece & ~ndimage.binary_erosion(piece, border_value=0)
            dom = np.argmax(A[(slice(None),) + sl], axis=0)
            core = piece & ~surface
            if surface.any() and core.any():
                s_counts = np.bincount(dom[surface], minlength=A.shape[0])
                c_counts = np.bincount(dom[core], minlength=A.shape[0])
                b['membrane'] = bool(s_counts.max() >= SURFACE_SHARE * surface.sum() and int(s_counts.argmax()) != int(c_counts.argmax()))
            host = int(np.bincount(dom[piece], minlength=A.shape[0]).argmax())
            for c in range(A.shape[0]):
                if c == host:                                      # the host's own stuff is not an organelle
                    continue
                regs, nb = ndimage.label(piece & (dom == c))
                if not nb:
                    continue
                sizes = np.bincount(regs.ravel())
                touching = np.unique(regs[surface])
                for r in range(1, nb + 1):
                    if r not in touching and ORG_MIN <= sizes[r] <= ORG_SHARE * cells:
                        b['organelles'] += 1
        out.append(b)
    return lab, out


def summary(found):
    sizes = [b['cells'] for b in found]
    return dict(corps=len(found), creux=sum(b['hollow'] for b in found), membranes=sum(b['membrane'] for b in found),
                organites=sum(b['organelles'] for b in found), avec_organites=sum(b['organelles'] > 0 for b in found),
                plus_grand=max(sizes) if sizes else 0, taille_moyenne=round(float(np.mean(sizes)), 1) if sizes else 0.)


class Inflexions:
    """Tell, look after look, when a series turns: the mean of the last `w` looks against the `w` before gives the
    slope; a turn is a change of its sign when both slopes are stronger than `share` of the series' range so far, and
    at least `w` looks after the last turn."""

    def __init__(self, w=5, share=.03):
        self.w, self.share, self.values, self.slope, self.since = w, share, {}, {}, {}

    def tell(self, key, v):
        """'rise' (it starts to rise), 'fall' (it starts to fall) or None."""
        vals = self.values.setdefault(key, [])
        vals.append(float(v))
        self.since[key] = self.since.get(key, self.w) + 1
        w = self.w
        if len(vals) < 2 * w:
            return None
        now = float(np.mean(vals[-w:]) - np.mean(vals[-2 * w:-w]))
        span = max(vals) - min(vals)
        strong = abs(now) > self.share * span and span > 0
        before = self.slope.get(key)
        if strong:
            self.slope[key] = now
        if strong and before is not None and (now > 0) != (before > 0) and self.since[key] > w:
            self.since[key] = 0
            return 'rise' if now > 0 else 'fall'
        return None
