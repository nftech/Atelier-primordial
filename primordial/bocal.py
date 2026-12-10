"""The jar (preview): the whole world as shaded voxels, drawn slowly and well, to look into like a jar on a shelf.

The owner: "I tried to grow lichen in a jar" ; "an ecosystem" ; "jars rendering details of the next cut one by one,
not just polygon but actual light shading. It's voxel so we see the mass, the details, the life" ; "slow rendering
long term things: responsive, but you need some minutes maybe for a grown plant; it doesn't use all your 16 GB".

How a picture is made (pure NumPy; the window paints it, app/bocal.py):
  1. light falls through the matter, one horizontal cut after the other from the top: each cut takes away a part of
     the light in proportion to the matter it holds, so thick matter shades what is under and behind it. The fine
     picture lets the light fall from several nearby directions: the shadows' edges are soft;
  2. each cell knows how crowded its surroundings are (the mean matter around it): hollows are darker;
  3. each cell's surface leans the way its matter thins out (the slope of the matter): light catches it accordingly;
  4. the picture is built cut by cut from the bottom: every cell is a little cube seen from above at an angle, in the
     colour of its rule, the stronger the more matter it holds, its three faces lit by all of the above.
A second array of the picture's size names the cell under each pixel: the pointer reads the world through it.

Memory: a few arrays of the world's size and two of the picture's; nothing grows with time.
PROPOSALS (untested against anyone's taste but the first pictures): LIGHT, ABSORB, AMBIENT, the quality table.
"""
import numpy as np

THIN = .1                                      # under this much matter a cell is empty air
LIGHT = np.array([.36, .52, .775])             # toward the light: above, from the side the picture's left faces look at
ABSORB = .55                                   # how much light one cell of matter 1 takes away
AMBIENT = .34                                  # the part of the light that comes from everywhere
QUALITY = dict(vite=dict(cell=8, lights=1, around=1, detail=1), fin=dict(cell=16, lights=5, around=2, detail=1),
               tres_fin=dict(cell=8, lights=9, around=4, detail=2), minutieux=dict(cell=8, lights=13, around=6, detail=3))
# detail: each cell of the world is drawn as detail^3 smaller cubes, the matter smoothed between neighbours: the
# surface follows the matter more closely. The pointer still reads the world's own cells.
FACES = (('haut', (0, 0, 1)), ('gauche', (0, 1, 0)), ('droite', (1, 0, 0)))
VIEWS = ('biais', 'dessus', 'face', 'cote')    # at an angle (the little cubes), straight from above, from the front, from the side
SMALL = .45                                    # `sized`: a cell holding less than this part of the usual matter is a half-size cube
BORDER = .2                                    # `smooth`: how dark the line is at a border (1: no line)


def _shift(a, dx, dy, fill):
    """`a` (X, Y) read `dx`, `dy` cells further: out[x, y] = a[x + dx, y + dy], `fill` where that is outside."""
    out = np.full_like(a, fill)
    X, Y = a.shape
    xs, xd = (slice(dx, X), slice(0, X - dx)) if dx >= 0 else (slice(0, X + dx), slice(-dx, X))
    ys, yd = (slice(dy, Y), slice(0, Y - dy)) if dy >= 0 else (slice(0, Y + dy), slice(-dy, Y))
    out[xd, yd] = a[xs, ys]
    return out


def light_through(m, toward=LIGHT, absorb=ABSORB):
    """The light that reaches each cell (1: all of it), falling through the matter `m` (X, Y, Z) cut after cut from
    the top, toward -`toward`. The light enters from outside the cube unshaded."""
    X, Y, Z = m.shape
    sx, sy = toward[0] / toward[2], toward[1] / toward[2]
    out = np.ones(m.shape, np.float32)
    here = np.ones((X, Y), np.float32)
    for z in range(Z - 2, -1, -1):                              # the cut z receives what the cut above let through
        k = Z - 1 - z
        dx = int(np.floor(k * sx)) - int(np.floor((k - 1) * sx))
        dy = int(np.floor(k * sy)) - int(np.floor((k - 1) * sy))
        here = _shift(here * np.exp(-absorb * m[:, :, z + 1]), dx, dy, 1.)
        out[:, :, z] = here
    return out


