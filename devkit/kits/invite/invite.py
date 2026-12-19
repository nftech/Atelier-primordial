"""Guest alone (kit 'invite', dev kit 1.2.4, for kit 1.25.9): each glider, ALONE, in every other glider's world.

The table of meetings showed a guest turning right round in its host's world. Was it the meeting, or only the host's
physics? This is the control: the same formed body (grown alone in its own world), placed the same way in a cube of
the same size, with nobody else in it; once at home (its own physics), once in each other glider's physics, keeping
its own rule when the engine allows it (as in Mirrors and mixes: one world has one physics, its kernels and laws).

For each host: does it still travel, at what share of its speed at home, and by how many degrees its heading differs
from home. A turn found here, alone, is the host's physics and not the meeting. It plugs into: gliders.
Saved in <data folder>/invite/: reglages.json, resultats.csv, the moments. Exploratory; nothing is declared alive.
"""
import numpy as np

from primordial.app import banc_kit as K

L = K.L
TOOL = dict(key='invite', nom=L('Invité seul', 'Guest alone'), prise='planeur',
            quoi=L('Chaque planeur, seul, dans le monde de chaque autre : le témoin de la table des rencontres',
                   'Each glider, alone, in every other glider\'s world: the control for the table of meetings'))
K.TOOLS['invite'] = TOOL['nom']
VERDICT = 'voyage'


def world_for(host, guest_field, guest, n):
    """(universe, rule kept?) : the host's physics in a cube of n, holding only the guest's body in the middle."""
    from primordial import robustesse as R, tournoi as T, univers3d as U
    from primordial.bases import universe
    eh, eg = T.entry_of(host), T.entry_of(guest)
    sh, sg = U.from_json(dict(R.parts(eh)[0], rate=0.)), U.from_json(dict(R.parts(eg)[0], rate=0.))
    sh['murs'] = [0, 0, 0]
    u = universe(sh, n=n, channels=R.parts(eh)[2])
    u.A[:] = 0
    u.G[:] = 0
    own = len(sg['r']) == u.K
    P, Q = (np.array(sg['P'], float)[0], np.array(sg['Q'], float)[0]) if own else (u.P[0], u.Q[0])
    u.plant(P, Q, [(n - 1) / 2] * 3, block=guest_field)
    return u, own


def centred(A):
    """A body brought to the middle of its cube (whole cells, faces joining)."""
    from primordial.app.regard import centre_of
    n = A.shape[1]
    return np.roll(A, [int(round(n / 2 - x)) for x in centre_of(A.sum(axis=0))], axis=(1, 2, 3))


def jobs(how, mode='ref'):
    """One job a (guest, host): the guest at home first, so the others can be compared with it."""
    cache, home = {}, {}

    def job(host, guest):
        def fn(batch, d):
            if guest not in cache:
                cache[guest] = centred(np.array(K.grown(guest, how['warm']).u.A, float))
            u, own = world_for(host, cache[guest], guest, how['side'])
            rows = K.run_world(u, how['steps'], batch)
            v, h = K.speed(rows), K.heading(rows)
            if host == guest:
                home[guest] = (v, h)
            v0, h0 = home.get(guest, (None, None))
            n, share = K.bodies(u)
            turn = K.angle(h, h0) if host != guest else 0.
            return dict(hote=host, invite=guest, regle='la sienne' if own else 'matiere seule', voyage=K.travels(rows), vitesse=round(v, 3),
                        part_vitesse=round(v / v0, 3) if v0 else None, virage=None if turn is None else round(turn, 1), corps=n, part_plus_grand=round(share, 3))
        return fn
    return [(f'{g} ' + (L('chez lui', 'at home') if h == g else L(f'chez {h}', f'in {h}\'s world')), job(h, g))
            for g in how['codes'] for h in [g] + [c for c in how['codes'] if c != g]]


def grid(rows, codes):
    """The grid as html: a line a guest, a column a host."""
    def cell(g, h):
        r = next((x for x in rows if x['invite'] == g and x['hote'] == h), None)
        if r is None:
            return ''
        if not r['corps']:
            return L('dissous', 'dissolved')
        if not r['voyage']:
            return L('ne voyage plus', 'stops')
        return f"{r['vitesse']:.1f}" + ('' if g == h else f" · {r['virage']:.0f}°" if r['virage'] is not None else '')
    head = ''.join(f'<th>&nbsp;{L("chez", "in")} {h}&nbsp;</th>' for h in codes)
    return '<table cellspacing="0" border="1"><tr><th></th>' + head + '</tr>' + ''.join(
        f'<tr><th>{g}</th>' + ''.join(f'<td align="center">&nbsp;{cell(g, h)}&nbsp;</td>' for h in codes) + '</tr>' for g in codes) + '</table>'


class Panel(K.Panel):
    NAME = 'invite'
    NOTE = L('<b>Invité seul</b><br>Chaque planeur coché, seul, dans le monde de chaque autre : voyage-t-il encore, à quelle vitesse, et de combien '
             'tourne-t-il par rapport à chez lui ? Un demi-tour vu ici, sans personne en face, vient de la physique de l’hôte, pas de la rencontre.',
             '<b>Guest alone</b><br>Each glider ticked, alone, in every other one\'s world: does it still travel, how fast, and by how much does it '
             'turn compared with home? A turn seen here, with nobody in front of it, comes from the host\'s physics, not from the meeting.')

    def controls(self):
        self.list = K.ticks([(c, f'{n} ({c})') for c, n in K.names().items()], first=3)
        self.side, self.steps = K.combo([(n, L(f'cube de {n}', f'cube of {n}')) for n in (48, 64, 96)]), K.spin(100, 20000, 400, 100)
        return [(L('Les planeurs', 'The gliders'), self.list), (L('Le monde', 'The world'), self.side), (L('Pas par essai', 'Steps per run'), self.steps)]

    def take(self, what):
        from PySide6.QtCore import Qt
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.ItemDataRole.UserRole) == what[1]:
                self.list.item(i).setCheckState(Qt.CheckState.Checked)

    def how(self):
        return dict(codes=K.ticked(self.list), side=self.side.currentData(), steps=self.steps.value(), warm=300)

    def jobs(self, how):
        return jobs(how) if how['codes'] else []

    def report(self, rows, done):
        if not rows:
            return ''
        text = L('Vitesse (cases par 100 pas) · virage par rapport à chez lui :<br>', 'Speed (cells per 100 steps) · turn compared with home:<br>') + grid(rows, self.run_.how['codes'])
        away = [r for r in rows if r['hote'] != r['invite']]
        if done and away:
            back = sum(1 for r in away if r['voyage'] and r['virage'] is not None and r['virage'] > 120)
            text += '<br>' + L(f"{sum(r['voyage'] for r in away)} sur {len(away)} voyagent encore ailleurs ; {back} en faisant demi-tour (plus de 120°).",
                               f"{sum(r['voyage'] for r in away)} of {len(away)} still travel away from home; {back} of them turned right round (more than 120°).")
        return text


def make(main):
    return Panel(main)
