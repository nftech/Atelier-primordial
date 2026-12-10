"""Study 8 (PROTOCOLE_RECHERCHE_8.md, DRAFT open for comment): do fungi that pass food along their body help the
dark half of a lit world, beyond the same capacity to move food spread evenly?

The owner: fungi "transit nutrients" and "thrive on the survival as a whole". Three arms from each start:
S fungi as they are (they recycle, they move nothing), N fungi with transit (lumiere.transit), T no fungal path:
the same capacity to move food as the paired N world had at each step, spread evenly (the lesson of study 6: match
the side effect). The worlds: the nine kept physics, plants + fungi + eaters, light through the whole high face of
the first axis, that axis closed by walls so the low half is really the dark half.

  python -m primordial.etude_transit8 plan|sceau|run|measure|ouvrir FOLDER
  python -m primordial etude8          all of it, in Documents/Atelier primordial/etude8 (ETUDE_8.cmd)

Same seals as study 6: SCEAU.txt before the first world, measures frozen and fingerprinted before the key opens.
Everything here is a PROPOSAL until the protocol is sealed: nothing below has been run on a real world.
"""
import hashlib
import json
import sys
import time
import traceback
from pathlib import Path

import numpy as np

from . import etude_crispr as E
from . import etude_crispr6 as G

MASTER_SEED = 20261208
PHYSICS = list(E.PHYSICS)
SEEDS_PER_PHYSICS = 2
SIZE, STEPS, SAMPLE = E.SIZE, E.STEPS, E.SAMPLE
ARMS = ('S', 'N', 'T')
ROUNDS = 4                                                         # transit rounds per step (PROPOSAL)
CONFIRM = (('C1', 'matiere_sombre', 'N', 'S'), ('C2', 'matiere_sombre', 'N', 'T'), ('C3', 'diversite', 'N', 'T'))
SECONDARY = (('nourriture_sombre', 'N', 'S'), ('nourriture_sombre', 'N', 'T'), ('matiere_totale', 'N', 'S'),
             ('matiere_totale', 'N', 'T'), ('regnes_presents', 'N', 'S'), ('regnes_presents', 'N', 'T'),
             ('part_champignons', 'N', 'S'), ('part_plantes', 'N', 'S'), ('matiere_sombre', 'T', 'S'))
ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ('PROTOCOLE_RECHERCHE_8.md', 'primordial/etude_transit8.py', 'primordial/lumiere.py', 'primordial/regnes.py',
           'primordial/etude_crispr.py', 'primordial/univers3d.py')
KINGDOM_KEYS = ('plante', 'champignon', 'mangeur', 'plante+champignon')


def earlier_seeds():
    """The seeds of studies 4, 5 and 6, drawn again exactly as their plans drew them."""
    old = G.earlier_seeds()
    rng, six = np.random.default_rng(G.MASTER_SEED), []
    for _ in G.PHYSICS:
        for _ in range(G.SEEDS_PER_PHYSICS):
            g = int(rng.integers(2 ** 31))
            while g in old or g in six:
                g = int(rng.integers(2 ** 31))
            six.append(g)
    return old | set(six)