def soft_light(m, lights=1, absorb=ABSORB):
    """The same with `lights` nearby directions averaged: soft-edged shadows."""
    if lights <= 1:
        return light_through(m, LIGHT, absorb)
    rng = np.random.default_rng(3)
    total = np.zeros(m.shape, np.float32)
    for i in range(lights):
        d = LIGHT + (0 if i == 0 else rng.normal(0, .09, 3))
        d[2] = max(d[2], .4)
        total += light_through(m, d / np.linalg.norm(d), absorb)
    return total / lights


def crowding(m, around=1):
    """The mean matter around each cell (a box of 2 * around + 1 cells, air outside the cube)."""
    out = np.minimum(m, 1.).astype(np.float32)
    for ax in range(3):
        pad = [(0, 0)] * 3
        pad[ax] = (around + 1, around)
        c = np.cumsum(np.pad(out, pad), axis=ax)
        n = out.shape[ax]
        out = (np.take(c, range(2 * around + 1, 2 * around + 1 + n), axis=ax) - np.take(c, range(n), axis=ax)) / (2 * around + 1)
    return out


def leaning(m):
    """The way each cell's surface looks: minus the slope of the matter, unit length (0 where the matter is flat)."""
    g = np.stack(np.gradient(-m.astype(np.float32)), axis=-1)
    norm = np.linalg.norm(g, axis=-1, keepdims=True)
    return np.where(norm > 1e-6, g / np.maximum(norm, 1e-6), 0.)


def sprites(cell):
    """The pixels of a little cube's three faces, around its top corner: {face: (du, dv, edge)} (edge: 1 inside,
    darker on the outline). cell: the cube's width on screen, a multiple of 4."""
    h, q = cell // 2, cell // 4
    du, dv = np.meshgrid(np.arange(-h, h), np.arange(0, cell), indexing='ij')
    x, y = du + .5, dv + .5
    top = np.abs(x) / h + np.abs(y - q) / q <= 1
    left = (x < 0) & (y >= q + (x + h) * q / h) & (y <= q + (x + h) * q / h + h) & ~top
    right = (x >= 0) & (y >= h - x * q / h) & (y <= h - x * q / h + h) & ~top
    out = {}
    for name, mask in (('haut', top), ('gauche', left), ('droite', right)):
        inner = mask.copy()
        for s, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            inner &= np.roll(mask, s, axis=ax)
        edge = np.where(inner, 1., .86 if cell >= 8 else 1.)[mask]
        out[name] = (du[mask], dv[mask], edge.astype(np.float32))
    return out


