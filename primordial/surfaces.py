"""Cutting surfaces through a cube with Pac-Man walls: flat cuts along an axis, tilted rectangles,
sphere shells and cylinders, each unrolled into a flat picture. Pure NumPy, no display.

A surface is a grid of points (rows, cols, 3) in cell coordinates. Because the walls are Pac-Man
walls, any point is valid: coordinates are taken modulo the side, so a surface that leaves by one
wall comes back by the opposite one. Sampling is nearest-cell: what is shown is exactly what a cell holds.
"""
import numpy as np

KINDS = ('X', 'Y', 'Z', 'incline', 'sphere', 'cylindre')
LABELS = {'X': 'Plan X', 'Y': 'Plan Y', 'Z': 'Plan Z', 'incline': 'Rectangle incliné',
          'sphere': 'Sphère dépliée', 'cylindre': 'Cylindre déplié'}


def direction(az, el):
    """Unit vector from two angles in degrees: az around the third axis, el up from the first two."""
    a, e = np.radians(az), np.radians(el)
    return np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])


def basis(normal):
    """Two unit vectors at right angles to each other and to `normal`."""
    helper = np.array([0., 0., 1.]) if abs(normal[2]) < .9 else np.array([1., 0., 0.])
    u = np.cross(normal, helper)
    u /= np.linalg.norm(u)
    return u, np.cross(normal, u)


def points(kind, n, point, az=30., el=20., offset=0., radius=None):
    """The grid of points of one surface, through or around `point` (3 numbers, cell coordinates).
      X, Y, Z    the flat cut across that axis through the point: n x n, rows and cols along the other two axes
      incline    a rectangle n tall, 2n wide, at right angles to direction(az, el), moved `offset` cells along it
      sphere     the shell of `radius` around the point, unrolled: rows = latitude, cols = longitude
      cylindre   the tube of `radius` around the line through the point along direction(az, el),
                 unrolled: rows along the line (n), cols around it
    """
    c = np.asarray(point, float)
    shape = (n, n, n) if np.isscalar(n) else tuple(int(x) for x in n)   # the three sides (a stack of cubes is taller)
    n = max(shape)
    r = float(radius if radius is not None else min(shape) / 4)
    if kind in ('X', 'Y', 'Z'):
        ax = 'XYZ'.index(kind)
        rest = [a for a in range(3) if a != ax]
        g = np.zeros((shape[rest[0]], shape[rest[1]], 3))
        g[..., ax] = c[ax]
        g[..., rest[0]], g[..., rest[1]] = np.meshgrid(np.arange(shape[rest[0]]), np.arange(shape[rest[1]]), indexing='ij')
        return g
    if kind == 'incline':
        nrm = direction(az, el)
        u, v = basis(nrm)
        i, j = np.meshgrid(np.arange(n) - n / 2, np.arange(2 * n) - n, indexing='ij')
        return c + offset * nrm + i[..., None] * u + j[..., None] * v
    if kind == 'sphere':
        rows = max(8, int(round(np.pi * r)))
        lat = (np.arange(rows) + .5) / rows * np.pi - np.pi / 2
        lon = (np.arange(2 * rows) + .5) / (2 * rows) * 2 * np.pi
        la, lo = np.meshgrid(lat, lon, indexing='ij')
        d = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], axis=-1)
        return c + r * d[::-1]                                   # north at the top
    if kind == 'cylindre':
        axis = direction(az, el)
        u, v = basis(axis)
        cols = max(8, int(round(2 * np.pi * r)))
        t = (np.arange(cols) + .5) / cols * 2 * np.pi
        s = np.arange(n) - n / 2
        S, T = np.meshgrid(s, t, indexing='ij')
        return c + S[..., None] * axis + r * (np.cos(T)[..., None] * u + np.sin(T)[..., None] * v)
    raise ValueError(kind)


def sample(volume, pts):
    """The values of `volume` (n, n, n, ...) at the points, nearest cell, walls wrapping: (rows, cols, ...)."""
    k = np.floor(pts + .5).astype(int) % np.array(volume.shape[:3])
    return volume[k[..., 0], k[..., 1], k[..., 2]]
