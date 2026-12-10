"""The chambers (1.20.0): sterilize, crystallize, contaminate, copy; keep the last five minutes; save everything.

The owner, 4 December 2026: « contamination chambers where I select contamination structures and things; a
sterilisation chamber to crystallize the world structures; new worlds take new structures; a save that keeps the
5 minutes before I press the button, and another for all the data; all worlds can be pipetted, copied, sterilized.
Everything becomes hard food. »

  sterilize      every living cell stops: the core of the bodies (matter above the body threshold whose six
                 neighbours are matter too) becomes rock, all the rest of the matter becomes hard food in the terrain
                 (the reserve `Tf`, at its exact place). The owner's choice: « les deux ». The matter turned into rock
                 leaves the count of everything; the matter turned into hard food stays in it (u.total counts Tf).
  crystal        what a sterilized world leaves: its rock and its hard food, kept in a file of its own (cristaux/),
                 to lay as the terrain of a new world or to put into another one.
  contaminate    put something into a running world or dish: a banked species, a kept body (a dish file) or motif,
                 a crystal, or a whole world mixed in. Matter added is counted as added (like the pipette).
  copy           a region of a world (a cube around the cuts' point) as a new dish.
  memory         a state every minute, the last six kept in memory (compressed): five minutes back. Writing them is
                 the owner's gesture (« Garder les 5 dernières minutes »): the state of five minutes ago and now.
  save all       every open world and dish written at once in a new folder, with a manifest and the SHA-256 of each
                 file (for the copy to Baloo).

Nothing here is written over; every file is created. PROPOSALS: the thresholds, the minute, the six states.
Nothing here is declared alive.
"""
import hashlib
import io
import json
import time
from collections import deque
from pathlib import Path

import numpy as np

from . import VERSION, boite, corps, etats, especes, univers3d as U

CRYSTAL = 'primordial-cristal/1'
MEMORY_EVERY, MEMORY_KEEP = 60., 6
REGION = 32


# ---------- sterilize, crystallize
def interior(occ, closed=(0, 0, 0)):
    """Cells whose six face neighbours are in `occ` too (across an open wall the world wraps; at a closed wall the
    outside counts as empty)."""
    out = occ.copy()
    for ax in range(3):
        for s in (1, -1):
            nb = np.roll(occ, s, axis=ax)
            if closed[ax]:
                sl = [slice(None)] * 3
                sl[ax] = slice(0, 1) if s == 1 else slice(-1, None)
                nb[tuple(sl)] = False
            out &= nb
    return out


def sterilize(u, thr=corps.THR):
    """Stop all life in `u`: the core of the bodies becomes rock, the rest of the matter hard food where it lies.
    What lay in the cells that became rock (their food, heat, terrain reserves) leaves the world with them: rock
    holds nothing. Returns dict(roche_cases, matiere_en_roche, sous_la_roche, nourriture_dure, avant)."""
    total = u.A.sum(axis=0)
    before = float(total.sum())
    occ = total > thr
    core = interior(occ, getattr(u, 'closed', (0, 0, 0))) & ~u.S
    rock = float(total[core].sum())
    under = float(u.F[core].sum() + u.H[core].sum() + u.Tf[core].sum() + u.Th[core].sum())
    rest = np.where(core, 0., total)
    u.S = u.S | core
    u.Tf = np.where(u.S, 0., u.Tf + rest)
    u.Th = np.where(u.S, 0., u.Th)
    u.F, u.H = np.where(u.S, 0., u.F), np.where(u.S, 0., u.H)
    u.A[:] = 0.
    if hasattr(u, '_links'):
        u._links()
    u.last_moves, u._last = None, None
    return dict(roche_cases=int(core.sum()), matiere_en_roche=rock, sous_la_roche=under, nourriture_dure=float(rest.sum()),
                avant=before)


def crystal_of(u, name, source=None):
    """The rock and the hard food of a world, as a crystal."""
    return dict(nom=str(name), S=np.array(u.S, bool), Tf=np.array(u.Tf, np.float32), forme=list(u.S.shape),
                source=dict(source or {}, pas=int(u.tick), version=VERSION, date=time.strftime('%Y-%m-%d %H:%M:%S'),
                            roche_cases=int(np.asarray(u.S).sum()), nourriture_dure=float(np.asarray(u.Tf).sum())))


