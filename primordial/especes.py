"""Species of the live world: names, lineage, portraits, and the reading of saved worlds for the library.

A species is a rule (a row of numbers that matter carries) that has held at least 1 % of its world's
matter at some moment. Every rule knows its parent (the rule it mutated from), so species form lineages.

Names are PROPOSALS, made by a fixed recipe so the same rule always gets the same name:
  genus    from the founding rule of the lineage (all its descendants share it), e.g. « Selaome »
  epithet  a Latin colour root from the rule's colour on screen, and an ending drawn from the rule's
           own numbers, e.g. « viridensis ». Two species with the same name in one world get II, III.
Nothing here is declared alive: « species » is the lab's word for a rule that spread.

Files written in a world's folder (never over an existing file):
  especes.csv               one row each time a species appears, as it happens
  especes/NNNN_apparition.png   its portrait when it first reached 1 %
  especes/NNNN_apogee.png       its portrait at its largest share (written when the world ends)
  especes/NNNN_corps.npz        its matter at its largest share, around its densest place, for the pixel view
  especes.json              when the world ends: every species, its share over time, its lineage
"""
import colorsys
import csv
import hashlib
import json
import struct
import zlib
from pathlib import Path

import numpy as np

from .univers import colours

SHARE = .01
ONSETS = ('Bal', 'Dor', 'Fen', 'Gal', 'Hel', 'Lum', 'Mor', 'Nar', 'Ost', 'Pel', 'Quor', 'Ril', 'Sel', 'Tar', 'Ul',
          'Ver', 'Xan', 'Zel', 'Cor', 'Ith', 'Pyr', 'Sab', 'Thal', 'Ves')
LINKS = ('', 'a', 'i', 'o', 'e')
GENUS_ENDS = ('ome', 'ia', 'ella', 'ix', 'us', 'oma', 'ites', 'ara', 'ina', 'odon')
HUES = ((0, 'rubr'), (25, 'aurant'), (50, 'flav'), (75, 'chlor'), (110, 'virid'), (150, 'thalass'), (185, 'cyan'),
        (215, 'caerul'), (245, 'indig'), (275, 'violac'), (305, 'purpur'), (335, 'rose'))
