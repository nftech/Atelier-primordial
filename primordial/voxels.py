"""Shaded voxel pixels: a piece of matter drawn cell by cell as little cubes seen from above at an angle
(isometric). The top is lit, the sides darker, corners darkened where cells crowd (ambient occlusion),
colour strength from how much matter a cell holds. Pure NumPy: this module gives the polygons and their
colours; the window paints them (app/voxels.py). Walls are Pac-Man walls.
"""
import numpy as np

THR = .1


def largest_piece(mask):
    """The largest connected piece of `mask` (cells touching by a face, walls wrapping): a boolean array."""
    if not mask.any():
        return mask.copy()
    try:                                                    # SciPy when it is there: faster, same answer
        from scipy import ndimage
        lab, n = ndimage.label(mask)
        parent = np.arange(n + 1)

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for ax in range(3):
            a, b = np.take(lab, 0, axis=ax), np.take(lab, mask.shape[ax] - 1, axis=ax)
            for x, y in zip(a[(a > 0) & (b > 0)], b[(a > 0) & (b > 0)]):
                rx, ry = find(x), find(y)
                if rx != ry:
                    parent[rx] = ry
        lab = np.array([find(i) for i in range(n + 1)])[lab]
    except ImportError:                                     # NumPy alone: each cell takes the largest number around it
        lab = np.where(mask, np.arange(1, mask.size + 1).reshape(mask.shape), 0)
        while True:
            before = lab
            for ax in range(3):
                for s in (1, -1):
                    lab = np.where(mask, np.maximum(lab, np.roll(lab, s, axis=ax)), 0)
            if np.array_equal(lab, before):
                break
    ids, counts = np.unique(lab[lab > 0], return_counts=True)
    return lab == ids[np.argmax(counts)]


def unwrap(piece):
    """Roll the cube so that the piece does not cross a wall where it can. Returns (rolled, shift)."""
    shift = []
    for ax in range(3):
        prof = piece.sum(axis=tuple(a for a in range(3) if a != ax))
        empty = np.flatnonzero(prof == 0)
        shift.append(-int(empty[0]) if len(empty) else 0)
    return np.roll(piece, shift, axis=(0, 1, 2)), tuple(shift)


def piece_of(total, mask):
    """The matter of the largest piece of `mask`, unwrapped: an (X, Y, Z) array, 0 outside the piece."""
    piece = largest_piece(mask & (total > THR))
    rolled, shift = unwrap(piece)
    return np.roll(total, shift, axis=(0, 1, 2)) * rolled


def faces(mass, colour, target=360, turn=0):
    """The polygons of the picture: (width, height, [(points, (r, g, b)), ...]) in painting order.
    mass: (X, Y, Z) matter (cells under THR are empty); turn: quarter turns around the vertical axis."""
    m = np.rot90(np.asarray(mass, float), turn, axes=(0, 1))
    occ = m > THR
    if not occ.any():
        return 8, 8, []
    xs, ys, zs = np.nonzero(occ)
    sl = (slice(xs.min(), xs.max() + 1), slice(ys.min(), ys.max() + 1), slice(zs.min(), zs.max() + 1))
    m, occ = m[sl], occ[sl]
    X, Y, Z = occ.shape
    W = int(max(4, min(24, target / (X + Y + 1))))
    W -= W % 4
    W = max(W, 4)
    h, q = W // 2, W // 4
    pad = np.pad(occ, 1)
    width = (X + Y + 2) * h + 2
    height = (X + Y + 2) * q + Z * h + W + 2
    ox, oy = (Y + 1) * h, Z * h + 1
    base = np.asarray(colour, float)
    out = []
    for x, y, z in sorted(zip(*np.nonzero(occ)), key=lambda p: (p[0] + p[1], p[2])):
        px, py, pz = x + 1, y + 1, z + 1
        up, left, right = not pad[px, py, pz + 1], not pad[px, py + 1, pz], not pad[px + 1, py, pz]
        if not (up or left or right):
            continue
        u, v = ox + (x - y) * h, oy + (x + y) * q - z * h
        strength = .5 + .5 * min(1., m[x, y, z])
        occl = lambda cells: 1 - .09 * sum(int(pad[c]) for c in cells)
        tone = lambda k: tuple(int(c) for c in np.clip(base * strength * k, 0, 255))
        if up:
            k = occl([(px + 1, py, pz + 1), (px - 1, py, pz + 1), (px, py + 1, pz + 1), (px, py - 1, pz + 1)])
            out.append(([(u, v), (u + h, v + q), (u, v + h), (u - h, v + q)], tone(k)))
        if left:
            k = .72 * occl([(px, py + 1, pz + 1), (px, py + 1, pz - 1), (px + 1, py + 1, pz), (px - 1, py + 1, pz)])
            out.append(([(u - h, v + q), (u, v + h), (u, v + W), (u - h, v + 3 * q)], tone(k)))
        if right:
            k = .52 * occl([(px + 1, py, pz + 1), (px + 1, py, pz - 1), (px + 1, py + 1, pz), (px + 1, py - 1, pz)])
            out.append(([(u, v + h), (u + h, v + q), (u + h, v + 3 * q), (u, v + W)], tone(k)))
    return width, height, out
