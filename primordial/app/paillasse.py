"""The bench (1.6.0): Petri dishes side by side, each a small closed world running on its own while the big
world goes on. Each dish has its substrate and its medium, is followed step by step, and is recorded in a folder
of its own: boite.npz (the body as it was put down), etude.csv (one line a step), images, bilan.txt at the end.
PROPOSALS: a picture every 25 steps, the pause between steps that leaves the big world its share.

1.7.0, the workshop: each dish is kept at its temperature (degrees Celsius and kelvin; changed while it runs);
the structure printer lays chosen organisms and substrate in a new dish; the pipette, by hand only, moves a
little matter from one dish to another; « Comparer » runs a dish's partners alone, paired and tripled at
several temperatures and shows the table.

1.20.0, the big bench: up to 48 dishes as small tiles in a scrolling grid; a click shows the dish's controls on the
right. Each dish can be seen in 3D (« Vue 3D »), copied as it is now (with another chance, or the same chance: a
twin), kept as a point de reprise, contaminated and sterilized (chambres.py). The pipette also reaches the live
world. « Garder les 5 dernières minutes » writes, for every open world, its state of about five minutes ago and its
state now; « Tout sauvegarder » writes everything kept in memory. Both in sauvegardes/, a new folder each time,
with a manifest and the SHA-256 of each file. « Rouvrir… » puts any point de reprise back on the bench.
PROPOSAL: 48 dishes; on a PC with 8 GB, many large dishes at once slow every one of them down.

1.23.0, open space (espace_ouvert.py): a dish with no walls, computed only around its body. « Planeurs… » puts the
gliders whose settings and seeds are public (or any Study 10 world) in such dishes, all at the same side, so all at the
same zoom. The body moves inside its box; before it leaves the zone around the middle, a point de reprise is written
(in the dish's folder, reprises/), then the box follows it. « En espace ouvert » opens any dish's body that way,
« Une boîte par morceau » copies each piece of a body that has split into a box of its own, « Dessiner une boîte »
copies what lies under a rectangle drawn on the picture. « Carte des chemins » draws the path of every open dish
from one start point, at one scale, with rings every so many cells: the distances side by side. Each path is also kept
as chemin.csv in the dish's folder (step, x, y, z in the endless world, every 10 steps).
"""
import csv
import html
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QObject, Qt, QThread, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QImage, QPixmap
from PySide6.QtCore import QPointF, QRect, QSize
from PySide6.QtWidgets import QLineEdit, QListWidget, QListWidgetItem, QRubberBand, QSpinBox
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QPushButton, QScrollArea, QSplitter, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from .. import boite as B, chambres as CH, especes, espace_ouvert as EO, etats, univers3d as U
from ..i18n import tr, label as label_tr

MOST, PICTURE_EVERY, REST, TILE = 48, 25, .01, 150
CPU_VIEW = True                                    # 1.25.5: the 3D view on the processor (None: the old graphics-card view)
WAIT = 120.                                        # seconds a save or a chamber waits for the worlds to answer


class Runner(QThread):
    """One dish stepping in its own thread. What is asked of it (the pipette, a chamber, a picture, its state) is
    done between two steps, also while it is paused (chambres.Job)."""
    def __init__(self, dish, substrat, milieu, without, folder, seed, kelvin=B.T_REF, start=None, reseed=False):
        super().__init__()
        self.kelvin, self.notes = float(kelvin), []
        self.dish, self.substrat, self.milieu, self.without, self.folder, self.seed = dish, substrat, milieu, tuple(without), folder, seed
        self.stop, self.paused, self.error = False, False, None
        self.rgb, self.text, self.tick, self.ms, self.drift = None, 'démarrage', 0, None, 0.
        self.start_state, self.reseed = start, reseed
        self.side = int(np.asarray(start[0]['A']).shape[1]) if start else B.side_for(dish)
        self.given, self.jobs, self.memory, self.names, self.rows, self.word = 0., [], CH.Memory(), list(dish['noms']), [], ''
        self.focus, self.found = None, None              # a located species: its rules, and where it is (1.22.0)

    # ---------- asked between two steps
    def ask(self, fn, label=''):
        job = CH.Job(fn, label)
        self.jobs.append(job)
        return job

    def snapshot(self, u, why=''):
        arrays, meta = etats.state(u, why, self.dish['nom'])
        meta['boite'] = dict(nom=self.dish['nom'], noms=[str(n) for n in self.names], substrat=self.substrat, milieu=self.milieu,
                             kelvin=float(self.kelvin), sans=[int(r) for r in self.without], chaleur0=float(getattr(u, 'heat0', 0.)),
                             graine=int(self.seed))
        return arrays, meta

    def ask_state(self, why=''):
        return self.ask(lambda u: dict(etat=self.snapshot(u, why)), 'état')

    def ask_take(self):
        focus = self.focus

        def fn(u):
            s = B.take(u, self.names, rules=focus)                   # at the located species, if one is located
            if s is None:
                return dict(prelevement=None)
            return dict(prelevement=s, delta=-s['matiere'], note=f"pipette : {s['matiere']:.2f} de matière prélevée ({', '.join(s['noms'])})")
        return self.ask(fn, 'pipette')

    def set_focus(self, rules):
        """Locate a species in this dish (None: none): its plane is drawn, the rest faded, the pipette takes it."""
        self.focus = [int(r) for r in rules] if rules else None
        return self.ask(lambda u: dict(delta=0.), 'localiser')

    def ask_drop(self, sample, origin):
        def fn(u):
            rules, added = B.drop(u, sample)
            return dict(delta=added, arrivees=(rules, list(sample['noms'])),
                        note=f"pipette : {added:.2f} de matière déposée, venue de « {origin} » ({', '.join(sample['noms'])})")
        return self.ask(fn, 'pipette : dépôt')

    def advance(self, u):
        """One step. Returns the matter that came in by hand or went out (an open dish's edge): 0 for a closed dish."""
        u.step()
        return 0.

    # ---------- the dish
    def make(self):
        if self.start_state is None:
            u = B.make_world(self.dish, self.substrat, self.milieu, self.seed, self.without)
            if self.dish.get('cristal'):                                 # the printer's crystal: the dish's first terrain
                CH.apply_crystal(u, CH.load_crystal(self.dish['cristal']))
            return u
        arrays, meta = self.start_state
        u, _ = etats.restore_arrays(arrays, meta)
        box = meta.get('boite')
        # the bath's level at 20 °C: a dish's own medium, else (a world from elsewhere) the heat it has now
        u.heat0 = float(box.get('chaleur0', 0.)) if box else float(u.H[~u.S].mean()) if (~u.S).any() else 0.
        u.beta0 = u.beta
        if self.reseed:
            u.rng = np.random.default_rng(int(self.seed))
        return u

    def run(self):
        out = log = None
        try:
            u = self.make()
            t0, light0, out0 = u.total(), u.light_in, u.heat_out
            moved, redraw = 0., False                                    # heat from the bath, matter moved by hand: counted
            follow = B.Suivi(u, self.dish)
            self.names, self.rows = follow.dish['noms'], follow.rows

            def note(text):
                self.notes = (self.notes + [f'pas {u.tick} · {text}'])[-3:]
                if log:
                    log.write(f'pas {u.tick} · {text}\n')
                    log.flush()

            def serve():
                nonlocal moved, redraw
                while self.jobs:
                    job = self.jobs.pop(0)
                    r = job.run(u)
                    if job.error:
                        note(f"{job.label or 'demande'} impossible ({job.error})")
                        continue
                    moved += float(r.get('delta', 0.))
                    if r.get('arrivees') and r['arrivees'][0]:
                        follow.arrived(*r['arrivees'])
                        self.names = follow.dish['noms']
                    if r.get('note'):
                        note(r['note'])
                    redraw = redraw or 'delta' in r

            def balance():
                return abs((u.total() - given - moved - (u.light_in - light0) + (u.heat_out - out0)) / max(t0, 1e-12) - 1)
            if self.folder is not None:
                self.folder.mkdir(parents=True)
                (self.folder / 'images').mkdir()
                B.save(self.dish, self.folder / 'boite.npz')
                if self.start_state is not None:                         # where this dish goes on from, kept with it
                    etats.write(*self.start_state, self.folder / 'depart.npz')
                out = open(self.folder / 'etude.csv', 'x', newline='', encoding='utf-8')
                log = open(self.folder / 'evenements.txt', 'x', encoding='utf-8')
                w = csv.writer(out, delimiter=';')
                first = list(follow.partners)
                w.writerow(['pas', 'etat', 'corps', 'cases_du_plus_grand', 'part_de_la_matiere_dans_le_corps', 'nourriture', 'chaleur',
                            'temperature_K', 'temperature_C', 'chaleur_donnee_par_le_bain']
                           + [f'part {self.names[r]}' for r in first] + [f'profondeur {self.names[r]}' for r in first] + ['arrivees_par_pipette'])
            if self.start_state is not None:
                note(f"repris du pas {self.start_state[1]['pas']}" + (' avec un autre hasard' if self.reseed else ', même hasard'))
            if self.dish.get('cristal') and self.start_state is None:
                note(f"terrain cristallisé : {Path(self.dish['cristal']).name}")
            given, kelvin = 0., None
            self.given = 0.
            m = follow.last
            while not self.stop:
                if redraw:
                    m = follow.last = B.measure(u)
                if redraw or u.tick % PICTURE_EVERY == 0 or self.rgb is None:
                    self.rgb = B.picture(u, m, focus=self.focus)
                    if out and u.tick % PICTURE_EVERY == 0 and not redraw:
                        especes._write_new(self.folder / 'images' / f'pas_{u.tick:07d}.png', especes.png_bytes(self.rgb))
                elif u.tick % 3 == 0:
                    self.rgb = B.picture(u, m, focus=self.focus)
                if self.focus and (redraw or u.tick % 3 == 0):
                    f = B.locate(u, self.focus)
                    self.found = None if f is None else {k: v for k, v in f.items() if k != 'mask'}
                redraw = False
                names = self.names
                if out:
                    w.writerow([u.tick, follow.state(), m['corps'], m['cases'], f"{m['part_corps']:.4f}", f'{float(u.F.sum()):.3f}', f'{float(u.H.sum()):.3f}',
                                f'{self.kelvin:.2f}', f'{B.celsius(self.kelvin):.2f}', f'{given:.4f}']
                               + [f"{m['parts'].get(r, 0):.4f}" for r in first]
                               + [f"{m['profondeur'].get(r, float('nan')):.3f}" for r in first]
                               + [' | '.join(f"{names[r]} {m['parts'].get(r, 0):.4f}" for r in follow.partners if r not in first)])
                    if u.tick % 50 == 0:
                        out.flush()
                self.text, self.tick, self.drift, self.word = follow.text(), u.tick, balance(), follow.state()
                serve()
                if not self.paused and self.memory.due():                # the last five minutes, in memory only
                    self.memory.push(*self.snapshot(u, 'memoire'))
                while self.paused and not self.stop:
                    time.sleep(.05)
                    serve()
                if redraw:
                    continue
                if self.kelvin != kelvin:                                # the temperature was changed: said once
                    if kelvin is not None:
                        note(f'température : {B.celsius(self.kelvin):.1f} °C ({self.kelvin:.2f} K)')
                    kelvin = self.kelvin
                    B.set_temperature(u, kelvin)
                t = time.perf_counter()
                moved += self.advance(u)                                 # u.step(), and for an open dish its edge and zone
                given += B.bath(u, kelvin)
                self.given = given
                m = follow.add(u)
                self.ms = (time.perf_counter() - t) * 1000
                time.sleep(max(REST, self.ms / 1000))                   # half the time at most: the big world keeps its share
            if out:
                with open(self.folder / 'bilan.txt', 'x', encoding='utf-8') as f:
                    f.write(f"{self.dish['nom']} · substrat : {self.substrat} · milieu : {self.milieu}"
                            + (f" · sans : {', '.join(self.names[r] for r in self.without)}" if self.without else '')
                            + f" · {B.celsius(self.kelvin):.1f} °C ({self.kelvin:.2f} K)"
                            + f"\npas {u.tick} · tout conservé à {balance():.0e} près, en comptant le bain "
                              f"({given:+.3f} de chaleur), la pipette et les chambres ({moved:+.3f} de matière), la lumière entrée "
                              f"({u.light_in - light0:.3f}) et la chaleur sortie ({u.heat_out - out0:.3f})\n{follow.text()}\n")
        except Exception as e:                                           # the dish stops, the bench goes on
            import traceback
            where = traceback.extract_tb(e.__traceback__)[-1]
            self.error = f'{type(e).__name__} : {e} ({Path(where.filename).name}, ligne {where.lineno})'
            if log:                                                      # the whole trace, for the one who mends it
                log.write(f'arrêtée sur une erreur : {self.error}\n{traceback.format_exc()}')
        finally:
            for f in (out, log):
                if f:
                    f.close()
            for job in self.jobs:                                        # nothing waits for ever on a stopped dish
                job.error, job.done = job.error or 'la boîte est arrêtée', True


