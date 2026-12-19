"""Mirrors (kit 'miroirs', dev kit 1.2.2, for kit 1.25.6; devkit/BUILD_ON_TOP.md, step 3): a glider and its exact mirror image, sent at each other.

The engine treats a world and its mirror image alike (its kernels have no left or right), so a glider and its mirror
image, placed symmetrically about a plane, stay each other's reflection: where they meet, each behaves as if it met
a perfect mirror wall (reflection). Shift one sideways and the meeting is glancing; put a slab of matter in the plane
and both must cross it (refraction, absorption, a mess). The cube's faces join, so they meet again across them.

How a run is set up (all from the glider's own Study 10 start, settings and seed, mutation off):
  1. its heading: the ball runs alone for 300 steps in Study 10's cube of 32; the axis it goes furthest along is the
     mirror's axis;
  2. the glider is placed `gap` / 2 cells before the mirror plane, heading for it; its mirror image is the same
     field reflected across the plane, shifted sideways by `offset` cells (0: a perfect mirror);
  3. optional: a slab of matter in the plane, `thickness` cells thick, `density` matter a cell (the same rule).
Measured as it goes: the bodies (pieces of at least 20 cells above 0.1), the largest, the matter (conserved), and how
far the world is from its own mirror image (0: perfect reflection; a shift or a slab breaks it on purpose).
Seen with the Atelier's Regard (app/regard.py): the 3D view follows the matter, the mirror plane (and the slab) is
drawn in it and on the three flat views of the whole cube, the curves show the measures, and the moment the number of
bodies changes (they meet, merge, split) is marked in purple. A small copy of the picture is kept every 50 steps, to go
back with the slider, even after the run (« Look at a past run »).
Saved in <data folder>/miroirs/: the start (npz), the settings (json), the series (csv), the moments, the video if asked.
PROPOSALS: every number here. Nothing here is declared alive.
"""
import json
import math
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
                               QLineEdit, QPushButton, QSpinBox, QVBoxLayout, QWidget)

def L(fr, en):
    """The kit's own words: French when the Atelier is in French, else English (an add-on is not in the catalogue)."""
    try:
        from primordial.i18n import chosen
        return fr if str(chosen()).startswith('fr') else en
    except Exception:
        return fr


TOOL = dict(key='miroirs', prise='planeur', nom=L('Miroirs et mélanges', 'Mirrors and mixes'),
            quoi=L('Un planeur rencontre son reflet exact, ou un autre planeur : de face, par derrière, en croix, côte à côte',
                   'A glider meets its exact reflection, or another glider: head-on, from behind, crossing, side by side'))


# ---------- the world
def heading(entry, steps=300):
    """The unit vector a glider's ball travels along, alone, in Study 10's cube of 32 (robustesse.Setting)."""
    from primordial import robustesse as R
    s = R.Setting(entry, 'ref')
    s.end = steps
    s.advance(steps)
    d = np.array(s.rows[-1][1:4]) - np.array(s.rows[0][1:4])
    n = float(np.linalg.norm(d))
    return d / n if n > 1e-6 else np.array([1., 0., 0.]), n


def place(field, n, centre):
    """A (C, m, m, m) field put into a wrapped (C, n, n, n) cube, its middle at `centre` (cells)."""
    C, m = field.shape[0], field.shape[1]
    out = np.zeros((C, n, n, n))
    out[:, :m, :m, :m] = field
    shift = [int(round(c - m / 2)) for c in centre]
    return np.roll(out, shift, axis=(1, 2, 3))


def mirrored(A, axis):
    """The world reflected across the plane through the cube's middle, perpendicular to `axis` (0, 1 or 2)."""
    return np.flip(A, axis=axis + 1)


