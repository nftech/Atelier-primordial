"""Gas of gliders (kit 'gaz', dev kit 1.2.4, for kit 1.25.9): many copies of one glider in one world. At what
crowding do they stop passing each other and start merging?

One glider is grown alone, then N copies of its formed body are placed in a cube whose faces join, in its own
physics: at random places (not closer than `gap` cells), each turned a random way (one of the 48 ways a cube can be
turned or mirrored, which the engine treats alike). N goes up a ladder: 2, 4, 8, 16… For each: how many bodies are
left at the end, and the share of the matter the largest holds. « They merge » here: fewer than KEEP (75 %) of the
bodies placed are left (a PROPOSAL). It plugs into: a glider.
Saved in <data folder>/gaz/. One draw a crowding: exploratory. Nothing here is declared alive.
"""
import numpy as np

from primordial.app import banc_kit as K

L = K.L
TOOL = dict(key='gaz', nom=L('Gaz de planeurs', 'Gas of gliders'), prise='planeur',
            quoi=L('Beaucoup de copies d’un planeur dans un monde : à quelle densité cessent-ils de se croiser pour fusionner ?',
                   'Many copies of one glider in one world: at what crowding do they stop passing and start merging?'))
K.TOOLS['gaz'] = TOOL['nom']
KEEP = .75


def turned(F, rng):
    """The body turned one of the 48 ways of a cube: its axes in a random order, each flipped or not."""
    F = np.transpose(F, (0,) + tuple(1 + rng.permutation(3)))
    for ax in range(3):
        if rng.random() < .5:
            F = np.flip(F, axis=ax + 1)
    return np.ascontiguousarray(F)


def places(n, count, gap, rng, tries=4000):
    """Up to `count` points of a cube of n whose faces join, no two closer than `gap`."""
    out = []
    for _ in range(tries):
        if len(out) >= count:
            break
        p = rng.uniform(0, n, 3)
        if all(np.linalg.norm((p - q + n / 2) % n - n / 2) >= gap for q in out):
            out.append(p)
    return out


def gas(F, n, count, gap, seed):
    """(matter (C, n, n, n), how many were placed): copies of the body F (C, m, m, m), centred in its cube."""
    rng = np.random.default_rng(seed)
    m = F.shape[1]
    A = np.zeros((F.shape[0], n, n, n))
    pts = places(n, count, gap, rng)
    for p in pts:
        block = np.zeros_like(A)
        block[:, :m, :m, :m] = turned(F, rng)
        A += np.roll(block, [int(round(c - m / 2)) for c in p], axis=(1, 2, 3))
    return A, len(pts)


def jobs(how, mode='ref'):
    base = {}

    def job(count):
        def fn(batch, d):
            from primordial import robustesse as R, tournoi as T, univers3d as U
            from primordial.app.regard import centre_of
            from primordial.bases import universe
            if 'F' not in base:
                A = np.array(K.grown(how['code'], how['warm']).u.A, float)
                base['F'] = np.roll(A, [int(round(A.shape[1] / 2 - x)) for x in centre_of(A.sum(axis=0))], axis=(1, 2, 3))
            e = T.entry_of(how['code'])
            s = U.from_json(dict(R.parts(e)[0], rate=0.))
            s['murs'] = [0, 0, 0]
            u = universe(s, n=how['side'], channels=base['F'].shape[0])
            A, placed = gas(base['F'], how['side'], count, how['gap'], how['seed'] + count)
            u.A[:] = A
            u.G[:] = 0
            m0 = float(u.A.sum())
            K.run_world(u, how['steps'], batch)
            left, share = K.bodies(u)
            return dict(places=placed, par_100k=round(placed * 1e5 / how['side'] ** 3, 2), corps_fin=left, part_restante=round(left / max(placed, 1), 3),
                        fusionnent=bool(left < KEEP * placed), part_plus_grand=round(share, 3), derive=abs(float(u.A.sum()) / m0 - 1))
        return fn
    return [(L(f'{c} planeurs', f'{c} gliders'), job(int(c))) for c in how['nombres']]


class Panel(K.Panel):
    NAME = 'gaz'
    NOTE = L('<b>Gaz de planeurs</b><br>N copies du même planeur, placées au hasard et tournées au hasard, dans son propre monde. N monte : 2, 4, 8, 16… '
             'Combien de corps reste-t-il ? À partir de quelle densité fusionnent-ils ?',
             '<b>Gas of gliders</b><br>N copies of the same glider, placed and turned at random, in its own world. N goes up: 2, 4, 8, 16… How many bodies '
             'are left? From what crowding do they merge?')

    def controls(self):
        from PySide6.QtWidgets import QLineEdit
        self.counts, self.side = QLineEdit('2 4 8 16'), K.combo([(n, L(f'cube de {n}', f'cube of {n}')) for n in (48, 64, 96, 128)], 64)
        self.gap, self.steps, self.seed = K.spin(6, 60, 14), K.spin(100, 20000, 400, 100), K.spin(1, 99999, 1)
        return [(L('Le planeur', 'The glider'), self.glider_box()), (L('Combien de copies', 'How many copies'), self.counts), (L('Le monde', 'The world'), self.side),
                (L('Écart minimal au départ (cases)', 'Least gap at the start (cells)'), self.gap), (L('Pas par essai', 'Steps per run'), self.steps), (L('Graine', 'Seed'), self.seed)]

    def how(self):
        return dict(code=self.glider.currentData(), nombres=[int(c) for c in K.numbers(self.counts.text(), 1)], side=self.side.currentData(), gap=self.gap.value(),
                    steps=self.steps.value(), seed=self.seed.value(), warm=300)

    def jobs(self, how):
        return jobs(how)

    def report(self, rows, done):
        if not rows:
            return ''
        text = K.table(rows, [('places', L('placés', 'placed')), ('par_100k', L('pour 100 000 cases', 'per 100,000 cells')), ('corps_fin', L('corps à la fin', 'bodies at the end')),
                              ('part_restante', L('part restante', 'share left')), ('fusionnent', L('fusionnent', 'merge')), ('part_plus_grand', L('le plus grand (part)', 'the largest (share)'))])
        if done:
            first = next((r for r in rows if r['fusionnent']), None)
            text += '<br>' + (L('Aucune fusion nette aux densités essayées.', 'No clear merging at the crowdings tried.') if first is None else
                              L(f"<b>Ils fusionnent à partir de {first['places']} planeurs</b> ({first['par_100k']} pour 100 000 cases).",
                                f"<b>They merge from {first['places']} gliders</b> ({first['par_100k']} per 100,000 cells)."))
        return text


def make(main):
    return Panel(main)
