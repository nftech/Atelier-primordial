"""Points de reprise (1.9.0): the exact state of a world, written to disk, from which it restarts bit for bit.

A world's record is its state and its tables; pictures and films are views of it. A point de reprise keeps
everything the next step depends on:
  A, G             the matter (float64, every digit) and the rule each cell carries
  F, H, Tf, Th, S  food, heat, the terrain's food and heat stores, the solid cells
  P, Q, parent     every rule that ever appeared, and its parent (row_room too, for a stack)
  meta             the settings as they are now (after any change made while running), the tick, the state of
                   the random generators (the world's and CRISPR's), CRISPR's carriers and guides, the origins of
                   planted species, the version, why the point was taken
in one .npz file (NumPy's own format: any NumPy can open it, nothing else needed). The keys A, G and pas are
those of the older etat_final.npz, so everything that read those files reads these.

What a point does NOT keep: the other populations of eco.py (Bays life, Chan's creatures, amino acids); the
bodies' and species' trackers (they are rebuilt by watching the resumed world). Said in the file's meta.

Restarting from the same seed is not a substitute: the same PC and version give the same world, but another
version or another Fourier library may differ in the last digits, and those grow. The point is the record.
Files are created, never written over. PROPOSALS: one point every 10 minutes of running, one at the start, one
when a division becomes lasting (at most one a minute), one at the end; float64 kept whole (it barely
compresses: about 2.3 MB for a cube of 48, 8 MB for 72, 19 MB for 96, measured here).
"""
import json
import time
from pathlib import Path

import numpy as np

from . import VERSION, pile as PL, univers3d as U

FORMAT = 'primordial-etat/1'
ARRAYS = ('A', 'G', 'F', 'H', 'Tf', 'Th', 'S', 'P', 'Q', 'parent')


def _plain(v):
    """JSON-ready: tuples as lists, NumPy numbers as Python numbers (big integers stay exact in JSON)."""
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, np.ndarray):
        return v.tolist()
    if isinstance(v, np.generic):
        return v.item()
    return v


def _crispr_state(c):
    if c is None:
        return None
    return dict(cfg=_plain(c.cfg), rng=_plain(c.rng.bit_generator.state), cas=[bool(x) for x in c.cas],
                guides=[list(g) for g in c.guides], counts=_plain(c.counts),
                made=[[int(j), gene, int(new)] for (j, gene), new in c._made.items()],
                told=[[int(i), int(j), r] for i, j, r in sorted(c._told)])


def _crispr_restore(c, st):
    c.cfg = dict(st['cfg'])
    c.rng.bit_generator.state = st['rng']
    c.cas, c.guides = list(st['cas']), [list(g) for g in st['guides']]
    c.counts = dict(st['counts'])
    c._made = {(j, gene): new for j, gene, new in st['made']}
    c._told = {(i, j, r) for i, j, r in st['told']}
    c._genes, c._sites, c.events = {}, {}, []


def state(u, why='', name='', notes=()):
    """The world's state as (arrays, meta), copies: the world may go on while it is written."""
    arrays = {k: np.array(getattr(u, k)) for k in ARRAYS}
    if hasattr(u, 'row_room'):
        arrays['row_room'] = np.array(u.row_room)
    for k in ('vap', 'S_terrain'):                               # vapour, the rock under the paddle's path (1.15.0)
        if getattr(u, k, None) is not None:
            arrays[k] = np.array(getattr(u, k))
    meta = dict(format=FORMAT, version=VERSION, genre='pile' if hasattr(u, 'us') else 'cube', cote=int(u.n), pas=int(u.tick),
                raison=why, nom=name, date=time.strftime('%Y-%m-%d %H:%M:%S'), reglages=U.to_json(u.settings),
                hasard=_plain(u.rng.bit_generator.state), origines={str(k): _plain(v) for k, v in getattr(u, 'origins', {}).items()},
                crispr=_crispr_state(getattr(u, 'crispr', None)),
                compteurs=dict(lumiere_entree=float(getattr(u, 'light_in', 0.)), chaleur_sortie=float(getattr(u, 'heat_out', 0.)),
                               angle_du_moteur=float(getattr(u, 'motor_angle', 0.))),
                pas_garde=['les autres populations (Bays, Chan, acides aminés)', 'le suivi des corps et des espèces'] + list(notes))
    return arrays, meta


def write(arrays, meta, path):
    """Write a state into a new file (never over one). Returns the path and its size in bytes."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'xb') as f:
        np.savez_compressed(f, pas=np.int64(meta['pas']), meta=np.array(json.dumps(meta, ensure_ascii=False)), **arrays)
    return path, path.stat().st_size


def save(u, path, why='', name='', notes=()):
    arrays, meta = state(u, why, name, notes)
    return write(arrays, meta, path)


def new_path(folder, tick, why):
    """etat_pas0001234_why.npz in `folder`, with _2, _3... if that name is taken."""
    folder = Path(folder)
    stem = f'etat_pas{int(tick):07d}' + (f'_{why}' if why else '')
    k = 1
    while True:
        p = folder / (stem + ('' if k == 1 else f'_{k}') + '.npz')
        if not p.exists():
            return p
        k += 1


def info(path):
    """What a state file holds, without loading its arrays: its meta, or a short dict for an older file that only
    kept the matter (those cannot restart a world exactly: `resumable` is False)."""
    with np.load(path, allow_pickle=False) as z:
        if 'meta' in z.files:
            meta = json.loads(str(z['meta']))
            return dict(meta, resumable=meta.get('format') == FORMAT, chemin=str(path))
        return dict(format='ancien', pas=int(z['pas']) if 'pas' in z.files else None, resumable=False, chemin=str(path),
                    cote=int(z['A'].shape[1]) if 'A' in z.files else None)


def restore(path):
    """The world of a point de reprise, ready to step on exactly as it would have. Raises ValueError (in French,
    for the window) when the file cannot restart a world."""
    with np.load(path, allow_pickle=False) as z:
        if 'meta' not in z.files:
            raise ValueError("ce fichier ne garde que la matière et les règles (monde d'avant la 1.9.0) : "
                             "il ne permet pas une reprise exacte")
        meta = json.loads(str(z['meta']))
        if meta.get('format') != FORMAT:
            raise ValueError(f"format inconnu : {meta.get('format')}")
        arrays = {k: z[k] for k in z.files if k not in ('meta', 'pas')}
    return restore_arrays(arrays, meta)


def restore_arrays(arrays, meta):
    """As restore, from a state held in memory (etats.state): the world goes on from there, the arrays are copied."""
    settings = U.from_json(meta['reglages'])
    u = PL.make(settings, n=int(meta['cote']))
    for k in ARRAYS:
        setattr(u, k, np.array(arrays[k]))
    if 'row_room' in arrays:
        u.row_room = np.array(arrays['row_room'])
    for k in ('vap', 'S_terrain'):
        if k in arrays:
            setattr(u, k, np.array(arrays[k]))
    u.tick = int(meta['pas'])
    u.rng.bit_generator.state = meta['hasard']
    u.origins = {int(k): dict(v) for k, v in (meta.get('origines') or {}).items()}
    if getattr(u, 'crispr', None) is not None and meta.get('crispr'):
        _crispr_restore(u.crispr, meta['crispr'])
    c = meta.get('compteurs') or {}
    u.light_in, u.heat_out = float(c.get('lumiere_entree', 0.)), float(c.get('chaleur_sortie', 0.))
    u.motor_angle = float(c.get('angle_du_moteur', 0.))
    if hasattr(u, '_links'):
        u._links()
    u.last_moves, u._last = None, None
    return u, meta
