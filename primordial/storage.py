"""A project file: one zip, written only on an explicit save, never overwritten.

Inside: manifest.json (versioned), arrays/<sha256>.npy (each distinct array
once), points.json, events.jsonl. Reading validates everything in memory and
executes nothing: no pickle, no extraction to disk, bounded sizes, finite
values, and every snapshot's fingerprint is recomputed.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

import numpy as np

from . import VERSION
from .world import DEFAULTS, FIELDS, LEGACY, MAX_SIDE, MODES, TERRAINS, Snapshot

SCHEMA = 'primordial-projet/1'
MAX_ENTRIES = 5000
MAX_BYTES = 8 * 1024 ** 3
_NAME = re.compile(r'^(manifest\.json|points\.json|events\.jsonl|arrays/[0-9a-f]{64}\.npy)$')


class ProjectError(ValueError):
    pass


def save(path, snapshots, points=(), events=()):
    """Writes a new file. Refuses to replace an existing one."""
    path = Path(path)
    if path.exists():
        raise ProjectError(f'{path.name} existe déjà : choisir un autre nom (rien n’est écrasé).')
    arrays, entries = {}, []
    for s in snapshots:
        files = {}
        for k in FIELDS:
            h = hashlib.sha256(s.fields[k].tobytes()).hexdigest()
            arrays.setdefault(h, s.fields[k])
            files[k] = h
        entries.append(dict(run=s.run_id, parent=s.parent, tick=s.tick, mode=s.mode, terrain=s.terrain, shape=list(s.shape),
                            params=dict(s.params), digest=s.digest, fields=files))
    manifest = dict(schema=SCHEMA, app=VERSION, convention='tableaux [z,y,x], positions (x,y,z), float64', snapshots=entries)
    with zipfile.ZipFile(path, 'x', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', json.dumps(manifest, ensure_ascii=False, indent=1))
        for h, a in arrays.items():
            buf = io.BytesIO()
            np.save(buf, a, allow_pickle=False)
            z.writestr(f'arrays/{h}.npy', buf.getvalue())
        z.writestr('points.json', json.dumps([p.to_json() for p in points], ensure_ascii=False, indent=1))
        z.writestr('events.jsonl', ''.join(json.dumps(e, ensure_ascii=False) + '\n' for e in events))
    return path


def load(path):
    """Returns (snapshots, points as dicts, events). Raises ProjectError on
    anything unexpected; nothing is written and nothing is executed."""
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            if len(infos) > MAX_ENTRIES or sum(i.file_size for i in infos) > MAX_BYTES:
                raise ProjectError('projet trop grand')
            if any(not _NAME.match(i.filename) for i in infos):
                raise ProjectError('fichier inattendu dans le projet')

            def read(name, limit):
                with z.open(name) as f:
                    data = f.read(limit + 1)
                if len(data) > limit:
                    raise ProjectError(f'{name} dépasse la taille annoncée')
                return data

            manifest = json.loads(read('manifest.json', 64 * 1024 ** 2))
            if manifest.get('schema') != SCHEMA:
                raise ProjectError(f"format inconnu : {manifest.get('schema')!r}")
            cache, snapshots = {}, []
            for e in manifest['snapshots']:
                shape = tuple(int(n) for n in e['shape'])
                if len(shape) != 3 or not all(1 <= n <= MAX_SIDE for n in shape) or e['mode'] not in MODES or e['terrain'] not in TERRAINS:
                    raise ProjectError('instantané hors limites')
                if not set(LEGACY) <= set(e['params']) <= set(DEFAULTS) or set(e['fields']) != set(FIELDS):
                    raise ProjectError('instantané incomplet')
                fields = {}
                for k, h in e['fields'].items():
                    if h not in cache:
                        if not re.fullmatch(r'[0-9a-f]{64}', h):
                            raise ProjectError('empreinte invalide')
                        size = shape[0] * shape[1] * shape[2] * 8
                        a = np.load(io.BytesIO(read(f'arrays/{h}.npy', size + 4096)), allow_pickle=False)
                        if a.dtype != np.float64 or a.shape != shape or not np.isfinite(a).all():
                            raise ProjectError(f'tableau {k} invalide')
                        if hashlib.sha256(a.tobytes()).hexdigest() != h:
                            raise ProjectError(f'tableau {k} : empreinte différente')
                        cache[h] = a
                    fields[k] = cache[h]
                s = Snapshot(fields, e['mode'], e['terrain'], int(e['tick']), e['params'], str(e['run'])[:64], str(e.get('parent', ''))[:64])
                s.validate()
                if s.digest != e['digest']:
                    raise ProjectError('instantané : empreinte différente')
                snapshots.append(s)
            points = json.loads(read('points.json', 256 * 1024 ** 2)) if 'points.json' in z.namelist() else []
            events = [json.loads(l) for l in read('events.jsonl', 256 * 1024 ** 2).decode().splitlines() if l.strip()] \
                if 'events.jsonl' in z.namelist() else []
    except ProjectError:
        raise
    except Exception as e:                     # malformed zip, json, npy, pickle refused...
        raise ProjectError(f'projet illisible : {type(e).__name__}') from e
    if not snapshots:
        raise ProjectError('projet sans instantané')
    return snapshots, points, events


def export_slice_csv(path, s, plane):
    """One row per valid pixel of a cut, with its source voxel and the 7 values."""
    path = Path(path)
    if path.exists():
        raise ProjectError(f'{path.name} existe déjà : choisir un autre nom.')
    rows, cols = np.nonzero(plane['valid'])
    xyz = plane['xyz'][rows, cols]
    with open(path, 'x', encoding='utf-8', newline='') as f:
        f.write('# run=%s tick=%d digest=%s axe=%s origine=%s u=%s v=%s n=%s echantillonnage=voisin_le_plus_proche\n' % (
            s.run_id, s.tick, s.digest, plane['axis'], *[np.round(plane[k], 6).tolist() for k in ('origin', 'u', 'v', 'n')]))
        f.write('ligne,colonne,x,y,z,' + ','.join(FIELDS) + '\n')
        vals = [s.fields[k][xyz[:, 2], xyz[:, 1], xyz[:, 0]] for k in FIELDS]
        for i in range(len(rows)):
            f.write(f'{rows[i]},{cols[i]},{xyz[i,0]},{xyz[i,1]},{xyz[i,2]},' + ','.join(repr(float(v[i])) for v in vals) + '\n')
    return path