class OpenRunner(Runner):
    """A dish in open space (1.23.0, espace_ouvert.py). It always starts from a state that says where its box is in
    the endless world (meta['espace']); every state it gives (point de reprise, copy, memory) says it too."""
    LOOK_EVERY = 5                                       # the body and its pieces looked for every 5 steps (PROPOSAL)
    PATH_EVERY = 10                                      # a point of the path every 10 steps (PROPOSAL)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.space, self.saved, self.space_text, self.pieces, self.path = None, 0, '', [], []

    def make(self):
        arrays, meta = self.start_state
        u, _ = etats.restore_arrays(arrays, meta)
        u.heat0, u.beta0 = 0., u.beta
        if self.reseed:
            u.rng = np.random.default_rng(int(self.seed))
        self.space = EO.Espace.from_meta(u, meta.get('espace') or {})
        self.path = [list(p) for p in (meta.get('espace') or {}).get('chemin') or []]
        if self.space.leaving():                                         # a save point is written just before the box moves:
            self.space.follow()                                          # reopened, it moves at once, not saved twice
        self.pieces, self.space_text = list(self.space.pieces), self.space.text()
        return u

    def snapshot(self, u, why=''):
        arrays, meta = super().snapshot(u, why)
        if self.space is not None:
            meta['espace'] = dict(self.space.meta(), chemin=[list(p) for p in self.path])
        return arrays, meta

    def advance(self, u):
        u.step()
        out = self.space.clear_edge()
        if u.tick % self.LOOK_EVERY == 0 or self.space.leaving():
            self.space.look()
        if self.space.leaving():                                         # save first, then the box follows
            if self.folder is not None:
                etats.write(*self.snapshot(u, 'avant_de_quitter_la_zone'), etats.new_path(self.folder / 'reprises', u.tick, 'zone'))
                self.saved += 1
            self.space.follow()
        if u.tick % self.PATH_EVERY == 0:
            p = self.space.position()
            if p is not None:
                self.path.append([int(u.tick), float(p[2]), float(p[1]), float(p[0])])             # x, y, z
                if self.folder is not None:
                    f = self.folder / 'chemin.csv'
                    new = not f.exists()
                    with open(f, 'a', encoding='utf-8') as csv_file:      # not « out »: that name is the step's result (fixed 1.25)
                        if new:
                            csv_file.write('pas,x,y,z\n')
                        csv_file.write('%d,%.3f,%.3f,%.3f\n' % tuple(self.path[-1]))
        self.pieces = list(self.space.pieces)
        self.space_text = self.space.text() + (tr('lab.espace.reprises_ecrites', ' · {n} points de reprise écrits').format(n=self.saved) if self.saved else '')
        return -out


