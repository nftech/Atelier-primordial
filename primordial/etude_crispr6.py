"""Study 6 (PROTOCOLE_RECHERCHE_6.md): does CRISPR raise diversity beyond the new rules it makes?
Each start is played four times: S without CRISPR, C with CRISPR, M CRISPR without `ajout` repairs (no rule is born),
T the control (`temoin_ajouts.py`): as many insertions as C made, at the same steps, on as many cells, without guides
and without `modele` repairs.
The worlds and the measures are those of studies 4 and 5 (`etude_crispr.py`, `measures` unchanged).

  python -m primordial.etude_crispr6 plan   FOLDER   draw the seeds and the codes, write the sealed key
  python -m primordial.etude_crispr6 sceau  FOLDER   SCEAU.txt: SHA-256 of the protocol, the scripts and the key
  python -m primordial.etude_crispr6 run    FOLDER   every world not yet done (S and C first, then T); resumes
  python -m primordial.etude_crispr6 measure FOLDER  the measures from runs/ only, frozen, their SHA-256 noted
  python -m primordial.etude_crispr6 ouvrir FOLDER   check both fingerprints, open the key, the tests, the verdict
  python -m primordial etude6                        all of it, in Documents/Atelier primordial/etude6 (ETUDE_6.cmd)

Nothing in runs/ names the condition; the console prints "world k of 72", never a code. What names the condition
(the key, C's schedules, T's counts, the timings) stays in sealed/.
"""
import hashlib
import json
import sys
import time
import traceback
from pathlib import Path

import numpy as np

from . import etude_crispr as E

MASTER_SEED = 20261207
PHYSICS = list(E.PHYSICS)
SEEDS_PER_PHYSICS = 2
ARMS = ('S', 'C', 'M', 'T')
CRISPR_OF = {'C': {}, 'M': {'ajout': 0.}}             # M: the same CRISPR, no `ajout` repair (no rule is born)
CONFIRM = (('C1', 'C', 'S'), ('C2', 'C', 'T'), ('C3', 'M', 'S'))   # the three confirmatory tests (Holm), on diversity
SECONDARY = (('diversite', 'T', 'S'), ('diversite', 'C', 'M'), ('regles', 'C', 'T'), ('lignees', 'C', 'T'),
             ('dominance', 'C', 'T'), ('regles', 'M', 'S'), ('lignees', 'M', 'S'), ('dominance', 'M', 'S'))
ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ('PROTOCOLE_RECHERCHE_6.md', 'primordial/etude_crispr6.py', 'primordial/temoin_ajouts.py',
           'primordial/etude_crispr.py', 'primordial/immunite.py', 'primordial/univers3d.py')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def earlier_seeds():
    """The seeds of studies 4 and 5, drawn again exactly as their plans drew them."""
    rng = np.random.default_rng(20261203)                                    # study 4: 9 physics x 2
    out = {int(rng.integers(2 ** 31)) for _ in range(9 * 2)}
    rng = np.random.default_rng(20261205)                                    # study 5: 6 open x 2, then 3 closed x 6
    out |= {int(rng.integers(2 ** 31)) for _ in range(6 * 2 + 3 * 6)}
    return out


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
    codes = [f'X{i:02d}' for i in rng.permutation(len(runs))]
    key = dict(zip(codes, runs))
    text = json.dumps(dict(format='etude6-cle/1', taille=E.SIZE, pas=E.STEPS, cle=dict(sorted(key.items()))), indent=1)
    (folder / 'sealed').mkdir()
    with open(folder / 'sealed' / 'cle.json', 'x', encoding='utf-8') as f:
        f.write(text)
    with open(folder / 'codes.txt', 'x', encoding='utf-8') as f:
        f.write('\n'.join(sorted(key)) + '\n')
    print(f'Plan : {len(key)} mondes. Empreinte de la clé : {hashlib.sha256(text.encode("utf-8")).hexdigest()}', flush=True)