def build(entry, n=96, gap=40, offset=0, thickness=0, density=.05, head=None):
    """(universe, start matter A, info) of a mirror world."""
    from primordial import tournoi as T
    from primordial import univers3d as U
    from primordial.bases import universe
    from primordial.espace_ouvert import _ball
    from primordial.robustesse import parts
    settings, seed, channels, emptied = parts(entry)
    s = U.from_json(dict(settings, rate=0.))
    s['murs'] = [0, 0, 0]
    cfg = T.BALL
    ball = _ball(int(cfg['ball_cells']), float(cfg['ball_matter']), channels, int(cfg['n_rand']), seed, emptied)
    h, run = head if head is not None else heading(entry)
    axis = int(np.argmax(np.abs(h)))
    sign = 1. if h[axis] >= 0 else -1.
    mid = (n - 1) / 2
    centre = [mid, mid, mid]
    centre[axis] = mid - sign * gap / 2                       # before the plane, heading for it
    A = place(ball, n, centre)
    B = mirrored(A, axis)
    if offset:
        side = (axis + 1) % 3
        B = np.roll(B, int(offset), axis=side + 1)
    W = A + B
    if thickness > 0 and density > 0:                        # a slab of matter in the mirror plane, smooth edges
        x = np.arange(n) - mid
        prof = 1. / (1. + np.exp((np.abs(x) - thickness / 2) / .8))
        shape = [1, 1, 1]
        shape[axis] = n
        slab = np.broadcast_to(prof.reshape(shape), (n, n, n)).copy()
        slab *= density * thickness * n * n / max(slab.sum(), 1e-12)
        k = [c for c in range(W.shape[0]) if c not in emptied] or [0]
        for c in k:
            W[c] += slab / len(k)
    u = universe(s, n=n, channels=W.shape[0])
    u.A[:] = W
    u.G[:] = 0
    info = dict(axe=axis, sens=sign, cap=[round(float(v), 3) for v in h], course_seule=round(float(run), 2), cote=n, ecart=gap,
                decalage=offset, epaisseur=thickness, densite=density)
    return u, W, info


# ---------- mixing two different gliders (1.25.3)
MEETINGS = [('face', L('de face', 'head-on')), ('poursuite', L('B derrière A, même sens', 'B behind A, same way')),
            ('croix', L('en croix (à angle droit)', 'crossing (at a right angle)')), ('voisins', L('nés côte à côte', 'born side by side'))]
HOST_COLOUR, GUEST_COLOUR = (79, 209, 165), (242, 166, 90)        # the host's rule, the guest's rule


def grown(entry, steps=300):
    """A glider grown alone in its own world (Study 10's cube of 32, robustesse.Setting): (its matter (C, 32, 32, 32)
    turned round the wrapped edges so its centre is in the middle, its heading, how far it went). This is the smart
    pipette: the body is taken formed, from its own physics, whole."""
    from primordial import robustesse as R
    from primordial.app.regard import centre_of
    s = R.Setting(entry, 'ref')
    s.end = steps
    s.advance(steps)
    d = np.array(s.rows[-1][1:4]) - np.array(s.rows[0][1:4])
    run = float(np.linalg.norm(d))
    A = np.array(s.u.A, float)
    n = A.shape[1]
    c = centre_of(A.sum(0))
    A = np.roll(A, [int(round(n / 2 - x)) for x in c], axis=(1, 2, 3))
    return A, (d / run if run > 1e-6 else np.array([1., 0., 0.])), run


def turned(field, h, axis_to, sign_to):
    """The body turned so that its heading `h` points along `axis_to` with the sign `sign_to`: two axes swapped, and a
    flip when needed. The engine treats a world and such an image of it alike (its kernels are round)."""
    a = int(np.argmax(np.abs(h)))
    f = np.swapaxes(field, a + 1, axis_to + 1) if a != axis_to else field
    if (1. if h[a] >= 0 else -1.) != sign_to:
        f = np.flip(f, axis=axis_to + 1)
    return np.ascontiguousarray(f)


