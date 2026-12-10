"""A cut that does not depend on the camera: nearest voxel, explicit source
indices. Shapes are (z, y, x); u, v, n and the origin are (x, y, z)."""
import numpy as np

AXES = ('xy', 'xz', 'yz', 'oblique')


def plane(shape, axis='xy', offset=0., azimuth=35., tilt=55., roll=0., resolution=None):
    """offset: distance from the centre of the volume along the normal, in voxels."""
    if axis == 'xy':
        u, v, n = np.eye(3)
    elif axis == 'xz':
        u, v, n = np.eye(3)[[0, 2, 1]]
    elif axis == 'yz':
        u, v, n = np.eye(3)[[1, 2, 0]]
    elif axis == 'oblique':
        a, b = np.radians([azimuth, tilt])
        n = np.array([np.sin(b) * np.cos(a), np.sin(b) * np.sin(a), np.cos(b)])
        u = np.array([-np.sin(a), np.cos(a), 0])
        v = np.cross(n, u)
    else:
        raise ValueError('plane')
    r = np.radians(roll)
    u, v = np.cos(r) * u + np.sin(r) * v, -np.sin(r) * u + np.cos(r) * v
    center = (np.array(shape[::-1]) - 1) / 2
    origin = center + offset * n
    if axis == 'oblique':
        size = resolution or int(np.ceil(np.linalg.norm(shape)))
    else:
        size = resolution or max(shape)
    grid = np.arange(size) - (size - 1) / 2
    s, t = np.meshgrid(grid, grid)
    xyz = np.floor(origin + s[..., None] * u + t[..., None] * v + .5).astype(int)
    valid = ((xyz >= 0) & (xyz < np.array(shape[::-1]))).all(axis=-1)
    return {'xyz': xyz, 'valid': valid, 'origin': origin, 'u': u, 'v': v, 'n': n, 'axis': axis}


def sample(field, p):
    """Values on the plane; NaN outside the volume (never invented)."""
    out = np.full(p['valid'].shape, np.nan)
    xyz = p['xyz'][p['valid']]
    out[p['valid']] = field[xyz[:, 2], xyz[:, 1], xyz[:, 0]]
    return out


def disc(p, row, col, radius):
    """Source voxels (unique, inside the volume) under a brush on the plane."""
    h, w = p['valid'].shape
    rr, cc = np.ogrid[:h, :w]
    m = ((rr - row) ** 2 + (cc - col) ** 2 <= radius * radius) & p['valid']
    return np.unique(p['xyz'][m], axis=0)
