"""Build the example bank (primordial/data/banque_exemple) from saved worlds: species that still had a body at the end
of their world, kept as the "keep in the bank" button keeps them, then each run alone in a Petri dish of its own
physics to say what it does.

    python outils/banque_exemple.py OUT_FOLDER WORLD_FOLDER [WORLD_FOLDER ...] [--steps 300] [--pick 24] [--per-world K]

For each species: its bank entry (.json: name, rule, the physics of its world, where it came from) and its body
(_corps.npz); then a dish: the body alone, in the middle of a closed cube of its own physics, bare, no medium, seed 1,
`--steps` steps. What is written about it (catalogue.json, catalogue.csv) is measured, not judged:
  etat         the bench's word for the dish at the end: holds, divides, comes apart, swells (boite.Suivi.state)
  corps        how many bodies at the end; cases: cells of the largest; matiere: share of the start left in bodies
  deplacement  how far the centre of the largest body went, in cells (walls closed: it cannot wrap)
  battement    the rhythm of its size, in steps, when it beats (boite.Suivi.period), else empty
  regne        plant, fungus, both or eater, read from its own numbers (regnes.of)
A picture of the dish at the end goes in images/. With --pick N, the N kept are chosen to show the different kinds:
every state and kingdom found, then the largest bodies; the others are left out (the catalogue says which were tried).
A species already kept from another run of the same kept physics (same name, same world name) is left out too, with a
note. File names are made plain (Sphères → Spheres, and the #U00e8 escapes some unzip tools leave are decoded first).
LISEZ_MOI.md says what the bank is, with its counts.
Nothing here is declared alive: these are rules that work together in their world.
"""
import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
import tempfile
import unicodedata
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from primordial import boite as B, especes as E, regnes  # noqa: E402

WORDS = dict(tient='holds', divise='divides', defait='comes apart', gonfle='swells')
KINGDOMS = dict(plante='plant', champignon='fungus', mangeur='eater')