def seal(folder, root=ROOT):
    """SCEAU.txt, before the first world: the fingerprints of the protocol, the scripts and the key."""
    folder = Path(folder)
    lines = [f'{sha256(Path(root) / s)}  {s}' for s in SCRIPTS]
    lines.append(f'{sha256(folder / "sealed" / "cle.json")}  sealed/cle.json')
    with open(folder / 'SCEAU.txt', 'x', encoding='utf-8') as f:
        f.write(f'Étude n° 6, scellée le {time.strftime("%Y-%m-%d %H:%M:%S")}, avant le premier monde.\n'
                + '\n'.join(lines) + '\n')
    print('Sceau écrit :', folder / 'SCEAU.txt', flush=True)


def sealed_sha(folder, name):
    """The fingerprint SCEAU.txt (or SCEAU_MESURES.txt) holds for a file."""
    for line in (Path(folder) / ('SCEAU_MESURES.txt' if name == 'mesures.json' else 'SCEAU.txt')).read_text(encoding='utf-8').splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == name:
            return parts[0]
    raise SystemExit(f'{name} is not in the seal')


def write_new(path, text):
    """Create a file; a run that stopped half-way may have written it already: then it must be the same."""
    path = Path(path)
    if path.exists():
        if path.read_text(encoding='utf-8') != text:
            raise SystemExit(f'{path} exists and differs: nothing is written over it')
        return
    with open(path, 'x', encoding='utf-8') as f:
        f.write(text)


def play(u, crispr_events=None):
    """Study 4's loop, unchanged: every SAMPLE steps the shares of the rules, every LOOK steps the bodies."""
    from . import corps
    m0 = u.total()
    b = corps.Bodies(every=E.LOOK)
    ticks, shares, btick, bcount, lasting, rejoined, divisions = [], [], [], [], [], [], []
    for step in range(E.STEPS + 1):
        if step % E.SAMPLE == 0:
            ticks.append(u.tick)
            shares.append(u.shares().copy())
        if step % E.LOOK == 0:
            b.look(u)
            btick.append(u.tick)
            bcount.append(b.count)
            lasting.append(b.lasting)
            rejoined.append(b.rejoined)
            divisions.append(b.divisions)
        if step < E.STEPS:
            u.step()
    S = np.zeros((len(shares), len(u.P)))
    for i, x in enumerate(shares):
        S[i, :len(x)] = x
    return dict(ticks=np.array(ticks), shares=S, parent=np.array(u.parent), btick=np.array(btick),
                bodies=np.array(bcount), lasting=np.array(lasting), rejoined=np.array(rejoined),
                divisions=np.array(divisions), drift=np.float64(abs(u.total() / m0 - 1)))


def order(key):
    """S, C and M first, by code, then T (a control needs its C world's schedule)."""
    return sorted(c for c in key if key[c]['bras'] != 'T') + sorted(c for c in key if key[c]['bras'] == 'T')


def run(folder):
    from . import univers3d as U, temoin_ajouts
    from .app import vivant                       # the presets as the live window loads them (no window is opened)
    folder = Path(folder)
    if not (folder / 'SCEAU.txt').exists():
        raise SystemExit('No SCEAU.txt: seal the study before the first world (sceau).')
    key = json.loads((folder / 'sealed' / 'cle.json').read_text(encoding='utf-8'))['cle']
    c_of = {r['depart']: code for code, r in key.items() if r['bras'] == 'C'}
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
            s = dict(presets[r['physique']][1], seed=r['graine'], crispr=CRISPR_OF.get(r['bras']))
            u = U.Universe(s, n=E.SIZE)
            if r['bras'] == 'T':
                c = c_of[r['depart']]
                if (folder / 'sealed' / f'{c}_plante.txt').exists():
                    raise RuntimeError('le monde C de ce départ a planté : pas de relevé')
                plan_c = json.loads((folder / 'sealed' / f'{c}_ajouts.json').read_text(encoding='utf-8'))['ajouts']
                u.crispr = temoin_ajouts.Insertions(plan_c, seed=r['graine'])
            z = play(u)
            if r['bras'] in CRISPR_OF:
                write_new(folder / 'sealed' / f'{code}_crispr.json', json.dumps(u.crispr.record(u)))
            if r['bras'] == 'C':
                write_new(folder / 'sealed' / f'{code}_ajouts.json',
                          json.dumps(dict(ajouts=temoin_ajouts.schedule_of(u.crispr.events))))
            elif r['bras'] == 'T':
                write_new(folder / 'sealed' / f'{code}_temoin.json', json.dumps(u.crispr.record(u)))
            out.mkdir(parents=True, exist_ok=True)
            part = out / 'serie.part.npz'
            part.unlink(missing_ok=True)
            with open(part, 'xb') as f:
                np.savez_compressed(f, **z)
            part.rename(out / 'serie.npz')
        except Exception:
            write_new(folder / 'sealed' / f'{code}_plante.txt', traceback.format_exc())
            print('Un monde a planté (le détail est dans sealed/). On continue.', flush=True)
            continue
        dt = time.time() - t0
        times.append(dt)
        done += 1
        with open(folder / 'sealed' / 'temps.txt', 'a', encoding='utf-8') as f:
            f.write(f'{code} {dt:.0f} s\n')
        left = (len(todo) - done) * float(np.mean(times))
        print(f'Monde {done} sur {len(todo)} fait ({dt:.0f} s). Reste environ {left / 60:.0f} min.', flush=True)
    return done


