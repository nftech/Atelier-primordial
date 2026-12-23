"""Glider tournaments (1.24.0 beta, PROPOSAL): share a glider as small data, check it the same way for everyone, and
keep who found what, and when.

An ENTRY (format 'planeur/1', a few kilobytes of JSON) holds what makes the glider again, and nothing else:
  monde     the world's settings as the engine writes them (univers3d.to_json): R, r, m, s, a, b, w, c0, c1, theta,
            P, Q, seed. Only worlds of the kind Study 10 draws are accepted: 9 kernels, one rule, every number in the
            engine's drawing ranges (univers3d.RANGES, univers.THETA). The growth rate is set to 0.
  depart    the start: Study 10's ball (900 cells, 700 of matter) from its own seed (graine), with 1 or 3 channels
            (canaux), and perhaps one channel emptied at the start (canal_vide), its matter shared by the others.
  var       a variety name the finder may give (optional, at most 40 characters: letters, spaces, hyphens).
  note      one line from the finder (optional, at most 200 characters).
  trouve_avec  how it was found (optional): the master seed and the world's number of a search, or any short words.
The NAME comes from the rule, by the kit's fixed recipe (especes.py): the same rule always gets the same name, and
nobody chooses it. The finder adds the variety: « Rilaus indigina var. ... ».
The CHECK (`measure`) replays the entry in open space (espace_ouvert.py): a box of 48 that follows the body, 3,000
steps. The body is the largest piece; it is looked at every 5 steps, and a jump of more than 4 cells between two
looks is a hop to another piece, left out of the path. It gives:
  distance        cells between where the body starts and where it ends, hops left out
  rectitude       that distance over the length of the path
  cases, matiere  the body's size (cells) and matter at the end
  voyage          True when distance >= 15 and rectitude >= 0.5: Study 10's travel rule
Only a glider that travels by that rule is ranked. Two rankings: the farthest (distance) and the biggest (cells at
the end), over all time and over one week (ISO weeks, by the date the entry was sent).
The FINGERPRINT (SHA-256 of the world and the start) tells the same glider from another: the first to send it keeps it.
A world the lab has already published (Study 10's key, the leads in pistes/) is not a new find: the daily run does not
register it for anyone else, it stays credited where it was published.
THE DAILY RUN (`day`, python -m primordial tournoi jour) is the only check that counts, so that everyone is measured
the same way: once a day, on the lab's computer, with the same kit, it reads the entries sent since the last run (the
open GitHub issues that hold an entry, read from GitHub's public pages with no account, or a folder of entries),
checks each one, writes every check in planeurs/verifications.jsonl, adds the gliders that travel to
planeurs/registre.json, and writes the day's summary (leaders, new entries) and one answer per issue in planeurs/jour/.
The REGISTRY is written by that run, never by hand: one row per glider, with the finder's GitHub name, the date the
entry was sent, the check (with the kit, the engine's fingerprint and the libraries that ran it) and the names.
A SEARCH (`search`) draws new worlds as Study 10 drew its own, from a master seed of your own, runs each in the cube
of 32 for 3,000 steps, and writes an entry for every world whose body travels, ready to check and send.
THE PARAMETERS OF THE DAY (`day_params`): code is law. Each UTC day has one set of global parameters, a pure function
of the date and of the model's generation: the generation and its engine's fingerprint, the day's master seed (SHA-256
of the date, the generation and the engine), its seed space (worlds 0 to 999, drawn from that master seed as Study 10
drew its own), and the check's numbers. Nobody chooses them and anyone can compute them again. An entry mined in a
day's space says so (jour: date and world number) and may hold nothing else: the code draws the world again. Only
those entries count in that day's ranking. Each generation of the Rouxel Lenia models has its own engine, hence its
own seed spaces and rankings; generation 1 is the sealed engine of Study 10.
THE 100 UNIVERSES OF THE DAY (from 18 December 2026): each day's space holds 100 universes of 1,000 worlds. Universe
1 is the day's first space, unchanged (its master seed as above); universe U (2 to 100) has its own master seed,
SHA-256('atelier-primordial/jour/2|DATE|GENERATION|ENGINE|U'). Universes 11, 22, 33, 44, 55, 66, 77, 88 and 99 are
two-channel universes: one channel of the ball is emptied at the start and its matter shared by the other two (red in
11, 44, 77; green in 22, 55, 88; blue in 33, 66, 99), as in the two-channel batch that found Y027. A find is its
date, its universe and its world number; an entry with no universe is in universe 1.
EVERY BODY HAS ITS PAGE (corps.html on the website), named by the first 12 characters of its fingerprint: its names,
seeds, checks and videos, and the NOTES people add when they run it: a note is a few lines of plain text (format
'note/1', at most 600 characters) and perhaps the numbers of the run, sent like an entry (a GitHub issue with one
```atelier-note block). The daily run keeps each note in planeurs/notes.jsonl with its author's GitHub name and date.
EVERYONE'S RESULTS ARE KEPT (crowd-sourced research). A player picks a NICKNAME (pseudo: 2 to 24 letters, digits,
spaces, dots, hyphens or underscores) and sends the worlds they ran in a day's space, travellers or not, as one
```atelier-essais block (format 'essais/1': the day, and one row [world, distance, straightness, cells, travels] per
world). The daily run keeps every row in planeurs/essais/DATE.jsonl with the sender's GitHub name and nickname, as
REPORTED results; it checks itself the travellers reported (at most 20 per sending), and only its check registers a
glider. A nickname belongs to the first GitHub account that uses it (planeurs/pseudos.json).
THE GLOBAL SCORES (planeurs/scores.json, written by the daily run): for each player, the worlds explored (the first
to report a world of a day's space gets it), the gliders found (checked by the lab), the farthest and the biggest,
and points: 1 per world explored, 25 per glider found.
PROPOSALS: every number above. Nothing here is declared alive.
"""
import datetime
import hashlib
import json
import math
import re
import time
from pathlib import Path

import numpy as np

from . import corps, especes, univers3d as U
from .univers import THETA