def build_mix(entry_a, entry_b, host='a', meeting='face', n=96, gap=40, offset=0, warm=300, bodies=None):
    """(universe, start matter, info) of a world where glider A meets glider B.

    One world has one physics: its kernels and laws are the HOST's (A's or B's world, your choice). The guest comes
    with its formed body and, when both worlds have the same number of kernels, its own rule (its weights P and Q, a
    second rule row: the engine lets each cell carry its rule, univers3d.plant). So the guest is not in its home
    physics: seeing what it does in the other's world is the comparison. Each body is first grown alone `warm` steps in
    its own world, then placed. info['regle_invitee'] says whether the guest kept its rule ('la sienne') or brought
    only its matter ('matiere seule'). `bodies`, when given, is (grown(entry_a), grown(entry_b)) already made: a
    table of many meetings grows each glider once (the kit 'rencontres'). info['cap_a'] and info['cap_b'] are the
    headings the two bodies start with, as unit vectors."""
    from primordial import univers3d as U
    from primordial.bases import universe
    from primordial.robustesse import parts
    (fa, ha, run_a), (fb, hb, run_b) = bodies if bodies is not None else (grown(entry_a, warm), grown(entry_b, warm))
    ha, hb = np.array(ha, float), np.array(hb, float)

    def turn_vector(h, axis_to, sign_to):                     # the heading, turned as turned() turns the body
        h = h.copy()
        a = int(np.argmax(np.abs(h)))
        h[a], h[axis_to] = h[axis_to], h[a]
        if (1. if h[axis_to] >= 0 else -1.) != sign_to:
            h[axis_to] = -h[axis_to]
        return h
    axis = int(np.argmax(np.abs(ha)))
    sign = 1. if ha[axis] >= 0 else -1.
    side, third = (axis + 1) % 3, (axis + 2) % 3
    mid = (n - 1) / 2
    ca, cb = [mid] * 3, [mid] * 3
    if meeting == 'face':
        ca[axis], cb[axis] = mid - sign * gap / 2, mid + sign * gap / 2
        fb, hb = turned(fb, hb, axis, -sign), turn_vector(hb, axis, -sign)
        cb[side] += offset
    elif meeting == 'poursuite':
        ca[axis], cb[axis] = mid + sign * gap / 2, mid - sign * gap / 2
        fb, hb = turned(fb, hb, axis, sign), turn_vector(hb, axis, sign)
        cb[side] += offset
    elif meeting == 'croix':
        ca[axis], cb[side] = mid - sign * gap / 2, mid - gap / 2
        fb, hb = turned(fb, hb, side, 1.), turn_vector(hb, side, 1.)
        cb[third] += offset
    else:                                                     # born side by side: each keeps its own heading
        ca[side], cb[side] = mid - gap / 2, mid + gap / 2
        cb[axis] += offset
    bodies = dict(a=(entry_a, fa, ca), b=(entry_b, fb, cb))
    (eh, fh, ch), (eg, fg, cg) = bodies[host], bodies['b' if host == 'a' else 'a']
    sh, sg = U.from_json(dict(parts(eh)[0], rate=0.)), U.from_json(dict(parts(eg)[0], rate=0.))
    sh['murs'] = [0, 0, 0]
    u = universe(sh, n=n, channels=fh.shape[0])
    u.A[:] = place(fh, n, ch)
    u.G[:] = 0
    own = len(sg['r']) == u.K
    P, Q = (np.array(sg['P'], float)[0], np.array(sg['Q'], float)[0]) if own else (u.P[0], u.Q[0])
    rule, added = u.plant(P, Q, cg, block=fg)
    info = dict(axe=axis, sens=sign, cote=n, ecart=gap, decalage=offset, rencontre=meeting, hote=host, regle=int(rule),
                regle_invitee='la sienne' if own else 'matiere seule', course_a=round(run_a, 2), course_b=round(run_b, 2),
                canaux_hote=int(fh.shape[0]), canaux_invite=int(fg.shape[0]), matiere_invitee=round(added, 6),
                cap_a=[round(float(x), 4) for x in ha], cap_b=[round(float(x), 4) for x in hb])
    return u, u.A.copy(), info


def measure_mix(u, rule):
    from primordial import corps
    T = u.A.sum(0)
    lab = corps.label(T > corps.THR)
    cells = np.bincount(lab.ravel())
    cells[0] = 0
    total = max(float(T.sum()), 1e-12)
    guest = float(T[u.G == rule].sum()) / total
    return dict(corps=int((cells >= corps.MIN_CELLS).sum()), plus_grand=int(cells.max()) if len(cells) else 0,
                matiere=float(T.sum()), part_invite=round(guest, 6), part_hote=round(1 - guest, 6))


def colours_mix(u, rule, level):
    """The picture where the colour says whose rule the matter carries: the host's in green, the guest's in orange."""
    v = u.rgba(level=level, show='canaux').copy()
    g = u.G == rule
    v[..., :3] = np.where(g[..., None], np.array(GUEST_COLOUR, np.uint8), np.array(HOST_COLOUR, np.uint8))
    return v


def events_mix(before, now, guest_name):
    out = []
    if before and before['corps'] != now['corps']:
        out.append(L(f"{before['corps']} → {now['corps']} corps", f"{before['corps']} → {now['corps']} bodies"))
    if before:
        for lim, fr, en in ((.01, 'n’a plus de matière', 'has no matter left'), (.5, 'porte plus de la moitié', 'carries more than half')):
            if (before['part_invite'] < lim) != (now['part_invite'] < lim):
                gone = now['part_invite'] < lim
                if lim == .01 and gone:
                    out.append(L(f'la règle de {guest_name} {fr}', f"{guest_name}'s rule {en}"))
                elif lim == .5 and not gone:
                    out.append(L(f'la règle de {guest_name} {fr}', f"{guest_name}'s rule {en}"))
    return out