def measure(folder):
    """From runs/ only (this function never opens sealed/ but to skip a world that crashed)."""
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
                rows[code] = E.measures(z)
    with open(folder / 'mesures.json', 'x', encoding='utf-8') as f:
        json.dump(rows, f, indent=1)
    sha = sha256(folder / 'mesures.json')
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


def holm(ps):
    order_ = sorted(range(len(ps)), key=lambda i: ps[i])
    out, worst = [0.] * len(ps), 0.
    for rank, i in enumerate(order_):
        worst = max(worst, min(1., (len(ps) - rank) * ps[i]))
        out[i] = worst
    return out


def verdict(c1, c2, c3):
    """What the protocol said, before any world, it would say."""
    held = lambda t: t['p_holm'] < .05 and t['difference_moyenne'] > 0
    if not held(c1):
        return ("C1 non tenu : l'effet de CRISPR sur la diversité n'est pas répliqué une troisième fois. "
                "C2 et C3 sont rapportés sans être interprétés.")
    if held(c2) and held(c3):
        return ("C1 et C2 tenus, C3 à la hausse : CRISPR monte la diversité au-delà des règles qu'il fait naître, et "
                "même sans en faire naître aucune. L'effet tient à la défense ciblée ou à la conquête.")
    if held(c2):
        return ("C1 et C2 tenus, C3 pas à la hausse : CRISPR fait mieux que des naissances au hasard, mais pas sans "
                "naissances. Ce qui compte, c'est la combinaison : des naissances là où CRISPR coupe.")
    if held(c3):
        return ("C1 tenu, C2 non tenu, C3 à la hausse : les naissances suffisent à expliquer le niveau de C, mais CRISPR "
                "sans naissances monte aussi la diversité : deux chemins mènent au même effet.")
    return ("C1 tenu, C2 non tenu, C3 pas à la hausse : l'effet de CRISPR s'explique, au moins en grande partie, par "
            "les nouvelles règles qu'il fait naître. L'article sera corrigé dans ce sens.")