def plan(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(MASTER_SEED)
    old, worlds = earlier_seeds(), []
    for p in PHYSICS:
        for _ in range(SEEDS_PER_PHYSICS):
            g = int(rng.integers(2 ** 31))
            while g in old or any(w['graine'] == g for w in worlds):
                g = int(rng.integers(2 ** 31))
            worlds.append(dict(physique=p, graine=g))
    runs = [dict(w, depart=i, bras=a) for i, w in enumerate(worlds) for a in ARMS]
    codes = [f'Y{i:02d}' for i in rng.permutation(len(runs))]
    key = dict(zip(codes, runs))
    text = json.dumps(dict(format='etude8-cle/1', taille=SIZE, pas=STEPS, cle=dict(sorted(key.items()))), indent=1)
    (folder / 'sealed').mkdir()
    with open(folder / 'sealed' / 'cle.json', 'x', encoding='utf-8', newline='\n') as f:
        f.write(text)
    with open(folder / 'codes.txt', 'x', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(sorted(key)) + '\n')
    print(f'Plan : {len(key)} mondes. Empreinte de la clé : {G.sha256(folder / "sealed" / "cle.json")}', flush=True)


def seal(folder, root=ROOT):
    folder = Path(folder)
    lines = [f'{G.sha256(Path(root) / s)}  {s}' for s in SCRIPTS]
    lines.append(f'{G.sha256(folder / "sealed" / "cle.json")}  sealed/cle.json')
    with open(folder / 'SCEAU.txt', 'x', encoding='utf-8') as f:
        f.write(f'Étude n° 8, scellée le {time.strftime("%Y-%m-%d %H:%M:%S")}, avant le premier monde.\n' + '\n'.join(lines) + '\n')
    print('Sceau écrit :', folder / 'SCEAU.txt', flush=True)


def settings_for(preset, seed, arm, capacities=None, n=SIZE):
    """The world of one arm: a garden of the three kingdoms under light from the high face of the first axis, that
    axis closed. S: no transit. N: transit along fungi. T: the capacity of the paired N world, spread evenly."""
    from . import regnes
    s = dict(regnes.ecosystem(preset, regnes.KINGDOMS, n, seed), murs=(1, 0, 0))
    if arm == 'N':
        s['champignons'] = dict(s['champignons'], transit=dict(tours=ROUNDS))
    elif arm == 'T':
        s['champignons'] = dict(s['champignons'], transit=dict(tours=ROUNDS, temoin='uniforme', capacites=list(capacities)))
    return s


def kingdom_shares(u):
    """The share of the living matter held by each kingdom: plant, fungus, eater, both plant and fungus."""
    from . import regnes
    shares = np.asarray(u.shares(), float)
    out = dict.fromkeys(KINGDOM_KEYS, 0.)
    for i, k in enumerate(regnes.of(u.P, u.Q)[:len(shares)]):
        out['+'.join(k)] += float(shares[i])
    return [out[k] for k in KINGDOM_KEYS]


def play(u):
    """Every SAMPLE steps: the shares of the rules and of the kingdoms, living matter and food in the dark half (the
    low half of the first axis) and in the lit half, and what transit has moved so far."""
    half = u.n // 2
    alive0 = float(u.A.sum())
    rows = dict(ticks=[], shares=[], regnes=[], matiere_sombre=[], matiere_claire=[], nourriture_sombre=[],
                nourriture_claire=[], deplace=[], traverse=[])
    for step in range(STEPS + 1):
        if step % SAMPLE == 0:
            rows['ticks'].append(u.tick)
            rows['shares'].append(np.asarray(u.shares(), float).copy())
            rows['regnes'].append(kingdom_shares(u))
            rows['matiere_sombre'].append(float(u.A[:, :half].sum()))
            rows['matiere_claire'].append(float(u.A[:, half:].sum()))
            rows['nourriture_sombre'].append(float(u.F[:half].sum()))
            rows['nourriture_claire'].append(float(u.F[half:].sum()))
            rows['deplace'].append(float(getattr(u, 'transit_moved', 0.)))
            rows['traverse'].append(float(getattr(u, 'transit_across', 0.)))
        if step < STEPS:
            u.step()
    S = np.zeros((len(rows['shares']), len(u.P)))
    for i, x in enumerate(rows['shares']):
        S[i, :len(x)] = x
    ledger = u.total() - getattr(u, 'light_in', 0.) + getattr(u, 'heat_out', 0.)
    z = {k: np.array(v) for k, v in rows.items() if k != 'shares'}
    z.update(shares=S, parent=np.array(u.parent), depart=np.float64(alive0),
             capacite=np.array(getattr(u, 'transit_capacity', []), float), compte=np.float64(ledger))
    return z


def order(key):
    """S and N first, by code, then T (a control needs the capacities of its N world)."""
    return sorted(c for c in key if key[c]['bras'] != 'T') + sorted(c for c in key if key[c]['bras'] == 'T')


def run(folder, size=None):
    from . import univers3d as U
    from .app import vivant                       # the presets as the live window loads them (no window is opened)
    folder = Path(folder)
    if not (folder / 'SCEAU.txt').exists():
        raise SystemExit('No SCEAU.txt: seal the study before the first world (sceau).')
    key = json.loads((folder / 'sealed' / 'cle.json').read_text(encoding='utf-8'))['cle']
    n_of = {r['depart']: code for code, r in key.items() if r['bras'] == 'N'}
    presets = vivant.presets()
    todo = order(key)
    done = sum((folder / 'runs' / c / 'serie.npz').exists() for c in todo)
    times = []
    for code in todo:
        out = folder / 'runs' / code
        if (out / 'serie.npz').exists() or (folder / 'sealed' / f'{code}_plante.txt').exists():
            continue
        r = key[code]
        t0 = time.time()
        try:
            caps = None
            if r['bras'] == 'T':
                p = folder / 'sealed' / f'{n_of[r["depart"]]}_capacites.json'
                if not p.exists():
                    raise RuntimeError('le monde N de ce départ a planté : pas de capacités')
                caps = json.loads(p.read_text(encoding='utf-8'))['capacites']
            u = U.Universe(settings_for(presets[r['physique']][1], r['graine'], r['bras'], caps, size or SIZE), n=size or SIZE)
            z = play(u)
            if r['bras'] == 'N':                                  # kept sealed: its file name would give the arm away
                G.write_new(folder / 'sealed' / f'{code}_capacites.json', json.dumps(dict(capacites=[float(c) for c in z['capacite']])))
            out.mkdir(parents=True, exist_ok=True)
            part = out / 'serie.part.npz'
            part.unlink(missing_ok=True)
            with open(part, 'xb') as f:
                np.savez_compressed(f, **{k: v for k, v in z.items() if k != 'capacite'})
            part.rename(out / 'serie.npz')
        except Exception:
            G.write_new(folder / 'sealed' / f'{code}_plante.txt', traceback.format_exc())
            print('Un monde a planté (le détail est dans sealed/). On continue.', flush=True)
            continue
        dt = time.time() - t0
        times.append(dt)
        done += 1
        with open(folder / 'sealed' / 'temps.txt', 'a', encoding='utf-8') as f:
            f.write(f'{code} {dt:.0f} s\n')
        print(f'Monde {done} sur {len(todo)} fait ({dt:.0f} s). Reste environ {(len(todo) - done) * float(np.mean(times)) / 60:.0f} min.', flush=True)
    return done


def measures(z):
    """One world's numbers, from its coded file only. Averages run over the second half (steps 400 to 800)."""
    half = z['ticks'] >= STEPS // 2
    S = z['shares']
    p = np.where(S > 0, S, 1)
    effective = np.exp(-(S * np.log(p)).sum(axis=1))
    start = float(z['depart'])
    K = z['regnes']
    return dict(matiere_sombre=float(z['matiere_sombre'][half].mean() / start),
                matiere_totale=float((z['matiere_sombre'] + z['matiere_claire'])[half].mean() / start),
                nourriture_sombre=float(z['nourriture_sombre'][half].mean() / start),
                diversite=float(effective[half].mean()),
                regnes_presents=float((K[half] >= E.SHARE).sum(axis=1).mean()),
                part_plantes=float(K[half, 0].mean()), part_champignons=float(K[half, 1].mean()),
                deplace=float(z['deplace'][-1] / start), traverse=float(z['traverse'][-1] / start),
                regles_apparues=int(S.shape[1]), compte=float(z['compte']))


def measure(folder):
    folder = Path(folder)
    codes = (folder / 'codes.txt').read_text(encoding='utf-8').split()
    missing = [c for c in codes if not (folder / 'runs' / c / 'serie.npz').exists()
               and not (folder / 'sealed' / f'{c}_plante.txt').exists()]
    if missing:
        raise SystemExit(f'{len(missing)} mondes ne sont pas encore faits : relance les passages.')
    rows = {}
    for code in codes:
        p = folder / 'runs' / code / 'serie.npz'
        if p.exists():
            with np.load(p, allow_pickle=False) as z:
                rows[code] = measures(z)
    with open(folder / 'mesures.json', 'x', encoding='utf-8', newline='\n') as f:
        json.dump(rows, f, indent=1)
    sha = G.sha256(folder / 'mesures.json')
    with open(folder / 'SCEAU_MESURES.txt', 'x', encoding='utf-8') as f:
        f.write(f'Mesures figées le {time.strftime("%Y-%m-%d %H:%M:%S")}, avant d\'ouvrir la clé.\n{sha}  mesures.json\n')
    print(f'{len(rows)} mondes mesurés. Empreinte de mesures.json : {sha}', flush=True)


def test(starts, name, first, second):
    d = np.array([t[first][name] - t[second][name] for t in starts], float)
    return dict(mesure=name, comparaison=f'{first} - {second}', departs=len(d),
                moyenne_premier=float(np.mean([t[first][name] for t in starts])),
                moyenne_second=float(np.mean([t[second][name] for t in starts])),
                difference_moyenne=float(d.mean()), difference_mediane=float(np.median(d)),
                plus=int((d > 0).sum()), moins=int((d < 0).sum()), egales=int((d == 0).sum()), p=E.sign_flip(d))


def verdict(c1, c2, c3):
    """What the protocol said, before any world, it would say."""
    held = lambda t: t['p_holm'] < .05 and t['difference_moyenne'] > 0
    if not held(c1):
        return ("C1 non tenu : des champignons qui font passer la nourriture n'augmentent pas la matière vivante de "
                "la moitié sombre. C2 et C3 sont rapportés sans être interprétés.")
    if held(c2):
        if c3['p_holm'] < .05:
            third = 'C3 : la diversité change aussi (' + ('hausse' if c3['difference_moyenne'] > 0 else 'baisse') + ').'
        else:
            third = 'C3 : pas de changement de diversité établi.'
        return ("C1 et C2 tenus : le passage de nourriture le long des champignons aide la moitié sombre, et plus que la "
                "même capacité répartie partout. Le chemin compte, pas seulement la quantité. " + third)
    return ("C1 tenu, C2 non tenu : faire passer la nourriture aide la moitié sombre, mais pas plus le long des "
            "champignons que partout. Ce qui aide, c'est le transport, pas le réseau.")


def ouvrir(folder):
    folder = Path(folder)
    sha = G.sha256(folder / 'sealed' / 'cle.json')
    if sha != G.sealed_sha(folder, 'sealed/cle.json'):
        raise SystemExit(f'La clé a changé depuis le sceau : {sha}')
    msha = G.sha256(folder / 'mesures.json')
    if msha != G.sealed_sha(folder, 'mesures.json'):
        raise SystemExit(f'Les mesures ont changé depuis leur empreinte : {msha}')
    key = json.loads((folder / 'sealed' / 'cle.json').read_text(encoding='utf-8'))['cle']
    m = json.loads((folder / 'mesures.json').read_text(encoding='utf-8'))
    groups = {}
    for code, r in key.items():
        g = groups.setdefault(r['depart'], dict(physique=r['physique'], graine=r['graine'], codes={}))
        g['codes'][r['bras']] = code
    whole = {k: g for k, g in sorted(groups.items()) if all(g['codes'][a] in m for a in ARMS)}
    trip = [{a: m[g['codes'][a]] for a in ARMS} for g in whole.values()]
    report = dict(cle_sha256=sha, mesures_sha256=msha, departs=len(trip),
                  retires=sorted(int(k) for k in groups if k not in whole), confirmatoire={})
    for name, measure_, first, second in CONFIRM:
        report['confirmatoire'][name] = test(trip, measure_, first, second)
    for (name, *_), a in zip(CONFIRM, G.holm([report['confirmatoire'][n]['p'] for n, *_ in CONFIRM])):
        report['confirmatoire'][name]['p_holm'] = a
    report['verdict'] = verdict(*(report['confirmatoire'][n] for n, *_ in CONFIRM))
    report['secondaire'] = {f'{n}_{a}-{b}': test(trip, n, a, b) for n, a, b in SECONDARY}
    report['controle_des_bras'] = [dict(depart=int(k), physique=g['physique'],
                                        deplace={a: m[g['codes'][a]]['deplace'] for a in ARMS},
                                        traverse={a: m[g['codes'][a]]['traverse'] for a in ARMS},
                                        compte={a: m[g['codes'][a]]['compte'] for a in ARMS}) for k, g in whole.items()]
    report['bras_S_avec_transit'] = [c['depart'] for c in report['controle_des_bras'] if c['deplace']['S']]
    report['par_depart'] = {int(k): dict(physique=g['physique'], codes=g['codes'],
                                          mesures={a: m[g['codes'][a]] for a in ARMS}) for k, g in whole.items()}
    with open(folder / 'resultats.json', 'x', encoding='utf-8') as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    lines = ['# Étude n° 8 : résultats', '', f'Clé vérifiée ({sha[:12]}…), mesures vérifiées ({msha[:12]}…). '
             f'{len(trip)} départs' + (f', retirés : {report["retires"]}' if report['retires'] else '') + '.', '']
    for name, measure_, first, second in CONFIRM:
        t = report['confirmatoire'][name]
        lines.append(f'- **{name}** ({measure_}, {first} − {second}) : {t["moyenne_second"]:.4g} → {t["moyenne_premier"]:.4g}, '
                     f'plus haute dans {t["plus"]} départs sur {t["departs"]}, p = {t["p"]:.4g}, p corrigé = {t["p_holm"]:.4g}')
    lines += ['', f'**Verdict, tel qu\'écrit d\'avance** : {report["verdict"]}', '', 'Secondaires (sans décider) :']
    for n, t in report['secondaire'].items():
        lines.append(f'- {n} : {t["moyenne_second"]:.4g} → {t["moyenne_premier"]:.4g}, {t["plus"]} plus / {t["moins"]} moins, p = {t["p"]:.4g}')
    moved = {a: float(np.mean([c['deplace'][a] for c in report['controle_des_bras']])) for a in ARMS}
    lines += ['', f'Contrôle des bras : nourriture déplacée par le passage, en parts de la matière de départ : '
              f'S {moved["S"]:.3g}, N {moved["N"]:.3g}, T {moved["T"]:.3g}. '
              f'Bras S avec du passage (ne devrait jamais arriver) : {report["bras_S_avec_transit"] or "aucun"}.',
              '', 'Une taille, une durée, des réglages. Rien n\'est déclaré vivant.']
    with open(folder / 'RESULTATS_ETUDE_8.md', 'x', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines), flush=True)
    return report


def tout(folder):
    """ETUDE_8.cmd: plan and seal if not yet done, run what is left, freeze the measures, then open the key."""
    folder = Path(folder)
    if not (ROOT / 'PROTOCOLE_RECHERCHE_8.md').exists():
        raise SystemExit("Pas de PROTOCOLE_RECHERCHE_8.md : l'étude 8 n'est pas encore écrite et scellable.")
    if not (folder / 'sealed' / 'cle.json').exists():
        plan(folder)
    if not (folder / 'SCEAU.txt').exists():
        seal(folder)
    run(folder)
    if not (folder / 'mesures.json').exists():
        measure(folder)
    if not (folder / 'resultats.json').exists():
        ouvrir(folder)
    print(f'\nFini. Les résultats sont dans {folder / "RESULTATS_ETUDE_8.md"}', flush=True)


if __name__ == '__main__':
    what, where = sys.argv[1], Path(sys.argv[2])
    dict(plan=plan, sceau=seal, run=run, measure=measure, ouvrir=ouvrir, tout=tout)[what](where)