ENDINGS = ('ensis', 'ata', 'ina', 'ella', 'oides', 'ula', 'alis', 'ans', 'escens', 'ifera')
def roman(k):
    """' II', ' III', ... for the second, third... species of the same name in a world ('' for the first)."""
    if k <= 1:
        return ''
    out = ''
    for v, r in ((1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'), (100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'),
                 (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')):
        while k >= v:
            out, k = out + r, k - v
    return ' ' + out


def _digest(row):
    return hashlib.sha1(np.round(np.asarray(row, float), 6).tobytes()).digest()


def founder(parent, i):
    """The first rule of i's lineage, and how many mutations lie between them."""
    steps = 0
    while parent[i] >= 0:
        i, steps = int(parent[i]), steps + 1
    return i, steps


def genus_of(row):
    d = _digest(row)
    return ONSETS[d[0] % len(ONSETS)] + LINKS[d[1] % len(LINKS)] + GENUS_ENDS[d[2] % len(GENUS_ENDS)]


def epithet_of(row):
    r, g, b = colours(np.asarray(row, float)[None])[0]
    hue = colorsys.rgb_to_hsv(r, g, b)[0] * 360
    root = min(HUES, key=lambda h: min(abs(hue - h[0]), 360 - abs(hue - h[0])))[1]
    return root + ENDINGS[_digest(row)[3] % len(ENDINGS)]


def names(P, parent, ids, fixed=None):
    """{rule: (genus, epithet, full name)} for the given rules, duplicates in this world numbered.
    fixed: {rule: dict(genre, epithete)} for species planted from the bank: they keep their name,
    and their descendants keep their genus."""
    out, seen, fixed = {}, {}, fixed or {}
    for i in sorted(int(x) for x in ids):
        f, _ = founder(parent, i)
        g = fixed[f]['genre'] if f in fixed else genus_of(P[f])
        e = fixed[i]['epithete'] if i in fixed else epithet_of(P[i])
        k = seen.get(g + e, 0)
        seen[g + e] = k + 1
        out[i] = (g, e, f'{g} {e}{roman(k + 1)}')
    return out


def species_parent(parent, i, is_species):
    """The nearest ancestor of i that is itself a species (-1 if none)."""
    j = int(parent[i])
    while j >= 0 and not is_species(j):
        j = int(parent[j])
    return j


def portrait(A, G, rule, P):
    """The species seen along each axis, side by side: (n, 3n, 3) uint8. Its matter in its own colour,
    the rest of the world in faint grey behind it."""
    total = A.sum(axis=0)
    mine = np.where(G == rule, total, 0.)
    col = colours(np.asarray(P, float)[[rule]])[0]
    panels = []
    for ax in range(3):
        m = 1 - np.exp(-mine.sum(axis=ax) / 3)
        o = 1 - np.exp(-(total - mine).sum(axis=ax) / 3)
        rgb = np.full(m.shape + (3,), 14.) + o[..., None] * 38 + m[..., None] * (col * 255 - 14)
        panels.append(np.clip(rgb, 0, 255).astype(np.uint8))
        panels.append(np.full((m.shape[0], 1, 3), 40, np.uint8))
    h = max(x.shape[0] for x in panels)                             # a grid of rooms: views of different heights
    panels = [np.pad(x, ((0, h - x.shape[0]), (0, 0), (0, 0)), constant_values=14) for x in panels]
    return np.concatenate(panels[:-1], axis=1)


def png_bytes(rgb):
    """A PNG file of an (h, w, 3) uint8 array, with NumPy and zlib only."""
    h, w = rgb.shape[:2]
    raw = b''.join(b'\x00' + rgb[y].tobytes() for y in range(h))
    chunk = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def _write_new(path, data):
    """Create the file; if it exists, leave it as it is and say so."""
    try:
        with open(path, 'xb') as f:
            f.write(data)
        return True
    except FileExistsError:
        return False


class Tracker:
    """Follows the rules of one running world: which become species, when, how far they rise."""

    def __init__(self):
        self.known = {}                  # rule -> dict(first, peak, peak_step, last)
        self.history = []                # (step, {rule: share}) for the species, every call
        self._portraits = {}             # rule -> (share, array) at the largest share seen

    def update(self, u, shares, tick, folder=None):
        """Called every few steps with the shares of every rule. Returns the rules that just became species."""
        new = []
        for i in np.flatnonzero(shares >= SHARE):
            i = int(i)
            k = self.known.get(i)
            if k is None:
                self.known[i] = dict(first=tick, peak=float(shares[i]), peak_step=tick, last=tick)
                new.append(i)
            else:
                k['last'] = tick
                if shares[i] > k['peak']:
                    k['peak'], k['peak_step'] = float(shares[i]), tick
        for i in list(self.known):
            if shares[i] > 1.25 * self._portraits.get(i, (0, None))[0]:
                self._portraits[i] = (float(shares[i]), portrait(u.A, u.G, i, u.P), body_of(u.A, u.G, i).astype(np.float32))
        self.history.append((tick, {i: round(float(shares[i]), 5) for i in self.known if shares[i] > 0}))
        if new and folder is not None:
            self._write_new_species(u, new, tick, shares, Path(folder))
        return new

    def _write_new_species(self, u, new, tick, shares, folder):
        (folder / 'especes').mkdir(exist_ok=True)
        named = names(u.P, u.parent, self.known, getattr(u, 'origins', None))
        path = folder / 'especes.csv'
        fresh = not path.exists()
        with open(path, 'a', encoding='utf-8', newline='') as f:
            w = csv.writer(f, delimiter=';')
            if fresh:
                w.writerow(('pas', 'numero', 'espece_parente', 'nom', 'part', 'P', 'Q'))
            for i in new:
                sp = species_parent(u.parent, i, lambda j: j in self.known)
                w.writerow((tick, i, sp, named[i][2], round(float(shares[i]), 5),
                            json.dumps(np.round(u.P[i], 6).tolist()), json.dumps(np.round(u.Q[i], 6).tolist())))
                _write_new(folder / 'especes' / f'{i:04d}_apparition.png', png_bytes(portrait(u.A, u.G, i, u.P)))

    def close(self, u, folder):
        """When the world ends: the portraits at their peak, and especes.json."""
        folder = Path(folder)
        if not self.known:
            return
        (folder / 'especes').mkdir(exist_ok=True)
        shares = u.shares()
        named = names(u.P, u.parent, self.known, getattr(u, 'origins', None))
        rows = []
        for i, k in sorted(self.known.items()):
            f, steps = founder(u.parent, i)
            if i in self._portraits:
                _write_new(folder / 'especes' / f'{i:04d}_apogee.png', png_bytes(self._portraits[i][1]))
                buf = __import__('io').BytesIO()
                np.savez_compressed(buf, corps=self._portraits[i][2])
                _write_new(folder / 'especes' / f'{i:04d}_corps.npz', buf.getvalue())
            rows.append(dict(numero=i, nom=named[i][2], genre=named[i][0], epithete=named[i][1],
                             espece_parente=species_parent(u.parent, i, lambda j: j in self.known),
                             fondatrice=f, mutations_depuis_la_fondatrice=steps,
                             apparition=k['first'], apogee=k['peak'], pas_apogee=k['peak_step'], vue_en_dernier=k['last'],
                             part_finale=float(shares[i]), couleur=[int(c * 255) for c in colours(u.P[[i]])[0]],
                             P=np.round(u.P[i], 6).tolist(), Q=np.round(u.Q[i], 6).tolist(),
                             venue_de_la_banque=getattr(u, 'origins', {}).get(i),
                             piece=int(u.row_room[i]) if hasattr(u, 'row_room') else None))
            if getattr(u, 'crispr', None) is not None:              # its gene in letters, and the guides it carries
                rows[-1].update(u.crispr.record(u, [i])['regles'][0], numero=i)
                rows[-1].pop('parent', None)
        data = dict(format='primordial-especes/1', pas=u.tick, seuil=SHARE, especes=rows,
                    parts_au_fil_du_temps=[[t, {str(k): v for k, v in s.items()}] for t, s in self.history])
        _write_new(folder / 'especes.json', json.dumps(data, ensure_ascii=False).encode('utf-8'))


# ---------------------------------------------------------------- reading saved worlds (the library)

def load_world(folder):
    """The species of one saved world, whatever version made it. Returns (facts, species list).
    New worlds (1.0.4 and later) have especes.json; older ones only have regles.json and etat_final.npz:
    their species are then the rules present at the end with at least 1 %, and their ancestors."""
    folder = Path(folder)
    facts = dict(dossier=folder.name, chemin=str(folder))
    try:
        r = json.loads((folder / 'reglages.json').read_text(encoding='utf-8'))
        facts.update(nom=r.get('nom', folder.name), cote=r.get('cote'), version=r.get('version'), date=r.get('date'))
    except Exception:
        facts.update(nom=folder.name)
    if (folder / 'especes.json').exists():
        data = json.loads((folder / 'especes.json').read_text(encoding='utf-8'))
        facts.update(pas=data.get('pas'), source='especes.json')
        curves = {}
        for t, parts in data.get('parts_au_fil_du_temps', []):
            for k, v in parts.items():
                curves.setdefault(int(k), []).append((t, v))
        out = []
        for s in data['especes']:
            s = dict(s, monde=facts['nom'], dossier=folder.name, courbe=curves.get(s['numero'], []), source='especes.json')
            for kind in ('apparition', 'apogee'):
                p = folder / 'especes' / f"{s['numero']:04d}_{kind}.png"
                s['image_' + kind] = str(p) if p.exists() else None
            p = folder / 'especes' / f"{s['numero']:04d}_corps.npz"
            s['corps_apogee'] = str(p) if p.exists() else None
            out.append(s)
        return facts, out
    if (folder / 'especes.csv').exists() and not (folder / 'regles.json').exists():
        return _from_csv(folder, facts)               # a world still running, or one cut off before its end
    if not (folder / 'regles.json').exists():
        return dict(facts, source=None), []
    rules = json.loads((folder / 'regles.json').read_text(encoding='utf-8'))
    facts.update(pas=rules.get('pas'), source='regles.json')
    P = np.array([x['P'] for x in rules['regles']])
    parent = np.array([x['parent'] for x in rules['regles']])
    share = np.array([x['part'] for x in rules['regles']])
    present = set(int(i) for i in np.flatnonzero(share >= SHARE))
    founders = set(int(i) for i in np.flatnonzero(parent < 0))
    keep = present | founders
    planted = {x['numero']: x['venue_de_la_banque'] for x in rules['regles'] if x.get('venue_de_la_banque')}
    named = names(P, parent, keep, planted)
    out = []
    for i in sorted(keep):
        f, steps = founder(parent, i)
        out.append(dict(numero=i, nom=named[i][2], genre=named[i][0], epithete=named[i][1], Q=rules['regles'][i].get('Q'),
                        espece_parente=species_parent(parent, i, lambda j: j in keep), fondatrice=f,
                        mutations_depuis_la_fondatrice=steps, apparition=0 if i in founders else None,
                        apogee=None, pas_apogee=None, vue_en_dernier=facts['pas'] if i in present else None,
                        part_finale=float(share[i]), couleur=[int(c * 255) for c in colours(P[[i]])[0]],
                        P=P[i].tolist(), monde=facts['nom'], dossier=folder.name,
                        image_apparition=None, image_apogee=None, etat_final=i in present, source='regles.json'))
    return facts, out


def _from_csv(folder, facts):
    """The species written as they appeared (especes.csv): no peak and no end yet."""
    facts.update(source='especes.csv', pas=None)
    with open(folder / 'especes.csv', encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f, delimiter=';'))
    out, steps = [], {}
    for r in rows:
        i = int(r['numero'])
        P = json.loads(r['P'])
        genus, epithet = r['nom'].split(' ')[0], r['nom'].split(' ', 1)[1]
        parent = int(r['espece_parente'])
        steps[i] = 0 if parent < 0 else steps.get(parent, 0) + 1
        root = i if parent < 0 else next((x['fondatrice'] for x in out if x['numero'] == parent), parent)
        img = folder / 'especes' / f'{i:04d}_apparition.png'
        out.append(dict(numero=i, nom=r['nom'], genre=genus, epithete=epithet, espece_parente=parent, fondatrice=root,
                        mutations_depuis_la_fondatrice=None, apparition=int(r['pas']), apogee=float(r['part']),
                        pas_apogee=int(r['pas']), vue_en_dernier=None, part_finale=None,
                        couleur=[int(c * 255) for c in colours(np.asarray(P, float)[None])[0]], P=P,
                        monde=facts['nom'], dossier=folder.name, courbe=[], source='especes.csv',
                        image_apparition=str(img) if img.exists() else None, image_apogee=None))
    return facts, out


def final_portraits(folder, ids):
    """For older worlds: portraits of the given rules from etat_final.npz, {rule: array}."""
    folder = Path(folder)
    try:
        z = np.load(folder / 'etat_final.npz', allow_pickle=False)
        rules = json.loads((folder / 'regles.json').read_text(encoding='utf-8'))
    except Exception:
        return {}
    P = np.array([x['P'] for x in rules['regles']])
    return {i: portrait(z['A'], z['G'], i, P) for i in ids}


def worlds(base):
    """Every saved world folder under `base`, newest first."""
    base = Path(base)
    if not base.exists():
        return []
    return sorted((p for p in base.iterdir() if p.is_dir() and (p / 'reglages.json').exists()), reverse=True)


# ---------------------------------------------------------------- the bank of species: kept to be planted again

PHYSICS = ('R', 'r', 'm', 's', 'a', 'b', 'w', 'c0', 'c1', 'theta', 'rate', 'beta', 'dt', 'mut_side', 'mut_sigma')
KERNELS = ('R', 'r', 'm', 's', 'a', 'b', 'w', 'c0', 'c1')


def physics_of(folder, room=None):
    """The settings of a saved world at its end (regles.json), else at its start (reglages.json)."""
    folder = Path(folder)
    try:
        s = json.loads((folder / 'regles.json').read_text(encoding='utf-8'))['reglages_a_la_fin']
    except Exception:
        s = json.loads((folder / 'reglages.json').read_text(encoding='utf-8'))['reglages']
    if 'pieces' in s:                                       # a stack: the physics of the species' own room
        s = s['pieces'][int(room or 0)]
    return {k: s[k] for k in PHYSICS if k in s}


def fingerprint(physics):
    """Eight letters that are the same exactly when two worlds have the same kernels."""
    h = hashlib.sha1()
    for k in KERNELS:
        h.update(np.round(np.asarray(physics[k], float), 6).tobytes())
    return h.hexdigest()[:8]


def body_of(A, G, rule, side=16):
    """The densest piece of a species in a saved state: (C, b, b, b), only its own matter, b = min(side, n)."""
    shape = A.shape[1:]
    mine = A.sum(axis=0) * (G == rule)
    smooth = mine.copy()
    for ax in range(3):
        smooth = sum(np.roll(smooth, k, axis=ax) for k in (-2, -1, 0, 1, 2))
    c = np.unravel_index(int(np.argmax(smooth)), smooth.shape)
    idx = [(np.arange(min(side, shape[ax])) - min(side, shape[ax]) // 2 + c[ax]) % shape[ax] for ax in range(3)]
    I, J, K = np.ix_(*idx)
    return A[:, I, J, K] * (G[I, J, K] == rule)


def _safe(name):
    return ''.join(ch if ch.isalnum() else '_' for ch in name).strip('_')


def keep(s, world_folder, bank):
    """Put species s (from load_world) in the bank: a new file, never one written over.
    Returns (path, message)."""
    world_folder, bank = Path(world_folder), Path(bank)
    bank.mkdir(parents=True, exist_ok=True)
    stem = f"{_safe(s['nom'])}__{s['dossier']}__{s['numero']:04d}"
    path = bank / (stem + '.json')
    if path.exists():
        return path, f"{s['nom']} est déjà dans la banque."
    physics = physics_of(world_folder, s.get('piece'))
    body = None
    try:
        z = np.load(world_folder / 'etat_final.npz', allow_pickle=False)
        if (z['G'] == s['numero']).any():
            block = body_of(z['A'], z['G'], s['numero'])
            if block.sum() > 0:
                body = stem + '_corps.npz'
                with open(bank / body, 'xb') as f:
                    np.savez_compressed(f, corps=block)
    except (FileNotFoundError, KeyError, OSError):
        pass
    entry = dict(format='primordial-banque/1', nom=s['nom'], genre=s['genre'], epithete=s['epithete'],
                 couleur=s['couleur'], P=list(map(float, s['P'])), Q=list(map(float, s.get('Q') or s['P'])),
                 origine=dict(monde=s.get('monde'), dossier=s['dossier'], numero=s['numero'],
                              mutations_depuis_la_fondatrice=s.get('mutations_depuis_la_fondatrice')),
                 physique={k: (np.asarray(v).tolist()) for k, v in physics.items()}, empreinte=fingerprint(physics),
                 corps=body, gardee_le=__import__('time').strftime('%Y-%m-%d %H:%M:%S'))
    with open(path, 'x', encoding='utf-8') as f:
        json.dump(entry, f, ensure_ascii=False, indent=1)
    return path, f"{s['nom']} est gardée dans la banque" + (' avec un corps.' if body else ' (sans corps : elle n\'était plus là à la fin de son monde).')


def load_bank(bank):
    """Every species kept in the bank, as entries ready to plant (and to show in the library)."""
    bank = Path(bank)
    out = []
    if not bank.exists():
        return out
    for p in sorted(bank.glob('*.json')):
        try:
            e = json.loads(p.read_text(encoding='utf-8'))
            if e.get('format') != 'primordial-banque/1':
                continue
        except Exception:
            continue
        e['fichier'] = str(p)
        e['corps_chemin'] = str(bank / e['corps']) if e.get('corps') else None
        out.append(e)
    return out


EXAMPLE_BANK = Path(__file__).resolve().parent / 'data' / 'banque_exemple'     # shipped with the kit (1.22.0)


def load_banks(bank):
    """The person's own bank, then the example bank shipped with the kit (read-only): species found by the owner
    in his worlds, to plant and play with. Each example entry has exemple=True and its name marked."""
    own = load_bank(bank)
    if not EXAMPLE_BANK.exists() or Path(bank).resolve() == EXAMPLE_BANK:
        return own
    mine = {(e['nom'], e.get('empreinte')) for e in own}
    out = list(own)
    for e in load_bank(EXAMPLE_BANK):
        if (e['nom'], e.get('empreinte')) in mine:
            continue
        e['exemple'] = True
        out.append(e)
    return out


def bank_body(entry):
    """The body kept with a banked species, or None."""
    if not entry.get('corps_chemin'):
        return None
    try:
        return np.load(entry['corps_chemin'], allow_pickle=False)['corps']
    except Exception:
        return None