class Jar:
    """One picture of a world being made. `draw()` yields after each horizontal cut, from the bottom, so the caller
    can show the picture as it builds and stay responsive.

    total (X, Y, Z) matter, G (X, Y, Z) rule of each cell, colours (rules, 3) in 0..1.
    turn: quarter turns around the vertical axis. open_to: (x, y, z) in 0..1, the part of the cube kept along each
    axis of the picture (1: all; less: the cube is opened from the front or from the top to look inside).
    thin: the matter under which a cell is air. dim: rules drawn pale (those not in `only`, when given)."""

    def __init__(self, total, G, colours, turn=0, quality='fin', open_to=(1., 1., 1.), thin=THIN, only=None, glow=None,
                 view='biais', spread=0., sized=False, cells=None, smooth=False):
        """view: one of VIEWS. spread: how far apart the horizontal cuts are drawn, in cells of air between two cuts
        (0: the world as it is; more: each cut is seen by itself, like plates). sized: cells that hold little matter
        are drawn as half-size cubes, so the picture shows mass as volume. cells: a colour per cell (X, Y, Z, 3) in
        0..1 instead of the rules' colours (matter, bodies...). smooth: the surfaces are lit by the way the matter
        leans rather than by the cubes' faces, and `smoothed()` gives the finished picture with the shading evened
        inside each colour and a dark line at every border (between two colours, at an outline, at a drop)."""
        q = QUALITY[quality]
        self.smooth = bool(smooth)
        if cells is None:                                           # which cells are of one colour: borders run between them
            _, same = np.unique(np.round(np.asarray(colours, np.float32) * 64).astype(np.int32), axis=0, return_inverse=True)
            self.labels = same.reshape(-1)[np.asarray(G)].astype(np.int32)
            if only is not None:
                self.labels = np.where(np.isin(G, list(only)), self.labels, -2)
        else:
            c = np.round(np.asarray(cells, np.float32) * 12).astype(np.int32)
            self.labels = c[..., 0] * 4096 + c[..., 1] * 64 + c[..., 2]
        self.labels = self.labels.ravel()
        self.cell, self.turn, self.quality = int(q['cell']), int(turn) % 4, quality
        self.shape0 = total.shape
        self.index = np.rot90(np.arange(total.size, dtype=np.int32).reshape(total.shape), self.turn, axes=(0, 1))
        m = np.rot90(np.asarray(total, np.float32), self.turn, axes=(0, 1)).copy()
        g = np.rot90(np.asarray(G), self.turn, axes=(0, 1))
        own = None if cells is None else np.rot90(np.asarray(cells, np.float32), self.turn, axes=(0, 1))
        self.view, self.sized = view, bool(sized)
        d = int(q.get('detail', 1))
        if d > 1:                                                   # smaller cubes: the matter spread smoothly between cells
            for ax in range(3):
                m, g, self.index = (np.repeat(a, d, axis=ax) for a in (m, g, self.index))
                own = None if own is None else np.repeat(own, d, axis=ax)
            for ax in range(3):
                for _ in range(d - 1):
                    lo, hi = np.take(m, [0], axis=ax), np.take(m, [-1], axis=ax)
                    e = np.concatenate([lo, m, hi], axis=ax)
                    n = m.shape[ax]
                    m = (np.take(e, range(0, n), axis=ax) + 2 * m + np.take(e, range(2, n + 2), axis=ax)) / 4
        X, Y, Z = m.shape
        keep = [max(1, int(round(float(f) * n))) for f, n in zip(open_to, (X, Y, Z))]
        m[keep[0]:], m[:, keep[1]:], m[:, :, keep[2]:] = 0, 0, 0
        self.m, self.occ = m, m > thin
        self.light = soft_light(np.where(self.occ, m, 0), q['lights'])
        self.crowd = crowding(np.where(self.occ, m, 0), q['around'])
        self.lean = leaning(crowding(m, 1) if self.smooth else m)   # smooth: the slope of the matter evened over its neighbours
        base = np.asarray(colours, np.float32)[g] if own is None else own
        if only is not None:                                        # the rules not chosen: pale grey, still there
            pale = ~np.isin(g, list(only))
            base = np.where(pale[..., None], .30 + .12 * base.mean(axis=-1, keepdims=True), base)
        if glow:                                                    # rules to show brighter (those just born)
            bright = np.isin(g, list(glow))
            base = np.where(bright[..., None], .45 * base + .55, base)
        ref = max(float(np.percentile(m[self.occ], 90)) if self.occ.any() else 1., thin * 2)
        self.base = base * (.42 + .58 * np.clip(m / ref, 0, 1))[..., None] if own is None else base
        self.small = self.occ & (m < SMALL * ref) if self.sized and self.cell % 8 == 0 else np.zeros_like(self.occ)
        h, qq = self.cell // 2, self.cell // 4
        self.rise = int(round(h * (1 + max(0., float(spread)))))      # picture rows between two horizontal cuts
        if view == 'biais':
            self.width = (X + Y) * h + 2
            self.height = (X + Y) * qq + (Z - 1) * self.rise + h + self.cell + 2
            self.ox, self.oy = Y * h + 1, (Z - 1) * self.rise + h + 1
        else:                                                         # straight views: one square a cell
            side = max(2, self.cell // 2)
            a, b = {'dessus': (X, Y), 'face': (X, Z), 'cote': (Y, Z)}[view]
            self.width, self.height, self.ox, self.oy, self.square = a * side, b * side, 0, 0, side
        self.rgb = np.zeros((self.height, self.width, 3), np.uint8)
        self.depth = np.full((self.height, self.width), -2, np.int32)     # -2: nothing drawn; -1: the jar's floor
        self.floor = self.light[:, :, 0] * np.exp(-ABSORB * np.where(self.occ[:, :, 0], m[:, :, 0], 0))
        self.cells = np.full((self.height, self.width), -1, np.int32)      # the world's cell under each pixel (flat index)
        self._sprites = sprites(self.cell)
        self.done, self.layers = 0, Z if view == 'biais' else 1

    def project(self, x, y, z):
        """Where the corner (x, y, z) of the turned cube lands in the picture: (u, v)."""
        h, q = self.cell // 2, self.cell // 4
        return self.ox + (x - y) * h, self.oy + (x + y) * q - (z - 1) * self.rise - h

    def _tone(self, xs, ys, zs, normal):
        """How bright the face of normal `normal` of these cells is: light from everywhere dimmed by crowding, plus
        the light that falls there times how squarely the surface faces it."""
        X, Y, Z = self.m.shape
        nx, ny, nz = normal
        ax, ay, az = np.minimum(xs + nx, X - 1), np.minimum(ys + ny, Y - 1), np.minimum(zs + nz, Z - 1)
        outside = (xs + nx >= X) | (ys + ny >= Y) | (zs + nz >= Z)
        lit = np.where(outside, 1., self.light[ax, ay, az])
        crowd = np.where(outside, 0., self.crowd[ax, ay, az])
        face = .18 if self.smooth else .55                          # smooth: the cube's own faces count for little
        n = face * np.asarray(normal, np.float32) + (1 - face) * self.lean[xs, ys, zs]
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
        facing = np.clip(n @ LIGHT.astype(np.float32), 0, 1)
        return AMBIENT * (1 - .75 * np.clip(crowd * 1.6, 0, 1)) + (1.18 - AMBIENT) * lit * facing

    def draw_layer(self, z):
        occ = self.occ
        hides = np.pad(occ & ~self.small, ((0, 1), (0, 1), (0, 1)))  # only whole cubes hide their neighbours' faces
        apart = self.rise > self.cell // 2                           # cuts drawn apart: every top face is seen
        for half in (False, True):
            xs, ys = np.nonzero(occ[:, :, z] & (self.small[:, :, z] == half))
            if len(xs):
                self._draw_cubes(xs, ys, z, hides, half, apart)

    def _draw_cubes(self, xs, ys, z, hides, half, apart):
        zs = np.full(len(xs), z)
        order = np.argsort(xs + ys, kind='stable')
        xs, ys, zs = xs[order], ys[order], zs[order]
        u0, v0 = self.project(xs, ys, zs + 1)                       # the top corner of each little cube
        sprites = self._sprites
        if half:                                                    # a half-size cube in the middle of its cell
            c = self.cell // 2
            sprites = self._half = getattr(self, '_half', None) or globals()['sprites'](c)
            v0 = v0 + c // 4 + self.cell // 8                       # half a cell forward (down the picture), a quarter lower
        key = (zs * 4096 + xs + ys).astype(np.int32)                # a higher cut is in front of a lower one, then the nearer cell
        for name, normal in FACES:
            shown = ~hides[xs + normal[0], ys + normal[1], zs + normal[2]]
            if half or (apart and name == 'haut'):
                shown = np.ones(len(xs), bool)
            if not shown.any():
                continue
            x, y, zz = xs[shown], ys[shown], zs[shown]
            du, dv, edge = sprites[name]
            uu = (u0[shown][:, None] + du[None]).ravel()
            vv = (v0[shown][:, None] + dv[None]).ravel()
            k = np.repeat(key[shown], len(du))
            ok = k >= self.depth[vv, uu]
            if not ok.any():
                continue
            col = self.base[x, y, zz] * self._tone(x, y, zz, normal)[:, None]
            col = (np.clip(col[:, None, :] * edge[None, :, None], 0, 1) * 255).astype(np.uint8).reshape(-1, 3)
            ids = np.repeat(self.index[x, y, zz], len(du))
            uu, vv = uu[ok], vv[ok]
            self.rgb[vv, uu] = col[ok]                              # in the order of the cubes: the nearest is written last
            self.depth[vv, uu] = k[ok]
            self.cells[vv, uu] = ids[ok]

    def draw_floor(self):
        """The jar's floor under the matter: dark tiles, darker where the matter above keeps the light away."""
        X, Y, _ = self.m.shape
        xs, ys = (a.ravel() for a in np.meshgrid(np.arange(X), np.arange(Y), indexing='ij'))
        u0, v0 = self.project(xs, ys, np.zeros(len(xs), int))
        du, dv, edge = self._sprites['haut']
        uu, vv = (u0[:, None] + du[None]).ravel(), (v0[:, None] + dv[None]).ravel()
        tone = (.28 + .72 * self.floor[xs, ys])[:, None] * np.array([.115, .125, .17], np.float32)[None]
        col = (np.clip(tone[:, None, :] * (.9 + .1 * edge[None, :, None]), 0, 1) * 255).astype(np.uint8).reshape(-1, 3)
        ok = (uu >= 0) & (uu < self.width) & (vv >= 0) & (vv < self.height)
        self.rgb[vv[ok], uu[ok]] = col[ok]
        self.depth[vv[ok], uu[ok]] = -1

    def draw_straight(self):
        """A straight view: for each square of the picture, the nearest cell that holds matter along the line of sight,
        lit as its face turned to the eye. From above: x across, y down. Front and side: the height goes up."""
        X, Y, Z = self.m.shape
        axis, normal = {'dessus': (2, (0, 0, 1)), 'face': (1, (0, 1, 0)), 'cote': (0, (1, 0, 0))}[self.view]
        n = self.occ.shape[axis]
        near = n - 1 - np.argmax(np.flip(self.occ, axis=axis), axis=axis)       # the nearest occupied cell
        seen = self.occ.any(axis=axis)
        a, b = np.nonzero(seen)
        d = near[a, b]
        xs, ys, zs = {2: (a, b, d), 1: (a, d, b), 0: (d, a, b)}[axis]
        col = np.clip(self.base[xs, ys, zs] * self._tone(xs, ys, zs, normal)[:, None], 0, 1)
        s = self.square
        if self.view == 'dessus':
            pu, pv = xs, ys
        elif self.view == 'face':
            pu, pv = xs, Z - 1 - zs
        else:
            pu, pv = Y - 1 - ys, Z - 1 - zs
        small = np.zeros((self.height // s, self.width // s, 3), np.float32)
        ids = np.full((self.height // s, self.width // s), -1, np.int32)
        if self.view == 'dessus':                                    # the floor shows where nothing stands above it
            small[:] = ((.28 + .72 * self.floor.T)[..., None] * np.array([.115, .125, .17], np.float32))
        small[pv, pu] = col
        ids[pv, pu] = self.index[xs, ys, zs]
        big = np.repeat(np.repeat(small, s, axis=0), s, axis=1)
        if s >= 4:                                                   # a thin darker line between cells
            big[::s, :] *= .86
            big[:, ::s] *= .86
        self.rgb[:] = (big * 255).astype(np.uint8)
        self.cells[:] = np.repeat(np.repeat(ids, s, axis=0), s, axis=1)
        self.depth[:] = np.where(self.cells >= 0, 0, -1 if self.view == 'dessus' else -2)

    def draw(self):
        """Build the picture, one horizontal cut at a time from the bottom. Yields the number of cuts done."""
        if self.view != 'biais':
            self.draw_straight()
            self.done = 1
            yield 1
            return
        self.draw_floor()
        for z in range(self.layers):
            self.draw_layer(z)
            self.done = z + 1
            yield self.done

    def smoothed(self):
        """The finished picture, smooth with clear borders (a new array; the picture itself is left as drawn).
        Two neighbouring pixels are parted by a border when they are not of the same colour of cell, when one is air,
        or when the surface drops between them. The shading is then evened step by step between neighbours that no
        border parts (so it never runs across one), and the pixels along a border are darkened into a line."""
        lab = np.where(self.cells >= 0, self.labels[np.maximum(self.cells, 0)], np.where(self.depth == -1, -3, -1))
        z, s = self.depth // 4096, self.depth % 4096
        straight = self.view != 'biais'
        def parted(a, b):
            cut = lab[a] != lab[b]
            if not straight:
                both = (self.cells[a] >= 0) & (self.cells[b] >= 0)
                cut |= both & ((np.abs(z[a] - z[b]) > 2) | (np.abs(s[a] - s[b]) > 4))
            return cut
        H, W = lab.shape
        L, R = (slice(None), slice(0, W - 1)), (slice(None), slice(1, W))
        U, D = (slice(0, H - 1), slice(None)), (slice(1, H), slice(None))
        cut_h, cut_v = parted(L, R), parted(U, D)
        img = self.rgb.astype(np.float32)
        drawn = self.cells >= 0
        steps = max(4, self.cell + 2) if not straight else 0
        wh, wv = (~cut_h).astype(np.float32)[..., None], (~cut_v).astype(np.float32)[..., None]
        for _ in range(steps):
            total, n = img.copy(), np.ones((H, W, 1), np.float32)
            total[L] += wh * img[R]; n[L] += wh
            total[R] += wh * img[L]; n[R] += wh
            total[U] += wv * img[D]; n[U] += wv
            total[D] += wv * img[U]; n[D] += wv
            img = total / n
        line = np.zeros((H, W), bool)
        line[L] |= cut_h; line[R] |= cut_h; line[U] |= cut_v; line[D] |= cut_v
        if self.cell >= 16 and not straight:                        # big cubes: a line two pixels wide on each side
            wide = line.copy()
            wide[L] |= line[R]; wide[R] |= line[L]; wide[U] |= line[D]; wide[D] |= line[U]
            line = wide
        line &= drawn                                               # the line is drawn on the matter, never on the air
        img[line] *= BORDER
        return np.clip(img, 0, 255).astype(np.uint8)

    def cell_at(self, u, v):
        """The world's cell (x, y, z) drawn at pixel (u, v), or None over empty air."""
        if not (0 <= u < self.width and 0 <= v < self.height):
            return None
        i = int(self.cells[int(v), int(u)])
        return None if i < 0 else tuple(int(c) for c in np.unravel_index(i, self.shape0))

    def pixels_of(self, values):
        """For each pixel, the value its cell has in `values` (an array of the world's shape), -1 over air: which
        rule, or which body, is drawn where. For lighting up everything of one kind under the pointer."""
        flat = np.asarray(values).ravel()
        return np.where(self.cells >= 0, flat[np.maximum(self.cells, 0)], -1)

    def corners(self):
        """The jar's glass: the edges of the cube as picture lines [((u, v), (u, v)), ...], back ones then front ones."""
        if self.view != 'biais':
            return [], []
        X, Y, Z = self.m.shape
        P = lambda *c: tuple(float(t) for t in self.project(*c))
        back = [(P(0, 0, 0), P(X, 0, 0)), (P(0, 0, 0), P(0, Y, 0)), (P(0, 0, 0), P(0, 0, Z)),
                (P(0, 0, Z), P(X, 0, Z)), (P(0, 0, Z), P(0, Y, Z)), (P(X, 0, 0), P(X, 0, Z)), (P(0, Y, 0), P(0, Y, Z))]
        front = [(P(X, Y, 0), P(X, 0, 0)), (P(X, Y, 0), P(0, Y, 0)), (P(X, Y, 0), P(X, Y, Z)),
                 (P(X, Y, Z), P(X, 0, Z)), (P(X, Y, Z), P(0, Y, Z))]
        return back, front


# ---------------------------------------------------------------------------------------------- what lives there
def snapshot(u, bodies=None):
    """Everything the jar needs of a world at this step, copied (called between two steps, in the world's thread)."""
    from . import especes, regnes
    from .univers import colours
    total = u.A.sum(axis=0).astype(np.float32)
    shares = u.shares()
    present = [int(i) for i in np.flatnonzero(shares > 0)]
    known = sorted(set(present) | {founder(u.parent, i)[0] for i in present})     # founders that died out keep their name
    names = especes.names(u.P, u.parent, known, getattr(u, 'origins', None))
    snap = dict(pas=int(u.tick), total=total, G=u.G.copy(), couleurs=colours(np.asarray(u.P, float)),
                parts=np.asarray(shares, float), parent=np.asarray(u.parent).copy(), regnes=regnes.of(u.P, u.Q),
                noms={i: names[i][2] for i in known}, closed=tuple(u.closed),
                F=u.F.astype(np.float32).copy() if getattr(u, 'F', None) is not None and u.F.shape == total.shape else None,
                H=u.H.astype(np.float32).copy() if getattr(u, 'H', None) is not None and u.H.shape == total.shape else None,
                nourriture=float(u.F.sum()), chaleur=float(u.H.sum()),
                reserves=float(u.Tf.sum() + u.Th.sum()) if hasattr(u, 'Tf') else 0.,
                lumiere=bool(u.settings.get('lumiere')), matiere=float(u.mass()),
                crispr=u.crispr.summary(u) if getattr(u, 'crispr', None) is not None else None, corps={}, etiquettes=None,
                genes=None)
    im = getattr(u, 'crispr', None)
    if im is not None:                                             # CRISPR: each present rule's gene, guides and cut sites
        im._sync(u)
        born = {int(v) for v in im._made.values()} if isinstance(im._made, dict) else set()
        genes = {}
        for r in present:
            gene = im.gene(u, r)
            sites = im.sites(u, r)
            memory = [(g, [j for j in present if j != r and g in im.sites(u, j)]) for g in im.guides[r]]
            genes[r] = dict(gene=gene, cas9=bool(im.cas[r]), guides=list(im.guides[r]), sites=len(sites), memoire=memory,
                            nee_d_une_coupe=r in born,
                            visee_par=[j for j in present if j != r and im.cas[j] and any(g in sites for g in im.guides[j])])
        snap['genes'] = genes
        snap['comptes_crispr'] = dict(im.counts)
    if bodies is not None and bodies.prev is not None and bodies.prev.shape == total.shape:
        snap['etiquettes'] = bodies.prev.copy()
        mass = np.bincount(bodies.prev.ravel(), weights=total.ravel())
        size = np.bincount(bodies.prev.ravel())
        for k, name in bodies.ids.items():
            path = bodies.planeurs.paths.get(name) or []
            info = dict(nom=name, cases=int(size[k]) if k < len(size) else 0, matiere=float(mass[k]) if k < len(mass) else 0.,
                        vu_depuis=int(path[0][0]) if path else int(u.tick))
            if len(path) >= 2:
                from .corps import separation
                a, b = path[-2], path[-1]
                move = separation(a[1], b[1], total.shape, u.closed)
                steps = max(1, b[0] - a[0])
                info.update(vitesse=float(np.linalg.norm(move)) / steps * 100, sens=[float(x) for x in move])
            inside = bodies.prev == k
            held = np.bincount(u.G[inside], weights=total[inside], minlength=len(u.P))
            order = [int(i) for i in np.argsort(-held)[:4] if held[i] > 0]
            info['regles'] = [(i, float(held[i] / max(held.sum(), 1e-300))) for i in order]
            snap['corps'][int(k)] = info
        snap.update(divisions=int(bodies.divisions), fusions=int(bodies.fusions), nombre_de_corps=int(bodies.count))
    return snap


def founder(parent, i):
    """The rule a rule descends from (itself when it has no parent), and how many mutations away it is."""
    steps = 0
    while parent[i] >= 0 and steps < len(parent):
        i, steps = int(parent[i]), steps + 1
    return int(i), steps


def kingdom_word(k):
    return ' et '.join(k)


def describe(snap, cell):
    """What lives in one cell: a dict of plain facts (None over air)."""
    x, y, z = cell
    m = float(snap['total'][x, y, z])
    if m <= 0:
        return None
    r = int(snap['G'][x, y, z])
    f, away = founder(snap['parent'], r)
    out = dict(case=(x, y, z), matiere=m, regle=r, nom=snap['noms'].get(r, f'rule {r}'), regne=kingdom_word(snap['regnes'][r]),
               part=float(snap['parts'][r]), fondatrice=snap['noms'].get(f, f'rule {f}'), mutations=away,
               couleur=tuple(int(c * 255) for c in snap['couleurs'][r]),
               nourriture=float(snap['F'][x, y, z]) if snap['F'] is not None else None,
               chaleur=float(snap['H'][x, y, z]) if snap['H'] is not None else None, corps=None,
               gene=(snap.get('genes') or {}).get(r))
    if out['gene']:
        out['gene'] = dict(out['gene'], visee_par=[snap['noms'].get(j, f'rule {j}') for j in out['gene']['visee_par']],
                           memoire=[(g, [snap['noms'].get(j, f'rule {j}') for j in seen]) for g, seen in out['gene']['memoire']])
    if snap['etiquettes'] is not None:
        b = snap['corps'].get(int(snap['etiquettes'][x, y, z]))
        if b:
            kinds = {k for i, _ in b['regles'] for k in snap['regnes'][i]}
            out['corps'] = dict(b, age=snap['pas'] - b['vu_depuis'], regnes=sorted(kinds),
                                lichen='plante' in kinds and 'champignon' in kinds,
                                noms=[(snap['noms'].get(i, f'rule {i}'), share) for i, share in b['regles']])
    return out


def ecosystem(snap, least=.005):
    """The jar as a whole: kingdoms, species, diversity, reserves."""
    parts = snap['parts']
    kingdoms = {}
    for i, k in enumerate(snap['regnes']):
        if parts[i] > 0:
            key = kingdom_word(k)
            kingdoms[key] = kingdoms.get(key, 0.) + float(parts[i])
    p = parts[parts > 0]
    species = []
    for i in np.argsort(-parts):
        if parts[i] < least:
            break
        f, away = founder(snap['parent'], int(i))
        species.append(dict(regle=int(i), nom=snap['noms'].get(int(i), f'rule {i}'), part=float(parts[i]),
                            regne=kingdom_word(snap['regnes'][int(i)]), fondatrice=snap['noms'].get(f, f'rule {f}'),
                            mutations=away, couleur=tuple(int(c * 255) for c in snap['couleurs'][int(i)])))
    return dict(pas=snap['pas'], regnes=dict(sorted(kingdoms.items(), key=lambda kv: -kv[1])), especes=species,
                regles_presentes=int((parts > 0).sum()), diversite=float(np.exp(-(p * np.log(p)).sum())) if len(p) else 0.,
                matiere=snap['matiere'], nourriture=snap['nourriture'], chaleur=snap['chaleur'], reserves=snap['reserves'],
                lumiere=snap['lumiere'], crispr=snap['crispr'], corps=snap.get('nombre_de_corps'),
                divisions=snap.get('divisions'), fusions=snap.get('fusions'))


KINGDOM_COLOURS = {'plante': (.36, .78, .36), 'champignon': (.86, .62, .28), 'mangeur': (.46, .55, .95),
                   'plante et champignon': (.30, .80, .72)}
CRISPR_COLOURS = dict(porteuse=(.35, .62, .98), nee=(.98, .76, .25), visee=(.95, .45, .38), autre=(.55, .58, .64))


def palette(snap, mode='especes'):
    """The colour of each rule (rules, 3) in 0..1: 'especes' the rule's own colour, 'regnes' by kingdom, 'crispr'
    (born from a cut, else targeted by another's guide, else carries Cas9, else grey)."""
    own = np.asarray(snap['couleurs'], np.float32)
    if mode == 'regnes':
        return np.array([KINGDOM_COLOURS.get(kingdom_word(k), (.6, .6, .6)) for k in snap['regnes']], np.float32)
    if mode == 'crispr' and snap.get('genes'):
        out = np.tile(np.array(CRISPR_COLOURS['autre'], np.float32), (len(own), 1))
        for r, g in snap['genes'].items():
            key = 'nee' if g['nee_d_une_coupe'] else 'visee' if g['visee_par'] else 'porteuse' if g['cas9'] else 'autre'
            out[r] = CRISPR_COLOURS[key]
        return out
    return own


def gene_marks(gene, guides_against=()):
    """For drawing a gene: one mark per letter: 'g' under a place a guide of `guides_against` matches (it can be cut
    there), 'p' on its N-G-G, '.' elsewhere."""
    from . import crispr
    marks = ['.'] * len(gene)
    for g, cut, strand in crispr.sites(gene):
        if g not in guides_against:
            continue
        if strand == '+':
            i = gene.find(g)
            pam = range(i + len(g), min(len(gene), i + len(g) + 3))
        else:                                                       # a guide that reads the other strand
            i = gene.find(crispr.reverse(g))
            pam = range(max(0, i - 3), i)
        if i >= 0:
            marks[i:i + len(g)] = 'g' * len(g)
            for k in pam:
                marks[k] = 'p'
    return ''.join(marks)


def matter_colours(snap):
    """A colour per cell from its matter alone: deep blue (thin) through green and yellow to white (dense)."""
    m = snap['total']
    ref = max(float(np.percentile(m[m > THIN], 95)) if (m > THIN).any() else 1., THIN * 2)
    t = np.clip(m / ref, 0, 1)[..., None]
    stops = np.array([[.10, .16, .55], [.10, .62, .62], [.95, .85, .25], [1., 1., 1.]], np.float32)
    k = np.clip(t * 3, 0, 2.999)
    i = k.astype(int)[..., 0]
    f = k - i[..., None]
    return stops[i] * (1 - f) + stops[i + 1] * f


def body_colours(snap):
    """A colour per cell from the body it belongs to (matter outside every followed body: grey)."""
    lab = snap['etiquettes']
    if lab is None:
        return np.full(snap['total'].shape + (3,), .55, np.float32)
    names = np.zeros(int(lab.max()) + 1, np.int64)
    for k, b in snap['corps'].items():
        names[k] = int(b['nom'])
    hue = (names * 0.61803398875) % 1.                               # a fixed colour for each body's number
    k = (np.array([5., 3., 1.])[None] + hue[:, None] * 6) % 6
    rgb = (1 - .78 * np.clip(np.minimum(k, 4 - k), 0, 1)).astype(np.float32)
    rgb[names == 0] = .55
    return rgb[lab]