FORMAT = 'planeur/1'
STEPS, SIDE, LOOK, HOP = 3000, 48, 5, 4.
TRAVEL, STRAIGHT = 15., .5
BALL = dict(n_rand=32, ball_cells=900, ball_matter=700.)
KEYS = ('R', 'r', 'm', 's', 'a', 'b', 'w', 'c0', 'c1', 'theta', 'P', 'Q', 'seed')
SHAPES = dict(R=(), r=(9,), m=(9,), s=(9,), a=(9, 3), b=(9, 3), w=(9, 3), c0=(9,), c1=(9,), theta=(), P=(1, 9), Q=(1, 9), seed=())
MAX_BYTES = 16000
DAY_FORMAT, DAY_WORLDS, DAY_UNIVERSES = 'jour/1', 1000, 100
TWO_CHANNEL = {u: (u // 11 - 1) % 3 for u in range(11, 100, 11)}      # universe: the channel emptied at the start
# the generations of the model: each has its own engine, hence its own seed spaces and rankings
GENERATIONS = {1: dict(nom='Rouxel Lenia+, the sealed engine of Study 10', depuis='2026-12-18',
                       univers3d_sha256='286c84e6f444d9f42d0dd2628f9b40ebafc67df948b32caf10704f0a6475cd67')}
VAR = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ' -]{0,39}$")


class EntryError(ValueError):
    """An entry that cannot be checked: the message says why, in plain words."""


# ---------- entries
def check(entry):
    """The entry, cleaned (only the known fields kept), or EntryError. Reads data only: nothing in an entry is run."""
    if isinstance(entry, (str, bytes)):
        if len(entry) > MAX_BYTES:
            raise EntryError(f'the entry is larger than {MAX_BYTES} bytes')
        try:
            entry = json.loads(entry)
        except ValueError as e:
            raise EntryError(f'not JSON: {e}') from None
    if not isinstance(entry, dict) or entry.get('format') != FORMAT:
        raise EntryError(f"not a glider entry: the field format must be '{FORMAT}'")
    day_of = None
    if entry.get('jour') is not None:
        j = entry['jour']
        if not isinstance(j, dict) or not isinstance(j.get('date'), str) or not isinstance(j.get('numero'), int) or isinstance(j.get('numero'), bool):
            raise EntryError('jour must hold a date (YYYY-MM-DD) and a world number (numero)')
        uni = j.get('univers', 1)
        if not isinstance(uni, int) or isinstance(uni, bool) or not 1 <= uni <= DAY_UNIVERSES:
            raise EntryError(f'jour.univers must be a whole number from 1 to {DAY_UNIVERSES}')
        try:
            world_of_day = day_world(j['date'], j['numero'], uni)
        except ValueError as x:
            raise EntryError(f'jour: {x}') from None
        canon = dict(monde={k: world_of_day['reglages'][k] for k in KEYS},
                     depart=dict(recette='etude10', graine=world_of_day['graine'], canaux=3, canal_vide=TWO_CHANNEL.get(uni, -1)))
        if entry.get('monde') is None and entry.get('depart') is None:
            entry = dict(entry, **canon)
        day_of = (dict(date=j['date'], numero=j['numero'], **({'univers': uni} if uni != 1 else {}), generation=generation_of(j['date'])), canon)
    w, d = entry.get('monde'), entry.get('depart')
    if not isinstance(w, dict) or not isinstance(d, dict):
        raise EntryError('the fields monde and depart are needed')
    extra = set(w) - set(KEYS) - {'rate'}
    if extra:
        raise EntryError('unknown settings: ' + ', '.join(sorted(extra)))
    world = {}
    for k in KEYS:
        if k not in w:
            raise EntryError(f'the setting {k} is missing')
        v = np.asarray(w[k])
        if v.shape != SHAPES[k] or v.dtype.kind not in 'if' or not np.all(np.isfinite(v)):
            raise EntryError(f'the setting {k} must be {"a number" if not SHAPES[k] else "numbers, shape " + str(SHAPES[k])}')
        world[k] = w[k]
    ch = d.get('canaux')
    if ch not in (1, 3):
        raise EntryError('depart.canaux must be 1 or 3')
    for k, (lo, hi) in U.RANGES.items():
        v = np.asarray(world[k], float)
        if v.min() < lo or v.max() > hi:
            raise EntryError(f'the setting {k} is outside the range Study 10 draws from ({lo} to {hi})')
    if not THETA[0] <= float(world['theta']) <= THETA[1]:
        raise EntryError(f'theta is outside the range Study 10 draws from ({THETA[0]} to {THETA[1]})')
    for k in ('P', 'Q'):
        v = np.asarray(world[k], float)
        if v.min() < 0 or v.max() > 1:
            raise EntryError(f'{k} must be between 0 and 1')
    for k in ('c0', 'c1'):
        v = np.asarray(world[k])
        if np.any(v != np.round(v)) or v.min() < 0 or v.max() >= ch:
            raise EntryError(f'{k} must be whole numbers from 0 to {ch - 1}')
        world[k] = [int(x) for x in v]
    for k in ('seed',):
        if int(world[k]) != world[k] or not 0 <= int(world[k]) < 2 ** 31:
            raise EntryError('seed must be a whole number from 0 to 2^31 - 1')
        world[k] = int(world[k])
    g = d.get('graine')
    if not isinstance(g, int) or isinstance(g, bool) or not 0 <= g < 2 ** 31:
        raise EntryError('depart.graine must be a whole number from 0 to 2^31 - 1')
    empty = d.get('canal_vide', -1)
    if empty not in (-1, 0, 1, 2) or (empty >= 0 and ch != 3):
        raise EntryError('depart.canal_vide must be -1 (none), or 0, 1 or 2 with 3 channels')
    out = dict(format=FORMAT, monde=world, depart=dict(recette='etude10', graine=g, canaux=ch, canal_vide=empty))
    if day_of:
        canon = day_of[1]
        same = out['depart'] == canon['depart'] and all(
            np.allclose(np.asarray(world[k], float), np.asarray(canon['monde'][k], float), rtol=1e-9, atol=1e-12) for k in KEYS)
        if not same:
            raise EntryError(f"this is not world {day_of[0]['numero']} of universe {day_of[0].get('univers', 1)} of {day_of[0]['date']}: the code draws another one")
        out['monde'], out['jour'] = canon['monde'], day_of[0]      # the code's own numbers, to the last digit
    var = entry.get('var')
    if var not in (None, ''):
        if not isinstance(var, str) or not VAR.match(var.strip()):
            raise EntryError('var: at most 40 characters, letters, spaces, hyphens and apostrophes, starting with a letter')
        out['var'] = var.strip()
    if entry.get('pseudo') not in (None, ''):
        out['pseudo'] = check_pseudo(entry['pseudo'])
    for k, most in (('note', 200), ('trouve_avec', 200)):
        v = entry.get(k)
        if v not in (None, ''):
            if isinstance(v, dict):
                v = json.dumps(v, ensure_ascii=False, sort_keys=True)
            if not isinstance(v, str) or len(v) > most:
                raise EntryError(f'{k}: at most {most} characters')
            out[k] = v
    return out


def fingerprint(entry):
    """SHA-256 of the world and the start: the same glider gives the same fingerprint (names and notes aside)."""
    e = check(entry)
    core = dict(monde=e['monde'], depart=e['depart'])
    return hashlib.sha256(json.dumps(core, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def auto_name(entry):
    """The name the kit's fixed recipe gives the world's rule (especes.py)."""
    P = np.asarray(check(entry)['monde']['P'], float).reshape(1, -1)
    return especes.names(P, np.array([-1]), [0])[0][2]


def full_name(entry):
    e = check(entry)
    return auto_name(e) + (f" var. {e['var']}" if e.get('var') else '')


def entry_from(settings, seed, channels, emptied=-1, var=None, note=None, found_with=None):
    """An entry from a world's settings (as univers3d.to_json writes them) and its ball."""
    s = U.to_json(settings)
    e = dict(format=FORMAT, monde={k: s[k] for k in KEYS}, depart=dict(recette='etude10', graine=int(seed), canaux=int(channels),
                                                                       canal_vide=int(emptied)))
    for k, v in (('var', var), ('note', note), ('trouve_avec', found_with)):
        if v:
            e[k] = v
    return check(e)


def entry_of(code, var=None, note=None):
    """The entry of a public glider (data/planeurs_publics.json) or of a Study 10 world (data/etude10_cle.json); since
    1.25.11 also of a lead of the lab ('P021': pistes/P021/reglages.json) and of a world of a day's space
    ('jour:2026-12-19:748' or 'jour:2026-12-19:748:3', the last number its universe). So a kit that asks for a glider
    takes any of them."""
    from .espace_ouvert import _entry
    code = str(code)
    if code.startswith('jour:'):
        bits = code.split(':')
        return day_entry(bits[1], int(bits[2]), var, note, int(bits[3]) if len(bits) > 3 else 1)
    lead = Path(__file__).resolve().parent.parent / 'pistes' / code / 'reglages.json'
    if re.fullmatch(r'P\d{3}', code) and lead.exists():
        d = json.loads(lead.read_text(encoding='utf-8'))
        return entry_from(d['reglages'], d['graine_boule'], d.get('canaux', 3), d.get('canal_vide', -1), var, note, f'lead {code}')
    settings, seed, channels, emptied, _, _ = _entry(code)
    return entry_from(settings, seed, channels, emptied[0] if emptied else -1, var, note, f'Study 10, world {code}')


# ---------- the check
def start(entry, side=SIDE):
    """The universe of an entry, its ball in the middle of an open box of `side`, and its open space."""
    from .espace_ouvert import Espace, world_start
    from .bases import universe
    e = check(entry)
    d = e['depart']
    dish, (arrays, meta) = world_start(e['monde'], d['graine'], d['canaux'], (d['canal_vide'],) if d['canal_vide'] >= 0 else (),
                                       auto_name(e), BALL, side)
    s = U.from_json(dict(e['monde'], rate=0.))
    s['murs'] = [0, 0, 0]
    u = universe(s, n=int(side))
    u.A[:] = arrays['A']
    u.G[:] = 0
    return u, Espace(u)


def measure(entry, steps=STEPS, side=SIDE, progress=None):
    """Replay an entry in open space and measure its body (see the module's text). progress(step, steps) is called
    every 100 steps."""
    e = check(entry)
    t0 = time.time()
    u, sp = start(e, side)
    m0 = float(u.A.sum())
    pos, prev, hops, path = np.zeros(3), sp.position(), 0, [[0, 0., 0., 0.]]
    for t in range(1, steps + 1):
        u.step()
        sp.clear_edge()
        if t % LOOK == 0 or t == steps:
            sp.look()
            p = sp.position()
            if p is not None and prev is not None:
                d = p - prev
                if np.linalg.norm(d) > HOP:
                    hops += 1
                else:
                    pos = pos + d
            prev = p
            if sp.leaving():
                sp.follow()
                prev = sp.position()
            if t % 50 == 0 or t == steps:
                path.append([t, *[round(float(v), 3) for v in pos]])
        if progress and t % 100 == 0:
            progress(t, steps)
    P = np.array(path)[:, 1:]
    seg = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
    dist = float(np.linalg.norm(P[-1]))
    T = sp.density()
    body = float((T * sp.mask).sum()) if sp.mask is not None else 0.
    out = dict(distance=round(dist, 2), rectitude=round(dist / seg, 3) if seg > 0 else 0., chemin=round(seg, 2),
               cases=int(sp.mask.sum()) if sp.mask is not None else 0, matiere=round(body, 2), matiere_depart=round(m0, 2),
               sortie=round(float(sp.left.sum()), 2), sauts_suivi=hops, recentrages=int(sp.jumps), pas=steps, cote=int(side),
               voyage=bool(dist >= TRAVEL and seg > 0 and dist / seg >= STRAIGHT), chemin_tous_50_pas=path,
               moteur=_engine(), secondes=round(time.time() - t0))
    return out


def _engine():
    from . import VERSION
    eng = Path(U.__file__).read_bytes().replace(b'\r\n', b'\n')
    return dict(kit=VERSION, univers3d_sha256=hashlib.sha256(eng).hexdigest(), fft=getattr(U._fft, '__name__', '?'),
                numpy=np.__version__)


# ---------- the parameters of the day: code is law
def today():
    """The day, in UTC, as YYYY-MM-DD."""
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def generation_of(date):
    """The model's generation in force on a day: the latest one whose start date is not after it."""
    datetime.date.fromisoformat(date)
    if date < min(g['depuis'] for g in GENERATIONS.values()):
        raise ValueError(f'no seed space before {min(g["depuis"] for g in GENERATIONS.values())}')
    return max(n for n, g in GENERATIONS.items() if g['depuis'] <= date)


def day_master(date, generation=None):
    """The day's master seed: the first 31 bits of SHA-256('atelier-primordial/jour/1|DATE|GENERATION|ENGINE'), plus 1."""
    generation = generation or generation_of(date)
    text = f"atelier-primordial/{DAY_FORMAT}|{date}|{generation}|{GENERATIONS[generation]['univers3d_sha256']}"
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16) % (2 ** 31 - 1) + 1


def universe_master(date, univers=1, generation=None):
    """The master seed of one universe of a day: universe 1 is the day's first space (day_master); universe U, 2 to 100,
    the first 31 bits of SHA-256('atelier-primordial/jour/2|DATE|GENERATION|ENGINE|U'), plus 1."""
    generation = generation or generation_of(date)
    if univers == 1:
        return day_master(date, generation)
    text = f"atelier-primordial/jour/2|{date}|{generation}|{GENERATIONS[generation]['univers3d_sha256']}|{univers}"
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16) % (2 ** 31 - 1) + 1


def day_params(date=None):
    """The global parameters of a day (today, in UTC, by default): everything that day's ranking depends on."""
    date = date or today()
    g = generation_of(date)
    return dict(format=DAY_FORMAT, date=date, generation=g, modele=GENERATIONS[g]['nom'],
                univers3d_sha256=GENERATIONS[g]['univers3d_sha256'], graine_maitresse=day_master(date, g), mondes=DAY_WORLDS,
                univers=DAY_UNIVERSES, graines_maitresses={u: universe_master(date, u, g) for u in range(1, DAY_UNIVERSES + 1)},
                deux_canaux={u: ['rouge', 'vert', 'bleu'][c] + ' vidé au départ' for u, c in TWO_CHANNEL.items()},
                tirage='univers3d.draw(k=9, channels=3, genomes=1), then the world seed, then the ball seed, world after world',
                depart=dict(recette='etude10', canaux=3, **BALL),
                verification=dict(espace='ouvert', cote=SIDE, pas=STEPS, regard_tous_les=LOOK, saut_ecarte=HOP),
                voyage=dict(distance=TRAVEL, rectitude=STRAIGHT), classements=['distance', 'cases'])


_DAY_CACHE = {}


def day_world(date, numero, univers=1):
    """World `numero` (0 to 999) of one universe (1 to 100) of a day's seed space: dict(numero, reglages, graine)."""
    g = generation_of(date)
    if _engine()['univers3d_sha256'] != GENERATIONS[g]['univers3d_sha256']:
        raise ValueError(f'this kit does not hold the engine of generation {g}')
    if not 0 <= numero < DAY_WORLDS:
        raise ValueError(f'world numbers go from 0 to {DAY_WORLDS - 1}')
    if not 1 <= univers <= DAY_UNIVERSES:
        raise ValueError(f'universes go from 1 to {DAY_UNIVERSES}')
    key = (date, univers)
    if key not in _DAY_CACHE:
        if len(_DAY_CACHE) > 8:
            _DAY_CACHE.clear()
        _DAY_CACHE[key] = draw_worlds(universe_master(date, univers, g), DAY_WORLDS)
    return _DAY_CACHE[key][numero]


def day_entry(date, numero, var=None, note=None, univers=1):
    """The entry of a world of a day's space, checked."""
    e = dict(format=FORMAT, jour=dict(date=date, numero=int(numero), **({'univers': int(univers)} if univers != 1 else {})))
    for k, v in (('var', var), ('note', note)):
        if v:
            e[k] = v
    return check(e)


# ---------- the registry and its rankings
def row(entry, result, finder, sent, issue=None, pseudo=None):
    """One row of the registry: the entry, its names, its check, who sent it and when (ISO date, UTC)."""
    e = check(entry)
    day = datetime.date.fromisoformat(sent[:10])
    year, week, _ = day.isocalendar()
    return dict(empreinte=fingerprint(e), nom=full_name(e), nom_auto=auto_name(e), var=e.get('var'), par=finder, pseudo=pseudo or finder,
                envoye=sent, semaine=f'{year}-W{week:02d}', jour=(e.get('jour') or {}).get('date'),
                generation=(e.get('jour') or {}).get('generation', 1), ticket=issue, entree=e,
                verification={k: v for k, v in result.items() if k != 'chemin_tous_50_pas'}, chemin=result.get('chemin_tous_50_pas'))


def rankings(rows, by='distance', week=None, top=50, day=None, generation=None):
    """The travelling rows, best first by 'distance' or 'cases': over all time, over one ISO week ('2026-W51'), or for
    one day ('2026-12-18': only the entries mined in that day's seed space); for one generation of the model if given."""
    ok = [r for r in rows if r['verification'].get('voyage') and (week is None or r['semaine'] == week)
          and (day is None or r.get('jour') == day) and (generation is None or r.get('generation', 1) == generation)]
    ok.sort(key=lambda r: (-float(r['verification'][by]), r['envoye']))
    return ok[:top]


def known_seeds(rows=()):
    """World and ball seeds already tried: Study 10's (the opened key) and the registry's."""
    from .espace_ouvert import KEY10
    out = set()
    if KEY10.exists():
        key = json.loads(KEY10.read_text(encoding='utf-8'))
        for r in key['cle'].values():
            out.add(int(r['graine']))
            if 'reglages' in r:
                out.add(int(r['reglages']['seed']))
    for r in rows:
        out.add(int(r['entree']['depart']['graine']))
        out.add(int(r['entree']['monde']['seed']))
    return out


def lab_worlds():
    """(world seed, ball seed) of every world the lab has published: Study 10 (the opened key) and the leads
    (pistes/). An entry of one of them is not a new find: it is credited where it was published."""
    from .espace_ouvert import KEY10
    out = {}
    if KEY10.exists():
        for code, r in json.loads(KEY10.read_text(encoding='utf-8'))['cle'].items():
            if 'reglages' in r:
                out[(int(r['reglages']['seed']), int(r['graine']))] = f'Study 10, world {code}'
    leads = Path(__file__).resolve().parent.parent / 'pistes'
    for f in sorted(leads.glob('P*/reglages.json')):
        r = json.loads(f.read_text(encoding='utf-8'))
        out.setdefault((int(r['reglages']['seed']), int(r['graine_boule'])), f"lead {r['id']} ({r['monde']})")
    return out


def lab_bodies():
    """{fingerprint: where it was published} for every body the lab has published: Study 10's worlds, the public
    gliders and the leads. With the registry's, these are the bodies that have a page."""
    from .espace_ouvert import KEY10, gliders
    out = {}
    if KEY10.exists():
        for code, r in json.loads(KEY10.read_text(encoding='utf-8'))['cle'].items():
            if 'reglages' in r:
                out[fingerprint(entry_from(r['reglages'], r['graine'], r['voies']))] = f'Study 10, world {code}'
    for g in gliders():
        out.setdefault(fingerprint(entry_of(g[0])), f'Study 10, world {g[0]}')
    leads = Path(__file__).resolve().parent.parent / 'pistes'
    for f in sorted(leads.glob('P*/reglages.json')):
        r = json.loads(f.read_text(encoding='utf-8'))
        if 'rencontre' not in r:
            e = entry_from(r['reglages'], r['graine_boule'], r['canaux'], r.get('canal_vide_au_depart', -1))
            out.setdefault(fingerprint(e), f"lead {r['id']} ({r['monde']})")
    return out


NOTE_FORMAT, NOTE_MAX = 'note/1', 600
RESULTS_FORMAT, CHECKS_PER_SENDING = 'essais/1', 20
POINTS = dict(monde=1, planeur=25)
PSEUDO = re.compile(r"^[A-Za-z0-9À-ÖØ-öø-ÿ][A-Za-z0-9À-ÖØ-öø-ÿ _.'-]{1,23}$")


def check_pseudo(p):
    """A nickname, cleaned, or None when there is none; EntryError when it cannot be one."""
    if p in (None, ''):
        return None
    if not isinstance(p, str) or not PSEUDO.match(p.strip()):
        raise EntryError('pseudo: 2 to 24 letters, digits, spaces, dots, hyphens or underscores, starting with a letter or a digit')
    return ' '.join(p.split())


def check_results(res):
    """A sending of results, cleaned, or EntryError: dict(format, jour, pseudo, essais=[[world, distance, straightness,
    cells, travels], ...]), one row per world, the last one sent kept."""
    if isinstance(res, (str, bytes)):
        if len(res) > 60000:
            raise EntryError('the sending is larger than 60000 bytes')
        try:
            res = json.loads(res)
        except ValueError as e:
            raise EntryError(f'not JSON: {e}') from None
    if not isinstance(res, dict) or res.get('format') != RESULTS_FORMAT:
        raise EntryError(f"not results: the field format must be '{RESULTS_FORMAT}'")
    date = res.get('jour')
    try:
        generation_of(date)
    except (ValueError, TypeError) as x:
        raise EntryError(f'jour: {x}') from None
    rows = res.get('essais')
    if not isinstance(rows, list) or not rows or len(rows) > 2 * DAY_WORLDS:
        raise EntryError(f'essais: 1 to {2 * DAY_WORLDS} rows')
    out = {}
    for r in rows:
        ok = (isinstance(r, list) and len(r) in (5, 6) and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in r)
              and r[0] == int(r[0]) and 0 <= r[0] < DAY_WORLDS and 0 <= r[1] < 1e5 and 0 <= r[2] <= 1.001 and r[3] == int(r[3]) and 0 <= r[3] <= 32 ** 3
              and r[4] in (0, 1) and (len(r) == 5 or (r[5] == int(r[5]) and 1 <= r[5] <= DAY_UNIVERSES)))
        if not ok:
            raise EntryError('each row is [world 0-999, distance, straightness 0-1, cells, travels 0 or 1, universe 1-100 (optional)]')
        u = int(r[5]) if len(r) == 6 else 1
        out[(u, int(r[0]))] = [int(r[0]), round(float(r[1]), 2), round(float(r[2]), 3), int(r[3]), int(r[4]), u]
    return dict(format=RESULTS_FORMAT, jour=date, pseudo=check_pseudo(res.get('pseudo')), essais=[out[k] for k in sorted(out)])


def _pseudo(home, pseudo, login):
    """The nickname a GitHub account plays under: its own, if nobody else took it first; else its GitHub name."""
    f = home / 'pseudos.json'
    table = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    if not pseudo:
        return next((v['pseudo'] for v in table.values() if v['par'] == login), login)
    key = pseudo.casefold()
    if key not in table:
        table[key] = dict(pseudo=pseudo, par=login)
        f.write_text(json.dumps(table, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return pseudo if table[key]['par'] == login else login


def scores(home=None, rows=None):
    """The global scores, best first: one dict per player (GitHub account), from the results kept and the registry."""
    home = Path(home or HOME)
    if rows is None:
        rows = _read(home)[0]['lignes']
    P, first = {}, {}

    def player(login, pseudo):
        q = P.setdefault(login, dict(par=login, pseudo=pseudo or login, mondes=0, planeurs=0, plus_loin=0., plus_gros=0, jours=set()))
        if pseudo:
            q['pseudo'] = pseudo
        return q
    for f in sorted((home / 'essais').glob('*.jsonl')) if (home / 'essais').exists() else []:
        for x in map(json.loads, filter(None, f.read_text(encoding='utf-8').splitlines())):
            k = (x['jour'], x.get('univers', 1), x['numero'])
            q = player(x['par'], x.get('pseudo'))
            q['jours'].add(x['jour'])
            if k not in first or x['envoye'] < first[k][0]:
                first[k] = (x['envoye'], x['par'])
    for _, login in first.values():
        P[login]['mondes'] += 1
    for r in rows:
        if r['verification'].get('voyage'):
            q = player(r['par'], r.get('pseudo'))
            q['planeurs'] += 1
            q['plus_loin'] = max(q['plus_loin'], float(r['verification']['distance']))
            q['plus_gros'] = max(q['plus_gros'], int(r['verification']['cases']))
    out = []
    for q in P.values():
        q['jours'] = len(q['jours'])
        q['points'] = POINTS['monde'] * q['mondes'] + POINTS['planeur'] * q['planeurs']
        out.append(q)
    out.sort(key=lambda q: (-q['points'], -q['plus_loin'], q['pseudo'].casefold()))
    return out


def check_note(note):
    """A note on a body, cleaned, or EntryError: dict(format, corps, texte[, essai])."""
    if isinstance(note, (str, bytes)):
        if len(note) > 4000:
            raise EntryError('the note is larger than 4000 bytes')
        try:
            note = json.loads(note)
        except ValueError as e:
            raise EntryError(f'not JSON: {e}') from None
    if not isinstance(note, dict) or note.get('format') != NOTE_FORMAT:
        raise EntryError(f"not a note: the field format must be '{NOTE_FORMAT}'")
    body, text = note.get('corps'), note.get('texte')
    if not isinstance(body, str) or not re.fullmatch(r'[0-9a-f]{12,64}', body):
        raise EntryError("corps: the body's fingerprint, at least its first 12 characters")
    if not isinstance(text, str) or not text.strip() or len(text.strip()) > NOTE_MAX:
        raise EntryError(f'texte: 1 to {NOTE_MAX} characters')
    out = dict(format=NOTE_FORMAT, corps=body[:12], texte=text.strip())
    run = note.get('essai')
    if run is not None:
        if not isinstance(run, dict) or len(json.dumps(run)) > 600:
            raise EntryError('essai: a small set of numbers')
        keep = {}
        for k in ('distance', 'rectitude', 'cases', 'pas', 'cote'):
            v = run.get(k)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
                keep[k] = v
        for k in ('ou', 'kit'):
            if isinstance(run.get(k), str) and len(run[k]) <= 40:
                keep[k] = run[k]
        if keep:
            out['essai'] = keep
    return out


def _note(it, home, known, say, where):
    """Keep the note of an issue, once. Returns the answer."""
    m = re.findall(r'```atelier-note\s*\n(.*?)\n```', it['texte'], flags=re.S)
    if len(m) != 1:
        raise EntryError('the issue must hold exactly one ```atelier-note``` block')
    n = check_note(m[0])
    if n['corps'] not in known:
        raise EntryError(f"no body has the fingerprint {n['corps']}")
    f = home / 'notes.jsonl'
    old = [json.loads(x) for x in f.read_text(encoding='utf-8').splitlines() if x.strip()] if f.exists() else []
    if it.get('ticket') is not None and any(o.get('ticket') == it['ticket'] for o in old):
        say(f'{where}: note already kept')
        return 'This note is on the body\'s page already.'
    with open(f, 'a', encoding='utf-8') as out:
        out.write(json.dumps(dict(n, par=it['par'], envoye=it['envoye'], ticket=it.get('ticket')), ensure_ascii=False) + '\n')
    say(f"{where}: note kept for {n['corps']} ({known[n['corps']]})")
    return f"Note kept on the page of {known[n['corps']]} (corps.html#{n['corps']})."


# ---------- the daily run on the lab's computer
REPO = 'nftech/Atelier-primordial'
OWNER = 'nftech'
HOME = Path(__file__).resolve().parent.parent / 'planeurs'


def block(text):
    """The entry in an issue's text: exactly one fenced block ```atelier-planeur ... ```."""
    m = re.findall(r'```atelier-planeur\s*\n(.*?)\n```', text, flags=re.S)
    if len(m) != 1:
        raise EntryError('the issue must hold exactly one ```atelier-planeur``` block')
    return check(m[0])


def fetch_issues(repo=REPO):
    """The open issues that hold an entry (a ```atelier-planeur block), from GitHub's public API (no account needed).
    The label 'planeur' is not needed: GitHub adds a form's label only if the repository has it."""
    import urllib.request
    out, page = [], 1
    while True:
        url = f'https://api.github.com/repos/{repo}/issues?state=open&per_page=100&page={page}'
        req = urllib.request.Request(url, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'atelier-primordial'})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
        out += [dict(ticket=i['number'], par=i['user']['login'], envoye=i['created_at'], texte=i.get('body') or '')
                for i in data if 'pull_request' not in i and ('```atelier-planeur' in (i.get('body') or '') or '```atelier-note' in (i.get('body') or '') or '```atelier-essais' in (i.get('body') or ''))]
        if len(data) < 100:
            return out
        page += 1


def from_folder(folder):
    """Entries kept as files (*.json) in a folder, as if each had been sent now by 'local'."""
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    out = []
    for p in sorted(Path(folder).glob('*.json')):
        t = p.read_text(encoding='utf-8')
        kind = 'atelier-note' if '"note/1"' in t else 'atelier-essais' if '"essais/1"' in t else 'atelier-planeur'
        out.append(dict(ticket=None, par='local', envoye=now, texte=f'```{kind}\n{t}\n```', fichier=p.name))
    return out


def _read(home):
    reg = json.loads((home / 'registre.json').read_text(encoding='utf-8')) if (home / 'registre.json').exists() \
        else dict(format='registre-planeurs/1', lignes=[])
    log = [json.loads(x) for x in (home / 'verifications.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()] \
        if (home / 'verifications.jsonl').exists() else []
    return reg, log


def day(items, home=HOME, today=None, say=print):
    """Check the entries `items` ([dict(ticket, par, envoye, texte)]) as the daily run does. An entry already checked
    is not run again. Writes the registry, the checks and the day's summary in `home`. Returns [(item, answer)]."""
    home = Path(home)
    (home / 'jour').mkdir(parents=True, exist_ok=True)
    today = today or datetime.date.today().isoformat()
    reg, log = _read(home)
    done = {x['empreinte']: x for x in log}
    lab = lab_worlds()
    answers, new = [], []
    notes = [it for it in items if '```atelier-note' in it['texte']]
    results = [it for it in items if '```atelier-essais' in it['texte'] and it not in notes]

    def verify(e, it, where, pseudo):
        fp = fingerprint(e)
        say(f'{where}: {full_name(e)}, open space, box {SIDE}, {STEPS} steps...')
        r = measure(e)
        line = dict(empreinte=fp, jour=today, ticket=it.get('ticket'), par=it['par'], pseudo=pseudo, envoye=it['envoye'], nom=full_name(e),
                    verification={k: v for k, v in r.items() if k != 'chemin_tous_50_pas'})
        with open(home / 'verifications.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(line, ensure_ascii=False) + '\n')
        done[fp] = line
        if r['voyage']:
            reg['lignes'].append(row(e, r, it['par'], it['envoye'], it.get('ticket'), pseudo))
            new.append(fp)
        say(f"   {r['distance']} cells, straightness {r['rectitude']}, {r['cases']} cells at the end: "
            + ('travels' if r['voyage'] else 'does not travel'))
        return r
    # the entries first, then everyone's results, then the notes (a note may be about a body sent today)
    for it in [x for x in items if x not in notes and x not in results] + results + notes:
        where = f"#{it['ticket']}" if it.get('ticket') else it.get('fichier', '?')
        if it in results:
            try:
                m = re.findall(r'```atelier-essais\s*\n(.*?)\n```', it['texte'], flags=re.S)
                if len(m) != 1:
                    raise EntryError('the issue must hold exactly one ```atelier-essais``` block')
                res = check_results(m[0])
            except EntryError as x:
                answers.append((it, f'Results not kept: {x}'))
                say(f'{where}: results not kept ({x})')
                continue
            pseudo = _pseudo(home, res['pseudo'], it['par'])
            (home / 'essais').mkdir(exist_ok=True)
            f = home / 'essais' / f"{res['jour']}.jsonl"
            old = [json.loads(x) for x in f.read_text(encoding='utf-8').splitlines() if x.strip()] if f.exists() else []
            had = {(o.get('univers', 1), o['numero'], o['par']) for o in old}
            fresh = [r for r in res['essais'] if (r[5], r[0], it['par']) not in had]
            with open(f, 'a', encoding='utf-8') as out:
                for r in fresh:
                    out.write(json.dumps(dict(jour=res['jour'], univers=r[5], numero=r[0], distance=r[1], rectitude=r[2], cases=r[3], voyage=bool(r[4]),
                                              par=it['par'], pseudo=pseudo, envoye=it['envoye'], ticket=it.get('ticket')), ensure_ascii=False) + '\n')
            text = [f"{len(fresh)} result(s) kept for {res['jour']}, as {pseudo}" + (f" ({len(res['essais']) - len(fresh)} were here already)." if len(fresh) < len(res['essais']) else '.')]
            claims = [r for r in res['essais'] if r[4]]
            for r in claims[:CHECKS_PER_SENDING]:
                e = day_entry(res['jour'], r[0], univers=r[5])
                fp = fingerprint(e)
                if fp in done:
                    d = done[fp]
                    text.append(f"World {r[0]} of universe {r[5]} ({d['nom']}): checked already on {d['jour']}, sent by {d.get('pseudo') or d['par']}.")
                    continue
                v = verify(e, it, f'{where}, universe {r[5]}, world {r[0]}', pseudo)
                text.append(f"World {r[0]} of universe {r[5]}, checked by the lab:\n\n" + _answer(e, v))
            if len(claims) > CHECKS_PER_SENDING:
                text.append(f'{len(claims) - CHECKS_PER_SENDING} more reported travellers were not checked: at most {CHECKS_PER_SENDING} per sending.')
            answers.append((it, '\n\n'.join(text)))
            say(f"{where}: {len(fresh)} results kept for {res['jour']} ({pseudo})")
            continue
        if it in notes:
            try:
                known = {fp[:12]: w for fp, w in lab_bodies().items()}
                known.update({r['empreinte'][:12]: r['nom'] for r in reg['lignes']})
                answers.append((it, _note(it, home, known, say, where)))
            except EntryError as x:
                answers.append((it, f'Note not kept: {x}'))
                say(f'{where}: note not kept ({x})')
            continue
        try:
            e = block(it['texte'])
        except EntryError as x:
            answers.append((it, f'Not checked: {x}'))
            say(f'{where}: not checked ({x})')
            continue
        fp = fingerprint(e)
        where_from = lab.get((e['monde']['seed'], e['depart']['graine']))
        if where_from and it['par'] != OWNER:
            answers.append((it, f'Not registered: this glider was published already ({where_from}), so it is not a new find.'))
            say(f'{where}: already published ({where_from})')
            continue
        if fp in done:
            d = done[fp]
            answers.append((it, f"Already checked on {d['jour']} ({d['nom']}, sent by {d['par']} on {d['envoye'][:10]}): "
                                + ('registered.' if d['verification']['voyage'] else 'it does not travel by the rule.')))
            say(f'{where}: already checked')
            continue
        r = verify(e, it, where, _pseudo(home, e.get('pseudo'), it['par']))
        answers.append((it, _answer(e, r)))
    if new:
        (home / 'registre.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    table = scores(home, reg['lignes'])
    (home / 'scores.json').write_text(json.dumps(dict(format='scores/1', points=POINTS, mise_a_jour=today, joueurs=table), ensure_ascii=False, indent=1) + '\n',
                                      encoding='utf-8')
    _summary(home, today, reg['lignes'], new, answers)
    return answers


def _answer(e, v):
    return '\n'.join([
        f"**{full_name(e)}** · fingerprint `{fingerprint(e)[:16]}`", '',
        '| | |', '|---|---|',
        f"| from the start | {v['distance']} cells |", f"| straightness | {v['rectitude']} |",
        f"| body at the end | {v['cases']} cells, {v['matiere']} of {v['matiere_depart']} matter |",
        f"| matter that left the box | {v['sortie']} |", f"| tracker hops left out | {v['sauts_suivi']} |",
        f"| travels (at least {TRAVEL:g} cells, straightness at least {STRAIGHT:g}) | {'yes: registered' if v['voyage'] else 'no: not ranked'} |",
        f"| checked by | the daily run on the lab's computer: open space, box {v['cote']}, {v['pas']} steps, kit {v['moteur']['kit']}, "
        f"engine `{v['moteur']['univers3d_sha256'][:12]}`, {v['moteur']['fft']}, numpy {v['moteur']['numpy']} |"])


def _summary(home, today, rows, new, answers):
    """planeurs/jour/DATE.md: what was checked, the leaders now, the new entries; DATE_reponses.md: one answer per issue."""
    week = '%d-W%02d' % datetime.date.fromisoformat(today).isocalendar()[:2]
    out = [f'# Glider tournament, daily run of {today}', '', f'{len(answers)} entries read, {len(new)} registered.', '']
    for by, label in (('distance', 'The farthest (cells from the start)'), ('cases', 'The biggest (cells at the end)')):
        for title, wk, dy in ((f"the day's seed space ({today})", None, today), (f'week {week}', week, None), ('all time', None, None)):
            top = rankings(rows, by, wk, top=5, day=dy)
            out.append(f'## {label}, {title}')
            out += [f"{i + 1}. {r['nom']} ({r.get('pseudo') or r['par']}, {r['envoye'][:10]}): {r['verification'][by]}"
                    + ('  **new today**' if r['empreinte'] in new else '') for i, r in enumerate(top)] or ['none yet']
            out.append('')
    (home / 'jour' / f'{today}.md').write_text('\n'.join(out), encoding='utf-8')
    rep = [(f"## #{it['ticket']}" if it.get('ticket') else f"## {it.get('fichier', '?')}") + f'\n\n{a}\n' for it, a in answers]
    (home / 'jour' / f'{today}_reponses.md').write_text('\n'.join(rep) or 'Nothing to answer.\n', encoding='utf-8')


# ---------- a search of your own
def draw_worlds(master, count, avoid=()):
    """`count` worlds drawn as Study 10 drew its own (9 kernels, 3 channels, one rule), from a master seed, with their
    ball seeds; no seed already tried."""
    rng = np.random.default_rng(int(master))
    used = set(avoid)

    def seed():
        g = int(rng.integers(1, 2 ** 31))
        while g in used:
            g = int(rng.integers(1, 2 ** 31))
        used.add(g)
        return g
    out = []
    for i in range(count):
        s = U.to_json(U.draw(rng, k=9, channels=3, genomes=1))
        s['seed'] = seed()
        out.append(dict(numero=i, reglages=s, graine=seed()))
    return out


def follow_in_cube(settings, seed, channels=3, steps=STEPS, progress=None, watch=None, watch_every=250, emptied=-1, see=None):
    """A world started as in Study 10 in its wrapped cube of 32, its body followed as the largest piece (hops left
    out): (distance, rectitude, cells at the end, hops)."""
    from .bases import universe
    from .espace_ouvert import _ball
    s = U.from_json(dict(settings, rate=0.))
    s['murs'] = [0, 0, 0]
    n = BALL['n_rand']
    u = universe(s, n=n)
    u.A[:] = _ball(BALL['ball_cells'], BALL['ball_matter'], channels, n, seed, (emptied,) if emptied >= 0 else ())
    u.G[:] = 0
    ang = 2 * np.pi * np.arange(n) / n
    pos, prev, hops, seg, cells = np.zeros(3), None, 0, 0., 0
    for t in range(steps + 1):
        if t % LOOK == 0:
            T = u.A.sum(0)
            lab = corps.label(T > max(.05 * float(T.max()), 1e-12))
            w = np.bincount(lab.ravel(), weights=T.ravel())
            w[0] = 0
            big = lab == int(w.argmax())
            mT = np.where(big, T, 0.)
            c = np.array([np.angle((mT.sum(axis=tuple(j for j in range(3) if j != ax)) * np.exp(1j * ang)).sum()) * n / (2 * np.pi)
                          for ax in range(3)])
            if prev is not None:
                d = (c - prev + n / 2) % n - n / 2
                if np.linalg.norm(d) > HOP:
                    hops += 1
                else:
                    pos, seg = pos + d, seg + float(np.linalg.norm(d))
            prev, cells = c, int(big.sum())
        if progress and t % 100 == 0:
            progress(t, steps)
        if watch and t % watch_every == 0:
            watch(t, u.A, pos.copy())
        if see and t % watch_every == 0:                       # 1.29: the world itself, to record it (runs.py); read only
            see(t, u, pos.copy(), prev)
        if t < steps:
            u.step()
    dist = float(np.linalg.norm(pos))
    return dist, (dist / seg if seg > 0 else 0.), cells, hops


def search(master=None, count=10, folder=None, rows=(), say=print):
    """Draw `count` new worlds from a master seed (your own, or one drawn now), run each in the cube of 32, and write
    in `folder`: recherche.jsonl (one line per world) and, for each world whose body travels by the rule, an entry
    ready to check (python -m primordial tournoi verifier FILE) and send. Returns the travellers' entries."""
    if master is None:
        master = int(np.random.SeedSequence().entropy % (2 ** 31))
    folder = Path(folder or '.') / f'recherche_{master}'
    folder.mkdir(parents=True, exist_ok=True)
    found = []
    for w in draw_worlds(master, count, known_seeds(rows)):
        t0 = time.time()
        d, st, cells, hops = follow_in_cube(w['reglages'], w['graine'])
        travels = d >= TRAVEL and st >= STRAIGHT
        line = dict(graine_maitresse=master, numero=w['numero'], graine=w['graine'], distance=round(d, 2), rectitude=round(st, 3),
                    cases=cells, sauts_suivi=hops, voyage=travels, secondes=round(time.time() - t0), reglages=w['reglages'])
        with open(folder / 'recherche.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(line) + '\n')
        name = especes.names(np.asarray(w['reglages']['P'], float).reshape(1, -1), np.array([-1]), [0])[0][2]
        say(f"{w['numero'] + 1}/{count}  {name}: {d:.1f} cases, rectitude {st:.2f}" + ('  -> voyage' if travels else ''))
        if travels:
            e = entry_from(w['reglages'], w['graine'], 3, found_with=f"search, master seed {master}, world {w['numero']}")
            p = folder / f"planeur_{master}_{w['numero']:03d}.json"
            if not p.exists():
                p.write_text(json.dumps(e, indent=1), encoding='utf-8')
            found.append(e)
    return found


def search_day(count=10, folder=None, date=None, numbers=None, say=print, univers=1):
    """Mine the day's seed space: run `count` of its worlds (drawn at random among the 1,000, or the given numbers) in
    the cube of 32, and write an entry for each world whose body travels. Those entries count in the day's ranking."""
    date = date or today()
    if numbers is None:
        numbers = sorted(int(x) for x in np.random.default_rng().choice(DAY_WORLDS, size=min(count, DAY_WORLDS), replace=False))
    folder = Path(folder or '.') / (f'jour_{date}' + (f'_univers_{univers}' if univers != 1 else ''))
    folder.mkdir(parents=True, exist_ok=True)
    found = []
    for i, k in enumerate(numbers):
        w = day_world(date, k, univers)
        t0 = time.time()
        d, st, cells, hops = follow_in_cube(w['reglages'], w['graine'], emptied=TWO_CHANNEL.get(univers, -1))
        travels = d >= TRAVEL and st >= STRAIGHT
        with open(folder / 'recherche.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(dict(date=date, univers=univers, numero=k, distance=round(d, 2), rectitude=round(st, 3), cases=cells, sauts_suivi=hops,
                                    voyage=travels, secondes=round(time.time() - t0))) + '\n')
        e = day_entry(date, k, univers=univers)
        say(f"{i + 1}/{len(numbers)}  world {k} of universe {univers} of {date}, {auto_name(e)}: {d:.1f} cases, rectitude {st:.2f}" + ('  -> voyage' if travels else ''))
        if travels:
            p = folder / f'planeur_{date}_{univers:03d}_{k:03d}.json'
            if not p.exists():
                p.write_text(json.dumps(dict(format=FORMAT, jour=dict(date=date, numero=k, **({'univers': univers} if univers != 1 else {}))), indent=1), encoding='utf-8')
            found.append(e)
    return found


# ---------- the command line: python -m primordial tournoi ...
def main(args):
    """tournoi verifier FICHIER | tournoi fiche CODE [VAR] | tournoi chercher [N] [GRAINE_MAITRESSE]
    tournoi jour [DOSSIER]   the daily run: the open GitHub issues (or the entries in DOSSIER), checked here
    tournoi parametres [DATE]   the global parameters of a day (today, UTC, by default)
    chercher with no master seed mines the seed space of the day; with one, a space of your own (all-time ranking only)
    chercher N uU   mines universe U (1 to 100) of the day; 11, 22 ... 99 are two-channel universes"""
    what = args[0] if args else ''
    if what == 'verifier' and len(args) > 1:
        e = check(Path(args[1]).read_text(encoding='utf-8'))
        print(f'{full_name(e)}  ({fingerprint(e)[:12]})  open space, box {SIDE}, {STEPS} steps...', flush=True)
        r = measure(e, progress=lambda t, n: print(f'  {t}/{n}', end='\r', flush=True))
        print(json.dumps({k: v for k, v in r.items() if k != 'chemin_tous_50_pas'}, indent=1))
        return 0
    if what == 'fiche' and len(args) > 1:
        e = entry_of(args[1], var=' '.join(args[2:]) or None)
        p = Path(f'planeur_{args[1]}.json')
        if p.exists():
            raise SystemExit(f'{p} exists already: nothing is written over')
        p.write_text(json.dumps(e, indent=1), encoding='utf-8')
        print(f'{full_name(e)}: {p}')
        return 0
    if what == 'jour':
        items = from_folder(args[1]) if len(args) > 1 else fetch_issues()
        print(f'{len(items)} entries to read.', flush=True)
        day(items)
        print(f'Done. Registry, checks and the answers to post: {HOME}')
        return 0
    if what == 'parametres':
        print(json.dumps(day_params(args[1] if len(args) > 1 else None), indent=1, ensure_ascii=False))
        return 0
    if what == 'chercher':
        from .app.vivant import default_folder
        n = int(args[1]) if len(args) > 1 else 10
        where = default_folder().parent / 'tournoi'
        if len(args) > 2 and args[2].lower().startswith('u'):           # tournoi chercher 10 u37: universe 37 of the day
            found = search_day(n, where, univers=int(args[2][1:]))
        else:
            found = search(int(args[2]), n, where) if len(args) > 2 else search_day(n, where)
        print(f'{len(found)} world(s) out of {n} with a body that travels.')
        return 0
    print(main.__doc__)
    return 1
