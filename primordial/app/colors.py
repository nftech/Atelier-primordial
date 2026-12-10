"""From field values to colours. Display only: values are never changed."""
import numpy as np
from ..i18n import tr

# name, label, colour, weight in the 3D view, weight on a flat cut
LAYERS = (
    ('a', tr('lab.colors.matiere_a', 'Matière A'), (255, 190, 60), 1., 1.),
    ('b', tr('lab.colors.matiere_b', 'Matière B'), (235, 80, 200), 1., 1.),
    ('w', tr('lab.colors.sous_produit_w', 'Sous-produit W'), (80, 220, 230), 1., 1.),
    ('solid', tr('lab.colors.solide', 'Solide'), (150, 152, 165), .30, .55),
    ('water', tr('lab.colors.eau', 'Eau'), (60, 110, 225), .05, .30),
    ('gas', tr('lab.colors.gaz', 'Gaz'), (120, 220, 120), .06, .45),
    ('heat', tr('lab.colors.chaleur', 'Chaleur'), (240, 80, 50), .08, .50),
)
DEFAULT_VISIBLE = {'a': True, 'b': True, 'w': True, 'solid': True, 'water': False, 'gas': False, 'heat': False}
OUTSIDE = (38, 34, 48)


def strength(name, v):
    if name == 'heat':
        return np.clip((v - 25) / 35, 0, 1)
    if name in ('a', 'b', 'w'):
        return np.clip(v, 0, 1) ** .6
    return np.clip(v, 0, 1)


def volume_rgba(fields, visible):
    """uint8 [z, y, x, 4] for the 3D texture: colour and opacity per voxel."""
    shape = fields['a'].shape
    rgb = np.zeros(shape + (3,), np.float32)
    total = np.zeros(shape, np.float32)
    through = np.ones(shape, np.float32)
    for name, _, colour, w3, _ in LAYERS:
        if visible.get(name):
            a = (strength(name, fields[name]) * w3).astype(np.float32)
            rgb += a[..., None] * np.array(colour, np.float32)
            total += a
            through *= 1 - a
    out = np.empty(shape + (4,), np.uint8)
    np.divide(rgb, total[..., None], out=rgb, where=total[..., None] > 0)
    out[..., :3] = np.clip(rgb, 0, 255)
    out[..., 3] = np.clip((1 - through) * 255, 0, 255)
    return out


def slice_rgb(values, visible):
    """uint8 [h, w, 3] for a flat cut; pixels outside the volume get OUTSIDE."""
    first = values['a']
    rgb = np.zeros(first.shape + (3,), np.float32)
    for name, _, colour, _, w2 in LAYERS:
        if visible.get(name):
            rgb += (strength(name, np.nan_to_num(values[name])) * w2)[..., None] * np.array(colour, np.float32)
    out = np.clip(rgb + 14, 0, 255).astype(np.uint8)
    out[np.isnan(first)] = OUTSIDE
    return out