def ouvrir(folder):
    folder = Path(folder)
    sha = sha256(folder / 'sealed' / 'cle.json')
    if sha != sealed_sha(folder, 'sealed/cle.json'):
        raise SystemExit(f'La clé a changé depuis le sceau : {sha}')
    msha = sha256(folder / 'mesures.json')
    if msha != sealed_sha(folder, 'mesures.json'):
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
    for name, first, second in CONFIRM:
        report['confirmatoire'][name] = test(trip, 'diversite', first, second)
    for (name, *_), a in zip(CONFIRM, holm([report['confirmatoire'][n]['p'] for n, *_ in CONFIRM])):
        report['confirmatoire'][name]['p_holm'] = a
    report['verdict'] = verdict(*(report['confirmatoire'][n] for n, *_ in CONFIRM))
    report['secondaire'] = {f'{n}_{a}-{b}': test(trip, n, a, b) for n, a, b in SECONDARY}
    check = []
    for k, g in whole.items():
        c, t = g['codes']['C'], g['codes']['T']
        plan_c = json.loads((folder / 'sealed' / f'{c}_ajouts.json').read_text(encoding='utf-8'))['ajouts']
        rec_t = json.loads((folder / 'sealed' / f'{t}_temoin.json').read_text(encoding='utf-8'))['comptes']
        rec_m = json.loads((folder / 'sealed' / f'{g["codes"]["M"]}_crispr.json').read_text(encoding='utf-8'))['comptes']
        check.append(dict(depart=int(k), physique=g['physique'], coupes_M=rec_m['coupes'], conquetes_M=rec_m['modele'],
                          ajouts_M=rec_m['ajout'], ajouts_C=len(plan_c), cases_C=int(sum(n for _, n in plan_c)),
                          ajouts_T=rec_t['ajouts_faits'], cases_T=rec_t['cases_faites'], regles_nees_T=rec_t['regles_nees'],
                          ajouts_manques_T=rec_t['ajouts_manques'], regles_apparues_C=m[c]['regles_apparues'],
                          regles_apparues_T=m[t]['regles_apparues'], regles_apparues_S=m[g['codes']['S']]['regles_apparues'],
                          regles_apparues_M=m[g['codes']['M']]['regles_apparues'],
                          part_des_cases=(rec_t['cases_faites'] / int(sum(n for _, n in plan_c)) if plan_c else 1.)))
    report['controle_des_bras'] = check
    report['departs_sous_90_pourcent'] = [c['depart'] for c in check if c['part_des_cases'] < .9]
    report['bras_M_avec_ajouts'] = [c['depart'] for c in check if c['ajouts_M']]
    report['par_depart'] = {int(k): dict(physique=g['physique'], codes=g['codes'],
                                          mesures={a: m[g['codes'][a]] for a in ARMS}) for k, g in whole.items()}
    with open(folder / 'resultats.json', 'x', encoding='utf-8') as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    lines = ['# Étude n° 6 : résultats', '', f'Clé vérifiée ({sha[:12]}…), mesures vérifiées ({msha[:12]}…). '
             f'{len(trip)} départs' + (f', retirés : {report["retires"]}' if report['retires'] else '') + '.', '']
    for name, first, second in CONFIRM:
        t = report['confirmatoire'][name]
        lines.append(f'- **{name}** (diversité, {first} − {second}) : {t["moyenne_second"]:.2f} → {t["moyenne_premier"]:.2f}, '
                     f'plus haute dans {t["plus"]} départs sur {t["departs"]}, p = {t["p"]:.4g}, p corrigé = {t["p_holm"]:.4g}')
    lines += ['', f'**Verdict, tel qu\'écrit d\'avance** : {report["verdict"]}', '', 'Secondaires (sans décider) :']
    for n, t in report['secondaire'].items():
        lines.append(f'- {n} : {t["moyenne_second"]:.3g} → {t["moyenne_premier"]:.3g}, {t["plus"]} plus / {t["moins"]} moins, p = {t["p"]:.4g}')
    lines += ['', f'Contrôle du témoin : départs sous 90 % des cases prévues : {report["departs_sous_90_pourcent"] or "aucun"}. '
              f'Bras M avec des ajouts (ne devrait jamais arriver) : {report["bras_M_avec_ajouts"] or "aucun"}.',
              '', 'Une taille, une durée, des réglages. Rien n\'est déclaré vivant.']
    with open(folder / 'RESULTATS_ETUDE_6.md', 'x', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines), flush=True)
    return report


def tout(folder):
    """ETUDE_6.cmd: plan and seal if not yet done, run what is left, then freeze the measures (their fingerprint is
    written down) and only then open the key. Stopped half-way, it starts again where it was."""
    folder = Path(folder)
    if not (folder / 'sealed' / 'cle.json').exists():
        plan(folder)
    if not (folder / 'SCEAU.txt').exists():
        seal(folder)
    run(folder)
    if not (folder / 'mesures.json').exists():
        measure(folder)
    if not (folder / 'resultats.json').exists():
        ouvrir(folder)
    print(f'\nFini. Les résultats sont dans {folder / "RESULTATS_ETUDE_6.md"}', flush=True)


if __name__ == '__main__':
    what, folder = sys.argv[1], sys.argv[2]
    dict(plan=plan, sceau=seal, run=run, measure=measure, ouvrir=ouvrir, tout=tout)[what](folder)