def save_crystal(c, folder):
    """cristal_<date>_<name>.npz in `folder`, never over a file. Returns the path."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"cristal_{boite.stamp()}_{especes._safe(c['nom'])[:60]}"
    k = 1
    while True:
        path = folder / (stem + ('' if k == 1 else f'_{k}') + '.npz')
        try:
            with open(path, 'xb') as f:
                meta = dict(format=CRYSTAL, nom=c['nom'], forme=c['forme'], source=c['source'])
                np.savez_compressed(f, S=c['S'], Tf=c['Tf'], meta=json.dumps(meta, ensure_ascii=False))
            return path
        except FileExistsError:
            k += 1


def load_crystal(path):
    with np.load(path, allow_pickle=False) as z:
        meta = json.loads(str(z['meta']))
        if meta.get('format') != CRYSTAL:
            raise ValueError(f"ce fichier n'est pas une structure cristallisée ({meta.get('format')})")
        return dict(meta, S=z['S'].astype(bool), Tf=z['Tf'].astype(float), fichier=str(path))


def list_crystals(folder):
    """[(path, meta)] newest first; unreadable files skipped."""
    out = []
    for p in sorted(Path(folder).glob('cristal_*.npz'), reverse=True):
        try:
            with np.load(p, allow_pickle=False) as z:
                meta = json.loads(str(z['meta']))
            if meta.get('format') == CRYSTAL:
                out.append((p, meta))
        except Exception:
            continue
    return out


def fit(a, shape):
    """`a` brought to `shape`, centre to centre: cropped where it is larger, padded with zeros where smaller."""
    a = np.asarray(a)
    out = np.zeros(shape, a.dtype)
    src, dst = [], []
    for n_in, n_out in zip(a.shape, shape):
        if n_in >= n_out:
            lo = (n_in - n_out) // 2
            src.append(slice(lo, lo + n_out))
            dst.append(slice(0, n_out))
        else:
            lo = (n_out - n_in) // 2
            src.append(slice(0, n_in))
            dst.append(slice(lo, lo + n_in))
    out[tuple(dst)] = a[tuple(src)]
    return out


def apply_crystal(u, c):
    """Lay a crystal into a world: its rock where there is no matter, its hard food where there is no rock.
    What lay where new rock goes (food, heat, reserves) leaves with it. Returns dict(nourriture_dure: added,
    sous_la_roche: removed, roche_cases)."""
    shape = u.S.shape
    S = fit(c['S'], shape) & (u.A.sum(axis=0) <= 0) & ~u.S
    under = float(u.F[S].sum() + u.H[S].sum() + u.Tf[S].sum() + u.Th[S].sum())
    u.S = u.S | S
    Tf = np.where(u.S, 0., fit(np.asarray(c['Tf'], float), shape))
    u.Tf = np.where(u.S, 0., u.Tf + Tf)
    u.F, u.H, u.Th = np.where(u.S, 0., u.F), np.where(u.S, 0., u.H), np.where(u.S, 0., u.Th)
    if hasattr(u, '_links'):
        u._links()
    return dict(nourriture_dure=float(Tf.sum()), sous_la_roche=under, roche_cases=int(S.sum()))


# ---------- what can contaminate
def _add_rows(u, P, Q, rooms=None):
    """New founder rows in u (rooms: the room of each row in a stack of rooms). Returns the first new row."""
    first = len(u.P)
    P, Q = np.atleast_2d(np.asarray(P, float)), np.atleast_2d(np.asarray(Q, float))
    u.P, u.Q = np.vstack([u.P, P]), np.vstack([u.Q, Q])
    u.parent = np.append(u.parent, [-1] * len(P)).astype(np.asarray(u.parent).dtype if len(u.parent) else int)
    if hasattr(u, 'row_room'):
        rooms = np.zeros(len(P), int) if rooms is None else np.asarray(rooms, int)
        u.row_room = np.concatenate([u.row_room, rooms]).astype(u.row_room.dtype)
    return first


def sample_of_species(entry, dose=1., seed=1):
    """A banked species as a sample: its kept body (else a small cube of random matter), times `dose`."""
    e = boite.element_of_bank(entry, seed)
    A = np.asarray(e['A'], float) * float(dose)
    return dict(A=A, G=e['G'], P=e['P'], Q=e['Q'], noms=list(e['noms']), matiere=float(A.sum()), quoi=f"espèce {entry['nom']}")


def sample_of_dish(dish, dose=1.):
    """A kept body (a dish file) as a sample, times `dose`."""
    A = np.asarray(dish['A'], float) * float(dose)
    return dict(A=A, G=np.asarray(dish['G'], np.int32), P=np.asarray(dish['P'], float), Q=np.asarray(dish['Q'], float),
                noms=list(dish['noms']), matiere=float(A.sum()), quoi=f"corps {dish['nom']}")


def _rules_of_world(folder):
    """{rule number: (P, Q)} of a recorded world: from its latest point de reprise (every rule), else from
    especes.csv / especes.json (only the rules that became species). {} when none is there."""
    folder = Path(folder)
    out = {}
    states = sorted(folder.glob('etat_*.npz'), key=lambda q: (q.stat().st_mtime, q.name))
    for q in reversed(states):
        try:
            with np.load(q, allow_pickle=False) as z:
                P, Q = z['P'], z['Q']
            return {i: (P[i].tolist(), Q[i].tolist()) for i in range(len(P))}
        except Exception:
            continue
    p = folder / 'especes.csv'
    if p.exists():
        import csv
        try:
            for r in csv.DictReader(open(p, encoding='utf-8'), delimiter=';'):
                out[int(r['numero'])] = (json.loads(r['P']), json.loads(r['Q']))
        except Exception:
            pass
    p = folder / 'especes.json'
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding='utf-8'))
            for s in data.get('especes', []):
                if 'P' in s and 'Q' in s:
                    out.setdefault(int(s['numero']), (s['P'], s['Q']))
        except Exception:
            pass
    return out


def sample_of_motif(path, dose=1., channels=3):
    """A kept motif (motifs/motif_NNNN.npz of a recorded world) as a sample. The motif file keeps the total matter
    and the rule of each cell, not the channels: the matter is shared equally between the channels (said in the
    window). Raises ValueError when the world did not keep the rules' parameters."""
    path = Path(path)
    with np.load(path, allow_pickle=False) as z:
        total, local, rules = z['total'].astype(float), z['regle'].astype(np.int32), z['regles'].astype(int)
    known = _rules_of_world(path.parent.parent)
    missing = [int(r) for r in rules if int(r) not in known]
    if missing:
        raise ValueError(f"le monde de ce motif n'a pas gardé les règles {missing[:5]} : impossible de le recréer")
    P = np.array([known[int(r)][0] for r in rules], float)
    Q = np.array([known[int(r)][1] for r in rules], float)
    A = np.repeat(total[None] / channels, channels, axis=0) * float(dose)
    return dict(A=A, G=local, P=P, Q=Q, noms=[f'règle {int(r)}' for r in rules], matiere=float(A.sum()), quoi=f'motif {path.stem}')


