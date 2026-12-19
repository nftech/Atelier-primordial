"""The library of species: every species of every saved world, as cards to browse, each with its
portraits, its numbers, its share over time and its family tree. Reading only: nothing is written.
The species and their names come from especes.py."""
from pathlib import Path

import numpy as np
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QPushButton, QScrollArea, QSplitter, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from .. import especes as E
from ..i18n import tr
from .. import voxels as V
from .voxels import two_views

ROLE = Qt.ItemDataRole.UserRole
HIGH = 50                                                # potential from which a card is shown in purple (a proposal)


def potential(s, rivals):
    """A PROPOSAL of a number from 0 to 100 for « worth trying in a mix », from what the species did in its own world
    and nothing else: the biggest share of matter it carried (or its final share when the peak was not recorded),
    counted fully when it was still there at the end (1 % or more) and at 40 % when it was gone, and scaled by how
    many species its world had (5 or more: fully; alone: a fifth), since a share won against rivals says more than a
    share held alone. It says what happened there; nothing says what the species will do in another world."""
    peak = max(float(s.get('apogee') or 0), float(s.get('part_finale') or 0))
    there = float(s.get('part_finale') or 0) >= .01
    return int(round(100 * peak ** .5 * (1. if there else .4) * min(max(rivals, 1), 5) / 5))


def pixmap(rgb, width):
    """An (h, w, 3) uint8 array as a pixmap `width` wide, cells kept sharp."""
    rgb = np.ascontiguousarray(rgb)
    img = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3, QImage.Format.Format_RGB888).copy()
    return QPixmap.fromImage(img).scaledToWidth(width, Qt.TransformationMode.FastTransformation)