SERIES_MIX = [('corps', L('corps', 'bodies'), False), ('plus_grand', L('le plus grand (cases)', 'the largest (cells)'), False),
              ('part_hote', L('part sous la règle de l’hôte', 'share under the host’s rule'), False),
              ('part_invite', L('part sous la règle de l’invité', 'share under the guest’s rule'), False), ('matiere', L('matière', 'matter'), False)]


def measure(u, axis):
    from primordial import corps
    A = u.A
    T = A.sum(0)
    lab = corps.label(T > corps.THR)
    cells = np.bincount(lab.ravel())
    cells[0] = 0
    asym = float(np.abs(A - mirrored(A, axis)).sum() / max(float(A.sum()), 1e-12) / 2)
    return dict(corps=int((cells >= corps.MIN_CELLS).sum()), plus_grand=int(cells.max()) if len(cells) else 0,
                matiere=float(T.sum()), asymetrie=round(asym, 6))


SERIES = [('corps', L('corps', 'bodies'), False), ('plus_grand', L('le plus grand (cases)', 'the largest (cells)'), False),
          ('asymetrie', L('écart à son reflet', 'distance from its reflection'), True), ('matiere', L('matière', 'matter'), False)]


def events_of(before, now, perfect):
    """What happened between two measures: the number of bodies changed, or a perfect mirror stopped being one."""
    out = []
    if before and before['corps'] != now['corps']:
        out.append(L(f"{before['corps']} → {now['corps']} corps", f"{before['corps']} → {now['corps']} bodies"))
    if perfect and before and before['asymetrie'] < 1e-6 <= now['asymetrie']:
        out.append(L('la symétrie se casse', 'the symmetry breaks'))
    return out


class Steady:
    """The number of bodies, said only once it has held for `hold` measures in a row: a body that flickers round the
    size threshold is not an event (a mix can change its count every ten steps)."""

    def __init__(self, hold=3):
        self.hold, self.said, self.maybe, self.streak = hold, None, None, 0

    def tell(self, n):
        """(count before, count now) as they are to be said."""
        before = self.said
        if self.said is None:
            self.said = n
        elif n == self.said:
            self.maybe, self.streak = None, 0
        else:
            self.streak = self.streak + 1 if n == self.maybe else 1
            self.maybe = n
            if self.streak >= self.hold:
                self.said, self.maybe, self.streak = n, None, 0
        return (self.said if before is None else before), self.said