def put(u, sample, where='pres', seed=1):
    """Put a sample into a world: 'pres' (next to its body, as the pipette), 'centre', 'hasard', or a point (x, y, z)
    it is centred on. Its rules become new rows. Returns (the new rules, matter added)."""
    if np.asarray(sample['P']).shape[1] != u.P.shape[1]:
        raise ValueError("ce prélèvement n'a pas le même nombre de noyaux que ce monde")
    if np.asarray(sample['A']).shape[0] != u.A.shape[0]:
        raise ValueError("ce prélèvement n'a pas le même nombre de canaux de matière que ce monde")
    if isinstance(where, str) and where == 'pres':
        return boite.drop(u, sample)
    shape = np.array(u.S.shape)
    A, G = np.asarray(sample['A'], float), np.asarray(sample['G'], np.int32)
    size = np.minimum(np.array(A.shape[1:]), shape)
    A, G = A[(slice(None),) + tuple(slice(0, int(s)) for s in size)], G[tuple(slice(0, int(s)) for s in size)]
    if not isinstance(where, str):
        lo = np.clip(np.round(np.asarray(where, float)).astype(int) - size // 2, 0, shape - size)
    elif where == 'hasard':
        lo = np.array([np.random.default_rng(seed).integers(0, int(n - s) + 1) for n, s in zip(shape, size)])
    else:
        lo = (shape - size) // 2
    box = tuple(slice(int(a), int(a + s)) for a, s in zip(lo, size))
    block = A * ~u.S[box]
    room = int(np.clip((lo[2] + size[2] // 2) // u.n, 0, u.k - 1)) if hasattr(u, 'row_room') else 0
    first = _add_rows(u, sample['P'], sample['Q'], [room] * len(sample['P']))
    before = u.A[(slice(None),) + box].sum(axis=0)
    u.A[(slice(None),) + box] += block
    u.G[box] = np.where(block.sum(axis=0) > before, G + first, u.G[box])
    return list(range(first, first + len(sample['P']))), float(block.sum())


def world_arrays(path):
    """A point de reprise as matter to mix in: dict(A, G, P, Q, noms)."""
    with np.load(path, allow_pickle=False) as z:
        meta = json.loads(str(z['meta'])) if 'meta' in z.files else {}
        A, G, P, Q = z['A'], z['G'], z['P'], z['Q']
    return dict(A=A, G=G, P=P, Q=Q, noms=[f'règle {i}' for i in range(len(P))], nom=meta.get('nom') or Path(path).stem)


def mix_world(u, other, dose=.25):
    """Mix a whole world into `u`: `dose` of each of its cells' matter, brought to u's shape centre to centre, nowhere
    in rock; its rules become new rows. Returns (the new rules, matter added)."""
    rules, added, _ = _mix(u, other, dose)
    return rules, added


def _mix(u, other, dose):
    if np.asarray(other['P']).shape[1] != u.P.shape[1]:
        raise ValueError("ce monde n'a pas le même nombre de noyaux que celui-ci")
    if np.asarray(other['A']).shape[0] != u.A.shape[0]:
        raise ValueError("ce monde n'a pas le même nombre de canaux de matière que celui-ci")
    shape = u.S.shape
    A = fit(np.asarray(other['A'], float), (u.A.shape[0],) + tuple(shape)) * float(dose) * ~u.S
    G = fit(np.asarray(other['G'], np.int32), shape)
    ids = np.unique(G[A.sum(axis=0) > 0])
    look = np.zeros(len(other['P']), np.int32)
    look[ids] = np.arange(len(ids))
    rooms = None
    if hasattr(u, 'row_room'):                              # a stack: each new rule lives where most of its matter is
        m = A.sum(axis=0)
        z = np.arange(shape[2]) // u.n
        rooms = [int(np.argmax(np.bincount(z, weights=(m * (G == i)).sum(axis=(0, 1)), minlength=u.k))) for i in ids]
    first = _add_rows(u, np.asarray(other['P'])[ids], np.asarray(other['Q'])[ids], rooms)
    before = u.A.sum(axis=0)
    u.A += A
    u.G = np.where(A.sum(axis=0) > before, look[G] + first, u.G).astype(u.G.dtype)
    return list(range(first, first + len(ids))), float(A.sum()), [int(i) for i in ids]


# ---------- copy
def region_dish(u, point=None, side=REGION, name='copie'):
    """A cube of `side` around `point` (else the middle) as a dish: everything in it, as it is. The world is left
    as it is."""
    shape = np.array(u.S.shape)
    c = np.array(point if point is not None else shape // 2, int) % shape
    idx = [np.arange(int(ci) - side // 2, int(ci) - side // 2 + min(side, int(n))) % int(n) for ci, n in zip(c, shape)]
    A = u.A[np.ix_(range(u.A.shape[0]), *idx)]
    G = u.G[np.ix_(*idx)]
    S = np.asarray(u.S)[np.ix_(*idx)]
    A = A * ~S
    ids = np.unique(G[A.sum(axis=0) > 0])
    if not len(ids):
        return None
    look = np.zeros(len(u.P), np.int32)
    look[ids] = np.arange(len(ids))
    room = u.us[0].settings if hasattr(u, 'us') else u.settings
    physics = {key: v for key, v in U.to_json(room).items()
               if key not in ('P', 'Q', 'seed', 'terrain', 'murs', 'origines', 'echanges', 'crispr', 'boite')}
    names = especes.names(u.P, u.parent, ids, getattr(u, 'origins', None))
    return dict(nom=str(name), physique=physics, P=u.P[ids].copy(), Q=u.Q[ids].copy(), A=A.copy(), G=look[G],
                noms=[names[int(i)][2] for i in ids],
                source=dict(pas=int(u.tick), cases=int((A.sum(axis=0) > corps.THR).sum()), matiere=float(A.sum()),
                            regles=[int(i) for i in ids], copie=True, centre=[int(x) for x in c], cote=int(side)))


# ---------- a state as a dish
def read_state(path):
    """(arrays, meta) of a point de reprise, without making its world."""
    with np.load(path, allow_pickle=False) as z:
        if 'meta' not in z.files:
            raise ValueError("ce fichier ne garde que la matière et les règles : il ne permet pas une reprise")
        meta = json.loads(str(z['meta']))
        if meta.get('format') != etats.FORMAT:
            raise ValueError(f"format inconnu : {meta.get('format')}")
        return {k: z[k] for k in z.files if k not in ('meta', 'pas')}, meta


def dish_of_state(arrays, meta, name=None):
    """A whole state as a dish (every rule of the world keeps its number): for a dish that goes on from a state."""
    box = meta.get('boite') or {}
    physics = {key: v for key, v in meta['reglages'].items()
               if key not in ('P', 'Q', 'seed', 'terrain', 'murs', 'origines', 'echanges', 'crispr', 'boite')}
    P, Q = np.asarray(arrays['P'], float), np.asarray(arrays['Q'], float)
    names = [str(x) for x in (box.get('noms') or [])][:len(P)]
    if len(names) < len(P):
        origins = {int(k): v for k, v in (meta.get('origines') or {}).items()}
        known = especes.names(P, np.asarray(arrays['parent']), list(range(len(P))), origins)
        names += [known[i][2] for i in range(len(names), len(P))]
    A = np.asarray(arrays['A'], float)
    return dict(nom=str(name or box.get('nom') or meta.get('nom') or 'monde repris'), physique=physics, P=P.copy(), Q=Q.copy(),
                A=A.copy(), G=np.asarray(arrays['G'], np.int32).copy(), noms=names,
                source=dict(repris=True, pas=int(meta['pas']), cases=int((A.sum(axis=0) > corps.THR).sum()), matiere=float(A.sum())))


# ---------- the last five minutes
class Memory:
    """A state every MEMORY_EVERY seconds, the last MEMORY_KEEP kept compressed in memory."""

    def __init__(self, every=MEMORY_EVERY, keep=MEMORY_KEEP):
        self.every, self.items, self.last = float(every), deque(maxlen=int(keep)), -1e18

    def due(self, now=None):
        return (time.time() if now is None else now) - self.last >= self.every

    def push(self, arrays, meta, now=None):
        buf = io.BytesIO()
        np.savez_compressed(buf, pas=np.int64(meta['pas']), meta=np.array(json.dumps(meta, ensure_ascii=False)), **arrays)
        now = time.time() if now is None else now
        self.items.append((now, int(meta['pas']), buf.getvalue()))
        self.last = now

    def oldest(self):
        return self.items[0] if self.items else None

    def nbytes(self):
        return sum(len(x[2]) for x in self.items)

    def write_oldest(self, folder, why='il_y_a_5_min'):
        """The oldest state kept, written as a point de reprise (create only). Returns (path, seconds ago) or None."""
        item = self.oldest()
        if item is None:
            return None
        when, tick, data = item
        path = etats.new_path(folder, tick, why)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'xb') as f:
            f.write(data)
        return path, time.time() - when


# ---------- save everything
def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def new_save_folder(root, what=''):
    """root/<date>[_what], a new folder (never one that exists)."""
    root = Path(root)
    stamp = boite.stamp() + (f'_{what}' if what else '')
    k = 1
    while True:
        f = root / (stamp + ('' if k == 1 else f'_{k}'))
        try:
            f.mkdir(parents=True)
            return f
        except FileExistsError:
            k += 1


def write_manifest(folder, pieces):
    """manifeste.json in `folder` (create only): each piece, its files and their SHA-256."""
    folder = Path(folder)
    rows = []
    for p in pieces:
        files = [dict(fichier=Path(f).name, octets=Path(f).stat().st_size, sha256=sha256(f)) for f in p.get('fichiers', []) if Path(f).exists()]
        rows.append(dict(p, fichiers=files))
    data = dict(format='primordial-sauvegarde/1', version=VERSION, date=time.strftime('%Y-%m-%d %H:%M:%S'), pieces=rows)
    path = folder / 'manifeste.json'
    with open(path, 'x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return path


def read_manifest(folder):
    data = json.loads((Path(folder) / 'manifeste.json').read_text(encoding='utf-8'))
    if data.get('format') != 'primordial-sauvegarde/1':
        raise ValueError('ce dossier n\'est pas une sauvegarde de l\'atelier')
    return data


# ---------- asked of a running world, between two steps
class Job:
    """Something asked of a world that is stepping in its own thread: done between two steps (also while it is
    paused). fn(u) returns a dict; its 'delta' (matter added, negative: taken away) enters the world's count of
    everything, its 'note' its notebook, its 'arrivees' (rules, names) its follow-up."""

    def __init__(self, fn, label=''):
        self.fn, self.label, self.done, self.result, self.error = fn, label, False, None, None

    def run(self, u):
        try:
            self.result = self.fn(u) or {}
        except Exception as e:
            self.error = f'{type(e).__name__} : {e}'
            self.result = {}
        finally:
            self.done = True
        return self.result


def do_sterilize(crystals=None, name='monde', source=None):
    """A job: sterilize; with `crystals`, the structure left is kept there as a crystal."""
    def fn(u):
        r = sterilize(u)
        out = dict(r, delta=-(r['matiere_en_roche'] + r['sous_la_roche']),
                   note=f"stérilisée : {r['roche_cases']} cases de cœur devenues roche ({r['matiere_en_roche']:.2f} de matière), "
                        f"{r['nourriture_dure']:.2f} de matière devenue nourriture dure, {r['sous_la_roche']:.2f} de nourriture et "
                        f"de chaleur sous la nouvelle roche retirées")
        if crystals is not None:
            path = save_crystal(crystal_of(u, name, source), crystals)
            out['cristal'] = str(path)
            out['note'] += f' · cristal gardé : {path.name}'
        return out
    return fn


def do_put(sample, where='pres', seed=1):
    def fn(u):
        rules, added = put(u, sample, where, seed)
        return dict(delta=added, arrivees=(rules, list(sample['noms'])),
                    note=f"contaminée : {sample.get('quoi', 'prélèvement')}, {added:.2f} de matière ajoutée ({where})")
    return fn


def do_mix(other, dose=.25, what='un monde'):
    def fn(u):
        rules, added, ids = _mix(u, other, dose)
        names = list(other.get('noms') or [])
        named = [f"{other.get('nom', 'monde')} · {names[i] if i < len(names) else f'règle {i}'}" for i in ids]
        return dict(delta=added, arrivees=(rules, named),
                    note=f"contaminée : {what} mêlé à {dose:.0%}, {added:.2f} de matière ajoutée, {len(rules)} règles")
    return fn


def do_crystal(c):
    def fn(u):
        r = apply_crystal(u, c)
        return dict(r, delta=r['nourriture_dure'] - r['sous_la_roche'],
                    note=f"cristal posé : {c['nom']}, {r['roche_cases']} cases de roche, {r['nourriture_dure']:.2f} de nourriture dure")
    return fn


def do_rgba(level=1., show='especes', focus=None):
    """The 3D picture; with focus (rules of a located species), every other cell faded (boite.focus_rgba)."""
    def fn(u):
        from . import boite
        rgba = u.rgba(level, 1.2, show)
        found = boite.locate(u, focus) if focus else None
        if found:
            rgba = boite.focus_rgba(rgba, found['mask'])
        return dict(rgba=rgba, pas=int(u.tick), trouve=None if found is None else {k: v for k, v in found.items() if k != 'mask'})
    return fn


def do_region(point=None, side=REGION, name='copie'):
    return lambda u: dict(boite=region_dish(u, point, side, name))