def plain(name):
    """A file name that travels: '#U00e8' escapes decoded, then accents dropped (Sphères → Spheres)."""
    name = re.sub(r'#U([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), name)
    return unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode('ascii')


README = """# Example bank · Banque d'exemple

**EN.** A sample of {kept} species found by Sébastien Rouxel in his own worlds of the Atelier primordial (2 December 2026),
kept as the "keep in the bank" button keeps them: each `.json` holds the species' name, its rule (P, Q), the physics
of the world it came from and where it came from; each `_corps.npz` holds the body it had at the end of that world.
They appear in the live world's species bank marked "Example", to plant at the point of the cuts or to start a world.

`catalogue.csv` (and `catalogue.json`) says what each one did alone in a closed Petri dish of its own physics, bare,
no medium, seed 1, {steps} steps: holds, divides, comes apart or swells (the bench's words), how many bodies, the cells of
the largest, how far it moved, whether it beats, and its kingdom (plant, fungus, both or eater) read from its numbers.
One run, one seed: it describes, it proves nothing. {tried} species were tried; the catalogue says which were left out
and why. Rules that work together in their world, not organisms. Nothing here is declared alive.

Made by `outils/banque_exemple.py` from the saved worlds; `EMPREINTES.txt` gives the SHA-256 of every file.
Data under CC BY 4.0, Sébastien Rouxel.

**FR.** Un échantillon de {kept} espèces trouvées par Sébastien Rouxel dans ses propres mondes de l'Atelier primordial
(2 décembre 2026), gardées comme le bouton « garder dans la banque » les garde : la règle, la physique de son monde,
son corps à la fin. Elles apparaissent dans la banque du monde vivant, marquées « Exemple ». `catalogue.csv` dit ce
que chacune a fait seule dans une boîte fermée de sa propre physique (nue, sans milieu, graine 1, {steps} pas). Une seule
course, une seule graine : cela décrit, cela ne prouve rien. Des règles qui marchent ensemble dans leur monde, pas des
organismes. Rien ici n'est déclaré vivant. Données sous CC BY 4.0.
"""


def view(rgba, tilt=18., turn=35., up=3):
    """Front-to-back compositing of an RGBA volume, turned and tilted: an (H, W, 3) uint8 picture (as the films)."""
    from scipy import ndimage
    v = rgba.astype(np.float32) / 255.
    v[..., 3] = np.clip(v[..., 3] * .55, 0, 1)
    v = v.repeat(up, 0).repeat(up, 1).repeat(up, 2)
    v[..., 3] = 1 - (1 - v[..., 3]) ** (1 / up)
    v = ndimage.rotate(v, turn, axes=(1, 2), reshape=True, order=1, mode='constant', cval=0.)
    v = ndimage.rotate(v, tilt, axes=(0, 2), reshape=True, order=1, mode='constant', cval=0.)
    img = np.zeros(v.shape[:2] + (3,))
    left = np.ones(v.shape[:2])
    for k in range(v.shape[2]):
        a = v[:, :, k, 3]
        img += (left * a)[..., None] * v[:, :, k, :3]
        left *= 1 - a
    img += left[..., None] * np.array([.07, .08, .11])
    return (np.clip(img[::-1], 0, 1) * 255).astype(np.uint8)


def dish_of(entry, body):
    G = (body.sum(axis=0) > 0).astype(np.int32) * 0
    return dict(nom=entry['nom'], physique=entry['physique'], P=np.array([entry['P']]), Q=np.array([entry['Q']]),
                A=body.astype(float), G=G, noms=[entry['nom']], source=dict(pas=0, cases=int((body.sum(axis=0) > 0).sum()),
                                                                               matiere=float(body.sum()), regles=[0], seuil=0.))


def run(entry, body, steps, picture_path):
    dish = dish_of(entry, body)
    u = B.make_world(dish, 'nu', 'sans', seed=1)
    follow = B.Suivi(u, dish)
    m0 = follow.first
    c0 = None if m0['centre'] is None else np.array(m0['centre'])
    start = float(u.A.sum())
    for t in range(steps):
        u.step()
        if t % 4 == 3 or t == steps - 1:
            follow.add(u)
    m = follow.last
    c1 = None if m['centre'] is None else np.array(m['centre'])
    moved = float(np.sqrt(((c1 - c0) ** 2).sum())) if c0 is not None and c1 is not None else 0.
    beat = follow.period()
    from PIL import Image
    Image.fromarray(view(u.rgba(1., 1.2, 'especes'))).save(picture_path)
    king = regnes.of(np.array([entry['P']]), np.array([entry['Q']]))[0]
    return dict(etat=follow.state(), corps=int(m['corps']), cases=int(m['cases']),
                matiere=round(float(m['part_corps']) * float(u.A.sum()) / start, 3) if start else 0.,
                deplacement=round(moved, 1), battement=int(beat) if beat else None,
                regne='+'.join(king), cote=int(u.n), pas=steps)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('worlds', nargs='+')
    ap.add_argument('--steps', type=int, default=300)
    ap.add_argument('--pick', type=int, default=0)
    ap.add_argument('--per-world', type=int, default=0, help='at most K species a world, the largest bodies first')
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        sys.exit(f'{out} exists: the example bank is written in a new folder')
    tmp = Path(tempfile.mkdtemp(prefix='banque_'))
    seen, tried = set(), []
    for w in a.worlds:
        w = Path(w)
        facts, species = E.load_world(w)
        try:
            G = np.load(w / 'etat_final.npz', allow_pickle=False)['G']
        except Exception:
            continue
        for s in species:
            if not (G == s['numero']).any():
                continue
            path, _ = E.keep(s, w, tmp)
            entry = json.loads(path.read_text(encoding='utf-8'))
            key = (entry['nom'], entry['empreinte'])
            if key in seen or not entry.get('corps'):
                path.unlink(missing_ok=True)
                continue
            seen.add(key)
            tried.append(path)
    print(len(tried), 'species with a body, after removing the same species seen in several runs', flush=True)
    if a.per_world:                                                  # a sample: the largest bodies of each world
        by_world = {}
        for path in tried:
            entry = json.loads(path.read_text(encoding='utf-8'))
            cells = int((np.load(tmp / entry['corps'], allow_pickle=False)['corps'].sum(axis=0) > 0).sum())
            by_world.setdefault(entry['origine'].get('dossier'), []).append((cells, path))
        tried = [p for group in by_world.values() for _, p in sorted(group, key=lambda x: -x[0])[:a.per_world]]
        print(len(tried), f'kept, at most {a.per_world} a world', flush=True)
    rows = []
    (tmp / 'images').mkdir()
    for i, path in enumerate(tried):
        entry = json.loads(path.read_text(encoding='utf-8'))
        body = np.load(tmp / entry['corps'], allow_pickle=False)['corps']
        stem = path.stem
        try:
            r = run(entry, body, a.steps, tmp / 'images' / f'{stem}.png')
        except Exception as ex:
            r = dict(erreur=f'{type(ex).__name__}: {ex}')
        row = dict(fichier=path.name, nom=entry['nom'], genre=entry['genre'], monde=entry['origine'].get('monde'),
                   physique=entry['empreinte'], **r)
        rows.append(row)
        print(i + 1, len(tried), entry['nom'], {k: row.get(k) for k in ('etat', 'regne', 'corps', 'deplacement', 'battement', 'erreur')}, flush=True)
    good = [r for r in rows if 'erreur' not in r]
    pick = good
    if a.pick and len(good) > a.pick:
        chosen, rest = [], sorted(good, key=lambda r: -r['cases'])
        for key in ('etat', 'regne', 'monde'):                       # every kind found, then the largest bodies
            for value in sorted({r[key] for r in good}):
                r = next((x for x in rest if x[key] == value and x not in chosen), None)
                if r is not None and len(chosen) < a.pick:
                    chosen.append(r)
        for r in rest:
            if len(chosen) >= a.pick:
                break
            if r not in chosen:
                chosen.append(r)
        pick = chosen
    seen_names, kept = set(), []
    for r in pick:                                                    # the same species from another run of the same physics
        if (r['nom'], r['monde']) in seen_names:
            r['note'] = (f"the same species as one already kept from {r['monde']}, from another run "
                         f"(cube of {r.get('cote')}): left out")
            continue
        seen_names.add((r['nom'], r['monde']))
        kept.append(r)
    pick = kept
    out.mkdir(parents=True)
    (out / 'images').mkdir()
    for r in pick:
        entry = json.loads((tmp / r['fichier']).read_text(encoding='utf-8'))
        name, body = plain(r['fichier']), plain(entry['corps'])
        shutil.copyfile(tmp / entry['corps'], out / body)
        entry['corps'] = body
        entry['origine']['dossier'] = plain(entry['origine']['dossier'])
        (out / name).write_text(json.dumps(entry, ensure_ascii=False, indent=1), encoding='utf-8')
        shutil.copyfile(tmp / 'images' / (Path(r['fichier']).stem + '.png'), out / 'images' / (Path(name).stem + '.png'))
        r['dans_la_banque'] = True
    for r in rows:
        r.setdefault('dans_la_banque', False)
        r['fichier'] = plain(r['fichier'])
    meta = dict(format='primordial-banque-exemple/1', especes_essayees=len(rows), especes_gardees=len(pick),
                boite=dict(substrat='nu', milieu='sans', graine=1, pas=a.steps, murs='fermes'), lignes=rows,
                mots=dict(etat=WORDS, regne=KINGDOMS))
    (out / 'catalogue.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')
    keys = ['nom', 'genre', 'monde', 'physique', 'regne', 'etat', 'corps', 'cases', 'matiere', 'deplacement', 'battement',
            'cote', 'pas', 'dans_la_banque', 'fichier', 'note', 'erreur']
    with open(out / 'catalogue.csv', 'w', newline='', encoding='utf-8') as f:
        wr = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore')
        wr.writeheader()
        for r in rows:
            wr.writerow(r)
    (out / 'LISEZ_MOI.md').write_text(README.format(kept=len(pick), tried=len(rows), steps=a.steps), encoding='utf-8')
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out).as_posix()}"
             for p in sorted(out.rglob('*')) if p.is_file()]
    (out / 'EMPREINTES.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(out, len(pick), 'kept of', len(rows))


if __name__ == '__main__':
    main()