class Run(QThread):
    def __init__(self, source, how, folder, video=None, look=None):
        super().__init__()
        self.source, self.how, self.folder, self.video, self.look = source, how, folder, video, look
        self.stop, self.paused, self.t, self.ms, self.last, self.image, self.error, self.done_path = False, False, 0, None, {}, None, None, None
        self.steps = int(how.get('steps', 3000))
        self.phase = ''

    def run(self):
        try:
            from primordial import films as F
            from primordial.app.regard import framed, level_of
            from primordial.app.travaux import frame, free, plain, SIZES
            self.phase = 'cap'
            other = self.how.get('other')                          # another glider to mix with, or None: its mirror image
            if other:
                u, W, info = build_mix(self.source['entree'], other['entree'], self.how['host'], self.how['meeting'], self.how['n'],
                                       self.how['gap'], self.how['offset'])
                rule = info['regle']
                host, guest = (self.source, other) if info['hote'] == 'a' else (other, self.source)
                info.update(nom_b=other['nom'], code_b=other['code'], entree_b=other['entree'], nom_hote=host['nom'], nom_invite=guest['nom'])
                title, stem = f"{self.source['nom']} × {other['nom']}", f"melange_{plain(self.source['code'])}_{plain(other['code'])}"
            else:
                u, W, info = build(self.source['entree'], self.how['n'], self.how['gap'], self.how['offset'], self.how['thickness'], self.how['density'])
                title, stem = f"{self.source['nom']} · " + L('miroir', 'mirror'), f"miroir_{plain(self.source['code'])}"
            self.info, axis, self.title = info, info['axe'], title
            base = Path(self.folder)
            base.mkdir(parents=True, exist_ok=True)
            k = 1
            while (base / f"{stem}_{k:03d}").exists():
                k += 1
            d = base / f"{stem}_{k:03d}"
            d.mkdir()
            self.done_path = d
            np.savez_compressed(d / 'depart.npz', A=W, **({'G': u.G} if other else {}))
            (d / 'reglages.json').write_text(json.dumps(dict(format='melange/1' if other else 'miroir/1', titre=title, nom=self.source['nom'], code=self.source['code'],
                                                             entree=self.source['entree'], **info), ensure_ascii=False, indent=1), encoding='utf-8')
            n, perfect = info['cote'], not other and not self.how['offset'] and not self.how['thickness']
            keys = ['corps', 'plus_grand', 'matiere'] + (['part_hote', 'part_invite'] if other else ['asymetrie'])
            if self.look is not None:
                self.look.set_series(SERIES_MIX if other else SERIES)
                self.look.start(title, d, every=50)
                self.look.set_marks([] if other else [dict(axis=axis, at=(n - 1) / 2, width=self.how['thickness'], label=L('miroir', 'mirror'))])
            self.events, steady = [], Steady()
            csv = open(d / 'serie.csv', 'w', encoding='utf-8')
            csv.write('pas,' + ','.join(keys) + '\n')
            enc = None
            if self.video:
                Wv, Hv, mb = SIZES[self.video['size']]
                enc = F.Encoder(free(d, 'video', '.mp4'), Wv, Hv, 30, seconds=self.steps / 10 / 30, mb=mb)
            self.phase = 'run'
            t0 = time.time()
            for t in range(self.steps + 1):
                while self.paused and not self.stop:
                    time.sleep(.2)
                if self.stop:
                    break
                if t:
                    u.step()
                self.t = t
                self.ms = (time.time() - t0) * 1000 / max(t, 1)
                if t % 10 == 0:
                    before, self.last = self.last, (measure_mix(u, rule) if other else measure(u, axis))
                    was, now = steady.tell(self.last['corps'])
                    b_, n_ = (dict(before, corps=was) if before else before), dict(self.last, corps=now)
                    happened = events_mix(b_, n_, info['nom_invite']) if other else events_of(b_, n_, perfect)
                    self.events += [(t, e) for e in happened]
                    csv.write(f'{t},' + ','.join(f'{self.last[k]:.9g}' for k in keys) + '\n')
                    level = level_of(u.A.sum(0))
                    show = self.look.view() if self.look is not None else self.how.get('colour', 'canaux')
                    vol = colours_mix(u, rule, level) if other and show == 'especes' else u.rgba(level=level, show='canaux' if show == 'especes' else show)
                    if self.look is not None:
                        self.look.feed(t, rgba=vol, measures=self.last, events=happened)
                    if enc is not None:
                        yaw = .6 + 2 * math.pi * t / 1200.
                        rgb = F.volume_picture(framed(vol)[0], 360, yaw=yaw, zoom=1.)
                        enc.add(frame(rgb, enc.w, enc.h, title, self.video.get('by'),
                                      L(f"pas {t} · {self.last['corps']} corps", f"step {t} · {self.last['corps']} bodies")
                                      + (' · ' + ' · '.join(happened) if happened else '')))
            if self.events:
                (d / 'evenements.txt').write_text(''.join(f'{t}\t{e}\n' for t, e in self.events), encoding='utf-8')
            csv.close()
            if enc is not None:
                self.video_path = enc.close()
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