class DishPanel(QFrame):
    """One dish: a small tile in the grid (its picture, its name, a line), and its controls, shown on the right of
    the bench when it is chosen."""
    def __init__(self, bench, dish, substrat='nu', milieu='sans', without=(), kelvin=B.T_REF, start=None, reseed=False):
        super().__init__()
        self.bench, self.dish, self.without, self.start_state, self.reseed = bench, dish, tuple(without), start, reseed
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(TILE + 14)
        tile = QVBoxLayout(self)
        tile.setContentsMargins(5, 5, 5, 5)
        tile.setSpacing(2)
        self.label = QLabel()
        self.label.setStyleSheet('font-size: 11px; font-weight: 600;')
        self.image = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.image.setFixedSize(TILE, TILE)
        self.image.setStyleSheet('background: #0b0d12;')
        self.brief = QLabel(tr('lab.paillasse.demarrage', 'démarrage'))
        self.brief.setStyleSheet('font-size: 10px; color: #8a92a8;')
        for wdg in (self.label, self.image, self.brief):
            tile.addWidget(wdg)
        self.image.mousePressEvent = lambda e: self.bench.clicked(self)
        self.label.mousePressEvent = lambda e: self.bench.clicked(self)

        self.controls = QWidget()                                        # shown on the right when chosen
        lay = QVBoxLayout(self.controls)
        lay.setContentsMargins(8, 8, 8, 8)
        self.title = QLabel()
        self.title.setWordWrap(True)
        self.facts = QLabel(tr('lab.paillasse.demarrage', 'démarrage'))
        self.facts.setWordWrap(True)
        self.facts.setStyleSheet('font-size: 11px;')
        self.facts.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.big = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.big.setMinimumSize(240, 240)
        self.big.mousePressEvent = lambda e: self.bench.clicked(self)
        self.substrat, self.milieu = QComboBox(), QComboBox()
        for key, (label, _) in B.SUBSTRATS.items():
            self.substrat.addItem(label_tr('substrats', key, label), key)
        for key, v in B.MILIEUX.items():
            self.milieu.addItem(label_tr('milieux', key, v[0]), key)
        for box, key in ((self.substrat, substrat), (self.milieu, milieu)):
            k = box.findData(key)
            if k < 0:
                box.addItem(tr('lab.paillasse.repris', '{key} (repris)').format(key=key), key)
                k = box.count() - 1
            box.setCurrentIndex(k)
        self.is_open = bool(start is not None and start[1].get('espace'))
        self.substrat.activated.connect(lambda _: self.restart())
        self.milieu.activated.connect(lambda _: self.restart())
        self.degrees = QDoubleSpinBox(decimals=1, minimum=-272., maximum=500., singleStep=5., suffix=' °C', keyboardTracking=False)
        self.degrees.setValue(B.celsius(kelvin))
        self.kelvin_label = QLabel()
        self.degrees.valueChanged.connect(self._temperature)
        trow = QHBoxLayout()
        trow.addWidget(QLabel(tr('lab.paillasse.temperature', 'Température')))
        trow.addWidget(self.degrees)
        trow.addWidget(self.kelvin_label, 1)
        self.copy = QComboBox()
        self.copy.addItem(tr('lab.paillasse.copie_sans', 'Copie sans…'))
        left = [p for p in B.partners(dish) if p[0] not in self.without]
        for r, name, share in left if len(left) > 1 else []:                     # never the last partner
            self.copy.addItem(tr('lab.paillasse.sans', 'sans {name} ({v:.0f} %)').format(name=name, v=share * 100), r)
        self.copy.activated.connect(self._copy)
        self.pause = QPushButton(tr('lab.paillasse.pause', 'Pause'))
        self.pause.setCheckable(True)
        self.pause.toggled.connect(lambda on: setattr(self.runner, 'paused', on))
        again, folder, gone, cmp_ = QPushButton(tr('lab.paillasse.recommencer', 'Recommencer')), QPushButton(tr('lab.paillasse.dossier_bouton', 'Dossier')), QPushButton(tr('lab.paillasse.retirer', 'Retirer')), QPushButton(tr('lab.paillasse.comparer', 'Comparer'))
        cmp_.setToolTip(tr('lab.paillasse.ses_partenaires_seuls_par_deux_par_trois', 'Ses partenaires seuls, par deux, par trois, à plusieurs températures'))
        cmp_.clicked.connect(lambda: self.bench.compare(self))
        again.clicked.connect(self.restart)
        folder.clicked.connect(lambda: self.runner.folder and QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.runner.folder))))
        gone.clicked.connect(lambda: self.bench.remove(self))
        view, dup, twin, keep = QPushButton(tr('lab.paillasse.vue_3d', 'Vue 3D')), QPushButton(tr('lab.paillasse.copier', 'Copier')), QPushButton(tr('lab.paillasse.jumelle', 'Jumelle')), QPushButton(tr('lab.paillasse.point_de_reprise', 'Point de reprise'))
        dup.setToolTip(tr('lab.paillasse.une_nouvelle_boite_qui_repart_de_celle_c', 'Une nouvelle boîte qui repart de celle-ci telle qu\'elle est maintenant, avec un autre hasard'))
        twin.setToolTip(tr('lab.paillasse.la_meme_copie_avec_le_meme_hasard_un_tem', 'La même copie, avec le même hasard : un témoin, elle doit faire exactement pareil'))
        keep.setToolTip(tr('lab.paillasse.ecrit_l_etat_de_la_boite_maintenant_dans', 'Écrit l\'état de la boîte maintenant (dans son dossier, sinon dans « sauvegardes »)'))
        view.clicked.connect(lambda: self.bench.view3d(self))
        dup.clicked.connect(lambda: self.bench.copy_now(self))
        twin.clicked.connect(lambda: self.bench.copy_now(self, same_chance=True))
        keep.clicked.connect(lambda: self.bench.checkpoint(self))
        dirty, clean = QPushButton(tr('lab.paillasse.contaminer', 'Contaminer…')), QPushButton(tr('lab.paillasse.steriliser', 'Stériliser…'))
        dirty.clicked.connect(lambda: self.bench.show_contamination([self]))
        clean.clicked.connect(lambda: self.bench.show_sterilization([self]))
        if start is not None:                                    # a dish that goes on from a state: its terrain is that state's
            for wdg in (self.substrat, self.milieu, self.copy, cmp_):
                wdg.setEnabled(False)
                wdg.setToolTip(tr('lab.paillasse.reprise_d_un_etat_le_substrat_et_le_mili', 'Reprise d\'un état : le substrat et le milieu sont ceux de cet état. « Recommencer » repart de lui.'))
        to_open = QPushButton(tr('lab.espace.en_espace_ouvert', 'En espace ouvert'))
        to_open.setToolTip(tr('lab.espace.en_espace_ouvert_aide', 'Une nouvelle boîte sans murs, calculée seulement autour du plus grand corps de celle-ci, tel qu’il est maintenant (une copie : celle-ci continue).'))
        to_open.clicked.connect(lambda: self.bench.open_from(self, 'corps'))
        self.draw = QPushButton(tr('lab.espace.dessiner_une_boite', 'Dessiner une boîte'))
        self.draw.setCheckable(True)
        self.draw.setToolTip(tr('lab.espace.dessiner_aide', 'Trace un rectangle sur la grande image : ce qui est dessous, sur toute la profondeur, est copié dans une nouvelle boîte en espace ouvert.'))
        self.split = QPushButton(tr('lab.espace.une_boite_par_morceau', 'Une boîte par morceau'))
        self.split.setToolTip(tr('lab.espace.morceaux_aide', 'Quand le corps est en plusieurs morceaux : chaque morceau est copié dans une boîte à lui, en espace ouvert (celle-ci continue).'))
        self.split.clicked.connect(lambda: self.bench.open_from(self, 'morceaux'))
        self.split.setEnabled(False)
        self.band, self._from_point = QRubberBand(QRubberBand.Shape.Rectangle, self.big), None
        self.big.mousePressEvent = self._press
        self.big.mouseMoveEvent = self._move
        self.big.mouseReleaseEvent = self._release
        lay.addWidget(self.title)
        lay.addWidget(self.big, 1)
        lay.addWidget(self.facts)
        if self.is_open:                                                 # no walls, no substrate, no medium: matter only
            for wdg in (self.substrat, self.milieu, self.copy, cmp_, dirty, clean):
                wdg.setVisible(False)
            note = QLabel(tr('lab.espace.boite_ouverte', 'Espace ouvert : pas de murs, la boîte suit le corps. Avant qu’il ne quitte la zone du milieu, un point de reprise est écrit (dossier de la boîte, reprises), puis la boîte se recentre. Seuls la matière et ses règles y sont : ni roche, ni nourriture, ni chaleur, ni lumière.'))
            note.setWordWrap(True)
            note.setStyleSheet('font-size: 11px; color: #8a92a8;')
            lay.addWidget(note)
        lay.addWidget(self.substrat)
        lay.addWidget(self.milieu)
        lay.addLayout(trow)
        lay.addWidget(self.copy)
        frow = QHBoxLayout()                                             # locate a species in this dish (1.22.0)
        self.find = QComboBox()
        self.find.setToolTip(tr('lab.paillasse.localiser_aide', 'Choisis une espèce : la coupe passe par sa case la plus dense, le reste '
                                                                'pâlit, un anneau la montre, la vue 3D ne montre qu’elle, et la pipette la '
                                                                'prélève elle plutôt que le plus dense.'))
        self.find.activated.connect(self._find)
        self.find_names = None
        frow.addWidget(QLabel(tr('lab.paillasse.localiser', 'Localiser')))
        frow.addWidget(self.find, 1)
        self.found_note = QLabel()
        self.found_note.setStyleSheet('font-size: 11px; color: #8a92a8;')
        lay.addLayout(frow)
        lay.addWidget(self.found_note)
        for row in ((self.pause, again, cmp_, folder, gone), (view, dup, twin, keep), (dirty, clean), (to_open, self.draw, self.split)):
            h = QHBoxLayout()
            for b in row:
                h.addWidget(b)
            lay.addLayout(h)
        lay.addStretch(1)
        self.runner = None
        self.start()
        self._temperature()

    def start(self):
        s, m = self.substrat.currentData(), self.milieu.currentData()
        names = self.dish['noms']
        less = ''.join(f'_sans_{especes._safe(names[r])}' for r in self.without)
        folder = self.bench.new_folder(f"{especes._safe(self.dish['nom'])}_{s}_{m}{less}") if self.bench.record.isChecked() else None
        kind = OpenRunner if self.is_open else Runner
        self.runner = kind(self.dish, s, m, self.without, folder, self.bench.next_seed(), self.degrees.value() + 273.15,
                           self.start_state, self.reseed)
        self.runner.paused = self.pause.isChecked()
        self.runner.start()
        title = self.name()
        self.title.setText(f'<b>{title}</b>')
        self.label.setText(title if len(title) <= 24 else title[:23] + '…')
        self.label.setToolTip(title)

    def _temperature(self):
        K = self.degrees.value() + 273.15
        self.kelvin_label.setText(f'{K:.2f} K')
        if self.runner:
            self.runner.kelvin = K                                   # the running dish follows

    def name(self):
        names = self.dish['noms']
        return self.dish['nom'] + (f" sans {', '.join(names[r] for r in self.without)}" if self.without else '')

    def halt(self):
        if self.runner:
            self.runner.stop = True
            self.runner.wait(20000)

    def restart(self):
        self.halt()
        self.start()

    def _copy(self, i):
        if i > 0:
            self.bench.add(self.dish, self.substrat.currentData(), self.milieu.currentData(), self.without + (self.copy.itemData(i),),
                           self.degrees.value() + 273.15)
        self.copy.setCurrentIndex(0)

    # ---------- what the bench and its chambers ask of a dish
    def ask(self, fn, label=''):
        return self.runner.ask(fn, label)

    def ask_state(self, why=''):
        return self.runner.ask_state(why)

    def ask_take(self):
        return self.runner.ask_take()

    def ask_drop(self, sample, origin):
        return self.runner.ask_drop(sample, origin)

    def where(self, place):
        return place

    @property
    def memory(self):
        return self.runner.memory

    def extra(self, folder, stem):
        """With « Tout sauvegarder »: the dish as it was put down, and its follow-up so far."""
        files = [B.save(self.dish, Path(folder) / f'{stem}_boite.npz')]
        path = Path(folder) / f'{stem}_suivi.csv'
        with open(path, 'x', newline='', encoding='utf-8') as f:
            w = csv.writer(f, delimiter=';')
            w.writerow(['pas', 'corps', 'cases_du_plus_grand', 'part_de_la_matiere_dans_le_corps'])
            w.writerows(list(self.runner.rows))
        return files + [path]

    # ---------- a box drawn by hand on the large picture (1.23.0)
    def _cell(self, point):
        """(row, column) of the cell under a point of the large picture, or None outside it."""
        pm = self.big.pixmap()
        if pm is None or pm.isNull():
            return None
        x0, y0 = (self.big.width() - pm.width()) // 2, (self.big.height() - pm.height()) // 2
        k = pm.width() / max(1, self.runner.side)
        r, c = int((point.y() - y0) // k), int((point.x() - x0) // k)
        n = self.runner.side
        return (min(max(r, 0), n - 1), min(max(c, 0), n - 1)) if -k <= point.y() - y0 <= pm.height() + k and -k <= point.x() - x0 <= pm.width() + k else None

    def _press(self, e):
        if not self.draw.isChecked():
            self.bench.clicked(self)
            return
        self._from_point = e.position().toPoint()
        self.band.setGeometry(QRect(self._from_point, QSize()))
        self.band.show()

    def _move(self, e):
        if self._from_point is not None:
            self.band.setGeometry(QRect(self._from_point, e.position().toPoint()).normalized())

    def _release(self, e):
        if self._from_point is None:
            return
        a, b = self._cell(self._from_point), self._cell(e.position().toPoint())
        self._from_point = None
        self.band.hide()
        self.draw.setChecked(False)
        if a is None or b is None:
            self.bench.say(tr('lab.espace.rectangle_hors_image', 'Le rectangle doit commencer et finir sur l’image.'))
            return
        self.bench.open_from(self, 'region', rows=sorted((a[0], b[0])), cols=sorted((a[1], b[1])))

    # ---------- the display
    def _pixmap(self, rgb, side):
        fine = max(1, rgb.shape[0] // self.runner.side)
        rgb = np.ascontiguousarray(rgb[::fine, ::fine])                         # one pixel a cell ...
        img = QImage(rgb.data, rgb.shape[1], rgb.shape[0], 3 * rgb.shape[1], QImage.Format.Format_RGB888)
        k = max(1, side // rgb.shape[0])                                         # ... then whole pixels a cell: crisp
        return QPixmap.fromImage(img).scaled(rgb.shape[1] * k, rgb.shape[0] * k, Qt.AspectRatioMode.KeepAspectRatio,
                                             Qt.TransformationMode.FastTransformation)

    def _fill_find(self):
        names = list(self.runner.names)
        if names == self.find_names:
            return
        keep = self.find.currentData()
        self.find.clear()
        self.find.addItem(tr('lab.paillasse.aucune_espece', '(aucune : le plus dense)'), None)
        for r, name in enumerate(names):
            self.find.addItem(f"{name} ({tr('lab.vivant.regle_n', 'règle {i}').format(i=r)})", r)
        k = self.find.findData(keep)
        self.find.setCurrentIndex(max(k, 0))
        self.find_names = names

    def _find(self, _=0):
        r = self.find.currentData()
        self.runner.set_focus(None if r is None else [r])

    def refresh(self, chosen=False):
        r = self.runner
        self._fill_find()
        f = r.found if r.focus else None
        self.found_note.setText('' if not r.focus else (
            tr('lab.paillasse.trouvee', 'Trouvée : {cells} cases, {matter:.2f} de matière, la plus dense en {point}').format(
                cells=f['cells'], matter=f['matter'], point=tuple(f['point'])) if f else tr('lab.paillasse.introuvable', 'Introuvable : cette espèce n’a plus de matière ici.')))
        if r.error:
            self.facts.setText(tr('lab.paillasse.arretee_sur_une_erreur', 'Arrêtée sur une erreur : {error}').format(error=r.error))
            self.brief.setText(tr('lab.paillasse.arretee_erreur', 'arrêtée : erreur'))
            return
        if r.rgb is not None:
            self.image.setPixmap(self._pixmap(r.rgb, TILE))
            if chosen:
                self.big.setPixmap(self._pixmap(r.rgb, max(64, min(self.big.width(), self.big.height()))))
        speed = tr('lab.paillasse.pas_par_seconde', '{v:.1f} pas/s').format(v=1000 / r.ms) if r.ms else ''
        bath = tr('lab.paillasse.bain_de_chaleur', ' · bain {v:+.1f} de chaleur').format(v=r.given) if abs(r.given) > 1e-9 else ''
        self.brief.setText(tr('lab.paillasse.pas', 'pas {tick} · {v}').format(tick=r.tick, v=label_tr('etats', r.word, B.STATES.get(r.word, r.word)) if r.word else '…') + (tr('lab.paillasse.pause_t', ' · pause') if r.paused else ''))
        pieces = len(getattr(r, 'pieces', []))
        self.split.setEnabled(pieces > 1)
        self.split.setText(tr('lab.espace.une_boite_par_morceau_n', 'Une boîte par morceau ({n})').format(n=pieces) if pieces > 1 else tr('lab.espace.une_boite_par_morceau', 'Une boîte par morceau'))
        self.facts.setText(tr('lab.paillasse.pas_conserve_a_pres', 'pas {tick} · {speed} · conservé à {drift:.0e} près{bath}').format(tick=r.tick, speed=speed, drift=r.drift, bath=bath) + ('' if r.folder else tr('lab.paillasse.non_enregistre', ' · non enregistré')) + '\n' + r.text
                           + (('\n' + r.space_text) if getattr(r, 'space_text', '') else '')
                           + ''.join('\n' + n for n in r.notes[-2:]))


NEW_DISH = object()                     # the pipette's « new dish »: a target that is not there yet (1.25.12)


def physics_of(end):
    """The physics a sample came from: a dish's own, or the live world's (as chambres.region keeps it)."""
    if isinstance(end, LiveEnd):
        st = getattr(end.live, 'stepper', None)
        u = getattr(st, 'live', None)
        settings = (u.us[0].settings if hasattr(u, 'us') else u.settings) if u is not None else end.live.settings
        return {k: v for k, v in U.to_json(settings).items()
                if k not in ('P', 'Q', 'seed', 'terrain', 'murs', 'origines', 'echanges', 'crispr', 'boite')}
    return dict(end.dish['physique'])


class LiveEnd:
    """The live world, for the pipette, the chambers and the saves: asked between two of its steps."""
    def __init__(self, live):
        self.live = live

    def name(self):
        return tr('lab.paillasse.le_monde_vivant', 'le monde vivant')

    def ask(self, fn, label=''):
        return self.live.stepper.ask(fn, label)

    def ask_state(self, why=''):
        return self.ask(lambda u: dict(etat=etats.state(u, why, self.live.name)), 'état')

    @staticmethod
    def _names(u):
        named = especes.names(u.P, u.parent, range(len(u.P)), getattr(u, 'origins', None))
        return [named[i][2] for i in range(len(u.P))]

    def ask_take(self):
        def fn(u):
            if hasattr(u, 'us'):
                raise ValueError('la pipette ne va pas encore dans une pile de pièces')
            s = B.take(u, self._names(u), rules=getattr(self.live.stepper, 'focus', None))   # at the located species, if any
            if s is None:
                return dict(prelevement=None)
            return dict(prelevement=s, delta=-s['matiere'], note=f"pipette : {s['matiere']:.2f} de matière prélevée ({', '.join(s['noms'])})")
        return self.ask(fn, 'pipette')

    def ask_drop(self, sample, origin):
        point = list(self.live.point)

        def fn(u):
            rules, added = CH.put(u, sample, point)
            return dict(delta=added, arrivees=(rules, list(sample['noms'])),
                        note=f"pipette : {added:.2f} de matière déposée au point des coupes, venue de « {origin} »")
        return self.ask(fn, 'pipette : dépôt')

    def where(self, place):
        return list(self.live.point) if place == 'pres' else place

    @property
    def memory(self):
        return self.live.stepper.memory

    def extra(self, folder, stem):
        return []

    def setStyleSheet(self, _):
        pass

    def __eq__(self, other):
        return isinstance(other, LiveEnd) and other.live is self.live

    def __hash__(self):
        return id(self.live)


class Saving(QObject):
    """Writes every open world into a new folder of sauvegardes/, with manifeste.json (each file's SHA-256).
    kind '5min': the oldest state kept in memory (about five minutes ago) and the state now.
    kind 'tout': the state now, every state kept in memory, and for each dish what it was put down as and its
    follow-up. Nothing is written over. say(text) is told when it is done."""
    def __init__(self, ends, root, kind, say, parent=None):
        super().__init__(parent)
        self.ends, self.kind, self.say, self.done, self.text = list(ends), kind, say, False, ''
        self.folder = CH.new_save_folder(root, '5_min' if kind == '5min' else 'tout')
        self.stems = [f'{i + 1:02d}_{especes._safe(e.name())[:40]}' for i, e in enumerate(self.ends)]
        self.pieces = [dict(quoi=e.name(), fichiers=[], notes=[]) for e in self.ends]
        for e, stem, piece in zip(self.ends, self.stems, self.pieces):
            try:
                if kind == '5min':
                    got = e.memory.write_oldest(self.folder, f'{stem}_il_y_a_5_min')
                    if got:
                        piece['fichiers'].append(got[0])
                        piece['notes'].append(f'il y a {got[1] / 60:.1f} min')
                    else:
                        piece['notes'].append('mémoire encore vide')
                else:
                    for k, (when, tick, data) in enumerate(list(e.memory.items)):
                        path = self.folder / f'{stem}_memoire_{k + 1}_pas{tick:07d}.npz'
                        with open(path, 'xb') as f:
                            f.write(data)
                        piece['fichiers'].append(path)
            except Exception as ex:
                piece['notes'].append(f'mémoire : {type(ex).__name__} : {ex}')
        self.jobs = [e.ask_state('maintenant') for e in self.ends]
        self.deadline = time.time() + WAIT
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(150)

    def poll(self):
        if not all(j.done for j in self.jobs) and time.time() < self.deadline:
            return
        self.timer.stop()
        missing = []
        for e, stem, piece, job in zip(self.ends, self.stems, self.pieces, self.jobs):
            try:
                if job.done and not job.error:
                    arrays, meta = job.result['etat']
                    piece['fichiers'].append(etats.write(arrays, meta, etats.new_path(self.folder, meta['pas'], f'{stem}_maintenant'))[0])
                    piece['pas'] = int(meta['pas'])
                else:
                    missing.append(e.name())
                    piece['notes'].append(job.error or 'pas de réponse')
                if self.kind == 'tout':
                    piece['fichiers'] += e.extra(self.folder, stem)
            except Exception as ex:
                missing.append(e.name())
                piece['notes'].append(f'{type(ex).__name__} : {ex}')
        for piece in self.pieces:
            piece['fichiers'] = [str(f) for f in piece['fichiers']]
        CH.write_manifest(self.folder, self.pieces)
        count = sum(len(p['fichiers']) for p in self.pieces)
        self.text = (tr('lab.paillasse.monde_s_fichiers_dans', '{v} : {len} monde(s), {count} fichiers dans {folder}').format(v='Les 5 dernières minutes' if self.kind == '5min' else 'Tout', len=len(self.ends), count=count, folder=self.folder) + (tr('lab.paillasse.sans_reponse', ' · sans réponse : {join}').format(join=', '.join(missing)) if missing else ''))
        self.done = True
        self.say(self.text)


class DishView(QWidget):
    """A dish in 3D, in its own window, refreshed from the running dish."""
    def __init__(self, panel):
        super().__init__()
        from .volume import CpuVolume, Volume
        self.panel, self.job, self.job_runner, self.seen, self.dirty = panel, None, None, -1, True
        self.setWindowTitle(tr('lab.paillasse.vue_3d_t', 'Vue 3D · {name}').format(name=panel.name()))
        self.resize(560, 640)
        lay = QVBoxLayout(self)
        self.view = CpuVolume(self) if CPU_VIEW else Volume(self)
        if isinstance(self.view, Volume):
            self.view.grid, self.view.smooth, self.view.show_cut = False, True, False
            self.view.cam.dist = 2.2
            self.view.max_steps, self.view.scale, self.view.adaptive = 220, .6, True
            self.view.failed.connect(self._no_gl)
        lay.addWidget(self.view, 1)
        row = QHBoxLayout()
        self.show_what = QComboBox()
        for key in U.SHOWS + ('lois',):                    # 'lois': the laws per spot of the dish's rules (bases.py)
            self.show_what.addItem(key, key)
        self.show_what.activated.connect(lambda _: setattr(self, 'dirty', True))
        row.addWidget(QLabel(tr('lab.paillasse.couleur', 'Couleur')))
        row.addWidget(self.show_what, 1)
        lay.addLayout(row)
        self.said = QLabel('…')
        self.said.setStyleSheet('font-size: 11px; color: #8a92a8;')
        lay.addWidget(self.said)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(300)

    def _no_gl(self, why):
        from .volume import CpuVolume
        old = self.view
        self.view = CpuVolume(self)
        self.layout().replaceWidget(old, self.view)
        old.hide()
        self.dirty = True

    def tick(self):
        r = self.panel.runner
        if self.job is not None and self.job_runner is not r:            # the dish was started again
            self.job = None
        if self.job is not None:
            if not self.job.done:
                return
            res = self.job.result or {}
            if res.get('rgba') is not None:
                self.view.set_volume(res['rgba'])
                self.seen = res['pas']
                self.said.setText(tr('lab.paillasse.pas_glisser_pour_tourner', 'pas {pas} · glisser pour tourner').format(pas=res['pas']))
            elif self.job.error:
                self.said.setText(tr('lab.paillasse.vue_impossible', 'Vue impossible : ') + self.job.error)
            self.job = None
        if r.focus != getattr(self, 'focus_seen', None):                 # a species located: show only it
            self.dirty, self.focus_seen = True, r.focus
        if r.isRunning() and (r.tick != self.seen or self.dirty):
            self.job, self.job_runner, self.dirty = r.ask(CH.do_rgba(1., self.show_what.currentData(), focus=r.focus), tr('lab.paillasse.vue_3d_2', 'vue 3D')), r, False


class Paillasse(QWidget):
    """The bench: up to MOST dishes as tiles; the chosen one's controls on the right."""
    def __init__(self, base, bank=None, live=None, worlds=None):
        super().__init__()
        self.base, self.panels, self._seed = Path(base), [], int(time.time()) % 100000
        self.bank, self._from, self._waiting, self.tables = Path(bank) if bank else None, None, None, []
        self.saves, self.crystals = self.base.parent / 'sauvegardes', self.base.parent / 'cristaux'
        self.worlds = Path(worlds) if worlds else self.base.parent / 'mondes'
        self.live, self.chosen, self.views, self.waits, self.savings, self.dialogs = live, None, {}, [], [], []
        self._given = set()
        self.setWindowTitle(tr('lab.paillasse.paillasse_boites_de_petri_atelier_primor', 'Paillasse · boîtes de Petri · Atelier primordial'))
        self.resize(1320, 960)
        lay = QVBoxLayout(self)
        note = QLabel(tr('lab.paillasse.jusqu_a_boites_chacune_est_un_petit_mond', "Jusqu'à {most} boîtes : chacune est un petit monde fermé qui tourne tout seul, à côté du grand monde. Clique une boîte pour voir ses réglages à droite. Elle est suivie pas à pas : tient, se divise, gonfle ou se défait ; la part et la profondeur de chaque partenaire ; son rythme quand elle bat. Gris : roche ; vert sombre : nourriture ; brun : chaleur. Les chambres contaminent et stérilisent (le cœur des corps devient roche, le reste nourriture dure). Les seuils et les quantités sont des propositions. Rien ici n'est déclaré vivant.").format(most=MOST))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        lay.addWidget(note)
        top = QHBoxLayout()
        self.record = QCheckBox(tr('lab.paillasse.enregistrer_chaque_boite_dossier_boites', 'Enregistrer chaque boîte (dossier « boites »)'))
        self.record.setChecked(True)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.memory_facts = QLabel()
        self.memory_facts.setStyleSheet('color: #8a92a8; font-size: 11px;')
        top.addWidget(self.record)
        top.addWidget(self.status, 1)
        top.addWidget(self.memory_facts)
        lay.addLayout(top)
        from .flow import Flow, pair
        tools = Flow()                                       # 1.25.6: the row wraps; it no longer widens the window
        self.pipette = QPushButton(tr('lab.paillasse.pipette', 'Pipette'))
        self.pipette.setCheckable(True)
        self.pipette.setToolTip(tr('lab.paillasse.clique_la_boite_ou_prelever_puis_la_boit', 'Clique la boîte où prélever, puis la boîte où déposer. Rien ne passe d\'une boîte à l\'autre autrement.'))
        self.pipette.toggled.connect(self._pipette)
        self.live_button = QPushButton(tr('lab.paillasse.monde_vivant', 'Monde vivant'))
        self.live_button.setToolTip(tr('lab.paillasse.avec_la_pipette_prelever_dans_le_monde_v', 'Avec la pipette : prélever dans le monde vivant (au plus dense) ou y déposer (au point des coupes)'))
        self.live_button.clicked.connect(lambda: self.live and self.clicked(LiveEnd(self.live)))
        self.live_button.setVisible(live is not None)
        self.to_new = QPushButton(tr('lab.paillasse.pipette_nouvelle', '→ Nouvelle boîte'))     # 1.25.12
        self.to_new.setToolTip(tr('lab.paillasse.pipette_nouvelle_aide', 'Avec la pipette : déposer le prélèvement dans une boîte neuve, seul, sous la physique d’où il vient'))
        self.to_new.clicked.connect(self.into_new_dish)
        self.to_new.setVisible(False)
        buttons = [self.pipette, self.live_button, self.to_new]
        for text, fn, tip in ((tr('lab.paillasse.imprimante', 'Imprimante…'), self.show_printer, tr('lab.paillasse.poser_des_organismes_et_un_substrat_dans', 'Poser des organismes et un substrat dans une nouvelle boîte')),
                              (tr('lab.paillasse.contamination', 'Contamination…'), lambda: self.show_contamination(), tr('lab.paillasse.mettre_une_espece_un_corps_un_motif_un_c', 'Mettre une espèce, un corps, un motif, un cristal ou un monde dans des boîtes')),
                              (tr('lab.paillasse.sterilisation', 'Stérilisation…'), lambda: self.show_sterilization(), tr('lab.paillasse.le_cur_des_corps_devient_roche_le_reste', 'Le cœur des corps devient roche, le reste nourriture dure ; la structure gardée en cristal')),
                              (tr('lab.paillasse.garder_les_5_dernieres_minutes', 'Garder les 5 dernières minutes'), lambda: self.save('5min'), tr('lab.paillasse.pour_chaque_monde_ouvert_son_etat_d_il_y', 'Pour chaque monde ouvert : son état d\'il y a environ 5 minutes et son état maintenant')),
                              (tr('lab.paillasse.tout_sauvegarder', 'Tout sauvegarder'), lambda: self.save('tout'), tr('lab.paillasse.tout_ce_qui_est_en_memoire_pour_chaque_m', 'Tout ce qui est en mémoire, pour chaque monde ouvert')),
                              (tr('lab.paillasse.rouvrir', 'Rouvrir…'), lambda: self.reopen(), tr('lab.paillasse.remettre_un_point_de_reprise_sur_la_pail', 'Remettre un point de reprise sur la paillasse')),
                              ('Dossier', lambda: (self.base.mkdir(parents=True, exist_ok=True), QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.base.parent)))), '')):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(fn)
            buttons.append(b)
        gl = QPushButton(tr('lab.espace.planeurs', 'Planeurs…'))
        gl.setToolTip(tr('lab.espace.planeurs_aide', 'Les planeurs dont les réglages et les graines sont publics, ou tout monde de l’étude 10, chacun dans une boîte en espace ouvert, tous au même côté : au même zoom.'))
        gl.clicked.connect(self.show_gliders)
        buttons.insert(0, gl)
        carte = QPushButton(tr('lab.espace.carte', 'Carte des chemins'))
        carte.setToolTip(tr('lab.espace.carte_aide', 'Le chemin de chaque boîte en espace ouvert, toutes depuis un même point de départ, à la même échelle : les distances côte à côte.'))
        carte.clicked.connect(self.show_map)
        buttons.insert(1, carte)
        self.pause_all = QPushButton(tr('lab.paillasse.tout_en_pause', 'Tout en pause'))
        self.pause_all.setCheckable(True)
        self.pause_all.toggled.connect(self._pause_all)
        buttons.insert(2, self.pause_all)
        for b in buttons:
            tools.addWidget(b)
        side_label = QLabel(tr('lab.paillasse.taille_boite', 'Taille des prochaines boîtes'))
        self.dish_side = QComboBox()                         # 1.22.0: automatic, or a chosen side (more room: the way to jars)
        self.dish_side.addItem(tr('lab.paillasse.taille_auto', 'automatique (juste ce qu’il faut au corps)'), None)
        for n in B.CHOICES:
            self.dish_side.addItem(f'{n} × {n} × {n}', n)
        self.dish_side.setCurrentIndex(max(0, self.dish_side.findData(B.CHOSEN_SIDE)))
        self.dish_side.setToolTip(tr('lab.paillasse.taille_aide', 'Le côté du cube fermé des boîtes faites ensuite. Jamais plus petit que '
                                                                 'ce que le corps demande ; plus grand, il lui laisse de la place pour grandir.'))
        self.dish_side.activated.connect(lambda _=0: setattr(B, 'CHOSEN_SIDE', self.dish_side.currentData()))
        tools.addWidget(pair(side_label, self.dish_side))
        open_label = QLabel(tr('lab.espace.cote_espace_ouvert', 'Espace ouvert'))
        self.open_side = QComboBox()                         # 1.23.0: one side for every open box made next: the same zoom
        for n in EO.SIDES:
            self.open_side.addItem(f'{n} × {n} × {n}', n)
        self.open_side.setCurrentIndex(max(0, self.open_side.findData(EO.SIDE)))
        self.open_side.setToolTip(tr('lab.espace.cote_aide', 'Le côté des boîtes en espace ouvert faites ensuite. Le même pour toutes : elles sont toutes au même zoom.'))
        tools.addWidget(pair(open_label, self.open_side))
        lay.addLayout(tools)
        split = QSplitter(Qt.Orientation.Horizontal)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        inner = QWidget()
        self.grid = QGridLayout(inner)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.grid.setSpacing(6)
        self.scroll.setWidget(inner)
        self.inspector = QStackedWidget()
        self.empty = QLabel(tr('lab.paillasse.clique_une_boite_pour_voir_ici_ses_regla', 'Clique une boîte pour voir ici ses réglages.'), alignment=Qt.AlignmentFlag.AlignCenter)
        self.empty.setWordWrap(True)
        self.inspector.addWidget(self.empty)
        side = QScrollArea()
        side.setWidgetResizable(True)
        side.setWidget(self.inspector)
        side.setMinimumWidth(380)
        split.addWidget(self.scroll)
        split.addWidget(side)
        split.setSizes([860, 440])
        lay.addWidget(split, 1)
        self._cols, self._beat = 0, 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(250)
        self.arrange()

    def next_seed(self):
        self._seed += 1
        return self._seed

    def new_folder(self, name):
        """A folder of its own for each run of a dish: never one that exists."""
        k, stamp = 0, B.stamp()
        while True:
            f = self.base / (f'{stamp}_{name}' + (f'_{k}' if k else ''))
            if not f.exists() and f not in self._given:          # nor one just promised to another dish
                self._given.add(f)
                return f
            k += 1

    def ends(self):
        """Every open world: the live one (when the bench was opened from it), then the dishes."""
        return ([LiveEnd(self.live)] if self.live is not None else []) + list(self.panels)

    def wait_for(self, jobs, then, limit=WAIT):
        """then() once every job is done (or after `limit` seconds)."""
        self.waits.append((list(jobs), then, time.time() + limit))

    def say(self, text):
        self.status.setText(text)

    # ---------- choosing a dish, the pipette (by hand only)
    def choose(self, panel):
        self.chosen = panel
        self.inspector.setCurrentWidget(panel.controls if panel else self.empty)
        self._mark()

    def _mark(self):
        for p in self.panels:
            if self._from is p:
                p.setStyleSheet('DishPanel { border: 2px solid #e0b040; }')
            elif p is self.chosen:
                p.setStyleSheet('DishPanel { border: 2px solid #5b8def; }')
            else:
                p.setStyleSheet('')

    def set_live(self, live):
        """The live world, when it opens after the bench (1.25.12): the pipette and the chambers reach it from then on."""
        self.live = live
        self.live_button.setVisible(live is not None)

    def into_new_dish(self):
        """The pipette's sample, into a new dish of its own (1.25.12): no dish needs to be there first."""
        if not self.pipette.isChecked() or self._from is None or self._waiting:
            return None
        self._waiting = (self._from, NEW_DISH, self._from.ask_take())
        self.to_new.setVisible(False)
        return self._waiting

    def _pipette(self, on):
        self._from = self._waiting = None
        self.to_new.setVisible(False)
        self._mark()
        self.status.setText(tr('lab.paillasse.pipette_clique_l_image_de_la_boite_ou_pr', 'Pipette : clique l\'image de la boîte où prélever (ou « Monde vivant »).') if on else tr('lab.paillasse.boite_s_sur', '{len} boîte(s) sur {most}').format(len=len(self.panels), most=MOST))

    def clicked(self, end):
        if not self.pipette.isChecked():
            if isinstance(end, DishPanel):
                self.choose(end)
            return
        if self._waiting:
            return
        if self._from is None:
            self._from = end
            self.to_new.setVisible(True)
            self._mark()
            self.status.setText(tr('lab.paillasse.pipette_prelevement_dans_clique_maintena', 'Pipette : prélèvement dans « {name} ». Clique maintenant la boîte où déposer.').format(name=end.name()))
        elif end != self._from:
            self._waiting = (self._from, end, self._from.ask_take())

    def _pour(self):
        """The sample is out of the first world: put it down in the second."""
        src, dst, job = self._waiting
        if not job.done:
            return
        sample = (job.result or {}).get('prelevement')
        alive = dst in self.ends()
        if dst is NEW_DISH and not job.error and isinstance(sample, dict):
            try:
                element = dict(nom=tr('lab.paillasse.pipette_nom', 'pipette de {name}').format(name=src.name()), physique=physics_of(src),
                               P=sample['P'], Q=sample['Q'], A=sample['A'], G=sample['G'], noms=list(sample['noms']))
                panel = self.add(B.compose([element], ['centre']), 'nu', 'sans')
                text = (tr('lab.paillasse.pipette_dans_nouvelle', 'Pipette : {matiere:.2f} de matière de « {name} » dans une boîte neuve.').format(matiere=sample['matiere'], name=src.name())
                        if panel is not None else self.status.text())
            except (ValueError, KeyError) as e:
                text = tr('lab.paillasse.pipette_prelevement_impossible', 'Pipette : prélèvement impossible ({error}).').format(error=e)
            self._waiting = None
            self.pipette.setChecked(False)
            self.status.setText(text)
            return
        if job.error:
            text = tr('lab.paillasse.pipette_prelevement_impossible', 'Pipette : prélèvement impossible ({error}).').format(error=job.error)
        elif isinstance(sample, dict) and alive:
            dst.ask_drop(sample, src.name())
            text = tr('lab.paillasse.pipette_de_matiere_de_deposee_dans', 'Pipette : {matiere:.2f} de matière de « {name} » déposée dans « {name2} ».').format(matiere=sample['matiere'], name=src.name(), name2=dst.name())
        elif isinstance(sample, dict):
            text = tr('lab.paillasse.pipette_la_boite_ou_deposer_a_ete_retire', 'Pipette : la boîte où déposer a été retirée ; le prélèvement est perdu (compté dans la boîte d\'origine).')
        else:
            text = tr('lab.paillasse.pipette_rien_a_prelever_dans_cette_boite', 'Pipette : rien à prélever dans cette boîte.')
        self.pipette.setChecked(False)
        self.status.setText(text)

    def _pause_all(self, on):
        for p in self.panels:
            p.pause.setChecked(on)

    # ---------- the printer, the comparison, the 3D view, the chambers
    def show_printer(self):
        from .onglets import show as on_desk
        self.printer = Printer(self)
        return on_desk(self.printer, self.printer.windowTitle(), 'moitie')

    def compare(self, panel):
        from .onglets import show as on_desk
        t = Comparison(self, panel)
        self.tables.append(t)
        return on_desk(t, t.windowTitle(), 'moitie')

    def view3d(self, panel):
        """The dish in 3D: one window per dish, above the Atelier's, drawn on the processor (regard.Window3D, 1.25.5;
        before, DishView needed a graphics card and could open behind the window)."""
        from .regard import Window3D, ask_picture
        v = self.views.get(id(panel))
        if v is None or v.closed:
            if CPU_VIEW is None:                                 # the old view on the graphics card, kept for who asks
                v = DishView(panel)
            else:
                def grab(panel=panel):
                    r = panel.runner
                    if r is None or not r.isRunning():
                        return None
                    return ask_picture(r.ask, v.look.view(), r.focus)
                v = Window3D(self.window(), panel.name(), grab, views=U.SHOWS + ('lois',))
            self.views[id(panel)] = v
        return v.bring() if hasattr(v, 'bring') else (v.show(), v.raise_(), v)[2]

    def show_contamination(self, chosen=()):
        from .chambres_ui import Contamination
        from .onglets import show as on_desk
        d = Contamination(self, chosen)
        self.dialogs.append(d)
        return on_desk(d, d.windowTitle(), 'moitie')

    def show_sterilization(self, chosen=()):
        from .chambres_ui import Sterilisation
        from .onglets import show as on_desk
        d = Sterilisation(self, chosen)
        self.dialogs.append(d)
        return on_desk(d, d.windowTitle(), 'moitie')

    # ---------- copies, points de reprise, saves
    def copy_now(self, panel, same_chance=False):
        """A new dish going on from this one as it is now (another chance, or the same one: a twin)."""
        job = panel.ask_state('copie')
        self.status.setText(tr('lab.paillasse.copie_de', 'Copie de « {name} »…').format(name=panel.name()))

        def then():
            if not job.done or job.error:
                self.status.setText(tr('lab.paillasse.copie_impossible', 'Copie impossible : {v}').format(v=job.error or 'pas de réponse'))
                return
            arrays, meta = job.result['etat']
            dish = CH.dish_of_state(arrays, meta, f"{panel.dish['nom']} ({'jumelle' if same_chance else 'copie'})")
            p = self.add(dish, panel.substrat.currentData(), panel.milieu.currentData(), (), panel.degrees.value() + 273.15,
                         start=(arrays, meta), reseed=not same_chance)
            self.status.setText((tr('lab.paillasse.repart_du_pas', '{nom} : repart du pas {pas}').format(nom=dish['nom'], pas=meta['pas']) + ('' if same_chance else tr('lab.paillasse.autre_hasard', ', autre hasard'))) if p else
                                tr('lab.paillasse.la_paillasse_est_pleine_boites_retire_un', "La paillasse est pleine ({most} boîtes) : retire une boîte d'abord.").format(most=MOST))
        self.wait_for([job], then)
        return job

    def checkpoint(self, panel):
        job = panel.ask_state('point_de_reprise')

        def then():
            if not job.done or job.error:
                self.status.setText(tr('lab.paillasse.point_de_reprise_impossible', 'Point de reprise impossible : {v}').format(v=job.error or 'pas de réponse'))
                return
            arrays, meta = job.result['etat']
            folder = panel.runner.folder if panel.runner.folder else self.saves / 'points_de_reprise'
            path, size = etats.write(arrays, meta, etats.new_path(folder, meta['pas'], especes._safe(panel.name())[:40]))
            self.status.setText(tr('lab.paillasse.point_de_reprise_mo_dans', 'Point de reprise : {name} ({v:.1f} Mo) dans {folder}').format(name=path.name, v=size / 1e6, folder=folder))
        self.wait_for([job], then)
        return job

    def save(self, kind):
        ends = self.ends()
        if not ends:
            self.status.setText(tr('lab.paillasse.rien_d_ouvert_a_sauvegarder', 'Rien d\'ouvert à sauvegarder.'))
            return None
        s = Saving(ends, self.saves, kind, self.say, self)
        self.savings.append(s)
        self.status.setText(tr('lab.paillasse.ecriture_dans', '{v} : écriture dans {folder}…').format(v='Les 5 dernières minutes' if kind == '5min' else 'Tout', folder=s.folder))
        return s

    def reopen(self, path=None, same_chance=True):
        """Put a point de reprise back on the bench (a dish's, or a cube world's)."""
        if path is None:
            start = self.saves if self.saves.exists() else self.base.parent
            path, _ = QFileDialog.getOpenFileName(self, tr('lab.paillasse.rouvrir_un_point_de_reprise', 'Rouvrir un point de reprise'), str(start),
                                                  'Points de reprise (etat_*.npz depart.npz);;Tous les .npz (*.npz)')
            if not path:
                return None
        try:
            arrays, meta = CH.read_state(path)
            if meta.get('genre') == 'pile':
                raise ValueError('une pile de pièces ne va pas sur la paillasse')
            dish = CH.dish_of_state(arrays, meta)
        except Exception as e:
            self.status.setText(tr('lab.paillasse.impossible_de_rouvrir', 'Impossible de rouvrir {name} : {e}').format(name=Path(path).name, e=e))
            return None
        box = meta.get('boite') or {}
        p = self.add(dish, box.get('substrat', 'repris'), box.get('milieu', 'repris'), (), float(box.get('kelvin', B.T_REF)),
                     start=(arrays, meta), reseed=not same_chance)
        self.status.setText(tr('lab.paillasse.rouvert_pas', 'Rouvert : {nom}, pas {pas}').format(nom=dish['nom'], pas=meta['pas']) if p else tr('lab.paillasse.la_paillasse_est_pleine_boites', 'La paillasse est pleine ({most} boîtes).').format(most=MOST))
        return p

    # ---------- open space (1.23.0)
    def open_from(self, panel, how, rows=None, cols=None):
        """New open boxes from a dish as it is now: its body ('corps'), each of its pieces ('morceaux'), or what lies
        under a rectangle drawn on its picture ('region'). Copies: the dish goes on."""
        job = panel.ask_state('espace_ouvert')
        side = int(self.open_side.currentData())

        def then():
            if not job.done or job.error:
                self.say(tr('lab.espace.impossible', 'Espace ouvert impossible : {v}').format(v=job.error or 'pas de réponse'))
                return
            arrays, meta = job.result['etat']
            base = panel.name()
            try:
                if how == 'corps':
                    masks = [(EO.body_mask(arrays, meta), base)]
                elif how == 'morceaux':
                    parts = EO.piece_masks(arrays, meta)
                    masks = [(m, tr('lab.espace.morceau', '{name} · morceau {i} sur {n}').format(name=base, i=i + 1, n=len(parts))) for i, m in enumerate(parts)]
                else:
                    masks = [(EO.region_mask(np.asarray(arrays['A']).shape[1:], 0, rows, cols), tr('lab.espace.region', '{name} · boîte dessinée').format(name=base))]
                made = 0
                for mask, name in masks:
                    a2, m2 = EO.open_start(arrays, meta, mask, side, name=name)
                    if self.add(CH.dish_of_state(a2, m2, name=name), 'espace ouvert', 'espace ouvert', (), float((meta.get('boite') or {}).get('kelvin', B.T_REF)),
                                start=(a2, m2), reseed=False) is None:
                        break
                    made += 1
                self.say(tr('lab.espace.ouvertes', '{n} boîte(s) en espace ouvert ({side}³) depuis {name}').format(n=made, side=side, name=base))
            except ValueError as e:
                self.say(tr('lab.espace.impossible', 'Espace ouvert impossible : {v}').format(v=e))
        self.wait_for([job], then)
        return job

    def add_glider(self, code, side=None):
        """A public glider, or any Study 10 world, in an open box (its study start, its own chance)."""
        side = int(side or self.open_side.currentData())
        try:
            dish, start = EO.glider_start(code, side)
        except ValueError as e:
            self.say(str(e))
            return None
        return self.add(dish, 'espace ouvert', 'espace ouvert', (), B.T_REF, start=start, reseed=False)

    def show_gliders(self):
        from .onglets import show as on_desk
        d = Gliders(self)
        self.dialogs.append(d)
        return on_desk(d, d.windowTitle(), 'moitie')

    def show_map(self):
        from .onglets import show as on_desk
        d = PathMap(self)
        self.dialogs.append(d)
        return on_desk(d, d.windowTitle(), 'moitie')

    # ---------- the grid
    def add(self, dish, substrat='nu', milieu='sans', without=(), kelvin=B.T_REF, start=None, reseed=False):
        """A new dish on the bench. Returns its panel, or None when the bench is full."""
        if len(self.panels) >= MOST:
            self.status.setText(tr('lab.paillasse.la_paillasse_est_pleine_boites_retire_un', "La paillasse est pleine ({most} boîtes) : retire une boîte d'abord.").format(most=MOST))
            return None
        p = DishPanel(self, dish, substrat, milieu, without, kelvin, start, reseed)
        if self.pause_all.isChecked():
            p.pause.setChecked(True)
        self.panels.append(p)
        self.inspector.addWidget(p.controls)
        self.arrange(force=True)
        self.choose(p)
        return p

    def remove(self, panel):
        if self._from is panel or (self._waiting and panel in self._waiting[:2]):
            self.pipette.setChecked(False)
        panel.halt()
        v = self.views.pop(id(panel), None)
        if v:
            v.end() if hasattr(v, 'end') else v.close()        # the dish is gone: its 3D window too, for good
        self.panels.remove(panel)
        self.grid.removeWidget(panel)
        self.inspector.removeWidget(panel.controls)
        panel.controls.deleteLater()
        panel.deleteLater()
        if self.chosen is panel:
            self.choose(self.panels[-1] if self.panels else None)
        self.arrange(force=True)

    def arrange(self, force=False):
        cols = max(1, (self.scroll.viewport().width() - 12) // (TILE + 20))
        if force or cols != self._cols:
            self._cols = cols
            for i, p in enumerate(self.panels):
                self.grid.addWidget(p, i // cols, i % cols)
        self.status.setText(tr('lab.paillasse.boite_s_sur', '{len} boîte(s) sur {most}').format(len=len(self.panels), most=MOST))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        cols = max(1, (self.scroll.viewport().width() - 12) // (TILE + 20))
        if cols != self._cols:
            self._cols = cols
            for i, p in enumerate(self.panels):
                self.grid.addWidget(p, i // cols, i % cols)

    def refresh(self):
        for p in self.panels:
            p.refresh(p is self.chosen)
        if self._waiting:
            self._pour()
        now = time.time()
        for w in list(self.waits):
            jobs, then, limit = w
            if all(j.done for j in jobs) or now > limit:
                self.waits.remove(w)
                then()
        self._beat += 1
        if self._beat % 8 == 0:
            mb = sum(p.runner.memory.nbytes() for p in self.panels) / 1e6
            self.memory_facts.setText(tr('lab.paillasse.memoire_des_5_dernieres_minutes_mo', 'mémoire des 5 dernières minutes : {mb:.0f} Mo').format(mb=mb))

    def closeEvent(self, e):
        for t in self.tables + list(self.views.values()) + self.dialogs:
            t.end() if hasattr(t, 'end') else t.close()
        for p in self.panels:
            p.runner.stop = True
        for p in self.panels:
            p.runner.wait(20000)
        super().closeEvent(e)


class PathMap(QDialog):
    """The paths of the open dishes (1.23.0), all from one start point, at one scale: seen from above (x, y) and from
    the side (x, z), with rings every so many cells. Each dish is its own world: the paths are put side by side, they
    do not meet. The distance written is the straight line from the start, in three dimensions."""
    COLOURS = ('#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647')   # fixed order; then grey

    def __init__(self, bench):
        super().__init__(bench)
        self.bench = bench
        self.setWindowTitle(tr('lab.espace.carte_titre', 'Carte des chemins (espace ouvert)'))
        lay = QVBoxLayout(self)
        self.picture, self.legend = QLabel(), QLabel()
        self.picture.setMinimumSize(900, 470)
        self.legend.setWordWrap(True)
        self.legend.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lay.addWidget(self.picture, 1)
        lay.addWidget(self.legend)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.draw)
        self.timer.start(1000)
        self.resize(980, 620)
        self.draw()

    def paths(self):
        out = []
        for p in self.bench.panels:
            r = getattr(p, 'runner', None)
            if isinstance(r, OpenRunner) and len(r.path) > 1:
                P = np.array(r.path, float)
                out.append((p.name(), P[:, 1:] - P[0, 1:], int(P[-1, 0])))
        return out

    def draw(self):
        from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
        paths = self.paths()
        W, H = max(900, self.picture.width()), max(470, self.picture.height())
        pm = QPixmap(W, H)
        pm.fill(QColor('#ffffff'))
        qp = QPainter(pm)
        qp.setRenderHint(QPainter.RenderHint.Antialiasing)
        qp.setFont(QFont('', 9))
        reach = max([20.] + [float(np.abs(P).max()) for _, P, _ in paths]) * 1.1
        ring = next(v for v in (5, 10, 25, 50, 100, 250, 500, 1000, 1e9) if reach / v <= 5)
        half = (W - 60) / 4
        k = (min(half, (H - 60) / 2)) / reach
        for i, (title, axes) in enumerate(((tr('lab.espace.vue_dessus', 'Vu de dessus (x, y)'), (0, 1)), (tr('lab.espace.vue_cote', 'Vu de côté (x, z)'), (0, 2)))):
            cx, cy = 20 + half + i * (2 * half + 20), 30 + (H - 60) / 2
            qp.setPen(QPen(QColor('#666666')))
            qp.drawText(int(cx - half), 18, title)
            qp.setPen(QPen(QColor('#e6e6e6'), 1))
            qp.setBrush(Qt.BrushStyle.NoBrush)
            v = ring
            while v <= reach:
                qp.drawEllipse(QPointF(cx, cy), v * k, v * k)
                qp.drawText(QPointF(cx + v * k * .71 + 3, cy - v * k * .71 - 3), f'{v:g}')
                v += ring
            for j, (name, P, tick) in enumerate(paths):
                col = QColor(self.COLOURS[j] if j < len(self.COLOURS) else '#9c9c9c')
                qp.setPen(QPen(col, 2))
                pts = [QPointF(cx + a * k, cy - b * k) for a, b in P[:, list(axes)]]
                for a, b in zip(pts[:-1], pts[1:]):
                    qp.drawLine(a, b)
                qp.setBrush(col)
                qp.drawEllipse(pts[-1], 3, 3)
            qp.setBrush(QColor('#191919'))
            qp.setPen(QPen(QColor('#191919')))
            qp.drawEllipse(QPointF(cx, cy), 3, 3)
        qp.end()
        self.picture.setPixmap(pm)
        if not paths:
            self.legend.setText(tr('lab.espace.carte_vide', 'Aucune boîte en espace ouvert n’a encore de chemin : ouvrez des planeurs, ou « En espace ouvert » sur une boîte.'))
            return
        lines = []
        for j, (name, P, tick) in enumerate(paths):
            col = self.COLOURS[j] if j < len(self.COLOURS) else '#9c9c9c'
            d = float(np.linalg.norm(P[-1]))
            lines.append(f'<span style="color:{col}">■</span> ' + tr('lab.espace.carte_ligne', '{name} : {d:.1f} cases depuis le départ, au pas {tick}').format(name=html.escape(name), d=d, tick=tick))
        self.legend.setText('<br>'.join(lines) + '<br><span style="color:#666666">' + tr('lab.espace.carte_note', 'Anneaux tous les {ring:g} cases. Chaque boîte est son propre monde : les chemins sont posés côte à côte, ils ne se croisent pas vraiment.').format(ring=ring) + '</span>')


class Gliders(QDialog):
    """Which gliders to put in open boxes (1.23.0): those whose settings and seeds are public, or a Study 10 world."""
    def __init__(self, bench):
        super().__init__(bench)
        self.bench = bench
        self.setWindowTitle(tr('lab.espace.planeurs_titre', 'Planeurs en espace ouvert'))
        lay = QVBoxLayout(self)
        note = QLabel(tr('lab.espace.planeurs_note', 'Chaque planeur part comme dans l’étude 10 : la boule de l’étude, de sa propre graine, et le hasard de son monde. Réglages et graines publics : {archive}. Plusieurs boîtes à la fois ralentissent chacune.').format(archive=EO.ARCHIVE))
        note.setWordWrap(True)
        note.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lay.addWidget(note)
        self.list = QListWidget()
        for code, name in EO.gliders():
            it = QListWidgetItem(f'{name} ({code})')
            it.setData(Qt.ItemDataRole.UserRole, code)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if code in ('Y015', 'Y234') else Qt.CheckState.Unchecked)
            self.list.addItem(it)
        lay.addWidget(self.list, 1)
        form = QFormLayout()
        self.other = QLineEdit()
        self.other.setPlaceholderText('Y042')
        form.addRow(tr('lab.espace.autre_monde', 'Autre monde de l’étude 10 (code)'), self.other)
        self.side = QComboBox()
        for n in EO.SIDES:
            self.side.addItem(f'{n} × {n} × {n}', n)
        self.side.setCurrentIndex(max(0, self.side.findData(bench.open_side.currentData())))
        form.addRow(tr('lab.espace.cote', 'Côté des boîtes (le même pour toutes : même zoom)'), self.side)
        lay.addLayout(form)
        row = QHBoxLayout()
        go, close = QPushButton(tr('lab.espace.ouvrir', 'Ouvrir')), QPushButton(tr('lab.espace.fermer', 'Fermer'))
        go.clicked.connect(self.go)
        close.clicked.connect(self.close)
        row.addStretch(1)
        row.addWidget(go)
        row.addWidget(close)
        lay.addLayout(row)
        self.resize(460, 520)

    def chosen(self):
        codes = [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())
                 if self.list.item(i).checkState() == Qt.CheckState.Checked]
        other = self.other.text().strip().upper()
        return codes + ([other] if other and other not in codes else [])

    def go(self):
        side = int(self.side.currentData())
        self.bench.open_side.setCurrentIndex(max(0, self.bench.open_side.findData(side)))
        made = [c for c in self.chosen() if self.bench.add_glider(c, side) is not None]
        self.bench.say(tr('lab.espace.planeurs_ouverts', '{n} planeur(s) en espace ouvert ({side}³) : {codes}').format(n=len(made), side=side, codes=', '.join(made)))
        if made:
            self.close()


class Printer(QDialog):
    """The structure printer: up to three organisms and four pieces of substrate, each where chosen, in a new dish."""
    def __init__(self, bench):
        super().__init__(bench)
        self.bench = bench
        self.setWindowTitle(tr('lab.paillasse.imprimante_de_structures', 'Imprimante de structures'))
        form = QFormLayout(self)
        note = QLabel(tr('lab.paillasse.choisis_jusqu_a_trois_organismes_especes', 'Choisis jusqu\'à trois organismes (espèces de la banque, corps des boîtes de la paillasse) et où les poser : seul, '
                      'par deux, par trois. Puis le substrat, pièce par pièce. Les places sont celles de l\'image de la boîte. La boîte '
                      'prend la physique du premier organisme : les autres vivent sous elle. Là où deux organismes se recouvrent, le '
                      'premier garde la case.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        self.sources = [('—', None)]
        self.sources += [(tr('lab.paillasse.boite_nom', 'Boîte : {name}').format(name=p.name()), ('boite', p.dish)) for p in bench.panels]
        if bench.bank:                                  # the dishes on the bench, then your own species, then the examples
            self.sources += [((tr('lab.paillasse.exemple_nom', 'Exemple : {name}') if e.get('exemple')
                               else tr('lab.paillasse.banque_nom', 'Banque : {name}')).format(name=e['nom']), ('banque', e))
                             for e in especes.load_banks(bench.bank)]
        self.organisms = []
        for k, place in enumerate(('centre', 'gauche', 'droite')):
            what, where = QComboBox(), QComboBox()
            for label, data in self.sources:
                what.addItem(label, data)
            for k_ in B.PLACES:
                where.addItem(label_tr('places', k_), k_)
            where.setCurrentIndex(where.findData(place))
            row = QHBoxLayout()
            row.addWidget(what, 3)
            row.addWidget(where, 1)
            form.addRow(tr('lab.paillasse.organisme', 'Organisme {v}').format(v=k + 1), row)
            self.organisms.append((what, where))
        self.gap = QComboBox()
        for k_ in B.GAPS:
            self.gap.addItem(label_tr('ecarts', k_), k_)
        self.gap.setCurrentIndex(self.gap.findData('proches'))
        form.addRow(tr('lab.paillasse.ecart_entre_eux', 'Écart entre eux'), self.gap)
        self.items = []
        for k in range(4):
            what, where, size = QComboBox(), QComboBox(), QComboBox()
            what.addItem('—', None)
            for key, label in B.ITEMS.items():
                what.addItem(label_tr('objets', key, label), key)
            for k_ in B.PLACES:
                where.addItem(label_tr('places', k_), k_)
            where.setCurrentIndex(1 + k % 6)
            for k_ in B.SIZES:
                size.addItem(label_tr('tailles', k_), k_)
            size.setCurrentIndex(size.findData('moyen'))
            row = QHBoxLayout()
            row.addWidget(what, 2)
            row.addWidget(where, 1)
            row.addWidget(size, 1)
            form.addRow(tr('lab.paillasse.substrat', 'Substrat {v}').format(v=k + 1), row)
            self.items.append((what, where, size))
        self.milieu = QComboBox()
        for key, v in B.MILIEUX.items():
            self.milieu.addItem(label_tr('milieux', key, v[0]), key)
        form.addRow(tr('lab.paillasse.milieu', 'Milieu'), self.milieu)
        self.fungi = QCheckBox(tr('lab.paillasse.champignons_les_especes_dont_le_gene_por', 'Champignons : les espèces dont le gène porte ce rôle mangent la matière qui se défait autour d\'elles'))
        self.fungi.setChecked(True)
        form.addRow(self.fungi)
        light = QLabel(tr('lab.paillasse.fenetre_de_lumiere_choisis_la_comme_piec', 'Fenêtre de lumière : choisis-la comme pièce de substrat, sur une face. La lumière entre là, traverse la boîte, '
                       'et la matière l\'absorbe : nourriture sur les espèces « plantes », chaleur ailleurs. La chaleur sort par les '
                       'faces. Tout est compté (propositions).'))
        light.setWordWrap(True)
        light.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(light)
        self.degrees = QDoubleSpinBox(decimals=1, minimum=-272., maximum=500., singleStep=5., suffix=' °C')
        self.degrees.setValue(20.)
        form.addRow(tr('lab.paillasse.temperature', 'Température'), self.degrees)
        self.crystal = QComboBox()
        self.crystal.addItem(tr('lab.paillasse.aucun', 'aucun'), None)
        for path, meta in CH.list_crystals(bench.crystals) if bench.crystals.exists() else []:
            self.crystal.addItem(f"{meta['nom']} · {path.name}", str(path))
        self.crystal.setToolTip(tr('lab.paillasse.une_structure_cristallisee_roche_et_nour', 'Une structure cristallisée (roche et nourriture dure) comme premier terrain de la boîte'))
        form.addRow(tr('lab.paillasse.terrain_cristallise', 'Terrain cristallisé'), self.crystal)
        self.said = QLabel()
        self.said.setWordWrap(True)
        form.addRow(self.said)
        b = QPushButton(tr('lab.paillasse.imprimer_la_boite', 'Imprimer la boîte'))
        b.clicked.connect(self.print_dish)
        form.addRow(b)

    def print_dish(self):
        """Returns the new panel, or None with the reason shown."""
        elements, places = [], []
        for k, (what, where) in enumerate(self.organisms):
            data = what.currentData()
            if data:
                elements.append(B.element_of_bank(data[1], seed=k + 1) if data[0] == 'banque' else data[1])
                places.append(where.currentData())
        items = [dict(quoi=what.currentData(), place=where.currentData(), taille=size.currentData())
                 for what, where, size in self.items if what.currentData()]
        if len(set(places)) < len(places):
            self.said.setText(tr('lab.paillasse.deux_organismes_a_la_meme_place_donne_a', 'Deux organismes à la même place : donne à chacun la sienne.'))
            return None
        try:
            dish = B.compose(elements, places, self.gap.currentData(), items, self.fungi.isChecked())
            B.side_for(dish)
            if self.crystal.currentData():
                dish['cristal'] = self.crystal.currentData()
                dish['source']['cristal'] = Path(self.crystal.currentData()).name
        except ValueError as e:
            self.said.setText(str(e).capitalize() + '.')
            return None
        panel = self.bench.add(dish, 'imprime', self.milieu.currentData(), (), self.degrees.value() + 273.15)
        self.said.setText(tr('lab.paillasse.imprimee', 'Imprimée : {nom}.').format(nom=dish['nom']) if panel else tr('lab.paillasse.la_paillasse_est_pleine_retire_une_boite', 'La paillasse est pleine : retire une boîte d\'abord.'))
        return panel


class Comparing(QThread):
    def __init__(self, dish, substrat, milieu, kelvins, steps, seed):
        super().__init__()
        self.args, self.rows, self.done, self.total, self.stop, self.error = (dish, substrat, milieu, kelvins, steps, seed), [], 0, 1, False, None

    def run(self):
        try:
            self.rows = B.compare(*self.args, progress=self._progress, stop=lambda: self.stop)
        except Exception as e:
            self.error = f'{type(e).__name__} : {e}'

    def _progress(self, k, n):
        self.done, self.total = k, n


class Comparison(QWidget):
    """A dish's partners alone, by two, by three, at several temperatures: one table, kept in a file."""
    STEPS = 200

    def __init__(self, bench, panel, kelvins=None, steps=None):
        super().__init__()
        self.bench, self.dish = bench, panel.dish
        here = panel.degrees.value() + 273.15
        self.kelvins = tuple(kelvins or sorted({273.15, 293.15, 313.15, round(here, 2)}))
        self.steps = steps or self.STEPS
        self.substrat, self.milieu = panel.substrat.currentData(), panel.milieu.currentData()
        self.setWindowTitle(tr('lab.paillasse.comparaison', 'Comparaison · {name}').format(name=panel.name()))
        self.resize(820, 420)
        lay = QVBoxLayout(self)
        self.said = QLabel()
        self.said.setWordWrap(True)
        lay.addWidget(self.said)
        self.table = QTableWidget()
        lay.addWidget(self.table, 1)
        self.folder = None
        self.work = Comparing(self.dish, self.substrat, self.milieu, self.kelvins, self.steps, bench.next_seed())
        self.work.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(300)

    def refresh(self):
        w = self.work
        if w.error:
            self.said.setText(tr('lab.paillasse.arretee_sur_une_erreur', 'Arrêtée sur une erreur : {error}').format(error=w.error))
            self.timer.stop()
        elif w.isRunning():
            self.said.setText(tr('lab.paillasse.pas_par_essai_substrat_milieu_essai_sur', '{steps} pas par essai · substrat : {substrat} · milieu : {milieu} · essai {v} sur {total}… (les boîtes de la paillasse continuent)').format(steps=self.steps, substrat=self.substrat, milieu=self.milieu, v=w.done + 1, total=w.total))
        else:
            self.timer.stop()
            self.fill(w.rows)

    def fill(self, rows):
        combos = []
        for r in rows:
            if r['qui'] not in combos:
                combos.append(r['qui'])
        self.table.setRowCount(len(combos))
        self.table.setColumnCount(len(self.kelvins))
        self.table.setHorizontalHeaderLabels([f'{B.celsius(K):.0f} °C · {K:.2f} K' for K in self.kelvins])
        self.table.setVerticalHeaderLabels([('seul : ' if len(c) == 1 else 'à deux : ' if len(c) == 2 else 'à trois : ') + ' + '.join(c) for c in combos])
        for r in rows:
            text = tr('lab.paillasse.corps', '{v} · {pourcent:.0f} % · {corps} corps').format(v=label_tr('etats', r['etat'], B.STATES[r['etat']]), pourcent=r['pourcent'], corps=r['corps'])
            if r['periode']:
                text += f" · bat tous les {r['periode']:.0f} pas"
            if r['partis']:
                text += f"\nparti : {', '.join(r['partis'])}"
            self.table.setItem(combos.index(r['qui']), self.kelvins.index(r['kelvin']), QTableWidgetItem(text))
        self.table.resizeColumnsToContents()
        self.table.resizeRowsToContents()
        where = ''
        if self.bench.record.isChecked() and rows:
            self.folder = self.bench.new_folder(f"comparaison_{especes._safe(self.dish['nom'])}")
            self.folder.mkdir(parents=True)
            with open(self.folder / 'comparaison.csv', 'x', newline='', encoding='utf-8') as f:
                w = csv.writer(f, delimiter=';')
                w.writerow(['partenaires', 'nombre', 'temperature_K', 'temperature_C', 'etat', 'corps', 'cases', 'pourcent_du_depart',
                            'rythme_en_pas', 'partis', 'parts', 'profondeurs', 'ecart_de_conservation', 'pas', 'substrat', 'milieu'])
                for r in rows:
                    w.writerow([' + '.join(r['qui']), r['nombre'], f"{r['kelvin']:.2f}", f"{B.celsius(r['kelvin']):.2f}", r['etat'], r['corps'],
                                r['cases'], f"{r['pourcent']:.1f}", f"{r['periode']:.1f}" if r['periode'] else '', ', '.join(r['partis']),
                                ' | '.join(f'{k} {v:.4f}' for k, v in r['parts'].items()),
                                ' | '.join(f'{k} {v:.3f}' for k, v in r['profondeur'].items() if v is not None),
                                f"{r['ecart']:.1e}", self.steps, self.substrat, self.milieu])
            B.save(self.dish, self.folder / 'boite.npz')
            where = f' · gardée dans {self.folder}'
        self.said.setText(tr('lab.paillasse.pas_par_essai_une_graine_substrat_milieu', '{steps} pas par essai, une graine · substrat : {substrat} · milieu : {milieu} · chaque case : état, taille en % du départ, nombre de corps{where}').format(steps=self.steps, substrat=self.substrat, milieu=self.milieu, where=where))

    def closeEvent(self, e):
        self.work.stop = True
        self.work.wait(20000)
        super().closeEvent(e)