def swatch(colour, w=240, h=80):
    pm = QPixmap(w, h)
    pm.fill(QColor('#14151c'))
    q = QPainter(pm)
    q.fillRect(w // 2 - h // 3, h // 6, 2 * h // 3, 2 * h // 3, QColor(*colour))
    q.end()
    return pm


class Bars(QWidget):
    """The weights of the nine kernels a species carries, as bars in its colour."""

    def __init__(self):
        super().__init__()
        self.values, self.colour = [], (200, 200, 200)
        self.setMinimumHeight(70)

    def paintEvent(self, _):
        q = QPainter(self)
        q.fillRect(self.rect(), QColor('#14151c'))
        if not self.values:
            return
        v = np.asarray(self.values, float)
        top = max(1., float(np.abs(v).max()))
        w = self.width() / len(v)
        mid = self.height() / 2
        q.setPen(QPen(QColor('#3a3f52'), 1))
        q.drawLine(0, int(mid), self.width(), int(mid))
        for i, x in enumerate(v):
            h = x / top * (mid - 6)
            q.fillRect(int(i * w + 3), int(mid - max(h, 0)), int(w - 6), int(abs(h)), QColor(*self.colour))


class Curve(QWidget):
    """A species' share of its world's matter over time."""

    def __init__(self):
        super().__init__()
        self.points, self.colour = [], (200, 200, 200)
        self.setMinimumHeight(90)

    def paintEvent(self, _):
        q = QPainter(self)
        q.fillRect(self.rect(), QColor('#14151c'))
        q.setPen(QColor('#8a92a8'))
        if len(self.points) < 2:
            q.drawText(8, 20, tr('lab.bibliotheque.pas_de_courbe_ce_monde_a_ete_enregistre', 'Pas de courbe : ce monde a été enregistré avant la version 1.0.4.'))
            return
        t = np.array([p[0] for p in self.points], float)
        s = np.array([p[1] for p in self.points], float)
        t0, t1, top = t.min(), max(t.max(), t.min() + 1), max(s.max(), .01)
        W, H = self.width() - 16, self.height() - 26
        xs = 8 + (t - t0) / (t1 - t0) * W
        ys = 8 + H - s / top * H
        q.drawText(8, self.height() - 4, tr('lab.bibliotheque.pas_a_au_plus_de_la_matiere', 'pas {int} à {int2} · au plus {v:.1f} % de la matière').format(int=int(t0), int2=int(t1), v=top * 100))
        q.setPen(QPen(QColor(*self.colour), 2))
        for i in range(len(xs) - 1):
            q.drawLine(int(xs[i]), int(ys[i]), int(xs[i + 1]), int(ys[i + 1]))


class Bibliotheque(QWidget):
    def __init__(self, base, bank=None):
        super().__init__(None, Qt.WindowType.Window)
        self.base = Path(base)
        self.bank = Path(bank) if bank else self.base.parent / 'banque'
        self.setWindowTitle(tr('lab.bibliotheque.bibliotheque_des_especes_atelier_primord', 'Bibliothèque des espèces · Atelier primordial'))
        self.resize(1400, 860)
        self.worlds, self.species, self.pictures, self._todo = [], [], {}, []
        lay = QVBoxLayout(self)
        bar = QHBoxLayout()
        self.which = QComboBox()
        self.which.currentIndexChanged.connect(lambda _: self.fill())
        self.find = QLineEdit(placeholderText=tr('lab.bibliotheque.chercher_un_nom_un_genre_une_couleur_vir', 'Chercher un nom, un genre, une couleur (viridis, rubr…)'))
        self.find.textChanged.connect(lambda _: self.fill())
        self.order = QComboBox()
        self.order.addItems([tr('lab.bibliotheque.par_lignee', 'Par lignée'), tr('lab.bibliotheque.par_part_la_plus_haute', 'Par part la plus haute'), tr('lab.bibliotheque.par_apparition', 'Par apparition'),
                             tr('lab.bibliotheque.par_potentiel', 'Par potentiel de mélange (proposition)')])
        self.order.currentIndexChanged.connect(lambda _: self.fill())
        self.only = QComboBox()                                  # 1.25.3: tell apart what is already yours from what is worth a try
        for text, key in ((tr('lab.bibliotheque.f_toutes', 'Toutes'), None), (tr('lab.bibliotheque.f_pas_gardees', 'Pas encore dans ma banque'), 'new'),
                          (tr('lab.bibliotheque.f_gardees', '★ Déjà dans ma banque'), 'kept'), (tr('lab.bibliotheque.f_la_fin', 'Encore là à la fin de leur monde'), 'there'),
                          (tr('lab.bibliotheque.f_potentiel', 'Fort potentiel, pas encore gardées'), 'try')):
            self.only.addItem(text, key)
        self.only.currentIndexChanged.connect(lambda _: self.fill())
        again = QPushButton(tr('lab.bibliotheque.relire_les_dossiers', 'Relire les dossiers'))
        again.clicked.connect(self.reload)
        for w, stretch in ((self.which, 2), (self.find, 3), (self.only, 1), (self.order, 1), (again, 0)):
            bar.addWidget(w, stretch)
        lay.addLayout(bar)
        self.count = QLabel()
        self.count.setStyleSheet('color: #8a92a8;')
        lay.addWidget(self.count)

        split = QSplitter()
        self.cards = QListWidget()
        self.cards.setViewMode(QListWidget.ViewMode.IconMode)
        self.cards.setIconSize(QSize(240, 80))
        self.cards.setGridSize(QSize(262, 146))
        self.cards.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.cards.setMovement(QListWidget.Movement.Static)
        self.cards.setWordWrap(True)
        self.cards.currentItemChanged.connect(lambda item, _: self.show_species(item.data(ROLE) if item else None))
        split.addWidget(self.cards)

        detail = QWidget()
        d = QVBoxLayout(detail)
        self.title = QLabel()
        self.title.setStyleSheet('font-size: 22px; font-style: italic;')
        self.subtitle = QLabel()
        self.subtitle.setStyleSheet('color: #8a92a8;')
        self.subtitle.setWordWrap(True)
        self.plates = QLabel()
        self.plates.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pixels_title = QLabel()
        self.pixels_title.setStyleSheet('color: #aab2c8;')
        self.pixels = QLabel()
        self.pixels.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.vox_cache, self._final = {}, (None, None, None)
        self.keep_button = QPushButton(tr('lab.bibliotheque.garder_cette_espece_dans_la_banque', 'Garder cette espèce dans la banque'))
        self.keep_button.clicked.connect(self.keep_current)
        self.kept = QLabel()
        self.kept.setWordWrap(True)
        self.kept.setStyleSheet('color: #8fd18f;')
        self.facts = QFormLayout()
        self.bars, self.curve = Bars(), Curve()
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(['Lignée dans ce monde', 'Mutations depuis la fondatrice', 'Part la plus haute'])
        self.tree.setMinimumHeight(220)
        self.tree.itemClicked.connect(lambda item, _: self.select(item.data(0, ROLE)))
        legend = QLabel(tr('lab.bibliotheque.legende', '★ sur fond vert : déjà dans votre banque · en violet : fort potentiel de mélange (une proposition : '
                           'grande part de matière, dans un monde à plusieurs espèces, encore là à la fin). Survolez une carte pour le détail.'))
        legend.setStyleSheet('color: #8a92a8;')
        legend.setWordWrap(True)
        lay.insertWidget(2, legend)
        note = QLabel(tr('lab.bibliotheque.une_espece_une_regle_qui_a_porte_au_moin', 'Une espèce : une règle qui a porté au moins 1 % de la matière de son monde. Les noms sont faits par une '
                      'recette fixe (genre : la fondatrice de la lignée ; épithète : la couleur et les nombres de la règle). '
                      'Rien ici n\'est déclaré vivant.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #6f768a; font-size: 11px;')
        for w in (self.title, self.subtitle, self.keep_button, self.kept, self.pixels_title, self.pixels, self.plates):
            d.addWidget(w)
        d.addLayout(self.facts)
        self.curve_label = QLabel(tr('lab.bibliotheque.sa_part_de_la_matiere_au_fil_du_temps', 'Sa part de la matière au fil du temps'))
        d.addWidget(self.curve_label)
        d.addWidget(self.curve)
        d.addWidget(QLabel(tr('lab.bibliotheque.les_poids_des_neuf_noyaux_qu_elle_porte', 'Les poids des neuf noyaux qu\'elle porte')))
        d.addWidget(self.bars)
        d.addWidget(self.tree)
        d.addWidget(note)
        d.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(detail)
        split.addWidget(scroll)
        split.setSizes([760, 640])
        lay.addWidget(split, 1)
        self.timer = QTimer(self, interval=30)
        self.timer.timeout.connect(self._next_pictures)
        self.reload()

    # ---------- reading
    def reload(self):
        self.worlds, self.species = [], []
        for folder in E.worlds(self.base):
            try:
                facts, sp = E.load_world(folder)
            except Exception as e:                     # a damaged folder is shown, not hidden
                facts, sp = dict(dossier=folder.name, chemin=str(folder), nom=folder.name, erreur=str(e)), []
            facts['n_especes'] = len(sp)
            self.worlds.append(facts)
            self.species += sp
        self.banked = E.load_bank(self.bank)
        for e in self.banked:                          # the bank as one more shelf of cards
            self.species.append(dict(numero=e['origine']['numero'], nom=e['nom'], genre=e['genre'], epithete=e['epithete'],
                                     couleur=e['couleur'], P=e['P'], Q=e['Q'], dossier='__banque__', fichier=e['fichier'],
                                     monde=tr('lab.bibliotheque.banque_de', 'banque · de « {m} »').format(m=e['origine'].get('monde')), origine_monde=e['origine'].get('monde'), source='banque',
                                     mutations_depuis_la_fondatrice=e['origine'].get('mutations_depuis_la_fondatrice'),
                                     espece_parente=None, fondatrice=None, apparition=None, apogee=None, part_finale=None,
                                     courbe=[], corps=E.bank_body(e), gardee_le=e.get('gardee_le'), empreinte=e['empreinte']))
        mine = {(e['origine'].get('dossier'), e['origine'].get('numero')): e for e in self.banked}
        rivals = {w['dossier']: w.get('n_especes', 1) for w in self.worlds}
        by_key = {}
        for sp in self.species:                                  # what each card says at a glance
            if sp['dossier'] != '__banque__':
                sp['en_banque'] = (sp['dossier'], sp['numero']) in mine
                sp['rivales'] = rivals.get(sp['dossier'], 1)
                sp['potentiel'] = potential(sp, sp['rivales'])
                by_key[(sp['dossier'], sp['numero'])] = sp
        for sp, e in zip([x for x in self.species if x['dossier'] == '__banque__'], self.banked):
            o = by_key.get((e['origine'].get('dossier'), e['origine'].get('numero')))   # its world is still on this computer?
            sp['en_banque'], sp['potentiel'], sp['rivales'] = True, (o['potentiel'] if o else None), (o['rivales'] if o else None)
            if o:
                sp.update(apogee=o.get('apogee'), part_finale=o.get('part_finale'))
        keep = self.which.currentData()
        self.which.blockSignals(True)
        self.which.clear()
        self.which.addItem(tr('lab.bibliotheque.tous_les_mondes', 'Tous les mondes ({len})').format(len=len(self.worlds)), None)
        self.which.addItem(tr('lab.bibliotheque.banque_d_especes', "Banque d'espèces ({len})").format(len=len(self.banked)), '__banque__')
        for w in self.worlds:
            label = tr('lab.bibliotheque.cube_de_pas_especes', '{v} · {get} · cube de {get2} · {get3} pas · {n_especes} espèces').format(v=w.get('date') or w['dossier'], get=w.get('nom'), get2=w.get('cote', '?'), get3=w.get('pas', '?'), n_especes=w['n_especes'])
            self.which.addItem(label + (tr('lab.bibliotheque.illisible', ' · illisible') if 'erreur' in w else ''), w['dossier'])
        i = self.which.findData(keep)
        self.which.setCurrentIndex(max(i, 0))
        self.which.blockSignals(False)
        self._todo = [w for w in self.worlds if w.get('source') == 'regles.json']
        self.fill()
        self.timer.start()

    def _key(self, s):
        return s['dossier'], s['numero']

    def _picture(self, s):
        """The best portrait there is: at its peak, at its appearance, or at the end of an older world;
        for a banked species, the body kept with it."""
        if s.get('dossier') == '__banque__':
            body = s.get('corps')
            if body is None:
                return None
            rgb = E.portrait(body, np.zeros(body.shape[1:], int), 0, [s['P']])
            return pixmap(rgb, 6 * rgb.shape[0])
        for kind in ('image_apogee', 'image_apparition'):
            if s.get(kind):
                return QPixmap(s[kind])
        rgb = self.pictures.get(self._key(s))
        return None if rgb is None else pixmap(rgb, 3 * rgb.shape[0])

    def _next_pictures(self):
        """Older worlds: their portraits are drawn from etat_final.npz, one world at a time, while the window stays usable."""
        if not self._todo:
            self.timer.stop()
            return
        w = self._todo.pop(0)
        ids = [s['numero'] for s in self.species if s['dossier'] == w['dossier'] and s.get('etat_final')]
        for i, rgb in E.final_portraits(w['chemin'], ids).items():
            self.pictures[(w['dossier'], i)] = rgb
        for row in range(self.cards.count()):
            item = self.cards.item(row)
            s = item.data(ROLE)
            if s['dossier'] == w['dossier']:
                pm = self._picture(s)
                if pm is not None:
                    item.setIcon(QIcon(pm.scaled(240, 80, Qt.AspectRatioMode.KeepAspectRatio)))
        cur = self.cards.currentItem()
        if cur is not None and cur.data(ROLE)['dossier'] == w['dossier']:
            self.show_species(cur.data(ROLE))

    # ---------- showing
    def shown(self):
        world, text = self.which.currentData(), self.find.text().strip().lower()
        out = [s for s in self.species if ((world is None and s['dossier'] != '__banque__') or s['dossier'] == world)
               and (not text or text in s['nom'].lower() or text in s.get('monde', '').lower())]
        only = self.only.currentData()
        if only:
            out = [s for s in out if dict(new=not s.get('en_banque'), kept=bool(s.get('en_banque')), there=(s.get('part_finale') or 0) >= .01,
                                          **{'try': not s.get('en_banque') and (s.get('potentiel') or 0) >= HIGH})[only]]
        o = self.order.currentIndex()
        if o == 3:
            out.sort(key=lambda s: (-(s.get('potentiel') if s.get('potentiel') is not None else -1), s['nom']))
        elif o == 0:
            out.sort(key=lambda s: (s['dossier'], s['genre'], s.get('mutations_depuis_la_fondatrice', 0), s['numero']))
        elif o == 1:
            out.sort(key=lambda s: -(s.get('apogee') or s.get('part_finale') or 0))
        else:
            out.sort(key=lambda s: (s.get('apparition') is None, s.get('apparition') or 0, s['numero']))
        return out

    def fill(self):
        keep = self.cards.currentItem().data(ROLE) if self.cards.currentItem() else None
        self.cards.clear()
        shown = self.shown()
        for s in shown:
            share = s.get('apogee') or s.get('part_finale') or 0
            star = '★ ' if s.get('en_banque') else ''
            pot = s.get('potentiel')
            line = (tr('lab.bibliotheque.carte_potentiel', 'potentiel {p}').format(p=pot) if pot is not None else tr('lab.bibliotheque.carte_sans_monde', 'monde d’origine absent'))
            if s['dossier'] == '__banque__':
                item = QListWidgetItem(f"{star}{s['nom']}\n{line} · {s.get('gardee_le', '')[:10]}\n{s.get('monde', '')}")
            else:
                gone = '' if (s.get('part_finale') or 0) >= .01 else tr('lab.bibliotheque.carte_partie', ' · partie à la fin')
                item = QListWidgetItem(f"{star}{s['nom']}\n{line} · {share * 100:.1f} %{gone}\n{s.get('monde', '')}")
            if pot is not None and pot >= HIGH:
                item.setForeground(QColor('#c3a6f2'))               # the strip's purple: something to look at
            if s.get('en_banque') and s['dossier'] != '__banque__':
                item.setBackground(QColor(79, 209, 165, 36))        # already yours
            pm = self._picture(s)
            item.setIcon(QIcon(pm.scaled(240, 80, Qt.AspectRatioMode.KeepAspectRatio) if pm is not None else swatch(s['couleur'])))
            item.setData(ROLE, s)
            item.setToolTip(tr('lab.bibliotheque.regle', '{nom} · règle {numero} · {dossier}').format(nom=s['nom'], numero=s['numero'], dossier=s['dossier'])
                            + ('\n' + tr('lab.bibliotheque.astuce_gardee', '★ déjà dans votre banque') if s.get('en_banque') else '')
                            + ('\n' + tr('lab.bibliotheque.astuce_potentiel', 'Potentiel de mélange {p} / 100 (proposition) : sa plus grande part ({a:.1f} %), {r} espèces dans son monde, {f}. '
                                         'Dit ce qui s’est passé dans son monde, pas ce qu’elle fera ailleurs.').format(
                                p=pot, a=max(s.get('apogee') or 0, s.get('part_finale') or 0) * 100, r=s.get('rivales'),
                                f=tr('lab.bibliotheque.astuce_la', 'encore là à la fin') if (s.get('part_finale') or 0) >= .01 else tr('lab.bibliotheque.astuce_partie', 'partie avant la fin')) if pot is not None else ''))
            self.cards.addItem(item)
        n_worlds = len({s['dossier'] for s in shown})
        self.count.setText(tr('lab.bibliotheque.especes_dans_mondes_dossier_lu', '{len} espèces dans {n_worlds} mondes · dossier lu : {base}').format(len=len(shown), n_worlds=n_worlds, base=self.base) if self.species
                           else tr('lab.bibliotheque.aucun_monde_enregistre_dans_pour_l_insta', "Aucun monde enregistré dans {base} pour l'instant.").format(base=self.base))
        if keep is not None:
            self.select(keep)
        elif self.cards.count():
            self.cards.setCurrentRow(0)

    def select(self, s):
        for row in range(self.cards.count()):
            if self._key(self.cards.item(row).data(ROLE)) == self._key(s):
                self.cards.setCurrentRow(row)
                return
        self.show_species(s)                           # filtered out of the cards: still shown

    def show_species(self, s):
        while self.facts.rowCount():
            self.facts.removeRow(0)
        if s is None:
            self.title.setText('')
            return
        self.current = s
        self.kept.setText('')
        self._show_pixels(s)
        in_bank = s.get('dossier') == '__banque__'
        self.keep_button.setVisible(not in_bank)
        if in_bank:
            self.kept.setText(tr('lab.bibliotheque.dans_la_banque_depuis_le_physique_a_plan', 'Dans la banque depuis le {get} · physique {get2} · à planter depuis la fenêtre des paramètres du monde vivant.').format(get=s.get('gardee_le'), get2=s.get('empreinte')))
        self.title.setText(s['nom'])
        self.title.setStyleSheet(f"font-size: 22px; font-style: italic; color: rgb{tuple(s['couleur'])};")
        self.subtitle.setText(tr('lab.bibliotheque.genre_dans_la_banque_venue', 'genre {genre} · dans la banque, venue {replace}').format(genre=s['genre'], replace=s.get('monde', '').replace('banque · ', '')) if in_bank
                              else tr('lab.bibliotheque.genre_regle_du_monde_dossier', 'genre {genre} · règle {numero} du monde « {get} » · dossier {dossier}').format(genre=s['genre'], numero=s['numero'], get=s.get('monde'), dossier=s['dossier']))
        self.tree.setVisible(not in_bank)
        pms = []
        for kind, label in (('image_apparition', tr('lab.bibliotheque.a_son_apparition', 'À son apparition')), ('image_apogee', tr('lab.bibliotheque.a_son_apogee', 'À son apogée'))):
            if s.get(kind):
                pms.append((label, QPixmap(s[kind])))
        if not pms and s.get('dossier') == '__banque__' and self._picture(s) is not None:
            pms.append((tr('lab.bibliotheque.le_corps_garde_avec_elle_titre', 'Le corps gardé avec elle'), self._picture(s)))
        if not pms and self._key(s) in self.pictures:
            pms.append((tr('lab.bibliotheque.a_la_fin_du_monde', 'À la fin du monde'), pixmap(self.pictures[self._key(s)], 3 * self.pictures[self._key(s)].shape[0])))
        if pms:
            w = 600
            out = QPixmap(w, sum(pm.scaledToWidth(w).height() + 22 for _, pm in pms))
            out.fill(QColor('#0b0c12'))
            q = QPainter(out)
            y = 0
            for label, pm in pms:
                q.setPen(QColor('#aab2c8'))
                q.drawText(4, y + 15, label + tr('lab.bibliotheque.vue_de_face_de_cote_de_dessus_le_reste_d', ' · vue de face, de côté, de dessus ; le reste du monde en gris'))
                big = pm.scaledToWidth(w, Qt.TransformationMode.FastTransformation)
                q.drawPixmap(0, y + 20, big)
                y += big.height() + 22
            q.end()
            self.plates.setPixmap(out)
        else:
            self.plates.setText(tr('lab.bibliotheque.pas_de_portrait_elle_avait_disparu_a_la', 'Pas de portrait : elle avait disparu à la fin de ce monde, enregistré avant la version 1.0.4.')
                                if s.get('source') != 'especes.json' else tr('lab.bibliotheque.pas_de_portrait', 'Pas de portrait.'))
        self.curve.setVisible(not in_bank)
        self.curve_label.setVisible(not in_bank)
        if in_bank:
            body = s.get('corps')
            for label, value in ((tr('lab.bibliotheque.venue_de', 'Venue de'), (f"« {s['origine_monde']} »" if s.get('origine_monde') else s.get('monde', ''))),
                                 (tr('lab.bibliotheque.sa_regle_dans_son_monde', 'Sa règle dans son monde'), str(s['numero'])),
                                 (tr('lab.bibliotheque.mutations_depuis_sa_fondatrice', 'Mutations depuis sa fondatrice'), tr('lab.bibliotheque.dans_son_monde', '{get} (dans son monde)').format(get=s.get('mutations_depuis_la_fondatrice', '?'))),
                                 (tr('lab.bibliotheque.physique', 'Physique'), tr('lab.bibliotheque.les_noyaux_de_son_monde_qu_elle_emporte', "{get} : les noyaux de son monde, qu'elle emporte").format(get=s.get('empreinte'))),
                                 (tr('lab.bibliotheque.corps', 'Corps'), 'aucun : elle sera plantée comme un cube de matière au hasard' if body is None
                                  else tr('lab.bibliotheque.corps_taille', '{n} cases de côté, {m:.1f} de matière').format(n=body.shape[1], m=float(body.sum())))):
                v = QLabel(value)
                v.setWordWrap(True)
                self.facts.addRow(label, v)
            self.bars.values, self.bars.colour = s.get('P', []), tuple(s['couleur'])
            self.bars.update()
            self._family(s)
            return
        pct = lambda v: '—' if v is None else f'{v * 100:.1f} %'
        step = lambda v: tr('lab.bibliotheque.inconnu_avant_104', 'inconnu (monde enregistré avant 1.0.4)') if v is None else tr('lab.bibliotheque.pas_n', 'pas {n}').format(n=v)
        parent = next((x for x in self.species if x['dossier'] == s['dossier'] and x['numero'] == s.get('espece_parente')), None)
        children = [x for x in self.species if x['dossier'] == s['dossier'] and x.get('espece_parente') == s['numero']]
        for label, value in ((tr('lab.bibliotheque.apparition', 'Apparition'), step(s.get('apparition'))),
                             (tr('lab.bibliotheque.apogee', 'Apogée'), tr('lab.bibliotheque.au_pas', '{pct} au pas {n}').format(pct=pct(s.get('apogee')), n=s['pas_apogee']) if s.get('pas_apogee') is not None else '—'),
                             (tr('lab.bibliotheque.a_la_fin_du_monde', 'À la fin du monde'), pct(s.get('part_finale'))),
                             (tr('lab.bibliotheque.mutations_depuis_la_fondatrice', 'Mutations depuis la fondatrice'), str(s.get('mutations_depuis_la_fondatrice', '?'))),
                             (tr('lab.bibliotheque.espece_parente', 'Espèce parente'), parent['nom'] if parent else tr('lab.bibliotheque.aucune_fondatrice', 'aucune : fondatrice de sa lignée')),
                             (tr('lab.bibliotheque.especes_filles', 'Espèces filles'), ', '.join(c['nom'] for c in children) or tr('lab.bibliotheque.aucune', 'aucune'))):
            v = QLabel(value)
            v.setWordWrap(True)
            self.facts.addRow(label, v)
        self.curve.points, self.curve.colour = s.get('courbe', []), tuple(s['couleur'])
        self.bars.values, self.bars.colour = s.get('P', []), tuple(s['couleur'])
        self.curve.update()
        self.bars.update()
        self._family(s)

    def keep_current(self):
        """Put the species shown in the bank (a new file; one already there is left as it is)."""
        s = getattr(self, 'current', None)
        if s is None or s.get('dossier') == '__banque__':
            return None
        path, message = E.keep(s, self.base / s['dossier'], self.bank)
        self.reload()
        self.kept.setText(message)
        return path

    def _final_state(self, dossier):
        """The final state of one world, kept while that world is looked at."""
        if self._final[0] != dossier:
            try:
                z = np.load(self.base / dossier / 'etat_final.npz', allow_pickle=False)
                self._final = (dossier, z['A'].sum(axis=0), z['G'])
            except Exception:
                self._final = (dossier, None, None)
        return self._final[1], self._final[2]

    def voxel_mass(self, s):
        """The matter to draw in pixels, and where it comes from: the body kept at its peak, the body kept in
        the bank, or its largest piece at the end of its world. (None, '') when there is none."""
        key = self._key(s)
        if key not in self.vox_cache:
            m, where = None, ''
            try:
                if s.get('dossier') == '__banque__' and s.get('corps') is not None:
                    total = s['corps'].sum(axis=0)
                    m, where = V.piece_of(total, total > V.THR), tr('lab.bibliotheque.le_corps_garde_avec_elle', 'le corps gardé avec elle')
                elif s.get('corps_apogee'):
                    total = np.load(s['corps_apogee'], allow_pickle=False)['corps'].sum(axis=0)
                    m, where = V.piece_of(total, total > V.THR), tr('lab.bibliotheque.a_son_apogee_pas', 'à son apogée (pas {n})').format(n=s.get('pas_apogee'))
                elif s.get('dossier') != '__banque__':
                    total, G = self._final_state(s['dossier'])
                    if total is not None and (G == s['numero']).any():
                        m, where = V.piece_of(total, G == s['numero']), tr('lab.bibliotheque.a_la_fin_de_son_monde', 'à la fin de son monde')
            except Exception:
                m, where = None, ''
            self.vox_cache[key] = (m if m is not None and (m > V.THR).any() else None, where)
        return self.vox_cache[key]

    def _show_pixels(self, s):
        m, where = self.voxel_mass(s)
        if m is None:
            self.pixels_title.setText(tr('lab.bibliotheque.en_pixels_pas_de_corps_enregistre_pour_e', 'En pixels : pas de corps enregistré pour elle (disparue avant la fin, monde fait avant 1.0.7).'))
            self.pixels.clear()
            return
        self.pixels_title.setText(tr('lab.bibliotheque.en_pixels_sa_plus_grande_piece_de_face_e', "En pixels · sa plus grande pièce {where}, de face et de l'autre côté").format(where=where))
        pm = QPixmap.fromImage(two_views(m, s['couleur'], 300))
        k = max(1, 600 // max(pm.width(), 1))                   # enlarged by a whole number: every pixel stays square
        if k > 1:
            pm = pm.scaled(pm.width() * k, pm.height() * k, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation)
        elif pm.width() > 620:
            pm = pm.scaledToWidth(620, Qt.TransformationMode.FastTransformation)
        self.pixels.setPixmap(pm)

    def _family(self, s):
        """The lineage of s in its world: from its founder down, every species of that genus."""
        self.tree.clear()
        if s.get('dossier') == '__banque__':
            return
        same = [x for x in self.species if x['dossier'] == s['dossier'] and x.get('fondatrice') == s.get('fondatrice')]
        items = {}
        for x in sorted(same, key=lambda x: (x.get('mutations_depuis_la_fondatrice', 0), x['numero'])):
            top = x.get('apogee') or x.get('part_finale') or 0
            it = QTreeWidgetItem([x['nom'], str(x.get('mutations_depuis_la_fondatrice', '?')), f'{top * 100:.1f} %'])
            it.setData(0, ROLE, x)
            it.setForeground(0, QColor(*x['couleur']))
            up = items.get(x.get('espece_parente'))
            (up.addChild(it) if up is not None else self.tree.addTopLevelItem(it))
            items[x['numero']] = it
            if x['numero'] == s['numero']:
                f = it.font(0)
                f.setBold(True)
                it.setFont(0, f)
                self.tree.setCurrentItem(it)
        self.tree.expandAll()
        for c in range(3):
            self.tree.resizeColumnToContents(c)