# ---------- the tab
class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main, self.run_ = main, None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Miroirs et mélanges</b><br>Un planeur A rencontre <b>son reflet exact</b> (chacun se comporte comme '
                      'devant un mur-miroir parfait), ou <b>un autre planeur B</b>. Pour un mélange, chaque corps grandit d’abord '
                      'seul dans son propre monde, puis il est prélevé entier et posé dans le monde de l’hôte : un monde n’a '
                      'qu’une physique, celle de l’hôte ; l’invité garde sa règle (ses poids). Vert : la matière sous la règle '
                      'de l’hôte ; orange : sous celle de l’invité. Exploratoire.',
                      '<b>Mirrors and mixes</b><br>A glider A meets <b>its exact reflection</b> (each behaves as if it met a '
                      'perfect mirror wall), or <b>another glider B</b>. For a mix, each body first grows alone in its own world, '
                      'then it is picked up whole and put in the host’s world: a world has one physics, the host’s; the guest '
                      'keeps its rule (its weights). Green: the matter under the host’s rule; orange: under the guest’s. Exploratory.'))
        note.setWordWrap(True)
        left.addWidget(note)
        form = QFormLayout()
        self.glider, self.second = QComboBox(), QComboBox()
        self.second.addItem(L('son reflet exact (miroir)', 'its exact reflection (mirror)'), None)
        self.second.insertSeparator(1)
        self.fill_gliders()
        self.host = QComboBox()
        self.host.addItem(L('celui de A (B est l’invité)', 'A’s (B is the guest)'), 'a')
        self.host.addItem(L('celui de B (A est l’invité)', 'B’s (A is the guest)'), 'b')
        self.meeting = QComboBox()
        for k, text in MEETINGS:
            self.meeting.addItem(text, k)
        self.second.currentIndexChanged.connect(self.mode_changed)
        self.side = QComboBox()
        for n in (64, 80, 96, 128):
            self.side.addItem(L(f'cube de {n}', f'cube of {n}'), n)
        self.side.setCurrentIndex(2)
        self.gap = QSpinBox()
        self.gap.setRange(16, 120)
        self.gap.setValue(40)
        self.gap.setSuffix(L(' cases', ' cells'))
        self.offset = QSpinBox()
        self.offset.setRange(0, 40)
        self.offset.setSuffix(L(' cases', ' cells'))
        self.thick = QSpinBox()
        self.thick.setRange(0, 30)
        self.thick.setSuffix(L(' cases', ' cells'))
        self.density = QDoubleSpinBox()
        self.density.setRange(0., 2.)
        self.density.setDecimals(3)
        self.density.setValue(.05)
        self.steps = QSpinBox()
        self.steps.setRange(100, 100000)
        self.steps.setSingleStep(500)
        self.steps.setValue(3000)
        self.record = QCheckBox(L('Enregistrer une vidéo', 'Record a video'))
        self.size = QComboBox()
        from primordial.app.travaux import size_names
        for k, text in size_names():
            self.size.addItem(text, k)
        self.by = QLineEdit(main.setting('pseudo', '') if hasattr(main, 'setting') else '')
        for label, w in ((L('Le planeur A', 'Glider A'), self.glider), (L('Il rencontre', 'It meets'), self.second),
                         (L('Dans le monde de', 'In the world of'), self.host), (L('La rencontre', 'The meeting'), self.meeting),
                         (L('La taille du monde', 'The size of the world'), self.side), (L('Écart au départ', 'Gap at the start'), self.gap),
                         (L('Décalage de côté (0 : bien en face)', 'Shift sideways (0: straight on)'), self.offset),
                         (L('Couche de matière dans le miroir', 'Slab of matter in the mirror'), self.thick),
                         (L('Matière par case de la couche', 'Matter a cell in the slab'), self.density), (L('Pas', 'Steps'), self.steps),
                         ('', self.record), (L('Taille de la vidéo', 'Video size'), self.size), (L('Votre nom sur la vidéo', 'Your name on the video'), self.by)):
            form.addRow(label, w)
        left.addLayout(form)
        row = QHBoxLayout()
        self.go = QPushButton(L('Lancer', 'Start'))
        self.go.clicked.connect(self.toggle)
        folder = QPushButton(L('Le dossier', 'The folder'))
        folder.clicked.connect(lambda: main.folder_of(self.folder()))
        row.addWidget(self.go)
        row.addWidget(folder)
        left.addLayout(row)
        past = QPushButton(L('Regarder une course passée…', 'Look at a past run…'))
        past.setToolTip(L('Ses moments gardés et ses courbes, avec le curseur', 'Its kept moments and its curves, with the slider'))
        past.clicked.connect(self.look_past)
        left.addWidget(past)
        how = QLabel(L('<small>Vue 3D : glisser pour tourner, molette pour s’approcher, double clic pour recadrer. '
                       'Les vues plates montrent tout le cube vu à travers ; le cadre bleu est la partie montrée en 3D ; '
                       'le trait jaune, le miroir. En violet : le nombre de corps change.</small>',
                       '<small>3D view: drag to turn, wheel to come closer, double click to frame again. The flat views '
                       'show the whole cube seen through; the blue frame is the part shown in 3D; the yellow line, the mirror. '
                       'In purple: the number of bodies changes.</small>'))
        how.setWordWrap(True)
        how.setStyleSheet('color:#9aa5ad')
        left.addWidget(how)
        self.say = QLabel()
        self.say.setWordWrap(True)
        left.addWidget(self.say)
        left.addStretch(1)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(460)
        lay.addWidget(box, 0)
        from primordial.app.regard import Regard
        self.look = Regard()
        self.look.set_series(SERIES)
        self.look.start(L('Choisissez un planeur, puis Lancer.', 'Choose a glider, then Start.'))
        lay.addWidget(self.look, 1)
        self.mode_changed()
        self.timer = QTimer(self, interval=300)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def folder(self):
        return self.main.data_folder() / 'miroirs'

    def fill_gliders(self):
        """Both lists: the catalogue, the leads in progress, and the worlds this computer has mined that travel."""
        from primordial.espace_ouvert import gliders
        items = [(f'{name} ({code})', ('code', code)) for code, name in gliders()]
        kit = Path(__file__).resolve().parent.parent.parent
        reg = kit / 'pistes' / 'pistes.json'
        leads = []
        if reg.exists():
            for lead in json.loads(reg.read_text(encoding='utf-8')).get('pistes', []):    # not « L »: that is the words
                if lead.get('statut') == 'en cours' and 'rencontre' not in lead:
                    leads.append((f"{lead['id']} · {lead.get('nom', '')}", ('piste', lead['id'])))
        mine = []
        try:
            for f in sorted((self.main.data_folder() / 'tournoi').glob('jour_*/u*_w*/resultat.json'), reverse=True):
                r = json.loads(f.read_text(encoding='utf-8'))
                if r.get('voyage'):
                    mine.append((L('à moi : ', 'mine: ') + f"{r.get('nom', '')} ({r.get('date', '')} w{r.get('numero', '')})",
                                 ('jour', r.get('date'), r.get('numero'), r.get('univers', 1), r.get('nom'))))
        except (OSError, ValueError):
            pass
        for box in (self.glider, self.second):
            for group in (items, leads, mine):
                if group and box.count() and box.itemData(box.count() - 1) is not None:
                    box.insertSeparator(box.count())
                for text, data in group:
                    box.addItem(text, data)

    def mode_changed(self, *_):
        mix = self.second.currentData() is not None
        for w in (self.host, self.meeting):
            w.setEnabled(mix)
        for w in (self.thick, self.density):
            w.setEnabled(not mix)
        from primordial.app.regard import VIEWS
        want = (('especes',) + VIEWS) if mix else VIEWS
        if [self.look.view_box.itemData(i) for i in range(self.look.view_box.count())] != list(want):
            self.look.set_views(want)
            if mix:
                self.look.view_box.setItemText(0, L('À qui est la règle : hôte vert, invité orange', 'Whose rule: host green, guest orange'))

    def take(self, what):
        """A glider plugged in (the tab Kits, « Ask a kit… »): ('planeur', 'Y015' | 'P021' | 'jour:date:n:u'[, name])."""
        if what[0] != 'planeur':
            return
        code = str(what[1])
        if code.startswith('jour:'):
            b = code.split(':')
            want = lambda d: d and d[0] == 'jour' and d[1] == b[1] and int(d[2]) == int(b[2]) and int(d[3] or 1) == int(b[3] if len(b) > 3 else 1)
        else:
            want = lambda d: d and d[0] in ('code', 'piste') and d[1] == code
        for i in range(self.glider.count()):
            if want(self.glider.itemData(i)):
                self.glider.setCurrentIndex(i)
                return
        data = ('jour', b[1], int(b[2]), int(b[3]) if len(b) > 3 else 1, what[2] if len(what) > 2 else None) if code.startswith('jour:') else \
            ('piste' if code.startswith('P') else 'code', code)
        self.glider.addItem(f'{what[2]} ({code})' if len(what) > 2 and what[2] else code, data)
        self.glider.setCurrentIndex(self.glider.count() - 1)

    def source_of(self, data):
        from primordial import films as F
        kit = Path(__file__).resolve().parent.parent.parent
        return (F.source_code(data[1]) if data[0] == 'code' else F.source_day(*data[1:]) if data[0] == 'jour'
                else F.source_lead(kit / 'pistes' / data[1]))

    def source(self):
        return self.source_of(self.glider.currentData())

    def toggle(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            return
        how = dict(n=self.side.currentData(), gap=self.gap.value(), offset=self.offset.value(), thickness=self.thick.value(),
                   density=self.density.value(), steps=self.steps.value())
        try:
            b = self.second.currentData()
            if b is not None:
                how.update(other=self.source_of(b), host=self.host.currentData(), meeting=self.meeting.currentData())
            source = self.source()
        except Exception as e:                                   # a world that cannot be read is said, never a crash
            self.say.setText(f'{type(e).__name__}: {e}')
            return
        video = dict(size=self.size.currentData(), by=self.by.text().strip() or None) if self.record.isChecked() else None
        self.run_ = Run(source, how, self.folder(), video, self.look)
        self.main.with_workers(self.run_)
        self.run_.start()
        self.go.setText(L('Arrêter', 'Stop'))

    def look_past(self, folder=None):
        """Show a past run's moments and curves (a folder miroir_*), chosen in a dialog when not given."""
        if not folder:
            self.folder().mkdir(parents=True, exist_ok=True)
            folder = QFileDialog.getExistingDirectory(self, L('Une course passée (dossier miroir_… ou melange_…)', 'A past run (folder miroir_… or melange_…)'), str(self.folder()))
        if not folder:
            return 0
        folder = Path(folder)
        k = self.look.open(folder, folder.name)
        try:
            info = json.loads((folder / 'reglages.json').read_text(encoding='utf-8'))
            mix = info.get('format') == 'melange/1'
            self.look.set_series(SERIES_MIX if mix else SERIES)
            self.look.set_marks([] if mix else [dict(axis=info['axe'], at=(info['cote'] - 1) / 2, width=info.get('epaisseur', 0))])
            self.look.title_text = info.get('titre') or (f"{info.get('nom', folder.name)} · " + L('miroir', 'mirror')) + f' ({folder.name})'
        except (OSError, ValueError, KeyError):
            pass
        ev = folder / 'evenements.txt'
        if ev.exists():
            with self.look.lock:
                for line in ev.read_text(encoding='utf-8').splitlines():
                    t, _, e = line.partition('\t')
                    if t.isdigit():
                        self.look.events.append((int(t), e))
        self.say.setText(L(f'{k} moments gardés' if k else 'Aucun moment gardé dans ce dossier', f'{k} kept moments' if k else 'No kept moments in this folder'))
        return k

    def tick(self):
        r = self.run_
        if r is None:
            return
        if r.phase == 'cap':
            self.say.setText(L('Chaque planeur court seul 300 pas dans son monde, pour se former et trouver son cap…',
                               'Each glider runs alone for 300 steps in its own world, to form and find its heading…'))
        elif r.last and 'part_invite' in r.last:
            m, i = r.last, r.info
            kept = L('l’invité garde sa règle', 'the guest keeps its rule') if i['regle_invitee'] == 'la sienne' else L(
                'l’invité n’apporte que sa matière (nombre de noyaux différent)', 'the guest brings only its matter (a different number of kernels)')
            self.say.setText(L(f"pas {r.t} / {r.steps} · {m['corps']} corps · le plus grand {m['plus_grand']} cases · matière {m['matiere']:.4f}<br>"
                               f"<span style='color:#4fd1a5'>■</span> hôte {i['nom_hote']} : {m['part_hote']:.0%} · "
                               f"<span style='color:#f2a65a'>■</span> invité {i['nom_invite']} : {m['part_invite']:.0%} · {kept}",
                               f"step {r.t} / {r.steps} · {m['corps']} bodies · the largest {m['plus_grand']} cells · matter {m['matiere']:.4f}<br>"
                               f"<span style='color:#4fd1a5'>■</span> host {i['nom_hote']}: {m['part_hote']:.0%} · "
                               f"<span style='color:#f2a65a'>■</span> guest {i['nom_invite']}: {m['part_invite']:.0%} · {kept}"))
        elif r.last:
            m = r.last
            self.say.setText(L(f"pas {r.t} / {r.steps} · {m['corps']} corps · le plus grand {m['plus_grand']} cases · "
                               f"matière {m['matiere']:.4f} · écart à son reflet {m['asymetrie']:.2e}",
                               f"step {r.t} / {r.steps} · {m['corps']} bodies · the largest {m['plus_grand']} cells · "
                               f"matter {m['matiere']:.4f} · distance from its reflection {m['asymetrie']:.2e}"))
        if not r.isRunning():
            self.go.setText(L('Lancer', 'Start'))
            if r.error:
                self.say.setText(L('Arrêté : ', 'Stopped: ') + r.error)
            elif r.done_path:
                self.say.setText(self.say.text() + L(' · gardé dans ', ' · kept in ') + str(r.done_path))
            self.run_ = None if r.error or r.done_path is None else r
            if self.run_ is r:
                self.run_ = None

    def running(self):
        r = self.run_
        if r and r.isRunning():
            seen = self.look.spotted()
            return [((getattr(r, 'title', None) or L('Miroir : ', 'Mirror: ') + r.source['nom']) + (f' · {seen}' if seen else ''), r.t, r.ms, r.paused,
                     lambda: setattr(r, 'paused', not r.paused), lambda: None,
                     dict(grab=self.look.newest_picture, progress=r.t / max(r.steps, 1), state='interesting' if seen else None, actions=[(L('Arrêter', 'Stop'), lambda: setattr(r, 'stop', True)),
                                                                    (L('Le dossier', 'The folder'), lambda: self.main.folder_of(self.folder()))]))]
        return []

    def stop_all(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            self.run_.wait(30000)
        self.look.stop()


def make(main):
    return Panel(main)
