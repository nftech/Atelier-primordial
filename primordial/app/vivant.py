"""The live world: a 3D Flow-Lenia universe that runs for as long as the window is open,
full screen, turning slowly, with a second window that shows and changes every parameter.
Display and gestures only; the rules are in univers3d.py, the notebook in carnet.py.

The world is computed on its own thread, never on the display thread. Before it starts, the
speed of this PC is measured and the size of the cube is chosen from it. Each world is recorded
in a new folder of its own (settings, measures, pictures), because the owner asked for every run
to be kept; the box "Enregistrer chaque monde" turns that off. Nothing is ever written over.
"""
import json
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QStandardPaths, Qt, QThread, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QGuiApplication, QImage, QPainter
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout,
                               QHeaderView, QLabel, QListWidget, QListWidgetItem, QPushButton, QScrollArea, QSlider, QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from . import film
from .. import bases, boite, champignon, budget, chambres, corps, especes, etats, gravite, grille as GR, immunite, lumiere, moteur, pile as PL, regnes, univers3d as U
from ..i18n import size as size_tr, tr, label as label_tr
from .. import VERSION
from ..carnet import Carnet, libraries
from ..univers import BETA, MUT_RATE, THETA, colours
from .coupes import TINT, WALLS, CutPanel
from .volume import CpuVolume, Volume

SIZES = (32, 40, 48, 56, 64, 72, 80, 96, 112, 128)
PILE_SIZES = (16, 24) + SIZES                    # a stack may use small cubes: 4 cubes of 16 make 16 x 16 x 64 (1.16.0)
PILE_HEIGHTS = (2, 3, 4)
GRID = (4, 4)                                     # the flat grid of rooms (grille.py, 1.16.0)


def standing(settings):
    """A stack of rooms, which the views stand upright (a grid lies flat, as a cube)."""
    return PL.is_pile(settings) and not GR.is_grid(settings)
# light windows in the live world, by what the 3D view shows: its top is the first array axis; in a stack, the third
WORLD_FACES = {'haut': (0, 1), 'bas': (0, 0), 'gauche': (2, 0), 'droite': (2, 1), 'avant': (1, 0), 'arrière': (1, 1)}
PILE_FACES = {'haut': (2, 1), 'bas': (2, 0), 'gauche': (1, 0), 'droite': (1, 1), 'avant': (0, 0), 'arrière': (0, 1)}
LIGHT_SIZES = (('tout', tr('lab.vivant.toute_la_face_le_soleil', 'toute la face (le soleil)')), ('grand', 'grande'), ('moyen', 'moyenne'), ('petit', 'petite'))
CHECKPOINT_MINUTES, LASTING_GAP = None, 60       # None: automatic; one per lasting division, a minute apart at least (PROPOSALS)
CHECKPOINT_BUDGET = 60e6                           # automatic: about 60 MB of regular points per hour of running, never more often than 10 min (PROPOSAL)
CHECKPOINT_CHOICES = ((None, tr('lab.vivant.automatique_selon_la_taille_du_monde', 'automatique : selon la taille du monde')), (10, tr('lab.vivant.toutes_les_10_minutes', 'toutes les 10 minutes')), (30, tr('lab.vivant.toutes_les_30_minutes', 'toutes les 30 minutes')),
                      (60, tr('lab.vivant.toutes_les_heures', 'toutes les heures')), (0, tr('lab.vivant.jamais_seulement_debut_divisions_durable', 'jamais (seulement début, divisions durables, fin)')))


def checkpoint_interval(minutes, last_bytes):
    """Minutes between two regular points: the chosen number, or automatic from the size of the last point
    (10 minutes for a cube of 48, about 40 for 96, 85 for 128 with food and terrain). 0: never."""
    if minutes is not None:
        return minutes
    return max(10., 60. * last_bytes / CHECKPOINT_BUDGET)
TARGET = 2.                                   # PROPOSAL: steps per second wanted at the chosen size (it need not be fast)
LOG_EVERY = 10
BYTES_PER_CELL = 700                          # measured: peak working memory of a step, per cell (1.34 GB at 128)

HELP = tr('lab.vivant.aide_clavier', ('Échap  sortir     F  plein écran     Espace  pause     P  fenêtre des paramètres     N  nouveau monde au hasard\n'
        '1 à 9  mondes retenus (7 à 9 : ils se divisent)     Flèches haut / bas  cube plus grand / plus petit     + / −  matière plus ou moins opaque\n'
        'R  rotation     V  surfaces ou brouillard     M  ce que montre la couleur     L  coupes lissées ou en pixels     A  flèches du mouvement     C  murs dans les vides\n'
        'G  coupes     D  disposition (grille, verticale)     E  mettre en boîte de Petri le corps au point des coupes     T  flèches dans la vue 3D     K  filmer la vue 3D (mp4, sans texte)     B  bibliothèque des espèces     O  banque de motifs     S  image maintenant     H  cacher l\'aide\n'
        'Souris  tourner, molette  approcher     Coupes : liste en haut à droite, molette  déplacer, Maj / Ctrl + molette  tourner / incliner, clic  y faire passer les coupes'))

# the numbers that can be changed while the world runs: key, label, lowest, highest, step, decimals, what it does
LIVE = (('theta', tr('lab.vivant.diffusion', 'Diffusion θ'), .3, 6., .1, 2, tr('lab.vivant.au_dessus_de_cette_quantite_la_matiere_s', 'Au-dessus de cette quantité, la matière s\'étale au lieu de s\'attirer. Petit : corps plus mous.')),
        ('rate', tr('lab.vivant.mutations_par_pas', 'Mutations par pas'), 0., .5, .005, 3, tr('lab.vivant.chance_a_chaque_pas_qu_un_petit_cube_voi', 'Chance, à chaque pas, qu\'un petit cube voie ses règles modifiées. 0 : aucune règle nouvelle.')),
        ('mut_side', tr('lab.vivant.cote_d_une_mutation', 'Côté d\'une mutation'), 2, 32, 1, 0, tr('lab.vivant.taille_du_cube_touche_par_une_mutation_e', 'Taille du cube touché par une mutation, en cases.')),
        ('mut_sigma', tr('lab.vivant.force_d_une_mutation', 'Force d\'une mutation'), 0., 1., .01, 2, tr('lab.vivant.de_combien_une_mutation_deplace_les_nomb', 'De combien une mutation déplace les nombres d\'une règle.')),
        ('beta', tr('lab.vivant.pression_de_negociation', 'Pression de négociation β'), 0., 1000., 5., 1, tr('lab.vivant.grand_la_regle_la_mieux_adaptee_a_l_endr', 'Grand : la règle la mieux adaptée à l\'endroit gagne presque toujours. 0 : hasard pur.')),
        ('dt', tr('lab.vivant.pas_de_temps', 'Pas de temps'), .02, .6, .01, 2, tr('lab.vivant.distance_parcourue_par_la_matiere_a_chaq', 'Distance parcourue par la matière à chaque pas. Petit : plus lent et plus fin.')),
        ('R', tr('lab.vivant.rayon_des_noyaux', 'Rayon des noyaux'), 2., 20., .5, 1, tr('lab.vivant.jusqu_ou_chaque_case_regarde_autour_d_el', 'Jusqu\'où chaque case regarde autour d\'elle, en cases. Change la taille des corps.')))
KERNEL_COLUMNS = ('de', 'vers', 'r', 'm', 's', 'a1', 'a2', 'a3', 'b1', 'b2', 'b3', 'w1', 'w2', 'w3')
DEFAULTS = dict(beta=BETA, dt=U.DT, mut_side=U.MUT_SIDE, mut_sigma=U.MUT_SIGMA, murs=[0, 0, 0])


SHOWS = U.SHOWS + ('lois', 'milieu')  # the engine's pictures, the laws per spot (bases.py), the soil and the air (air.py)
SHOW_LABELS = dict(U.SHOW_LABELS, milieu='Milieu : le sol mouillé en brun pâle, la matière dans la couleur de sa règle, '
                                         'les champignons fermes, les spores en jaune', lois='Lois : la couleur des lois de chaque endroit (bleu Lenia, orange asymptotique, '
                                       'vert Gray-Scott, turquoise Rouxel Lenia+, rose MaCE), mêlées comme elles sont mêlées')
BASE_LABELS = dict(rouxel='Rouxel Lenia+ (le moteur de l’Atelier)', lenia='Lenia (Chan)', asymptotique='Lenia asymptotique (Kawaguchi et al.)',
                   mace='MaCE (Papadopoulos, Guichard)', gray_scott='Gray-Scott', metaordial='Métaordial (les cinq, l’un après l’autre)',
                   lois='Les lois par endroit (base d’essai)')
LAW_NAMES = ('Lenia', 'asymptotique', 'Gray-Scott', 'Rouxel Lenia+', 'MaCE')


def base_name(settings):
    b = settings.get('base') if isinstance(settings, dict) else None
    return (b.get('nom') if isinstance(b, dict) else b) or 'rouxel'


def presets():
    """The kept worlds: the six of the start (keys 1 to 6), then the three of the division search (7 to 9)."""
    out = []
    for name in ('univers3d.json', 'univers3d_divisions.json'):
        path = Path(__file__).resolve().parent.parent / 'data' / name
        if path.exists():
            with open(path, encoding='utf-8') as f:
                out += [(p['name'], U.from_json(p['settings'])) for p in json.load(f)]
    return out


def found_folder():
    """Where the glider search keeps the worlds the owner chose to keep (1.17.0)."""
    return default_folder().parent / 'mondes_trouves'


def scenarios():
    """Scenarios shipped with the lab (1.18.0): the two glider candidates, set up as in the search that found them:
    open walls, blobs of random matter, nothing that pushes (no gravity, motor, light, boiling, food, terrain)."""
    out = []
    folder = Path(__file__).resolve().parent.parent / 'data' / 'scenarios'
    for path in sorted(folder.glob('*.json')):
        d = json.loads(path.read_text(encoding='utf-8'))
        s = {k: v for k, v in U.from_json(d['settings']).items()
             if k not in ('gravite', 'moteur', 'lumiere', 'ebullition', 'echanges', 'terrain', 'crispr', 'champignons', 'regnes')}
        out.append((str(d['name']), dict(s, murs=(0, 0, 0), rate=0., depart='taches')))
    return out


def found_worlds(folder=None):
    """The worlds kept from the glider search, after the nine: [(name, settings)]. Unreadable files are skipped."""
    out = []
    folder = Path(folder) if folder else found_folder()
    for path in sorted(folder.glob('*.json')) if folder.exists() else []:
        try:
            d = json.loads(path.read_text(encoding='utf-8'))
            out.append((str(d['name']), U.from_json(d['settings'])))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return out


def measure(n=32, steps=3):
    """Seconds for one step of a cube of side n on this PC."""
    u = U.Universe(U.draw(np.random.default_rng(1)), n=n)
    u.step()
    t = time.perf_counter()
    for _ in range(steps):
        u.step()
    return (time.perf_counter() - t) / steps


def memory_needed(n):
    return BYTES_PER_CELL * n ** 3


# a stack of k cubes, measured at 32 with two rooms: 2.5 times one cube's memory behind a closed wall, 3.6 times behind
# a sensing or open one; 2.5 to 3.4 times its time. Counted at the open-wall figure, so opening it live never runs out.
PILE_MEMORY, PILE_TIME = 1.8, 1.7                 # per room (PROPOSAL)


def pile_memory(n, k=2):
    return memory_needed(n) * k * PILE_MEMORY


def fits(n, ceiling=None):
    """Does a cube of side n fit in the memory this PC can give? (the lab's ceiling: budget.memory_ceiling)"""
    return memory_needed(n) <= (budget.memory_ceiling()[0] if ceiling is None else ceiling)


def choose_size(seconds_at_32, target=TARGET, ceiling=None):
    """The largest cube that should still run at `target` steps per second (cost grows as side cubed)
    and that fits in memory."""
    ok = [n for n in SIZES if seconds_at_32 * (n / 32) ** 3 <= 1 / target and fits(n, ceiling)]
    return ok[-1] if ok else SIZES[0]


def free_path(folder, stem, ext='.png'):
    """A file name that does not exist yet: nothing is ever written over."""
    i = 1
    while True:
        p = Path(folder) / f'{stem}_{i:03d}{ext}'
        if not p.exists():
            return p
        i += 1


def default_folder():
    """<data folder>/mondes. The data folder is the one chosen in the launcher (config.json, kit 1.21.0), or else
    Documents/Atelier primordial, as in the lab."""
    from ..langues import settings
    chosen = settings().get('dossier')
    if chosen:
        return Path(chosen) / 'mondes'
    docs = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation) or str(Path.home())
    return Path(docs) / 'Atelier primordial' / 'mondes'


def plane_mass(total):
    """Per axis, the matter in each plane across it, smoothed over three planes: three arrays (sides may differ)."""
    out = []
    for ax in range(3):
        w = total.sum(axis=tuple(a for a in range(3) if a != ax))
        out.append(w + np.roll(w, 1) + np.roll(w, -1))
    return out


def wall_shift(planes, current=(0, 0, 0), keep=1.5, closed=(0, 0, 0)):
    """The roll, per axis, that puts the emptiest plane on the walls, so the Pac-Man walls cut through gaps
    and not through bodies. The current roll is kept unless another plane is clearly emptier (keep times),
    so the view does not jump at every step."""
    out = []
    for ax in range(3):
        p = np.asarray(planes[ax])
        n = len(p)
        best, now = int(np.argmin(p)), (-current[ax]) % n
        if closed[ax]:                                     # a closed wall is real: the view does not move it
            out.append(0)
            continue
        out.append(current[ax] if p[now] <= keep * p[best] + .01 * p.max() else (-best) % n)
    return tuple(int(x) for x in out)



def checks_text(lines):
    out = []
    for l in lines:
        if l['verdict'] == 'erreur':
            out.append(f"{l['temoin']} : erreur ({l['note']})")
        else:
            out.append(f"{l['verdict'].upper()} · {l['temoin']} : attendu {l['attendu']:g}, mesuré {l['mesure']:.2f} (écart {l['ecart']}). {l['note']}")
    return '\n\n'.join(out)


HUNT_MODES = (('champignons', tr('lab.vivant.champignons_ils_recyclent_ce_qui_se_defa', 'Champignons (ils recyclent ce qui se défait)')),
              ('amibes', tr('lab.vivant.amibes_des_corps_qui_bougent_et_vers_quo', 'Amibes (des corps qui bougent, et vers quoi)')),
              ('plantes', tr('lab.vivant.plantes_vertes_chlorophylle_une_fenetre', 'Plantes vertes (chlorophylle, une fenêtre de lumière)')),
              ('ensemble', tr('lab.vivant.tous_ensemble_lumiere_champignons_tous_l', 'Tous ensemble (lumière, champignons, tous les règnes)')),
              ('separes', tr('lab.vivant.separes_une_pile_de_trois_cubes_un_regne', 'Séparés (une pile de trois cubes, un règne par cube)')))
HUNT_KINGDOMS = dict(champignons=('champignon', 'mangeur'), amibes=('mangeur',), plantes=('plante',),
                     ensemble=regnes.KINGDOMS, separes=regnes.KINGDOMS)



def divisions_screen(d):
    """corps.Bodies.summary, for the screen, in the chosen language (the numbers come from divisions_parts)."""
    if not d['divisions']:
        return tr('lab.vivant.divisions_confirmees', '{n} divisions confirmées').format(n=d['divisions'])
    parts = [tr('lab.vivant.rejointes_avant_pas', '{early} rejointes avant {durable} pas').format(early=d['early'], durable=d['durable'])]
    if d['median'] is not None:
        parts[0] += tr('lab.vivant.mediane_pas', ' (médiane {median} pas)').format(median=d['median'])
    text = tr('lab.vivant.separees_pas_ou_plus', '{lasting} séparées {durable} pas ou plus').format(lasting=d['lasting'], durable=d['durable'])
    if d['lasting']:
        text += tr('lab.vivant.dont_rejointes_plus_tard_encore_separees', ' (dont {rejoined} rejointes plus tard, {still} encore séparées)').format(
            rejoined=d['lasting_rejoined'], still=d['still'])
    parts.append(text)
    if d['lost']:
        parts.append(tr('lab.vivant.avec_une_fille_disparue', '{lost} avec une fille disparue').format(lost=d['lost']))
    if d['waiting']:
        parts.append(tr('lab.vivant.trop_recentes_pour_juger', '{waiting} trop récentes pour juger').format(waiting=d['waiting']))
    return tr('lab.vivant.divisions_confirmees_detail', '{n} divisions confirmées : ').format(n=d['divisions']) + ' · '.join(parts)


def divisions_parts(b):
    """The numbers behind corps.Bodies.summary, counted the same way."""
    early = b.rejoined - b.lasting_rejoined
    still = b.lasting - b.lasting_rejoined - b.lasting_lost
    waiting = b.divisions - early - (b.lost - b.lasting_lost) - b.lasting
    quick = [a for a in b.apart if a < b.durable]
    return dict(divisions=b.divisions, early=early, durable=b.durable, median=int(np.median(quick)) if quick else None,
                lasting=b.lasting, lasting_rejoined=b.lasting_rejoined, still=still, lost=b.lost, waiting=waiting)


def crispr_screen(c):
    """immunite's summary, for the screen."""
    carriers = (tr('lab.vivant.regles_porteuses_de_cas9_sur', '{carriers} règles porteuses de Cas9 sur {total} · ').format(
        carriers=c['carriers'], total=c['total']) if c['total'] else '')
    k = c['counts']
    return tr('lab.vivant.crispr_espaceurs_acquis_coupes', 'CRISPR : {carriers}{espaceurs} espaceurs acquis · {coupes} coupes ({perte} pertes, {ajout} ajouts, {modele} modèles), {cases} cases coupées').format(
        carriers=carriers, espaceurs=k['espaceurs'], coupes=k['coupes'], perte=k['perte'], ajout=k['ajout'], modele=k['modele'], cases=k['cases'])


def crispr_event_screen(ev):
    """immunite.text, for the screen (the notebook keeps immunite.text)."""
    if ev['quoi'] == 'espaceur':
        return tr('lab.vivant.crispr_la_regle_garde_un_espaceur', 'CRISPR : la règle {par} garde un espaceur de la règle {cible} : {guide}').format(
            par=ev['par'], cible=ev['cible'], guide=ev['guide'])
    more = (tr('lab.vivant.nouvelle_regle', ', nouvelle règle {nouvelle}').format(nouvelle=ev['nouvelle'])
            if ev.get('nouvelle') is not None else '')
    return tr('lab.vivant.crispr_la_regle_coupe_la_regle', 'CRISPR : la règle {par} coupe la règle {cible} (guide {guide}) · réparation : {reparation} · {cases} cases, {matiere:.1f} de matière{more}').format(
        par=ev['par'], cible=ev['cible'], guide=ev['guide'], reparation=label_tr('reparations', ev['reparation'], immunite.REPAIR_WORDS[ev['reparation']]),
        cases=ev['cases'], matiere=ev['matiere'], more=more)


def screen_divisions(f):
    return (divisions_screen(f['divisions_parts']) if f.get('divisions_parts')
            else tr('lab.vivant.divisions_confirmees', '{n} divisions confirmées').format(n=f.get('divisions', 0)))


def screen_crispr(f):
    return crispr_screen(f['crispr_screen']) if f.get('crispr_screen') else f.get('crispr') or ''


def mover_line(m):
    return (tr('lab.vivant.corps_rayons_pour_1_000_pas_droiture_mat', 'corps {get} : {rayons_par_fenetre:.2f} rayons pour 1 000 pas, droiture {droit:.2f}, matière {v} · {pourquoi}').format(get=m.get('corps', '?'), rayons_par_fenetre=m['rayons_par_fenetre'], droit=m['droit'], v=tr('lab.vivant.stable', 'stable') if m['matiere_stable'] else tr('lab.vivant.qui_change', 'qui change'), pourquoi=label_tr('mots', m['pourquoi'])))


def hunt_text(f):
    c = f['regnes']
    allowed = f.get('regnes_permis')
    lines = [(tr('lab.vivant.regnes_permis', 'Règnes permis : ') + ', '.join(label_tr('mots', a) for a in allowed) if allowed else tr('lab.vivant.tous_les_regnes_permis', 'Tous les règnes permis'))
             + tr('lab.vivant.matiere', ' · matière : ') + ', '.join(f"{label_tr('mots', k)} {v * 100:.0f} %" for k, v in c.items() if v > .0005)]
    found = f.get('planeurs') or []
    if found:
        lines.append(tr('lab.vivant.corps_ont_rempli_a1_un_rayon_en_1_000_pa', '{len} corps ont rempli A1 (un rayon en 1 000 pas, droit, matière stable) :').format(len=len(found)))
        lines += [mover_line(m) + (tr('lab.vivant.forces_en_marche_ne_compte_pas', ' (forces en marche : ne compte pas)') if m.get('forces') else '') for m in found]
    else:
        lines.append(tr('lab.vivant.aucun_corps_n_a_encore_rempli_a1_il_faut', 'Aucun corps n\'a encore rempli A1 (il faut 1 000 pas de suivi).'))
    best = f.get('planeurs_meilleurs') or []
    if best:
        lines.append(tr('lab.vivant.ceux_qui_bougent_le_plus_en_ce_moment', 'Ceux qui bougent le plus en ce moment :'))
        lines += [mover_line(m) for m in best]
    return '\n'.join(lines)


def motif_line(m):
    """One followed motif, under « Motifs (organites) » (motifs.measure)."""
    return (tr('lab.vivant.motif_regle_dans_le_corps_cases_l_hote_s', "motif {numero} : règle {regle} dans le corps {hote} ({cases} cases, l'hôte {hote_cases}) · suivi {duree} pas · {parcours:.1f} cases en ligne droite dans l'hôte, {a_travers:.1f} à travers sa matière · {courant}").format(numero=m['numero'], regle=m['regle'], hote=m['hote'], cases=m['cases'], hote_cases=m['hote_cases'], duree=m['duree'], parcours=m['parcours'], a_travers=m['a_travers'], courant=label_tr('mots', m['courant']))
            + (tr('lab.vivant.traverse', ' · traverse') if m['traverse'] else '') + (tr('lab.vivant.organite', ' · organite') if m['organite'] else ''))


def motif_text(f):
    r = f['motifs_resume']
    lines = [tr('lab.vivant.motifs_suivis_maintenant_vus_depuis_le_d', "{suivis} motifs suivis maintenant · {vus} vus depuis le début · {organites} organites terminés (dont {traversent} ont traversé leur hôte, {changent} sont passés d'un corps à un autre)").format(suivis=r['suivis'], vus=r['vus'], organites=r['organites'], traversent=r['traversent'], changent=r['changent'])]
    lines += [motif_line(m) for m in f.get('motifs') or []]
    if f.get('motifs_recents'):
        lines.append(tr('lab.vivant.derniers_organites_termines', 'Derniers organites terminés :'))
        lines += [motif_line(m) for m in f['motifs_recents'][-3:]]
    return '\n'.join(lines)


def motion_line(m):
    """One body's line under « Rotations et spirales » (tourbillons.average)."""
    if m.get('reseau'):
        head = tr('lab.vivant.corps_cases_reseau_il_fait_le_tour_du_mo', "corps {corps} ({cases} cases) : réseau, il fait le tour du monde et n'a pas de centre").format(corps=m['corps'], cases=m['cases'])
    else:
        head = (tr('lab.vivant.corps_cases_pas_fleches', 'corps {corps} ({cases} cases) : {mot} · {tour:.2f}°/pas · flèches ').format(corps=m['corps'], cases=m['cases'], mot=label_tr('mots', m['mot']), tour=m['tour'])
                + (tr('lab.vivant.vers_le_centre', 'vers le centre {v:.2f}').format(v=-m['radial']) if m['radial'] < 0 else tr('lab.vivant.vers_le_bord', 'vers le bord {radial:.2f}').format(radial=m['radial']))
                + tr('lab.vivant.pas', ' · pas {pas:+.0f}°').format(pas=m['pas']) + (tr('lab.vivant.respire', ' · respire') if m['respire'] else '')
                + (tr('lab.vivant.taille', ' · taille {grandeur} ({taille:+.2f})').format(grandeur=m['grandeur'], taille=m['taille']) if m.get('grandeur') else ''))
    p = m.get('peau')
    if p:
        head += tr('lab.vivant.plis_film', ' · plis {plis:.2f}, film {v:.0f} %').format(plis=p['plis'], v=p['film'] * 100)
        if p['glissement'] is not None:
            head += tr('lab.vivant.glissement', ', glissement {v:.0f} %').format(v=p['glissement'] * 100)
    return head

class Stepper(QThread):
    """Steps one universe for ever; keeps the latest picture ready for the display thread.
    Changes asked by the person are applied between two steps, never in the middle of one."""

    def __init__(self, settings, n, name='monde', record_in=None):
        super().__init__()
        self.settings, self.n, self.name, self.record_in = settings, n, name, record_in
        self.stop, self.paused, self.level = False, False, 1.
        self.frame, self.serial, self.ms, self.facts, self.error = None, 0, None, {}, None
        self.carnet, self.pending, self.want_carnet = None, [], record_in is not None
        self.centre, self.shift = True, (0, 0, 0)          # view only: the world is not moved
        self.tracker = especes.Tracker()                    # which rules became species, and their lineage
        self.plants, self.planted = [], []                  # (bank entry, point): planted between two steps
        self.film_every, self.film_hold = 0, False             # filming: every so many steps the world waits for its picture
        self.resume, self.resume_meta = None, None             # a point de reprise this world starts from
        self.checkpoint_minutes, self.checkpoint_now = CHECKPOINT_MINUTES, False
        self._checkpoint_at, self._lasting_at, self._lasting_seen, self._last_bytes = time.time(), 0., 0, 0
        self.dish_asks, self.dishes = [], []                 # points where a body is asked for a Petri dish; the dishes cut out
        self.bodies = corps.Bodies(every=20)                # bodies followed over time: divisions, fusions
        self._looked, self.flow, self.to_view = -10 ** 9, None, []
        self.eco, self.eco_adds = None, []                  # other populations sharing the cube (eco.py), added between steps
        self.feel_others, self.others_feel = .3, .25        # PROPOSALS: how much the species feel them, and they the species
        self.show = 'especes'                               # what the colour shows (univers3d.SHOWS)
        self.focus, self.located = None, None               # a located species: its rules, and where it is (1.22.0)
        self.jobs, self.memory = [], chambres.Memory()      # asked between two steps (1.20.0); the last five minutes
        self.crystal = None                                 # a crystal laid as the new world's first terrain

    crispr_lines = []
    crispr_shown = []                                   # the same events, for the screen in the chosen language

    def retune(self, settings, what):
        self.pending.append((settings, what))

    def ask(self, fn, label=''):
        """Something to do between two steps (chambres.Job), also while paused."""
        job = chambres.Job(fn, label)
        self.jobs.append(job)
        return job

    def _serve(self, u, m0):
        """The jobs asked: their matter enters the count of everything, their note the notebook. Returns the new m0."""
        while self.jobs:
            job = self.jobs.pop(0)
            r = job.run(u)
            if job.error:
                if self.carnet:
                    self.carnet.event(u.tick, f"{job.label or 'demande'} impossible : {job.error}")
                continue
            m0 += float(r.get('delta', 0.))
            if r.get('note') and self.carnet:
                self.carnet.event(u.tick, r['note'])
        return m0

    def run(self):
        u = None
        try:
            if self.resume:                                     # a world restarted from a point de reprise
                u, self.resume_meta = etats.restore(self.resume)
                self.live = u                                   # the world itself, for Ctrl+C (1.22.0)
                self.settings, self.n = u.settings, u.n
            else:
                u = PL.make(self.settings, n=self.n)            # one cube, or a stack of rooms
                self.live = u                                   # the world itself, for Ctrl+C (1.22.0)
                if self.crystal:                                # a crystallized structure as its first terrain
                    try:
                        laid = chambres.apply_crystal(u, chambres.load_crystal(self.crystal))
                        self.crystal_note = f"terrain cristallisé : {Path(self.crystal).name} ({laid['roche_cases']} cases de roche)"
                    except Exception as e:
                        self.crystal_note = f'terrain cristallisé impossible : {e}'
            self.m0 = m0 = u.total()                        # everything there is: bodies, food, heat, terrain
            self._publish(u, m0)
            while not self.stop:
                self._notebook(u)
                while self.dish_asks:
                    point = self.dish_asks.pop(0)
                    try:
                        dish = boite.cut_out(u, point)
                    except Exception as e:
                        dish = f'{type(e).__name__} : {e}'
                    self.dishes.append(dish)
                    if isinstance(dish, dict) and self.carnet:
                        self.carnet.event(u.tick, f"mis en boîte de Petri : {dish['nom']} ({dish['source']['cases']} cases, "
                                                  f"{len(dish['P'])} règles)")
                while self.plants:
                    entry, point = self.plants.pop(0)
                    rule, added = u.plant(entry['P'], entry['Q'], point, especes.bank_body(entry),
                                          dict(nom=entry['nom'], genre=entry['genre'], epithete=entry['epithete'],
                                               banque=Path(entry['fichier']).name))
                    self.m0 = m0 = m0 + added                   # planting adds matter: the drift is measured from here
                    self.planted.append((u.tick, entry['nom'], rule))
                    if self.carnet:
                        self.carnet.event(u.tick, f"plantée : {entry['nom']} (banque : {Path(entry['fichier']).name}), "
                                                  f"règle {rule} de ce monde, {added:.1f} de matière ajoutée au point "
                                                  f"{[round(float(c), 1) for c in point]}")
                while self.pending:
                    settings, what = self.pending.pop(0)
                    u.retune(settings)
                    self.settings = u.settings
                    if self.carnet:
                        self.carnet.event(u.tick, what)
                if getattr(self, 'crystal_note', None) and self.carnet:
                    self.carnet.event(u.tick, self.crystal_note)
                    self.crystal_note = None
                if self.jobs:
                    self.m0 = m0 = self._serve(u, m0)
                    self._publish(u, m0)
                if self.paused:
                    self.msleep(40)
                    continue
                if self.memory.due():                           # the last five minutes, in memory only
                    self.memory.push(*etats.state(u, 'memoire', self.name))
                t = time.perf_counter()
                u.step()
                if u.crispr is not None:
                    self._crispr(u)
                if self.eco_adds:
                    self._add_others(u)
                if self.eco is not None:
                    self._step_others(u)
                self.ms = (time.perf_counter() - t) * 1000
                self._publish(u, m0)
                self._checkpoints(u)
                if self.film_every and u.tick % self.film_every == 0:   # the film takes this step's picture before the next
                    self.film_hold, waited = True, 0
                    while self.film_hold and self.film_every and not self.stop and waited < 10000:
                        self.msleep(2)
                        waited += 2
                    self.film_hold = False
        except Exception as e:                # shown on screen, never hidden
            self.error = f'{type(e).__name__}: {e}'
        finally:
            for job in self.jobs:                 # nothing waits for ever on a world that has stopped
                job.error, job.done = job.error or 'le monde est arrêté', True
            if self.carnet:
                try:
                    if u is not None:
                        self.tracker.close(u, self.carnet.folder)
                        self.carnet.motifs(self.bodies.motifs.finish(u, u.G.shape, u.closed))
                    self.carnet.close(u)
                except Exception as e:
                    self.error = f'Carnet non terminé : {type(e).__name__}: {e}'

    def _crispr(self, u):
        """What CRISPR did on this step: into the notebook (each spacer kept; each kind of cut the first time it
        happens between two rules, and each new rule), and the last lines for the window."""
        for ev in u.crispr.take_events():
            if ev['quoi'] == 'espaceur' or ev.get('premiere') or ev.get('nouvelle') is not None:
                line = immunite.text(ev)
                if line != (self.crispr_lines[-1][1] if self.crispr_lines else None):
                    self.crispr_lines = (self.crispr_lines + [(u.tick, line)])[-5:]
                    self.crispr_shown = (self.crispr_shown + [(u.tick, ev)])[-5:]
                    if self.carnet:
                        self.carnet.event(u.tick, line)

    def _add_others(self, u):
        """Bays life, Chan's creatures, amino acids: into the same cube, between two steps."""
        from .. import eco as E, lenia
        if PL.is_pile(self.settings):
            self.eco_adds.clear()
            self.others_note = tr('lab.vivant.pas_encore_possible_dans_une_pile_de_cub', 'Pas encore possible dans une pile de cubes.')
            return
        if self.eco is None:
            self.eco = E.Eco(side=self.n, terrain='none', coupling=self.others_feel, wrap=not any(u.closed),
                             rng_seed=int(self.settings['seed']) % 100000)
            self.eco.state['solid'] = np.where(u.S, 1., 0.)
        while self.eco_adds:
            kind = self.eco_adds.pop(0)
            scale = (self.n / 96) ** 3
            try:
                if kind == 'bays':
                    self.eco.add_bays(0, gliders=max(4, round(40 * scale)), soups=max(1, round(6 * scale)))
                elif kind == 'chan':
                    for code in ('4Gu2s', '1Sp1l'):
                        self.eco.add_chan(lenia.find(3, code), max(1, round(2 * scale)))
                elif kind == 'amino':
                    self.eco.add_amino(max(1000, round(12000 * scale)))
                if self.carnet:
                    self.carnet.event(u.tick, f'autre population ajoutée : {self.eco.pops[-1].name}')
            except ValueError as e:
                self.others_note = tr('lab.vivant.pas_ajoute', 'Pas ajouté : {e}').format(e=e)

    def _step_others(self, u):
        """One step of the other populations; each side feels the other, no matter passes between them."""
        self.eco.coupling = self.others_feel
        self.eco.outside = u.A.sum(axis=0)
        self.eco.step()
        D = self.eco.densities()
        felt = sum(w * d for w, d in zip(self.eco.weights, D) if w) if any(self.eco.weights) else None
        u.outside = None if felt is None or self.feel_others == 0 else self.feel_others * np.asarray(felt, float)

    def _notebook(self, u):
        """Open or close the notebook when the person ticks or unticks the box."""
        if self.want_carnet and self.carnet is None and self.record_in is not None:
            self.carnet = Carnet(self.record_in, self.name, self.n, u.settings, tick=u.tick, origin=self.resume)
            if self.resume:
                self.carnet.event(u.tick, f'monde repris du point de reprise {self.resume} (pas {u.tick}) ; pas gardé dans ce point : '
                                          + ', '.join(self.resume_meta.get('pas_garde') or []))
            self._checkpoint(u, 'debut')                         # this folder holds its own start: it stands alone
        elif not self.want_carnet and self.carnet is not None:
            self.carnet.event(u.tick, 'enregistrement arrêté par la personne')
            self.tracker.close(u, self.carnet.folder)
            self.carnet.motifs(self.bodies.motifs.finish(u, u.G.shape, u.closed))
            self.carnet.close(u)
            self.carnet = None

    def _checkpoint(self, u, why):
        try:
            path, size = self.carnet.checkpoint(u, why, self.name)
        except Exception as e:                                   # the world goes on; the failure is said
            self.carnet.event(u.tick, f'point de reprise impossible : {type(e).__name__}: {e}')
            return
        self._checkpoint_at, self._last_bytes = time.time(), size
        self.facts = dict(self.facts, checkpoints=(self.carnet.checkpoints, self.carnet.checkpoint_bytes, str(path), size,
                                                   checkpoint_interval(self.checkpoint_minutes, size)))

    def _checkpoints(self, u):
        """Points de reprise: asked now, every `checkpoint_minutes` of running, when a division became lasting."""
        if self.carnet is None:
            return
        lasting = self.bodies.lasting
        if self.checkpoint_now:
            self.checkpoint_now = False
            self._checkpoint(u, 'demande')
        elif lasting > self._lasting_seen and time.time() - self._lasting_at >= LASTING_GAP:
            self._lasting_at = time.time()
            self._checkpoint(u, f'division_durable_{lasting}')
        else:
            every = checkpoint_interval(self.checkpoint_minutes, self._last_bytes)
            if every > 0 and time.time() - self._checkpoint_at >= 60 * every:
                self._checkpoint(u, 'regulier')
        self._lasting_seen = lasting

    def _publish(self, u, m0):
        # light in and heat out are counted: everything there is, plus what left, minus what came in, stays the same
        f = dict(self.facts, tick=u.tick, rules=len(u.P), drift=abs(u.total() - u.light_in + u.heat_out - m0) / m0)
        slow = (self.ms or 0) > 2000                           # a slow world: every step counts, look at each one
        every = 1 if slow else 5 if (self.ms or 0) > 400 else 20
        self.bodies.every = every
        if u.tick - self._looked >= every:
            self._looked = u.tick
            events = self.bodies.look(u)
            settled = self.bodies.take_pictures()
            if self.carnet:
                self.carnet.bodies(events)
                self.carnet.divisions(settled)
            for number, status, _ in settled:
                if status == 'confirmée':
                    self.to_view.append(number)             # the window adds its 3D view
            f['couples'] = self.bodies.couples()[:6]
            f['motions'] = self.bodies.motions()[:6]
            mot = self.bodies.motifs                            # small groups crossing bodies (motifs.py)
            u.motif_marks = mot.marks
            if self.carnet:
                self.carnet.motifs(mot.take())
            else:
                mot.take()
            f['motifs'] = mot.followed(u.G.shape, u.closed)[:6]
            f['motifs_resume'] = mot.summary()
            f['motifs_recents'] = list(mot.recent)
            f['regnes'] = regnes.census(u)
            f['regnes_permis'] = sorted(regnes.allowed_of(u.settings) or []) or None
            f['planeurs'] = list(self.bodies.planeurs.found[-5:])
            f['planeurs_meilleurs'] = self.bodies.planeurs.movers(u.G.shape, u.closed)[:3]
            f.update(bodies=self.bodies.count, divisions=self.bodies.divisions, fusions=self.bodies.fusions,
                     divisions_text=self.bodies.summary(), divisions_parts=divisions_parts(self.bodies), beats=self.bodies.beats(),
                     food=float(u.F.sum()), heat=float(u.H.sum()), stores=float(u.Tf.sum() + u.Th.sum()))
        if u.tick % (1 if slow else LOG_EVERY) == 0:
            shares = u.shares()
            chase = u.pursuit()
            if chase is not None:
                f['chase'] = chase.round(2).tolist()
            self.tracker.update(u, shares, u.tick, self.carnet.folder if self.carnet else None)
            order = [int(i) for i in np.argsort(-shares)[:8] if shares[i] > 0]
            col = colours(u.P[order])
            named = especes.names(u.P, u.parent, set(self.tracker.known) | set(order), u.origins)
            f.update(living=int((shares >= .01).sum()), species=len(self.tracker.known),
                     top=[(i, float(shares[i]), tuple(int(c * 255) for c in col[j]), named[i][2]) for j, i in enumerate(order)])
            if self.carnet:
                self.carnet.row(u.tick, 1000 / self.ms if self.ms else 0., len(u.P), f['living'], float(shares[order[0]]) if order else 0., u.mass(), f['drift'],
                                float(u.F.sum()), float(u.H.sum()), float(u.Tf.sum() + u.Th.sum()), f.get('bodies', ''), f.get('divisions', ''), f.get('fusions', ''))
        if hasattr(u, 'masses'):
            f['rooms'] = u.masses()
        f['crispr'] = u.crispr.summary() if u.crispr is not None else None
        f['crispr_screen'] = (dict(counts=dict(u.crispr.counts), carriers=int(sum(u.crispr.cas)), total=len(u.crispr.cas))
                              if u.crispr is not None else None)
        f['light'] = (u.light_in, u.heat_out) if u.settings.get('lumiere') else None
        f['fungi'] = bool(u.settings.get('champignons'))
        f['lois'] = u.law_shares() if hasattr(u, 'law_shares') else None          # the laws per spot (bases.py)
        f['champignon'] = champignon.facts(u) if getattr(u, 'fruit_cfg', None) else None   # the mushroom (champignon.py)
        f['base'] = base_name(u.settings)
        if self.eco is not None:
            f['others'] = [(p.name, round(m, 1)) for p, m in zip(self.eco.pops, self.eco.masses())]
            if u.tick % 10 == 0 or 'arnm' not in f:               # the longest amino-acid chain and its messenger RNA
                from .. import arnm
                best = [arnm.report(fld, most=1) for p, fld in zip(self.eco.pops, self.eco.state['fields']) if p.kind == 'amino']
                f['arnm'] = best[0][0] if best and best[0] else None
        self.facts = f
        frame = u.rgba(level=self.level, show=self.show)
        if self.focus:                                      # a located species: the rest faded, its densest cell found
            found = boite.locate(u, self.focus)
            if found is not None:
                frame = boite.focus_rgba(frame, found['mask'])
            self.located = None if found is None else {k: v for k, v in found.items() if k != 'mask'}
        if self.eco is not None:                                # the other populations, in their own colours, over the species
            for p, d in zip(self.eco.pops, self.eco.densities()):
                d = np.asarray(d, float)
                on = d > .3
                if on.any():
                    frame[on, :3] = p.colour
                    frame[on, 3] = np.maximum(frame[on, 3], (np.clip(d[on], 0, 1) * 230).astype(np.uint8))
        flow = getattr(u, 'last_flow', None)
        if self.centre:
            self.shift = wall_shift(plane_mass(u.A.sum(axis=0)), self.shift, closed=u.closed)
            if self.located:                                # the point in the view's frame, which is shifted
                self.located['view_point'] = tuple(int((v + d) % n) for v, d, n in zip(self.located['point'], self.shift, u.G.shape))
            frame = np.roll(frame, self.shift, axis=(0, 1, 2))
            if flow is not None:
                flow = np.roll(flow, self.shift, axis=(0, 1, 2))
        self.flow = flow
        self.frame = frame
        self.serial += 1


class Parametres(QWidget):
    """Every parameter of the running world, shown and changeable. A change is applied to the world
    as it runs (its matter stays) and is written in the run's notebook."""

    def __init__(self, live):
        super().__init__(live, Qt.WindowType.Tool)
        self.live, self._filling = live, False
        self.setWindowTitle(tr('lab.vivant.parametres_du_monde_vivant_atelier_primo', 'Paramètres du monde vivant · Atelier primordial {version}').format(version=VERSION))
        self.resize(760, 900)
        inner = QWidget()
        lay = QVBoxLayout(inner)

        box = QGroupBox(tr('lab.vivant.le_monde', 'Le monde'))
        form = QFormLayout(box)
        self.world = QComboBox()
        self.world.addItems([name for name, _ in live.presets])
        self.world.activated.connect(lambda i: live.use_preset(i))
        self.size = QComboBox()
        self.size.addItems([str(n) for n in SIZES])
        self.size.activated.connect(lambda i: live.set_size(SIZES[i]))
        row = QHBoxLayout()
        for text, fn in ((tr('lab.vivant.nouveau_monde_au_hasard', 'Nouveau monde au hasard'), live.new_random), (tr('lab.vivant.recommencer_ce_monde', 'Recommencer ce monde'), live.start), (tr('lab.vivant.pause_reprise', 'Pause / reprise'), live.toggle_pause)):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, fn=fn: fn())
            row.addWidget(b)
        form.addRow(tr('lab.vivant.monde_retenu', 'Monde retenu'), self.world)
        self.base = QComboBox()                                   # the base of the world (bases.py, 1.22.0)
        for key in bases.BASES:
            self.base.addItem(label_tr('bases', key, BASE_LABELS[key]), key)
        self.base.setToolTip(tr('lab.vivant.base_aide', 'La loi qui fait bouger et grandir la matière. Tout le reste de l’Atelier reste là : '
                                'murs, terrain, nourriture, chaleur, lumière, CRISPR, règnes, mutations. « Les lois par endroit » : chaque règle '
                                'porte un mélange des cinq lois, et ses descendantes en héritent ; la vue « Lois » montre qui tient quel endroit.'))
        self.base.activated.connect(lambda i: live.set_base(self.base.itemData(i)))
        form.addRow(tr('lab.vivant.base_du_monde', 'Base du monde'), self.base)
        essai = QPushButton(tr('lab.vivant.base_essai_commune', 'Base d’essai commune (la même pour tous)'))
        essai.setToolTip(tr('lab.vivant.base_essai_aide', 'La physique du monde retenu « Lagune » (tiré au hasard et retenu à l’œil au début : le nom dit son aspect, ce n’est pas une lagune), '
                            'les trois règnes sous la lumière, nourriture, chaleur, terrain, CRISPR, murs fermés, '
                            'graine 2026, cube de 48, les lois par endroit. Tout le monde la lance d’abord telle quelle ; les cases de cette fenêtre '
                            'ne la changent pas. Rien ici n’est un résultat tant qu’une étude scellée ne l’a pas dit.'))
        essai.clicked.connect(lambda: live.run_test_base())
        form.addRow('', essai)
        champ = QPushButton(tr('lab.vivant.un_champignon', 'Un champignon : sol mouillé, air, spores'))
        champ.setToolTip(tr('lab.vivant.un_champignon_aide', 'Un bocal fermé de 48 : sol mouillé et riche en bas, air au-dessus, une seule colonie de '
                            'champignons dans le sol (la physique de « Sphères », graine 2026, ni plantes ni lumière). Le mycélium mange le sol ; '
                            'quand la colonie est assez grande, elle bâtit un pied puis un chapeau ; le chapeau lâche des spores que l’air, '
                            'soufflé d’en haut, disperse ; elles se posent et peuvent fonder une colonie ; le champignon pourrit en nourriture. '
                            'Tout est proposition. Rien ici n’est déclaré vivant.'))
        champ.clicked.connect(lambda: live.run_mushroom())
        form.addRow('', champ)
        form.addRow(tr('lab.vivant.cote_du_cube_cases', 'Côté du cube (cases)'), self.size)
        walls_row = QHBoxLayout()
        self.walls = []
        for ax in 'XYZ':
            c = QCheckBox(tr('lab.vivant.fermer', 'fermer {ax}').format(ax=ax))
            c.toggled.connect(lambda _=False: self._changed('murs'))
            walls_row.addWidget(c)
            self.walls.append(c)
        note = QLabel(tr('lab.vivant.murs_pac_man_par_defaut_fermer_une_direc', 'Murs Pac-Man par défaut. Fermer une direction : la matière ne la traverse plus. Un : une tranche entre '
                      'un sol et un plafond ; deux : un couloir ; trois : une boîte fermée.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(tr('lab.vivant.murs', 'Murs'), walls_row)
        form.addRow('', note)
        form.addRow(row)
        self.speed = QLabel()
        self.speed.setWordWrap(True)
        form.addRow(self.speed)
        lib = libraries()
        self.versions = QLabel(tr('lab.vivant.atelier_python_numpy_pyside6_scipy', 'Atelier {version} · Python {python} · numpy {numpy} · PySide6 {pyside6} · SciPy {v}').format(version=VERSION, python=lib["python"], numpy=lib["numpy"], pyside6=lib["pyside6"], v=lib["scipy"] or "absent"))
        self.versions.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.versions.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(self.versions)
        self.room_pick = QComboBox()
        self.room_pick.activated.connect(lambda i: (setattr(self, 'room', i), self.fill(), self.fill_bank()))
        self.room_label = QLabel(tr('lab.vivant.piece_reglee', 'Pièce réglée'))
        form.addRow(self.room_label, self.room_pick)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.pile_de_cubes_2_a_4_elever_des_cellules', 'Pile de cubes (2 à 4) : élever des cellules, puis ouvrir les murs'))
        form = QFormLayout(box)
        note = QLabel(tr('lab.vivant.des_cubes_l_un_sur_l_autre_2_3_ou_4_chac', 'Des cubes l\'un sur l\'autre (2, 3 ou 4), chacun avec sa physique et son environnement, séparés par des murs. '
                      'Le mur se change en direct. Ouvert, ce qui passe vit sous la physique de l\'autre pièce. '
                      'Les réglages plus haut et plus bas s\'appliquent à la pièce choisie dans « Pièce réglée ».'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        self.pile_height = QComboBox()
        self.pile_height.addItems([tr('lab.vivant.k_cubes', '{k} cubes').format(k=k) for k in PILE_HEIGHTS] + [tr('lab.vivant.grille_4_4_16_cubes_a_plat', 'Grille 4 × 4 : 16 cubes à plat (le monde géant)')])
        self.pile_height.activated.connect(lambda _=0: (self._pile_rows(), self.fill()))
        form.addRow(tr('lab.vivant.hauteur_de_la_pile', 'Hauteur de la pile'), self.pile_height)
        self.pile_rooms, self._pile_form, self._pile_rowlays = [], form, []
        for label in (tr('lab.vivant.piece_4', 'Pièce 4'), tr('lab.vivant.piece_3', 'Pièce 3'), tr('lab.vivant.piece_du_haut', 'Pièce du haut'), tr('lab.vivant.piece_du_bas', 'Pièce du bas')):
            row_ = QHBoxLayout()
            pick = QComboBox()
            food = QCheckBox(tr('lab.vivant.nourriture_et_chaleur', 'nourriture et chaleur'))
            ground = QCheckBox('terrain')
            row_.addWidget(pick, 2)
            row_.addWidget(food)
            row_.addWidget(ground)
            form.addRow(label, row_)
            self.pile_rooms.append((pick, food, ground))
            self._pile_rowlays.append(row_)
        # bottom first, as in the engine: bas, haut (the second room), then rooms 3 and 4 above them
        self.pile_rooms = [self.pile_rooms[3], self.pile_rooms[2], self.pile_rooms[1], self.pile_rooms[0]]
        self._pile_rowlays = [self._pile_rowlays[3], self._pile_rowlays[2], self._pile_rowlays[1], self._pile_rowlays[0]]
        self.grid_each = QCheckBox(tr('lab.vivant.grille_chaque_piece_prend_l_un_des_neuf', 'Grille : chaque pièce prend l\'un des neuf mondes, à tour de rôle (sinon toutes celui de la pièce du bas)'))
        form.addRow(self.grid_each)
        self.grid_seeded = QSpinBox()
        self.grid_seeded.setRange(1, GRID[0] * GRID[1])
        self.grid_seeded.setValue(GRID[0] * GRID[1])
        self.grid_seeded.setToolTip(tr('lab.vivant.les_autres_pieces_commencent_vides_la_gr', 'Les autres pièces commencent vides : la grille va plus vite tant qu\'elles le restent.'))
        form.addRow(tr('lab.vivant.grille_pieces_qui_commencent_avec_de_la', 'Grille : pièces qui commencent avec de la matière'), self.grid_seeded)
        self.pile_size = QComboBox()
        self.pile_size.addItems([str(n) for n in PILE_SIZES])
        self.pile_size.setCurrentIndex(PILE_SIZES.index(choose_size(live.second * 2 * PILE_TIME)))
        self._pile_rows()
        form.addRow(tr('lab.vivant.cote_de_chaque_cube', 'Côté de chaque cube'), self.pile_size)
        self.barrier = QComboBox()
        self.barrier.addItems([label_tr('barrieres', k, PL.BARRIER_LABELS[k]) for k in PL.BARRIERS])
        self.barrier.activated.connect(lambda i: self.live.set_barrier(PL.BARRIERS[i]))
        form.addRow(tr('lab.vivant.mur_entre_les_pieces', 'Mur entre les pièces'), self.barrier)
        b = QPushButton(tr('lab.vivant.commencer_la_pile_ou_la_grille', 'Commencer la pile (ou la grille)'))
        b.clicked.connect(self._start_pile)
        form.addRow(b)
        self.pile_facts = QLabel()
        self.pile_facts.setWordWrap(True)
        form.addRow(self.pile_facts)
        self.layout_pick = QComboBox()
        self.layout_pick.addItems([tr('lab.vivant.disposition_automatique_verticale_sur_un', 'Disposition automatique (verticale sur un écran haut)'), tr('lab.vivant.grille_2_2', 'Grille 2 × 2'), tr('lab.vivant.verticale_la_3d_en_haut_les_coupes_desso', 'Verticale : la 3D en haut, les coupes dessous')])
        self.layout_pick.activated.connect(lambda i: self.live.set_layout(('auto', 'grille', 'verticale')[i]))
        form.addRow(tr('lab.vivant.disposition', 'Disposition'), self.layout_pick)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.reglages_en_direct_le_monde_continue_sa', 'Réglages en direct : le monde continue, sa matière reste'))
        form = QFormLayout(box)
        self.spins = {}
        for key, label, lo, hi, step, dec, tip in LIVE:
            sp = QSpinBox() if dec == 0 else QDoubleSpinBox()
            if dec:
                sp.setDecimals(dec)
            sp.setRange(lo, hi)
            sp.setSingleStep(step)
            sp.setKeyboardTracking(False)
            sp.valueChanged.connect(lambda v, key=key: self._changed(key))
            note = QLabel(tip)
            note.setWordWrap(True)
            note.setStyleSheet('color: #8a92a8; font-size: 11px;')
            form.addRow(label, sp)
            form.addRow('', note)
            self.spins[key] = sp
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.les_noyaux_comment_chaque_case_regarde_a', 'Les noyaux : comment chaque case regarde autour d\'elle'))
        v = QVBoxLayout(box)
        note = QLabel(tr('lab.vivant.une_ligne_par_noyau_de_canal_vers_canal', 'Une ligne par noyau. « de canal → vers canal » : quelle matière est regardée, quelle matière est poussée (0, 1 ou 2). '
                      'r : taille du noyau (part du rayon). m et s : la quantité de voisinage préférée et la tolérance autour. '
                      'a, b, w : place, force et largeur des trois anneaux du noyau.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        v.addWidget(note)
        self.table = QTableWidget(0, len(KERNEL_COLUMNS))
        self.table.setHorizontalHeaderLabels(KERNEL_COLUMNS)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setMinimumHeight(300)
        self.table.itemChanged.connect(lambda _: self._changed('noyaux'))
        v.addWidget(self.table)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.especes_presentes_une_couleur_une_regle', 'Espèces présentes : une couleur, une règle'))
        v = QVBoxLayout(box)
        self.rules = QLabel()
        self.rules.setTextFormat(Qt.TextFormat.RichText)
        self.rules.setWordWrap(True)
        v.addWidget(self.rules)
        frow = QHBoxLayout()                                  # locate a species in the 3D view (1.22.0)
        frow.addWidget(QLabel(tr('lab.vivant.localiser', 'Localiser')))
        self.find = QComboBox()
        self.find.setToolTip(tr('lab.vivant.localiser_aide', 'Choisis une espèce : dans la vue 3D elle seule ressort, les coupes passent par sa case la '
                                                             'plus dense (et la suivent si « Suivre » est coché), et la pipette de la paillasse la '
                                                             'prélève elle plutôt que le plus dense.'))
        self.find.activated.connect(lambda _=0: live.locate(self.find.currentData(), self.follow.isChecked()))
        frow.addWidget(self.find, 1)
        self.follow = QCheckBox(tr('lab.vivant.suivre', 'Suivre'), checked=True)
        self.follow.toggled.connect(lambda on: setattr(live, 'follow', on))
        frow.addWidget(self.follow)
        v.addLayout(frow)
        self.found_note = QLabel()
        self.found_note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        v.addWidget(self.found_note)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.echanges_et_terrain', 'Échanges et terrain'))
        form = QFormLayout(box)
        note = QLabel(tr('lab.vivant.nourriture_et_chaleur_la_ou_une_espece_s', 'Nourriture et chaleur : là où une espèce se plaît, elle change la nourriture et la chaleur en sa matière ; '
                      'partout sa matière se défait lentement, en chaleur et en nourriture ; la chaleur refroidit en nourriture. '
                      'Rien ne se crée, rien ne se perd. Le terrain : coques et plaques deviennent des murs, les masses des '
                      'gisements de nourriture, les points chauds des sources de chaleur. Les taux sont des propositions.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        self.exchanges = QCheckBox(tr('lab.vivant.nourriture_et_chaleur_en_direct', 'Nourriture et chaleur (en direct)'))
        self.exchanges.toggled.connect(lambda _=False: self._changed('echanges'))
        form.addRow(self.exchanges)
        self.rates = {}
        for key, label, hi, step in (('manger', tr('lab.vivant.manger_la_nourriture', 'Manger la nourriture'), .5, .01), ('thermo', tr('lab.vivant.manger_la_chaleur', 'Manger la chaleur'), .5, .01),
                                     ('defaire', tr('lab.vivant.se_defaire', 'Se défaire'), .1, .001), ('part_chaleur', tr('lab.vivant.part_qui_devient_chaleur', 'Part qui devient chaleur'), 1., .05),
                                     ('refroidir', tr('lab.vivant.refroidir_en_nourriture', 'Refroidir en nourriture'), .2, .005), ('perte', tr('lab.vivant.chaleur_perdue_part_par_pas', 'Chaleur perdue (part par pas)'), .2, .005),
                                     ('diffusion', tr('lab.vivant.diffusion_2', 'Diffusion'), 1 / 6, .01)):
            sp = QDoubleSpinBox(decimals=3, maximum=hi, singleStep=step, keyboardTracking=False)
            sp.valueChanged.connect(lambda _=0., key=key: self._changed('echanges'))
            form.addRow(label, sp)
            self.rates[key] = sp
        row = QHBoxLayout()
        self.terrain_parts = {}
        for key, label in (('murs', tr('lab.vivant.murs_coques_plaques', 'murs (coques, plaques)')), ('gisements', tr('lab.vivant.gisements_de_nourriture', 'gisements de nourriture')), ('sources', tr('lab.vivant.sources_de_chaleur', 'sources de chaleur'))):
            c = QCheckBox(label)
            c.setChecked(True)
            row.addWidget(c)
            self.terrain_parts[key] = c
        form.addRow(tr('lab.vivant.terrain', 'Terrain'), row)
        b = QPushButton(tr('lab.vivant.recommencer_ce_monde_avec_ce_terrain', 'Recommencer ce monde avec ce terrain'))
        b.clicked.connect(self._with_terrain)
        b2 = QPushButton(tr('lab.vivant.recommencer_sans_terrain', 'Recommencer sans terrain'))
        b2.clicked.connect(lambda: self._with_terrain(False))
        row = QHBoxLayout()
        row.addWidget(b)
        row.addWidget(b2)
        form.addRow(row)
        self.world_facts = QLabel()
        self.world_facts.setWordWrap(True)
        form.addRow(self.world_facts)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.film_la_vue_3d_seule_en_mp4', 'Film : la vue 3D seule, en mp4'))
        form = QFormLayout(box)
        note = QLabel(tr('lab.vivant.le_film_prend_une_image_par_pas_ou_tous', 'Le film prend une image par pas (ou tous les N pas), sans texte, sans coupes, sans curseur, et la lit à vitesse '
                      'fixe : il est fluide même si chaque pas met longtemps à calculer. Pour un mouvement plus fin, baisse le pas de '
                      'temps (dt) du monde : il y aura plus d\'images pour le même mouvement. Le monde attend que chaque image soit '
                      'prise. Si le PC ne peut pas écrire le mp4, les images sont gardées en fichiers numérotés.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        self.arrows3d = QCheckBox(tr('lab.vivant.fleches_du_mouvement_dans_la_vue_3d_t', 'Flèches du mouvement dans la vue 3D (T)'))
        self.arrows3d.toggled.connect(live.set_arrows3d)
        form.addRow(self.arrows3d)
        self.film_every = QSpinBox(minimum=1, maximum=100)
        self.film_fps = QSpinBox(minimum=10, maximum=60)
        self.film_fps.setValue(film.FPS)
        form.addRow(tr('lab.vivant.une_image_tous_les_n_pas', 'Une image tous les N pas'), self.film_every)
        form.addRow(tr('lab.vivant.images_par_seconde_du_film', 'Images par seconde du film'), self.film_fps)
        self.film_clean = QCheckBox(tr('lab.vivant.cacher_le_texte_de_la_fenetre_pendant_le', 'Cacher le texte de la fenêtre pendant le film'))
        self.film_clean.setChecked(True)
        self.film_clean.toggled.connect(lambda on: setattr(live, 'film_clean', on))
        form.addRow(self.film_clean)
        self.film_button = QPushButton(tr('lab.vivant.filmer_la_vue_3d_k', 'Filmer la vue 3D (K)'))
        self.film_button.clicked.connect(live.toggle_film)
        form.addRow(self.film_button)
        self.film_facts = QLabel(tr('lab.vivant.pas_de_film_en_cours', 'Pas de film en cours.'))
        self.film_facts.setWordWrap(True)
        self.film_facts.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(self.film_facts)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.boites_de_petri_un_corps_sa_boite_son_su', 'Boîtes de Petri : un corps, sa boîte, son substrat, son milieu'))
        form = QFormLayout(box)
        note = QLabel(tr('lab.vivant.place_le_point_des_coupes_sur_un_corps_c', 'Place le point des coupes sur un corps (clic dans une coupe), puis mets-le en boîte : une copie du corps part '
                      'dans une petite boîte fermée sur la paillasse, qui tourne en même temps que ce monde. Chaque boîte a son '
                      'substrat et son milieu, et est suivie pas à pas. Sans corps sous le point, c\'est le plus grand qui part.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        row_ = QHBoxLayout()
        b = QPushButton(tr('lab.vivant.mettre_en_boite_le_corps_au_point_des_co', 'Mettre en boîte le corps au point des coupes (E)'))
        b.clicked.connect(live.to_dish)
        b2 = QPushButton(tr('lab.vivant.ouvrir_la_paillasse', 'Ouvrir la paillasse'))
        b2.clicked.connect(live.show_bench)
        row_.addWidget(b)
        row_.addWidget(b2)
        form.addRow(row_)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.lumiere_plantes_et_champignons', 'Lumière, plantes et champignons'))
        form = QFormLayout(box)
        note = QLabel(tr('lab.vivant.la_lumiere_entre_par_une_fenetre_sur_une', 'La lumière entre par une fenêtre sur une face (haut et bas comme dans la vue 3D ; dans une pile, le haut '
                      'de la pile), traverse le monde, et la matière l\'absorbe : ce qui est près de la fenêtre fait de l\'ombre. '
                      'Sur une espèce « plante » elle devient nourriture, ailleurs chaleur ; la chaleur sort par les faces. Les '
                      'champignons prennent une part de la matière qui se défait autour d\'eux. Les rôles sont écrits dans le gène '
                      '(touche M : vue des rôles). Un mur fermé de pile arrête la lumière. Tout est compté. Propositions.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        self.light_on = QCheckBox(tr('lab.vivant.lumiere_en_direct_et_pour_les_prochains', 'Lumière (en direct, et pour les prochains mondes)'))
        self.light_on.toggled.connect(lambda _=False: self._light_changed())
        form.addRow(self.light_on)
        self.windows = []
        for k, (face, size) in enumerate((('haut', 'tout'), ('—', 'grand'))):
            where, big = QComboBox(), QComboBox()
            for f_ in (['—'] if k else []) + list(WORLD_FACES):
                where.addItem(f_ if f_ == '—' else label_tr('faces', f_), f_)
            where.setCurrentIndex(where.findData(face))
            for key, label in LIGHT_SIZES:
                big.addItem(label, key)
            big.setCurrentIndex([key for key, _ in LIGHT_SIZES].index(size))
            where.activated.connect(lambda _=0: self._light_changed())
            big.activated.connect(lambda _=0: self._light_changed())
            row_ = QHBoxLayout()
            row_.addWidget(where, 1)
            row_.addWidget(big, 1)
            form.addRow(tr('lab.vivant.fenetre', 'Fenêtre {v}').format(v=k + 1), row_)
            self.windows.append((where, big))
        self.light_flux = QDoubleSpinBox(decimals=4, minimum=0., maximum=1., singleStep=.002, keyboardTracking=False)
        self.light_flux.setValue(lumiere.LUMIERE['flux'])
        self.light_rad = QDoubleSpinBox(decimals=3, minimum=0., maximum=1., singleStep=.005, keyboardTracking=False)
        self.light_rad.setValue(lumiere.LUMIERE['rayonnement'])
        for sp in (self.light_flux, self.light_rad):
            sp.valueChanged.connect(lambda _=0.: self._light_changed())
        form.addRow(tr('lab.vivant.lumiere_par_case_de_fenetre_et_par_pas', 'Lumière par case de fenêtre et par pas'), self.light_flux)
        form.addRow(tr('lab.vivant.part_de_la_chaleur_des_bords_qui_sort_a', 'Part de la chaleur des bords qui sort à chaque pas'), self.light_rad)
        self.fungi_on = QCheckBox(tr('lab.vivant.champignons_en_direct_et_pour_les_procha', 'Champignons (en direct, et pour les prochains mondes)'))
        self.fungi_on.toggled.connect(lambda _=False: self._light_changed())
        form.addRow(self.fungi_on)
        b = QPushButton(tr('lab.vivant.voir_les_roles_plante_champignon', 'Voir les rôles (plante, champignon)'))
        b.clicked.connect(lambda: live.set_show('roles'))
        form.addRow(b)
        self.light_facts = QLabel(tr('lab.vivant.ni_lumiere_ni_champignons', 'Ni lumière ni champignons.'))
        self.light_facts.setWordWrap(True)
        form.addRow(self.light_facts)
        note = QLabel(tr('lab.vivant.forces_1_15_0_gravite_une_poussee_vers_l', 'Forces (1.15.0). Gravité : une poussée vers le bas de la vue 3D, sans inertie (comme dans le miel) ; '
                      'un monde lancé avec la gravité a un sol et un plafond. Ébullition : au-dessus du seuil de chaleur, la '
                      'matière s\'agite et une part devient vapeur, qui monte et retombe en nourriture. Moteur : une pale '
                      'rectangulaire solide au milieu, qui tourne et entraîne la matière qui la touche. Tout est compté. Propositions.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        self.gravity_on = QCheckBox(tr('lab.vivant.gravite_en_direct_le_sol_vient_au_procha', 'Gravité (en direct ; le sol vient au prochain monde)'))
        self.gravity_force = QDoubleSpinBox(decimals=3, minimum=0., maximum=.8, singleStep=.01, keyboardTracking=False)
        self.gravity_force.setValue(gravite.GRAVITE['force'])
        self.gravity_rules = QCheckBox(tr('lab.vivant.lourds_et_legers_chaque_regle_a_son_poid', 'Lourds et légers : chaque règle a son poids'))
        self.boil_on = QCheckBox(tr('lab.vivant.ebullition_en_direct', 'Ébullition (en direct)'))
        self.boil_at = QDoubleSpinBox(decimals=3, minimum=.001, maximum=5., singleStep=.01, keyboardTracking=False)
        self.boil_at.setValue(gravite.EBULLITION['seuil'])
        self.motor_on = QCheckBox(tr('lab.vivant.moteur_a_pale_au_milieu', 'Moteur à pale au milieu'))
        self.motor_run = QCheckBox(tr('lab.vivant.en_marche', 'En marche'))
        self.motor_run.setChecked(True)
        self.motor_way = QComboBox()
        self.motor_way.addItems(['sens direct', 'sens inverse'])
        self.motor_axis = QComboBox()
        self.motor_axis.addItems([tr('lab.vivant.axe_vertical', 'axe vertical'), tr('lab.vivant.axe_horizontal_1', 'axe horizontal 1'), tr('lab.vivant.axe_horizontal_2', 'axe horizontal 2')])
        self.motor_speed = QDoubleSpinBox(decimals=1, minimum=.1, maximum=20., singleStep=.5, keyboardTracking=False)
        self.motor_speed.setValue(moteur.MOTEUR['vitesse'])
        for tick in (self.gravity_on, self.gravity_rules, self.boil_on, self.motor_on, self.motor_run):
            tick.toggled.connect(lambda _=False: self._forces_changed())
        for sp in (self.gravity_force, self.boil_at, self.motor_speed):
            sp.valueChanged.connect(lambda _=0: self._forces_changed())
        for cb in (self.motor_way, self.motor_axis):
            cb.currentIndexChanged.connect(lambda _=0: self._forces_changed())
        form.addRow(self.gravity_on)
        form.addRow(tr('lab.vivant.force_de_la_gravite_cases_par_pas', 'Force de la gravité (cases par pas)'), self.gravity_force)
        form.addRow(self.gravity_rules)
        form.addRow(self.boil_on)
        form.addRow(tr('lab.vivant.seuil_de_chaleur_ou_ca_bout', 'Seuil de chaleur où ça bout'), self.boil_at)
        form.addRow(self.motor_on)
        form.addRow(self.motor_run)
        form.addRow(tr('lab.vivant.sens_du_moteur', 'Sens du moteur'), self.motor_way)
        form.addRow(tr('lab.vivant.axe_du_moteur', 'Axe du moteur'), self.motor_axis)
        form.addRow(tr('lab.vivant.vitesse_du_moteur_degres_par_pas', 'Vitesse du moteur (degrés par pas)'), self.motor_speed)
        check = QPushButton(tr('lab.vivant.temoins_des_situations_ordinaires_dont_o', 'Témoins : des situations ordinaires dont on connaît la réponse'))
        check.clicked.connect(self.run_checks)
        form.addRow(check)
        self.checks_label = QLabel(tr('lab.vivant.les_temoins_comparent_le_modele_a_des_re', 'Les témoins comparent le modèle à des réponses connues (une dizaine de secondes).'))
        self.checks_label.setWordWrap(True)
        self.checks_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(self.checks_label)
        note = QLabel(tr('lab.vivant.chasse_1_17_0_un_mode_prepare_un_nouveau', 'Chasse (1.17.0). Un mode prépare un nouveau monde avec la physique actuelle : les règnes permis '
                      '(le règne d\'une règle vient de ses nombres : plante, champignon, ou mangeur s\'il n\'est ni l\'un ni '
                      'l\'autre), la lumière, les champignons, la nourriture. « Séparés » : une pile de trois cubes, un règne '
                      'par cube, murs perméables, la lumière en haut. Le détecteur de planeurs tourne dans tous les modes. Propositions.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        self.hunt_mode = QComboBox()
        for key, label in HUNT_MODES:
            self.hunt_mode.addItem(label, key)
        self.hunt_mode.currentIndexChanged.connect(lambda _=0: self._hunt_defaults())
        form.addRow(tr('lab.vivant.mode_de_chasse', 'Mode de chasse'), self.hunt_mode)
        self.kingdoms = {}
        for k in regnes.KINGDOMS:
            self.kingdoms[k] = QCheckBox(label_tr('regnes', k, regnes.LABELS[k]))
            form.addRow(self.kingdoms[k])
        go = QPushButton(tr('lab.vivant.nouveau_monde_dans_ce_mode', 'Nouveau monde dans ce mode'))
        go.clicked.connect(self.start_hunt)
        form.addRow(go)
        search = QPushButton(tr('lab.vivant.chercher_des_physiques_ou_les_corps_avan', 'Chercher des physiques où les corps avancent (recherche guidée)'))
        search.clicked.connect(live.show_glider_search)
        form.addRow(search)
        self.hunt_label = QLabel(tr('lab.vivant.ni_regnes_choisis_ni_planeur_trouve_pour', 'Ni règnes choisis ni planeur trouvé pour l\'instant.'))
        self.hunt_label.setWordWrap(True)
        self.hunt_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(self.hunt_label)
        self._hunt_defaults()
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.crispr_cas9_dans_les_cellules', 'CRISPR-Cas9 dans les cellules'))
        form = QFormLayout(box)
        note = QLabel(tr('lab.vivant.chaque_espece_a_un_gene_sa_regle_ecrite', 'Chaque espèce a un gène : sa règle écrite en lettres A, C, G, T. Une espèce porteuse de Cas9 garde des '
                      'guides de 20 lettres, copiés du gène des espèces qu\'elle touche. Quand un guide correspond au gène '
                      'd\'une voisine, les cellules touchées sont coupées, et la réparation décide : perte (la matière devient '
                      'nourriture et chaleur ; seulement si « Nourriture et chaleur » est coché), ajout (une lettre en plus : '
                      'une nouvelle espèce, que le guide ne reconnaît plus), modèle (la cellule prend la règle de celle qui '
                      'coupe). Modèle sur des lettres ; tous les taux sont des propositions.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        self.crispr_on = QCheckBox(tr('lab.vivant.crispr_cas9_actif_en_direct_et_pour_les', 'CRISPR-Cas9 actif (en direct, et pour les prochains mondes)'))
        self.crispr_on.toggled.connect(lambda _=False: self._crispr_changed())
        form.addRow(self.crispr_on)
        self.crispr_spins = {}
        for key, label, hi, step, dec in (('porteurs', tr('lab.vivant.part_des_especes_porteuses_de_cas9_au_de', 'Part des espèces porteuses de Cas9 (au départ)'), 1., .1, 2),
                                          ('acquisition', tr('lab.vivant.chance_de_garder_un_espaceur_par_regard', 'Chance de garder un espaceur, par regard'), 1., .01, 3),
                                          ('coupe', tr('lab.vivant.part_des_cellules_touchees_qui_sont_coup', 'Part des cellules touchées qui sont coupées'), 1., .05, 2),
                                          ('perte', tr('lab.vivant.reparation_perte', 'Réparation : perte'), 1., .1, 2), ('ajout', tr('lab.vivant.reparation_ajout', 'Réparation : ajout'), 1., .1, 2),
                                          ('modele', tr('lab.vivant.reparation_modele', 'Réparation : modèle'), 1., .1, 2)):
            sp = QDoubleSpinBox(decimals=dec, maximum=hi, singleStep=step, keyboardTracking=False)
            sp.setValue(immunite.DEFAULTS[key])
            sp.valueChanged.connect(lambda _=0.: self._crispr_changed())
            form.addRow(label, sp)
            self.crispr_spins[key] = sp
        self.crispr_facts = QLabel(tr('lab.vivant.crispr_cas9_n_est_pas_actif', 'CRISPR-Cas9 n\'est pas actif.'))
        self.crispr_facts.setWordWrap(True)
        self.crispr_facts.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(self.crispr_facts)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.autres_populations_dans_le_meme_cube', 'Autres populations dans le même cube'))
        form = QFormLayout(box)
        note = QLabel(tr('lab.vivant.vie_de_bays_creatures_de_chan_acides_ami', 'Vie de Bays, créatures de Chan, acides aminés : ils partagent le cube avec les espèces. Chacun sent l\'autre ; '
                      'aucune matière ne passe de l\'un à l\'autre. Positif : les espèces sont attirées là où sont les autres ; négatif : repoussées.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        row = QHBoxLayout()
        for kind, label in (('bays', tr('lab.vivant.ajouter_la_vie_de_bays', 'Ajouter la vie de Bays')), ('chan', tr('lab.vivant.ajouter_des_creatures_de_chan', 'Ajouter des créatures de Chan')), ('amino', tr('lab.vivant.ajouter_des_acides_amines', 'Ajouter des acides aminés'))):
            b = QPushButton(label)
            b.clicked.connect(lambda _=False, kind=kind: self.live.add_others(kind))
            row.addWidget(b)
        form.addRow(row)
        self.feel = QDoubleSpinBox(minimum=-1., maximum=1., singleStep=.05, decimals=2, value=live.stepper.feel_others)
        self.feel.valueChanged.connect(lambda v: setattr(self.live.stepper, 'feel_others', v))
        self.felt = QDoubleSpinBox(minimum=0., maximum=1., singleStep=.05, decimals=2, value=live.stepper.others_feel)
        self.felt.valueChanged.connect(lambda v: setattr(self.live.stepper, 'others_feel', v))
        form.addRow(tr('lab.vivant.ce_que_les_especes_sentent_des_autres', 'Ce que les espèces sentent des autres'), self.feel)
        form.addRow(tr('lab.vivant.ce_que_les_autres_sentent_des_especes', 'Ce que les autres sentent des espèces'), self.felt)
        self.others = QLabel(tr('lab.vivant.aucune_autre_population', 'Aucune autre population.'))
        self.others.setWordWrap(True)
        form.addRow(self.others)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.banque_d_especes_a_planter_dans_ce_monde', 'Banque d\'espèces : à planter dans ce monde, ou pour commencer un monde'))
        v = QVBoxLayout(box)
        note = QLabel(tr('lab.vivant.on_garde_une_espece_depuis_la_bibliotheq', 'On garde une espèce depuis la bibliothèque (B). Elle emporte la physique de son monde : ses nombres sont '
                      'des poids sur les neuf noyaux de ce monde-là. Dans un monde de même physique, elle retrouve sa façon d\'être ; '
                      'dans une autre physique, les mêmes poids agissent sur d\'autres noyaux. Planter ajoute de la matière.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        v.addWidget(note)
        self.bank = QListWidget()
        self.bank.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.bank.setMinimumHeight(140)
        v.addWidget(self.bank)
        row = QHBoxLayout()
        for text, fn in ((tr('lab.vivant.planter_au_point_des_coupes', 'Planter au point des coupes'), self._plant), (tr('lab.vivant.nouveau_monde_avec_la_selection', 'Nouveau monde avec la sélection'), self._new_world),
                         (tr('lab.vivant.relire_la_banque', 'Relire la banque'), self.fill_bank)):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, fn=fn: fn())
            row.addWidget(b)
        v.addLayout(row)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.affichage', 'Affichage'))
        form = QFormLayout(box)
        self.opacity = QSlider(Qt.Orientation.Horizontal, minimum=0, maximum=100, value=50)
        self.opacity.setToolTip(tr('lab.vivant.en_vue_surfaces_a_partir_de_quelle_quant', 'En vue Surfaces : à partir de quelle quantité la matière forme une surface.'))
        self.opacity.valueChanged.connect(lambda v: live.set_level(6. * (.15 / 6.) ** (v / 100)))
        self.rotation = QCheckBox(tr('lab.vivant.le_cube_tourne', 'Le cube tourne'))
        self.rotation.setChecked(True)
        self.rotation.toggled.connect(lambda on: setattr(live, 'rotate', on))
        self.caption = QCheckBox(tr('lab.vivant.texte_en_bas_de_l_ecran', 'Texte en bas de l\'écran'))
        self.caption.setChecked(True)
        self.caption.toggled.connect(live.text.setVisible)
        self.look = QComboBox()
        self.look.addItems([tr('lab.vivant.brouillard_on_voit_a_travers_la_matiere', 'Brouillard : on voit à travers la matière'), tr('lab.vivant.surfaces_la_matiere_dense_eclairee', 'Surfaces : la matière dense, éclairée')])
        self.look.setCurrentIndex(getattr(live.view, 'mode', 0))
        self.look.activated.connect(live.set_view_mode)
        form.addRow(tr('lab.vivant.vue', 'Vue'), self.look)
        self.colour_by = QComboBox()
        self.colour_by.addItems([label_tr('vues', k, SHOW_LABELS[k]) for k in SHOWS])
        self.colour_by.activated.connect(lambda i: live.set_show(SHOWS[i]))
        form.addRow(tr('lab.vivant.la_couleur_montre', 'La couleur montre'), self.colour_by)
        self.smooth = QCheckBox(tr('lab.vivant.coupes_lissees_sinon_des_pixels_nets_tou', 'Coupes lissées (sinon : des pixels nets, tous de la même taille)'))
        self.smooth.toggled.connect(live.set_smooth_cuts)
        form.addRow(self.smooth)
        self.arrows = QCheckBox(tr('lab.vivant.fleches_sur_les_coupes_planes_ou_va_la_m', 'Flèches sur les coupes planes : où va la matière (la plus longue = la plus rapide)'))
        self.arrows.toggled.connect(live.set_arrows)
        form.addRow(self.arrows)
        self.chase = QLabel()
        self.chase.setTextFormat(Qt.TextFormat.RichText)
        self.chase.setWordWrap(True)
        form.addRow(tr('lab.vivant.qui_poursuit_qui', 'Qui poursuit qui'), self.chase)
        self.pairs = QLabel(tr('lab.vivant.pas_encore_de_couples_il_faut_deux_corps', 'Pas encore de couples : il faut deux corps proches, suivis sur quatre regards.'))
        self.pairs.setWordWrap(True)
        form.addRow(tr('lab.vivant.couples_de_corps', 'Couples de corps'), self.pairs)
        self.beat_label = QLabel('Pas encore de division confirmée.')
        self.beat_label.setWordWrap(True)
        form.addRow(tr('lab.vivant.divisions_suivies', 'Divisions suivies'), self.beat_label)
        self.motion_label = QLabel(tr('lab.vivant.pas_encore_de_mouvement_lu_il_faut_deux', 'Pas encore de mouvement lu : il faut deux regards sur un corps.'))
        self.motion_label.setWordWrap(True)
        self.motion_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(tr('lab.vivant.rotations_et_spirales', 'Rotations et spirales'), self.motion_label)
        self.motif_label = QLabel(tr('lab.vivant.pas_encore_de_motif_il_faut_un_petit_gro', 'Pas encore de motif : il faut un petit groupe d\'une autre règle à l\'intérieur d\'un corps.'))
        self.motif_label.setWordWrap(True)
        self.motif_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(tr('lab.vivant.motifs_organites', 'Motifs (organites)'), self.motif_label)
        bank = QPushButton(tr('lab.vivant.banque_de_motifs_o', 'Banque de motifs (O)'))
        bank.clicked.connect(live.show_motif_bank)
        form.addRow(bank)
        note = QLabel(tr('lab.vivant.pour_chaque_grand_corps_autour_de_son_pr', 'Pour chaque grand corps, autour de son propre axe : combien il tourne (degrés par pas), si sa matière va vers '
                      'le centre ou vers le bord (cases par 100 pas), et le pas de la spirale (0° : un cercle ; 90° : tout droit). '
                      'Moyenne des quatre derniers regards. « respire » : le mouvement vers le centre change de sens. Peau : « plis » vaut 1 '
                      'pour une boule lisse, plus quand la peau se plisse ou que le corps est creux ; « film » : la part du corps qui touche '
                      'le dehors ; « glissement » : la part du mouvement qui longe la peau (50 % : sans direction préférée). Touche M : vue Rotation.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow('', note)
        note = QLabel(tr('lab.vivant.une_division_confirmee_est_suivie_rejoin', 'Une division confirmée est suivie : « rejointe » quand ses deux filles se retrouvent dans un même corps, « durable » après {durable} pas séparées (proposition). Un corps « bat » quand ses filles reviennent au moins deux fois : il se sépare et se rejoint encore et encore.').format(durable=corps.DURABLE))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow('', note)
        self.cuts = QCheckBox(tr('lab.vivant.coupes_a_cote_de_la_vue_3d_plans_x_y_z_r', 'Coupes à côté de la vue 3D : plans X, Y, Z, rectangle incliné, sphère ou cylindre dépliés'))
        self.cuts.setChecked(True)
        self.cuts.toggled.connect(live.set_cuts)
        form.addRow(self.cuts)
        self.centring = QCheckBox(tr('lab.vivant.murs_pac_man_dans_les_vides_un_corps_qui', 'Murs Pac-Man dans les vides : un corps qui passe un mur reste entier à l\'écran'))
        self.centring.setChecked(live.stepper.centre)
        self.centring.toggled.connect(live.set_centring)
        form.addRow(self.centring)
        form.addRow(tr('lab.vivant.opacite_de_la_matiere', 'Opacité de la matière'), self.opacity)
        form.addRow(self.rotation)
        form.addRow(self.caption)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.enregistrement', 'Enregistrement'))
        form = QFormLayout(box)
        self.record = QCheckBox(tr('lab.vivant.enregistrer_chaque_monde_dans_un_dossier', 'Enregistrer chaque monde dans un dossier à lui (réglages, mesures, images)'))
        self.record.setChecked(live.recording)
        self.record.toggled.connect(live.set_recording)
        self.every = QSpinBox(minimum=1, maximum=100000, singleStep=1, value=live.picture_every)
        self.first = QSpinBox(minimum=0, maximum=1000, singleStep=5, value=live.first_steps)
        self.first.valueChanged.connect(lambda v: setattr(live, 'first_steps', v))
        self.every.valueChanged.connect(lambda v: setattr(live, 'picture_every', v))
        self.folder = QLabel()
        self.folder.setWordWrap(True)
        self.folder.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        row = QHBoxLayout()
        b = QPushButton(tr('lab.vivant.image_maintenant', 'Image maintenant'))
        b.clicked.connect(lambda: live.save_picture())
        row.addWidget(b)
        b = QPushButton(tr('lab.vivant.bibliotheque_des_especes', 'Bibliothèque des espèces'))
        b.clicked.connect(lambda: live.show_library())
        row.addWidget(b)
        b = QPushButton(tr('lab.vivant.ouvrir_le_dossier', 'Ouvrir le dossier'))
        b.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(live.current_folder()))))
        row.addWidget(b)
        form.addRow(self.record)
        form.addRow(tr('lab.vivant.une_image_a_chacun_des_premiers_pas', 'Une image à chacun des premiers pas'), self.first)
        form.addRow(tr('lab.vivant.ensuite_une_image_tous_les_pas', 'Ensuite, une image tous les (pas)'), self.every)
        form.addRow(QLabel(tr('lab.vivant.jamais_deux_images_a_moins_de_15_seconde', 'Jamais deux images à moins de 15 secondes (mondes rapides) ; une de plus à la fin du monde.')))
        form.addRow(self.folder)
        form.addRow(row)
        note = QLabel(tr('lab.vivant.point_de_reprise_l_etat_exact_du_monde_m', 'Point de reprise : l\'état exact du monde (matière, règles, nourriture, chaleur, terrain, hasard, CRISPR), '
                      'dans le dossier « etats » du monde. On peut repartir de n\'importe lequel : un nouveau monde reprend au même pas, '
                      'exactement comme l\'ancien aurait continué. Un au début, un à chaque division durable, un à la fin, et un toutes '
                      'les N minutes. En automatique (proposition), environ 60 Mo de points par heure de calcul : toutes les 10 minutes '
                      'pour un cube de 48, toutes les 40 minutes pour 96, toutes les 85 minutes pour 128. Un point pèse environ 2,5 à 5 Mo '
                      'pour 48, 9 à 16 Mo pour 72, 20 à 38 Mo pour 96, 44 à 84 Mo pour 128 (le plus avec nourriture et terrain).'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        self.checkpoint_minutes = QComboBox()
        for minutes, label in CHECKPOINT_CHOICES:
            self.checkpoint_minutes.addItem(label, minutes)
        self.checkpoint_minutes.activated.connect(lambda _: setattr(live.stepper, 'checkpoint_minutes', self.checkpoint_minutes.currentData()))
        form.addRow(tr('lab.vivant.points_de_reprise_reguliers', 'Points de reprise réguliers'), self.checkpoint_minutes)
        row = QHBoxLayout()
        b = QPushButton(tr('lab.vivant.point_de_reprise_maintenant', 'Point de reprise maintenant'))
        b.clicked.connect(live.checkpoint_now)
        row.addWidget(b)
        b = QPushButton(tr('lab.vivant.reprendre_depuis_un_point_de_reprise', 'Reprendre depuis un point de reprise…'))
        b.clicked.connect(self._pick_resume)
        row.addWidget(b)
        form.addRow(row)
        self.checkpoint_facts = QLabel(tr('lab.vivant.pas_encore_de_point_de_reprise', 'Pas encore de point de reprise.'))
        self.checkpoint_facts.setWordWrap(True)
        self.checkpoint_facts.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(self.checkpoint_facts)
        lay.addWidget(box)

        box = QGroupBox(tr('lab.vivant.memoire_chambres_cristaux', 'Mémoire, chambres, cristaux'))
        form = QFormLayout(box)
        note = QLabel(tr('lab.vivant.le_programme_garde_en_memoire_un_etat_pa', 'Le programme garde en mémoire un état par minute, les six derniers : cinq minutes en arrière. « Garder les 5 '
                      'dernières minutes » écrit, pour ce monde et chaque boîte de la paillasse, l\'état d\'il y a environ cinq minutes et '
                      'l\'état maintenant ; « Tout sauvegarder » écrit tout ce qui est en mémoire. Dans « sauvegardes », un nouveau dossier '
                      'à chaque fois, avec un manifeste (empreintes SHA-256). La stérilisation change le cœur des corps en roche et le reste '
                      'en nourriture dure ; la structure peut être gardée en cristal, terrain d\'un nouveau monde. Propositions.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        row = QHBoxLayout()
        for text, fn in ((tr('lab.vivant.garder_les_5_dernieres_minutes', 'Garder les 5 dernières minutes'), lambda: live.save_states('5min')),
                         (tr('lab.vivant.tout_sauvegarder', 'Tout sauvegarder'), lambda: live.save_states('tout'))):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        form.addRow(row)
        row = QHBoxLayout()
        for text, fn in ((tr('lab.vivant.steriliser', 'Stériliser…'), live.show_sterilization), (tr('lab.vivant.contaminer', 'Contaminer…'), live.show_contamination),
                         (tr('lab.vivant.copier_une_region_vers_la_paillasse', 'Copier une région vers la paillasse'), live.copy_region)):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, f=fn: f())
            row.addWidget(b)
        form.addRow(row)
        self.crystal = QComboBox()
        self.crystal.activated.connect(lambda _: setattr(live, 'next_crystal', self.crystal.currentData()))
        self.crystal.setToolTip(tr('lab.vivant.la_roche_et_la_nourriture_dure_d_un_mond', 'La roche et la nourriture dure d\'un monde stérilisé, posées dans chaque nouveau monde (pas dans une reprise)'))
        form.addRow(tr('lab.vivant.terrain_cristallise_des_nouveaux_mondes', 'Terrain cristallisé des nouveaux mondes'), self.crystal)
        self.memory_facts = QLabel()
        self.memory_facts.setWordWrap(True)
        self.memory_facts.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(self.memory_facts)
        lay.addWidget(box)
        lay.addStretch(1)
        self.fill_bank()
        self.fill_rooms()
        self.fill_crystals()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(inner)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.fill()

    def fill_crystals(self):
        """The crystals kept, and the one each new world takes (none at first)."""
        keep = getattr(self.live, 'next_crystal', None)
        self.crystal.clear()
        self.crystal.addItem(tr('lab.vivant.aucun_le_terrain_des_reglages', 'aucun : le terrain des réglages'), None)
        folder = self.live.crystals_folder()
        for path, meta in chambres.list_crystals(folder) if folder.exists() else []:
            self.crystal.addItem(f"{meta['nom']} · {path.name}", str(path))
        k = self.crystal.findData(keep)
        self.crystal.setCurrentIndex(max(k, 0))

    def fill_bank(self):
        """The banked species, each said to share this world's physics or not."""
        here = especes.fingerprint(self._cur())
        keep = {it.data(Qt.ItemDataRole.UserRole)['fichier'] for it in self.bank.selectedItems()}
        self.bank.clear()
        for e in especes.load_banks(self.live.bank_folder()):
            same = e['empreinte'] == here
            it = QListWidgetItem((tr('lab.vivant.exemple_prefixe', 'Exemple · ') if e.get('exemple') else '')
                                 + tr('lab.vivant.de', '{nom} · de « {get} » · ').format(nom=e['nom'], get=e['origine'].get('monde'))
                                 + (tr('lab.vivant.meme_physique_que_ce_monde', 'même physique que ce monde') if same else tr('lab.vivant.autre_physique', 'autre physique')) + (tr('lab.vivant.avec_corps', ' · avec corps') if e.get('corps') else ''))
            it.setForeground(QColor(*e['couleur']))
            it.setData(Qt.ItemDataRole.UserRole, e)
            self.bank.addItem(it)
            it.setSelected(e['fichier'] in keep)
        if not self.bank.count():
            it = QListWidgetItem(tr('lab.vivant.la_banque_est_vide_ouvre_la_bibliotheque', 'La banque est vide : ouvre la bibliothèque (B) et garde une espèce.'))
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            self.bank.addItem(it)

    def _chosen(self):
        return [it.data(Qt.ItemDataRole.UserRole) for it in self.bank.selectedItems() if it.data(Qt.ItemDataRole.UserRole)]

    def _plant(self):
        for e in self._chosen():
            self.live.plant(e)

    def _new_world(self):
        self.live.world_from_bank(self._chosen())
        self.fill_bank()

    def is_pile(self):
        return PL.is_pile(self.live.settings)

    def _pick_resume(self):
        from PySide6.QtWidgets import QFileDialog
        start = self.live.current_folder()
        path, _ = QFileDialog.getOpenFileName(self, tr('lab.vivant.reprendre_depuis_un_point_de_reprise_t', 'Reprendre depuis un point de reprise'), str(start),
                                              'Points de reprise (etat_*.npz etat_final.npz);;Tous les .npz (*.npz)')
        if path:
            self.live.resume(path)

    def light_settings(self, pile):
        """{'lumiere': ..., 'champignons': ...} as the boxes say, with windows placed for a cube or a stack."""
        faces = PILE_FACES if pile else WORLD_FACES
        windows = []
        for where, big in self.windows:
            if where.currentData() in faces:
                ax, side = faces[where.currentData()]
                windows.append(dict(face=where.currentData(), axe=ax, cote=side, taille=big.currentData()))
        light = (dict(lumiere.LUMIERE, flux=self.light_flux.value(), rayonnement=self.light_rad.value(), fenetres=windows)
                 if self.light_on.isChecked() and windows else None)
        return dict(lumiere=light, champignons=dict(lumiere.CHAMPIGNONS) if self.fungi_on.isChecked() else None)

    def _hunt_defaults(self):
        """Each mode ticks its kingdoms (they can be changed before starting)."""
        keep = HUNT_KINGDOMS[self.hunt_mode.currentData()]
        for k, box in self.kingdoms.items():
            box.setChecked(k in keep)
        for box in self.kingdoms.values():
            box.setEnabled(self.hunt_mode.currentData() != 'separes')

    def hunt_settings(self):
        """(mode, base physics, kingdoms) for a new world in the chosen mode."""
        mode = self.hunt_mode.currentData()
        base = {k: v for k, v in self._cur().items() if k not in ('pieces', 'barrieres', 'grille', 'murs_xy', 'ensemencees',
                                                               'lumiere', 'champignons', 'regnes')}
        kingdoms = sorted(k for k, box in self.kingdoms.items() if box.isChecked()) or list(regnes.KINGDOMS)
        return mode, base, kingdoms

    def start_hunt(self):
        mode, base, kingdoms = self.hunt_settings()
        self._filling = True
        try:
            self.light_on.setChecked(mode in ('plantes', 'ensemble', 'separes'))
            if mode in ('plantes', 'ensemble', 'separes'):
                self.windows[0][0].setCurrentIndex(self.windows[0][0].findData('haut'))
            self.fungi_on.setChecked(mode in ('champignons', 'ensemble', 'separes'))
        finally:
            self._filling = False
        live = self.live
        food = dict(echanges=dict(U.EXCHANGES), terrain=dict(U.TERRAIN)) if mode in ('amibes', 'champignons', 'ensemble', 'separes') else {}
        name = live.name.split(' · chasse')[0]
        if mode == 'separes':
            rooms = [dict(base, regnes=[k], **food) for k in ('mangeur', 'champignon', 'plante')]   # bottom, middle, top
            live.start_pile(rooms, 'permeable', live.n if live.n in PILE_SIZES else 32, [f'{name} · chasse séparée'])
            return
        live.settings = dict(base, regnes=kingdoms, **food)
        live.name = f'{name} · chasse {dict(HUNT_MODES)[mode].split(" (")[0].lower()}'
        live.start()

    def run_checks(self):
        """The known-answer checks (temoins.py), shown here; nothing is written."""
        from .. import temoins
        self.checks_label.setText(tr('lab.vivant.temoins_en_cours', 'Témoins en cours…'))
        QApplication.processEvents()
        self.checks_label.setText(checks_text(temoins.run()))

    def forces_settings(self, pile=False):
        """{'gravite', 'ebullition', 'moteur'} as the boxes say (None when off). In a stack the vertical is axis 2."""
        axis = self.motor_axis.currentIndex()
        if pile:
            axis = (2, 0, 1)[axis]
        return dict(
            gravite=dict(gravite.GRAVITE, force=self.gravity_force.value(),
                         poids='regles' if self.gravity_rules.isChecked() else 'egal') if self.gravity_on.isChecked() else None,
            ebullition=dict(gravite.EBULLITION, seuil=self.boil_at.value()) if self.boil_on.isChecked() else None,
            moteur=dict(moteur.MOTEUR, marche=self.motor_run.isChecked(), sens=1 if self.motor_way.currentIndex() == 0 else -1,
                        axe=axis, vitesse=self.motor_speed.value()) if self.motor_on.isChecked() else None)

    def _forces_changed(self):
        """A force box changed: the running world follows, and the dishes started next (boite.FORCES)."""
        if self._filling:
            return
        s = self.live.settings
        new = self.forces_settings(standing(s))
        from .. import boite
        boite.FORCES.clear()
        boite.FORCES.update({k: v for k, v in self.forces_settings(False).items() if v})
        if all(s.get(k) == v for k, v in new.items()):
            return
        what = []
        if new['gravite'] != s.get('gravite'):
            what.append(f"gravité {new['gravite']['force']:g}" + (' (lourds et légers)' if new['gravite']['poids'] == 'regles' else '')
                        if new['gravite'] else 'gravité arrêtée')
        if new['ebullition'] != s.get('ebullition'):
            what.append(f"ébullition au-dessus de {new['ebullition']['seuil']:g}" if new['ebullition'] else 'ébullition arrêtée')
        if new['moteur'] != s.get('moteur'):
            m = new['moteur']
            what.append('moteur retiré' if not m else ('moteur en marche' if m['marche'] else 'moteur à l\'arrêt')
                        + (f", {'sens direct' if m['sens'] > 0 else 'sens inverse'}, {m['vitesse']:g}° par pas" if m and m['marche'] else ''))
        self.live.retune(dict(s, **new), ' · '.join(what))

    def _light_changed(self):
        """A box or a number changed: the running world follows (the whole world, also a stack)."""
        if self._filling:
            return
        s = self.live.settings
        new = self.light_settings(standing(s))
        if all(s.get(k) == v for k, v in new.items()):
            return
        what = []
        if new['lumiere'] != s.get('lumiere'):
            what.append('lumière arrêtée' if new['lumiere'] is None else 'lumière : ' + ', '.join(
                f"fenêtre {w['face']} ({w['taille']})" for w in new['lumiere']['fenetres']) + f" · flux {new['lumiere']['flux']:g}")
        if new['champignons'] != s.get('champignons'):
            what.append('champignons actifs' if new['champignons'] else 'champignons arrêtés')
        self.live.retune(dict(s, **new), ' · '.join(what))

    def crispr_settings(self):
        return dict(immunite.DEFAULTS, **{k: sp.value() for k, sp in self.crispr_spins.items()})

    def _crispr_changed(self):
        """The box or a rate changed: the running world follows (the whole world, also a stack)."""
        if self._filling:
            return
        on = self.crispr_on.isChecked()
        old = self.live.settings.get('crispr')
        new = self.crispr_settings() if on else None
        if new == old:
            return
        what = 'CRISPR-Cas9 arrêté' if new is None else ('CRISPR-Cas9 actif : ' if old is None else 'CRISPR-Cas9 : ') + \
            ' · '.join(f'{k} {v:g}' for k, v in new.items() if old is None or old.get(k) != v)
        self.live.retune(dict(self.live.settings, crispr=new), what)

    def _cur(self):
        """The settings these controls edit: the world's, or in a stack, the chosen room's."""
        s = self.live.settings
        if PL.is_pile(s):
            self.room = min(getattr(self, 'room', 0), len(s['pieces']) - 1)
            return s['pieces'][self.room]
        return s

    def _put(self, room_settings):
        """The whole settings with the edited part put back."""
        s = self.live.settings
        if PL.is_pile(s):
            pieces = list(s['pieces'])
            pieces[self.room] = room_settings
            return dict(s, pieces=pieces)
        return room_settings

    def _room_choices(self):
        """What a room of a new stack can start from: the kept worlds, a random draw, the bank."""
        out = [(name, ('preset', i)) for i, (name, _) in enumerate(self.live.presets)] + [('Hasard', ('hasard', None))]
        out += [(f"Banque : {e['nom']}", ('banque', e)) for e in especes.load_banks(self.live.bank_folder())]
        return out

    def pile_k(self):
        i = self.pile_height.currentIndex()
        return PILE_HEIGHTS[i] if i < len(PILE_HEIGHTS) else GRID[0] * GRID[1]

    def is_grid_choice(self):
        return self.pile_height.currentIndex() >= len(PILE_HEIGHTS)

    def _pile_rows(self):
        """Show one row per room of the chosen height (the rooms above the second are « Pièce 3 », « Pièce 4 »)."""
        for k, lay_ in enumerate(self._pile_rowlays):
            self._pile_form.setRowVisible(lay_, k < (1 if self.is_grid_choice() else self.pile_k()))
        for w in (self.grid_each, self.grid_seeded):
            self._pile_form.setRowVisible(w, self.is_grid_choice())

    def fill_rooms(self):
        choices = self._room_choices()
        for k, (pick, _, _) in enumerate(self.pile_rooms):
            keep = pick.currentText()
            pick.clear()
            for label, data in choices:
                pick.addItem(label, data)
            i = pick.findText(keep)
            pick.setCurrentIndex(i if i >= 0 else (6 + k) % len(choices))

    def _start_pile(self):
        rooms, names = [], []
        rng = np.random.default_rng(int(time.time() * 1000) % (2 ** 31))
        grid = self.is_grid_choice()
        for pick, food, ground in self.pile_rooms[:1 if grid else self.pile_k()]:
            kind, data = pick.currentData()
            if kind == 'preset':
                name, room = self.live.presets[data]
                room = dict(room)
            elif kind == 'hasard':
                name, room = 'Hasard', U.draw(rng)
            else:
                name = data['nom']
                room = U.from_json(dict(data['physique'], P=[data['P']], Q=[data['Q']], seed=int(rng.integers(2 ** 31)),
                                        origines=[dict(nom=data['nom'], genre=data['genre'], epithete=data['epithete'],
                                                       banque=Path(data['fichier']).name)]))
            room['seed'] = int(rng.integers(2 ** 31))
            room['echanges'] = {k: sp.value() for k, sp in self.rates.items()} if food.isChecked() else None
            room['terrain'] = dict(U.TERRAIN) if ground.isChecked() else None
            if room['terrain'] is not None and room['echanges'] is None:
                room['echanges'] = {k: sp.value() for k, sp in self.rates.items()}   # a terrain feeds no one without exchanges
            rooms.append(room)
            names.append(name)
        self.room = 0
        if grid:
            first, k = rooms[0], GRID[0] * GRID[1]
            if self.grid_each.isChecked():
                grid_rooms, names = [], []
                for r in range(k):
                    name, room = self.live.presets[r % len(self.live.presets)]
                    room = dict(room, seed=int(rng.integers(2 ** 31)), echanges=first.get('echanges'), terrain=first.get('terrain'))
                    grid_rooms.append(room)
                    names.append(name)
            else:
                grid_rooms = [dict(first, seed=int(rng.integers(2 ** 31))) for _ in range(k)]
                names = names[:1]
            seeded = sorted(int(x) for x in rng.choice(k, size=self.grid_seeded.value(), replace=False))
            self.live.start_grid(grid_rooms, PL.BARRIERS[self.barrier.currentIndex()], PILE_SIZES[self.pile_size.currentIndex()],
                                 names, seeded)
            return
        self.live.start_pile(rooms, PL.BARRIERS[self.barrier.currentIndex()], PILE_SIZES[self.pile_size.currentIndex()], names)

    # ---------- from the world to the window
    def fill(self):
        self._filling = True
        s, live = self._cur(), self.live
        pile = self.is_pile()
        self.room_pick.setVisible(pile)
        self.room_label.setVisible(pile)
        if pile:
            k = len(live.settings['pieces'])
            self.room_pick.clear()
            if GR.is_grid(live.settings):
                cols = int(live.settings['grille'][1])
                self.room_pick.addItems([f'Pièce {i + 1} (rangée {i // cols + 1}, colonne {i % cols + 1})' for i in range(k)])
            else:
                self.room_pick.addItems([f'Pièce {i + 1}' + (' (en bas)' if i == 0 else ' (en haut)' if i == k - 1 else '') for i in range(k)])
            self.room_pick.setCurrentIndex(self.room)
            self.barrier.setCurrentIndex(PL.BARRIERS.index((live.settings.get('barrieres') or ['fermee'])[0]))
        lt = live.settings.get('lumiere')
        self.light_on.setChecked(bool(lt))
        self.fungi_on.setChecked(bool(live.settings.get('champignons')))
        if lt:
            self.light_flux.setValue(float(lt.get('flux', lumiere.LUMIERE['flux'])))
            self.light_rad.setValue(float(lt.get('rayonnement', lumiere.LUMIERE['rayonnement'])))
        cfg = live.settings.get('crispr')
        self.crispr_on.setChecked(cfg is not None)
        for k, sp in self.crispr_spins.items():
            if cfg is not None:
                sp.setValue(float(cfg.get(k, immunite.DEFAULTS[k])))
        for c in self.walls:                                   # a stack's outer walls are closed
            c.setEnabled(not pile)
        names = [name for name, _ in live.presets]
        self.world.setCurrentIndex(names.index(live.name) if live.name in names else -1)
        self.base.setCurrentIndex(max(0, self.base.findData(base_name(live.settings))))
        for i, n in enumerate(SIZES):
            self.size.setItemText(i, tr('lab.vivant.environ_s_par_pas', '{n}   ·   environ {seconds_per_step:.2g} s par pas, {human}').format(n=n, seconds_per_step=live.seconds_per_step(n), human=size_tr(memory_needed(n))))
        k = self.pile_k()
        for i, n in enumerate(PILE_SIZES):
            self.pile_size.setItemText(i, tr('lab.vivant.environ_s_par_pas_2', '{n}   ·   environ {v:.2g} s par pas, {human}').format(n=n, v=live.seconds_per_step(n) * k * PILE_TIME, human=size_tr(pile_memory(n, k))))
        if live.n in SIZES:                                        # a stack of small cubes is not in the list
            self.size.setCurrentIndex(SIZES.index(live.n))
        for key, sp in self.spins.items():
            sp.setValue(s.get(key, DEFAULTS.get(key)))
        for c, v in zip(self.walls, np.asarray(s.get('murs', (0, 0, 0))).ravel()):
            c.setChecked(bool(v))
        ex = s.get('echanges')
        self.exchanges.setChecked(ex is not None)
        for key, sp in self.rates.items():
            sp.setValue(float((ex or {}).get(key, U.EXCHANGES[key])))
        t = s.get('terrain')
        for key, c in self.terrain_parts.items():
            c.setChecked(bool((t or U.TERRAIN).get(key, 1)))
        k = len(s['r'])
        self.table.setRowCount(k)
        for i in range(k):
            values = [int(s['c0'][i]), int(s['c1'][i]), s['r'][i], s['m'][i], s['s'][i], *s['a'][i], *s['b'][i], *s['w'][i]]
            for j, val in enumerate(values):
                item = QTableWidgetItem(str(val) if j < 2 else f'{val:.4g}')
                item.setData(Qt.ItemDataRole.UserRole, float(val))            # the exact value, kept unless the person types another
                item.setData(Qt.ItemDataRole.UserRole + 1, item.text())
                self.table.setItem(i, j, item)
        self._filling = False

    def refresh(self):
        live, s = self.live, self.live.stepper
        f = s.facts
        speed = tr('lab.vivant.pas_par_seconde', '{v:.2f} pas par seconde').format(v=1000 / s.ms) if s.ms else tr('lab.vivant.demarrage', 'démarrage')
        self.speed.setText(tr('lab.vivant.pas_matiere_conservee_a_pres_br_ce_pc_ms', "{name} · pas {get} · {speed} · matière conservée à {get2:.0e} près<br>Ce PC : {v:.0f} ms par pas pour un cube de 32, d'où le cube de {chosen} choisi au départ.<br>Mémoire pour ce cube : environ {human}. ").format(name=live.name, get=f.get("tick", 0), speed=speed, get2=f.get("drift", 0), v=live.second * 1000, chosen=live.chosen, human=size_tr(memory_needed(live.n))) + live.picture_cost())
        rows = ''.join(tr('lab.vivant.span_style_background_rgb_color_rgb_span', '<span style="background: rgb{c}; color: rgb{c2};">████</span>&nbsp; <i>{name}</i> (règle {i}) : {v:.1f} % de la matière<br>').format(c=c, c2=c, name=name, i=i, v=share * 100)
                       for i, share, c, name in f.get('top', []))
        tops = [(i, name) for i, share, c, name in f.get('top', [])]
        if [self.find.itemData(k) for k in range(1, self.find.count())] != [i for i, _ in tops]:
            keep = self.find.currentData()
            self.find.clear()
            self.find.addItem(tr('lab.vivant.aucune_espece', '(aucune)'), None)
            for i, name in tops:
                self.find.addItem(f"{name} ({tr('lab.vivant.regle_n', 'règle {i}').format(i=i)})", i)
            if keep is not None and self.find.findData(keep) < 0:
                self.find.addItem(tr('lab.vivant.regle_n', 'règle {i}').format(i=keep), keep)
            self.find.setCurrentIndex(max(0, self.find.findData(keep)))
        loc = s.located if s.focus else None
        self.found_note.setText('' if not s.focus else (
            tr('lab.vivant.trouvee', 'Trouvée : {cells} cases, {matter:.2f} de matière, la plus dense en {point}').format(
                cells=loc['cells'], matter=loc['matter'], point=tuple(loc['point'])) if loc else
            tr('lab.vivant.introuvable', 'Introuvable : cette espèce n’a plus de matière.')))
        self.rules.setText(rows + tr('lab.vivant.regles_portent_chacune_plus_de_1_de_la_m', '{get} règles portent chacune plus de 1 % de la matière, sur {get2} apparues. {get3} espèces depuis le début de ce monde (une espèce : une règle qui a porté au moins 1 %).').format(get=f.get("living", 0), get2=f.get("rules", 0), get3=f.get("species", 0)))
        self.world_facts.setText(tr('lab.vivant.nourriture_chaleur_reserves_du_terrain_c', 'Nourriture {get:.0f} · chaleur {get2:.0f} · réserves du terrain {get3:.0f} · corps {get4} · divisions confirmées {get5} · fusions {get6}').format(get=f.get("food", 0), get2=f.get("heat", 0), get3=f.get("stores", 0), get4=f.get("bodies", "?"), get5=f.get("divisions", 0), get6=f.get("fusions", 0)))
        if f.get('others') or getattr(s, 'others_note', ''):
            a = f.get('arnm')
            self.others.setText(' · '.join(f'{name} : {m:g}' for name, m in f.get('others', [])) + ('  ' + getattr(s, 'others_note', ''))
                                + (tr('lab.vivant.plus_longue_chaine_arnm_arnm_possibles', '\nPlus longue chaîne : {chaine} · ARNm : {arnm_complet} · {possibles} ARNm possibles').format(chaine=a['chaine'], arnm_complet=a['arnm_complet'], possibles=a['possibles']) if a else ''))
        cp = f.get('checkpoints')
        if cp:
            every = checkpoint_interval(s.checkpoint_minutes, cp[3])
            self.checkpoint_facts.setText(tr('lab.vivant.point_s_de_reprise_dans_ce_monde_mo_dern', '{v} point(s) de reprise dans ce monde, {v2:.1f} Mo · dernier : {name}, {v3:.1f} Mo · ').format(v=cp[0], v2=cp[1] / 1e6, name=Path(cp[2]).name, v3=cp[3] / 1e6) + (tr('lab.vivant.le_prochain_dans_min_au_plus', 'le prochain dans {every:.0f} min au plus').format(every=every) if every else tr('lab.vivant.pas_de_point_regulier', 'pas de point régulier')))
        elif s.carnet is None:
            self.checkpoint_facts.setText(tr('lab.vivant.pas_de_point_de_reprise_ce_monde_n_est_p', 'Pas de point de reprise : ce monde n\'est pas enregistré.'))
        mem = getattr(s, 'memory', None)
        if mem is not None and hasattr(self, 'memory_facts'):
            old = mem.oldest()
            self.memory_facts.setText(tr('lab.vivant.memoire_etat_s_mo', 'Mémoire : {len} état(s), {v:.0f} Mo').format(len=len(mem.items), v=mem.nbytes() / 1e6)
                                      + (tr('lab.vivant.le_plus_ancien_au_pas_il_y_a_min', ', le plus ancien au pas {v} (il y a {v2:.1f} min)').format(v=old[1], v2=(time.time() - old[0]) / 60) if old else ''))
        if f.get('light') or f.get('fungi'):
            parts = []
            if f.get('light'):
                parts.append(tr('lab.vivant.lumiere_entree_chaleur_sortie', 'lumière entrée {v:.1f} · chaleur sortie {v2:.1f}').format(v=f['light'][0], v2=f['light'][1]))
            if f.get('fungi'):
                parts.append(tr('lab.vivant.champignons_actifs', 'champignons actifs'))
            self.light_facts.setText(' · '.join(parts))
        else:
            self.light_facts.setText(tr('lab.vivant.ni_lumiere_ni_champignons', 'Ni lumière ni champignons.'))
        fl = self.live.film
        if fl is not None:
            self.film_facts.setText(tr('lab.vivant.film_en_cours_images_s_de_film', 'Film en cours : {count} images, {seconds:.1f} s de film · {v}').format(count=fl.count, seconds=fl.seconds(), v=fl.frames if fl.png else fl.path)
                                    + (tr('lab.vivant.mp4_impossible_images_gardees', ' · mp4 impossible ({error}) : images gardées').format(error=fl.error) if fl.png else ''))
        elif getattr(self.live, 'last_film', None):
            self.film_facts.setText(tr('lab.vivant.dernier_film', 'Dernier film : {last_film}').format(last_film=self.live.last_film))
        if f.get('crispr'):
            self.crispr_facts.setText(screen_crispr(f) + '\n' + '\n'.join(tr('lab.vivant.pas_2', 'pas {t} · {line}').format(t=t, line=crispr_event_screen(ev)) for t, ev in s.crispr_shown[-4:]))
        elif not self.crispr_on.isChecked():
            self.crispr_facts.setText(tr('lab.vivant.crispr_cas9_n_est_pas_actif', 'CRISPR-Cas9 n\'est pas actif.'))
        if f.get('rooms'):
            self.pile_facts.setText(tr('lab.vivant.matiere_par_piece_du_bas_vers_le_haut', 'Matière par pièce, du bas vers le haut : ') + ' · '.join(f'{m:.0f}' for m in f['rooms'])
                                    + tr('lab.vivant.mur', ' · mur : {v}').format(v=label_tr('barrieres', (self.live.settings.get('barrieres') or ['fermee'])[0], PL.BARRIER_LABELS[(self.live.settings.get('barrieres') or ['fermee'])[0]])))
        else:
            self.pile_facts.setText(tr('lab.vivant.pas_de_pile_en_cours', 'Pas de pile en cours.'))
        if f.get('couples'):
            self.pairs.setText('\n'.join(
                tr('lab.vivant.corps_et_et_cases_a_cases_case_par_100_p', 'corps {a} et {b} ({ca} et {cb} cases) : {genre} · à {distance:g} cases · {vitesse:+.1f} case par 100 pas · la ligne entre eux tourne de {rotation:.0f}° par 100 pas').format(a=a, b=b, ca=ca, cb=cb, genre=label_tr('mots', c['genre']), distance=c['distance'], vitesse=c['vitesse'], rotation=c['rotation'])
                for c in f['couples'] for (a, b), (ca, cb) in [(c['corps'], c['cases'])]))
        moving = f.get('motions') or []
        if moving:
            self.motion_label.setText('\n'.join(motion_line(m) for m in moving))
        if f.get('motifs_resume') is not None:
            self.motif_label.setText(motif_text(f))
        if f.get('regnes') is not None:
            self.hunt_label.setText(hunt_text(f))
        beats = f.get('beats') or []
        lines = [screen_divisions(f) + '.'] if f.get('divisions_text') else []
        lines += [tr('lab.vivant.le_corps_bat_ses_filles_sont_revenues_fo', 'le corps {m} bat : ses filles sont revenues {len} fois, après {join} pas').format(m=m, len=len(g), join=', '.join(str(x) for x in g[-6:]))
                  for m, g in beats[:4]]
        self.beat_label.setText('\n'.join(lines) or 'Pas encore de division confirmée.')
        if f.get('chase'):
            names = (tr('lab.vivant.rouge', 'rouge'), tr('lab.vivant.verte', 'verte'), tr('lab.vivant.bleue', 'bleue'))
            rows = []
            for j, row in enumerate(f['chase'][:3]):
                rows.append(tr('lab.vivant.la', 'la {v} ').format(v=names[j]) + ', '.join((tr('lab.vivant.va_vers', 'va vers') if v > .05 else tr('lab.vivant.fuit', 'fuit') if v < -.05 else tr('lab.vivant.ignore', 'ignore')) + tr('lab.vivant.la_2', ' la {v} ({v2:+.2f})').format(v=names[i], v2=v)
                                                         for i, v in enumerate(row[:3]) if i != j))
            self.chase.setText('<br>'.join(rows) + tr('lab.vivant.br_span_style_color_8a92a8_les_trois_mat', '<br><span style="color:#8a92a8">Les trois matières (vue Canaux). Quand l\'une poursuit '
                               'une autre qui la fuit, le corps ne peut pas se poser : il tourne ou avance.</span>'))
        c = s.carnet
        self.folder.setText(tr('lab.vivant.dossier_de_ce_monde_br_images', 'Dossier de ce monde : {folder}<br>{images} images').format(folder=c.folder, images=c.images) + (tr('lab.vivant.limite_atteinte', ' (limite atteinte)') if c.images >= 500 else '') if c
                            else tr('lab.vivant.ce_monde_n_est_pas_enregistre_les_mondes', "Ce monde n'est pas enregistré. Les mondes vont dans : {base_folder}").format(base_folder=live.base_folder))

    # ---------- from the window to the world
    def settings(self):
        """The settings as written in the window, held inside their allowed ranges (in a stack: of the chosen room,
        returned inside the whole stack's settings)."""
        s = dict(self._cur())
        for key, sp in self.spins.items():
            shown = round(float(s.get(key, DEFAULTS.get(key, 0))), sp.decimals() if hasattr(sp, 'decimals') else 0)
            if abs(sp.value() - shown) > 1e-12:            # only a number the person changed; the others keep their exact value
                s[key] = sp.value()
        s['murs'] = [int(c.isChecked()) for c in self.walls]
        s['echanges'] = {k: sp.value() for k, sp in self.rates.items()} if self.exchanges.isChecked() else None
        k = self.table.rowCount()

        def col(j, lo, hi, old):
            out = []
            for i in range(k):
                try:
                    item = self.table.item(i, j)
                    if item.text() == item.data(Qt.ItemDataRole.UserRole + 1):   # not touched: the exact value, not its rounded display
                        out.append(float(item.data(Qt.ItemDataRole.UserRole)))
                    else:
                        out.append(min(hi, max(lo, float(item.text().replace(',', '.')))))
                except (ValueError, AttributeError):
                    out.append(float(old[i]))                 # not a number: the old value stays
            return np.array(out)
        s['c0'] = col(0, 0, 2, s['c0']).round().astype(int)
        s['c1'] = col(1, 0, 2, s['c1']).round().astype(int)
        R = U.RANGES
        s['r'], s['m'], s['s'] = col(2, .05, 1., s['r']), col(3, 0., 1., s['m']), col(4, 1e-4, 1., s['s'])
        for name, first in (('a', 5), ('b', 8), ('w', 11)):
            lo = 0. if name == 'a' else 1e-3
            s[name] = np.stack([col(first + j, lo, 1., np.asarray(s[name])[:, j]) for j in range(3)], axis=1)
        return self._put(s)

    def _with_terrain(self, on=True):
        """Start this world again from its beginning, with the terrain ticked (or none)."""
        s = dict(self._cur())
        s['terrain'] = dict(U.TERRAIN, **{k: int(c.isChecked()) for k, c in self.terrain_parts.items()}) if on else None
        if on and s.get('echanges') is None:
            s['echanges'] = {k: sp.value() for k, sp in self.rates.items()}   # a terrain feeds no one without exchanges
        self.live.settings = self._put(s)
        self.live.start()

    def _changed(self, what):
        if self._filling:
            return
        new = self.settings()
        new_part, old = (new['pieces'][self.room], self._cur()) if self.is_pile() else (new, self.live.settings)

        def same(a, b):
            if isinstance(a, dict) or isinstance(b, dict) or a is None or b is None:
                return a == b
            return np.array_equal(np.asarray(a), np.asarray(b))

        def show(v):
            if isinstance(v, dict):
                return '{' + ', '.join(f'{k} {float(x):.4g}' for k, x in v.items()) + '}'
            return 'aucun' if v is None else np.round(np.asarray(v), 4).tolist()
        diff = [f'{k}: {show(old.get(k, DEFAULTS.get(k)))} -> {show(new_part[k])}'
                for k in new_part if k not in ('P', 'Q', 'seed', 'origines', 'terrain') and not same(new_part[k], old.get(k, DEFAULTS.get(k)))]
        if diff:
            where = f'pièce {self.room + 1} : ' if self.is_pile() else ''
            self.live.retune(new, where + ' | '.join(diff))
            self.fill()                                        # shows what was really kept (clipped values)


class ArrowOverlay(QWidget):
    """The flow's arrows drawn over the 3D view; lets the mouse through."""
    def __init__(self, live):
        super().__init__(live)
        self.live = live
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)

    def paintEvent(self, _):
        if self.live.arrows3d:
            q = QPainter(self)
            self.live.paint_arrows(q, self.width(), self.height())
            q.end()


class Live(QWidget):
    def __init__(self, force_cpu=False, n=None, settings=None, name=None, folder=None, record=True):
        super().__init__()
        self.setWindowTitle(tr('lab.vivant.monde_vivant_atelier_primordial', 'Monde vivant · Atelier primordial {version}').format(version=VERSION))
        self.setStyleSheet('background: #0b0c12;')
        self.resize(1280, 800)
        self.presets = presets() + [bases.test_base()[:2], champignon.world()[:2]] + scenarios() + found_worlds()   # the nine kept worlds, the scenarios, then the worlds kept from the search
        self.second = measure()
        self.chosen = choose_size(self.second)
        self.n = n or self.chosen
        self.name, self.settings = (name or self.presets[0][0]), (settings or self.presets[0][1])
        self.base_folder, self.recording, self.picture_every = Path(folder) if folder else default_folder(), record, 5
        self.first_steps, self.picture_gap, self._last_picture = 20, 15., 0.   # every one of the first steps; then never two within 15 s
        self.rotate, self.level, self._seen, self._note, self._draws, self._pictured = True, 1., -1, '', 0, 0
        self.full_help = False                                         # H: the keys, over the 3D view
        lay = QGridLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        self.view = CpuVolume(self) if force_cpu else Volume(self)
        if isinstance(self.view, Volume):
            self.view.grid, self.view.smooth, self.view.show_cut, self.view.cursor = False, True, False, (-9, -9, -9)
            self.view.failed.connect(self._no_gl)
            self.view.cam.dist = 2.2
            # the picture's cost is held down: at most 220 samples along a ray, and a size that follows the
            # time a picture really takes, so a large cube cannot stall the graphics card
            self.view.max_steps, self.view.scale, self.view.adaptive = 220, .5, True
            self.view.mode = 1                                         # lit surfaces (V: back to the fog)
        # the cuts: one surface each through the shared point, flat or curved, chosen in each panel's list
        self.film, self.film_clean, self.arrows3d, self.last_film = None, True, False, None
        self.point = [s_ / 2 for s_ in self.world_shape()]
        self.cuts = [CutPanel(kind, self) for kind in ('X', 'Y', 'Z')]
        for panel in self.cuts:
            panel.picked.connect(self.set_point)
            panel.moved.connect(self.move_point)
        self.layout_mode, self._arranged = 'auto', None             # D: auto, grille, verticale
        self.arrange()
        self.overlay = ArrowOverlay(self)                       # the 3D arrows, over the view and under the text
        self.text = QLabel(self)
        self.text.setStyleSheet('color: #aab2c8; background: rgba(8, 9, 14, 150); padding: 8px 12px; font-size: 13px;')
        self.text.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.text.setWordWrap(True)
        self.stepper = None
        self.start()
        self.params = Parametres(self)
        self.timer = QTimer(self, interval=50)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def size_text(self):
        if GR.is_grid(self.settings):
            return tr('lab.vivant.grille_de_cubes_de', 'grille de {v} × {v2} cubes de {n}').format(v=self.settings['grille'][0], v2=self.settings['grille'][1], n=self.n)
        if PL.is_pile(self.settings):
            return tr('lab.vivant.pile_de_cubes_de', 'pile de {len} cubes de {n}').format(len=len(self.settings['pieces']), n=self.n)
        return tr('lab.vivant.cube_de', 'cube de {n}').format(n=self.n)

    def world_shape(self):
        """The sides of the running world: a cube, or rooms stacked on the third axis."""
        if GR.is_grid(self.settings):
            rows, cols = self.settings['grille']
            return (self.n, self.n * int(rows), self.n * int(cols))
        if PL.is_pile(self.settings):
            return (self.n, self.n, self.n * len(self.settings['pieces']))
        return (self.n,) * 3

    def arrange(self, force=False):
        """The 3D view and the three cuts: a 2 x 2 grid on a wide window; on a tall window (a vertical screen), the 3D
        view on top and the three cuts side by side below it."""
        mode = self.layout_mode
        if mode == 'auto':
            mode = 'verticale' if self.height() > 1.1 * self.width() else 'grille'
        if mode == self._arranged and not force:
            return
        lay = self.layout()
        for w in [self.view] + self.cuts:
            lay.removeWidget(w)
        for i in range(3):
            lay.setRowStretch(i, 0)
            lay.setColumnStretch(i, 0)
        if mode == 'verticale':
            lay.addWidget(self.view, 0, 0, 1, 3)
            for c, panel in enumerate(self.cuts):
                lay.addWidget(panel, 1, c)
                lay.setColumnStretch(c, 1)
            lay.setRowStretch(0, 1)
            lay.setRowStretch(1, 1)
        else:
            lay.addWidget(self.view, 0, 0)
            for panel, (row, col) in zip(self.cuts, ((0, 1), (1, 0), (1, 1))):
                lay.addWidget(panel, row, col)
            for i in range(2):
                lay.setRowStretch(i, 1)
                lay.setColumnStretch(i, 1)
        self._arranged = mode
        self.view.show()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if getattr(self, 'cuts', None):
            self.arrange()

    def set_layout(self, mode):
        self.layout_mode = mode
        self.arrange(force=True)
        if getattr(self, 'params', None):
            self.params.layout_pick.setCurrentIndex(('auto', 'grille', 'verticale').index(mode))

    def start_grid(self, rooms, barrier, n=None, names=(), seeded=None):
        """A new flat grid of rooms (grille.py): rooms row after row, one kind of wall, the side of each cube; `seeded`:
        the rooms that start with matter (the others start empty)."""
        n = n or self.n
        need, ceiling = pile_memory(n, len(rooms)), budget.memory_ceiling()[0]
        if need > ceiling:
            self._note = (tr('lab.vivant.grille_de_cubes_de_refusee_il_lui_faut_e', 'Grille de cubes de {n} refusée : il lui faut environ {human} de mémoire, plus que ce que ce PC peut donner ({human2}).').format(n=n, human=size_tr(need), human2=size_tr(ceiling)))
            return False
        if barrier not in GR.KINDS:
            barrier = 'fermee'
            self._note = tr('lab.vivant.grille_pas_de_mur_sensible_dans_cette_ve', 'Grille : pas de mur « sensible » dans cette version, les murs sont fermés.')
        seed = int(time.time() * 1000) % (2 ** 31)
        self.settings = GR.new_settings(rooms, GRID, barrier, seed=seed)
        if seeded is not None and len(seeded) < len(rooms):
            self.settings['ensemencees'] = [int(r) for r in seeded]
        self.n = n
        self.name = 'Grille · ' + ' / '.join(dict.fromkeys(names))[:80] if names else 'Grille de cubes'
        self.start()
        return True

    def start_pile(self, rooms, barrier, n=None, names=()):
        """A new stack: rooms bottom first (univers3d settings), the barrier between them, the side of each cube."""
        n = n or self.n
        need, ceiling = pile_memory(n, len(rooms)), budget.memory_ceiling()[0]
        if need > ceiling:
            self._note = (tr('lab.vivant.pile_de_cubes_de_refusee_il_lui_faut_env', 'Pile de cubes de {n} refusée : il lui faut environ {human} de mémoire, plus que ce que ce PC peut donner ({human2}).').format(n=n, human=size_tr(need), human2=size_tr(ceiling)))
            return False
        seed = int(time.time() * 1000) % (2 ** 31)
        self.settings = PL.new_settings(rooms, barrier, seed=seed)
        self.n = n
        self.name = 'Pile · ' + ' / '.join(names)[:80] if names else 'Pile de cubes'
        self.start()
        return True

    def show_walls(self):
        """Draw the walls between stacked rooms in the 3D view and the upright cuts, each as its kind."""
        s = self.settings
        walls = []
        if standing(s):                                         # 1.16.0: the walls of a grid are not drawn yet
            k = len(s['pieces'])
            walls = [((b + 1) * self.n, kind) for b, kind in enumerate(s.get('barrieres') or ['fermee'] * (k - 1))]
        for panel in getattr(self, 'cuts', []):
            panel.walls = walls
            panel.update()
        if hasattr(self, 'view'):
            self.view.walls = [(level / (self.n * len(s['pieces'])), WALLS[kind][0]) for level, kind in walls] if walls else []
            self.view.update()

    def resume(self, path):
        """A new world, in a folder of its own, starting exactly where a point de reprise left its world."""
        try:
            meta = etats.info(path)
        except Exception as e:
            self._note = tr('lab.vivant.reprise_impossible', 'Reprise impossible : {name} : {e}').format(name=type(e).__name__, e=e)
            return False
        if not meta.get('resumable'):
            self._note = tr('lab.vivant.reprise_impossible_ce_fichier_ne_garde_q', "Reprise impossible : ce fichier ne garde que la matière et les règles (monde d'avant la 1.9.0).")
            return False
        n, settings = int(meta['cote']), U.from_json(meta['reglages'])
        need = pile_memory(n, len(settings['pieces'])) if PL.is_pile(settings) else memory_needed(n)
        if need > budget.memory_ceiling()[0]:
            self._note = tr('lab.vivant.reprise_refusee_il_faut_environ_de_memoi', 'Reprise refusée : il faut environ {human} de mémoire, plus que ce que ce PC peut donner.').format(human=size_tr(need))
            return False
        import re
        base = re.sub(r' · reprise du pas \d+$', '', meta.get('nom') or 'monde')
        self.settings, self.n, self.name = settings, n, f"{base} · reprise du pas {meta['pas']}"
        self._resume_next = str(path)
        self.start()
        self._note = tr('lab.vivant.repris_du_pas', 'Repris du pas {pas} ({name})').format(pas=meta['pas'], name=Path(path).name)
        return True

    def checkpoint_now(self):
        if self.stepper.carnet is None:
            self._note = 'Pas de point de reprise : ce monde n\'est pas enregistré.'
            return False
        self.stepper.checkpoint_now = True
        return True

    def set_barrier(self, kind):
        """The wall between the rooms of a running stack becomes `kind` (fermee, permeable, sensible, ouverte)."""
        if not PL.is_pile(self.settings):
            return
        old = list(self.settings.get('barrieres') or [])
        s = dict(self.settings, barrieres=[kind] * (len(self.settings['pieces']) - 1))
        self.settings = s
        self.stepper.retune(s, f"mur entre les pièces : {', '.join(old)} -> {kind}")
        self._note = tr('lab.vivant.mur_t2', 'Mur : ') + label_tr('barrieres', kind, PL.BARRIER_LABELS[kind])
        self.show_walls()

    def show_parameters(self):
        """Open the parameter window, on the other screen when there is one."""
        screens = QGuiApplication.screens()
        mine = self.screen()
        other = [s for s in screens if s is not mine]
        g = (other[0] if other else mine).availableGeometry()
        self.params.move(g.left() + (40 if other else max(0, g.width() - self.params.width() - 30)), g.top() + 40)
        self.params.show()
        self.params.raise_()

    # ---------- the world
    def start(self):
        was_filming = getattr(self, 'film', None) is not None
        if was_filming:
            self.stop_film()                                # a film belongs to one world
            if getattr(self, 'params', None):
                self.params.film_button.setText(tr('lab.vivant.filmer_la_vue_3d_k', 'Filmer la vue 3D (K)'))
        self.halt()
        resume, self._resume_next = getattr(self, '_resume_next', None), None
        chosen = getattr(self, 'base_choice', None)
        if chosen and not resume and not self.settings.get('pieces'):      # the base chosen in the window (bases.py)
            self.settings = ({k: v for k, v in self.settings.items() if k not in ('base', 'lois')} if chosen == 'rouxel'
                             else dict(self.settings, base=dict(nom=chosen)))
        fixed = bool(self.settings.get('fixe')) or (isinstance(self.settings.get('base'), dict) and self.settings['base'].get('essai'))
        if fixed:
            resume = resume or None                                 # the shared test base: the boxes below leave it as it is
        if getattr(self, 'params', None) and self.params.crispr_on.isChecked() and not resume and not fixed:   # the new world keeps the CRISPR box
            self.settings = dict(self.settings, crispr=self.params.crispr_settings())
        if getattr(self, 'params', None) and not resume and not fixed:   # ... and the light and fungi boxes, for its own shape
            self.settings = dict(self.settings, **self.params.light_settings(standing(self.settings)))
            forces = {k: v for k, v in self.params.forces_settings(standing(self.settings)).items() if v}
            self.settings = dict(self.settings, **forces)      # gravity (with its floor), boiling, the paddle
        self.stepper = Stepper(self.settings, self.n, self.name, self.base_folder)
        self.stepper.resume = resume
        self.stepper.crystal = None if resume else getattr(self, 'next_crystal', None)
        if getattr(self, 'params', None):
            self.stepper.checkpoint_minutes = self.params.checkpoint_minutes.currentData()
        self.stepper.want_carnet = self.recording
        self.stepper.centre = getattr(self, 'centring', True)
        if getattr(self, 'params', None):                       # the new world keeps the window's pulls
            self.stepper.feel_others, self.stepper.others_feel = self.params.feel.value(), self.params.felt.value()
        self.stepper.show = getattr(self, 'colour_mode', 'especes')
        self.stepper.level = self.level
        self._seen, self._pictured, self._last_picture = -1, 0, 0.
        shape = self.world_shape()
        if getattr(self, 'point', None) is not None and shape != getattr(self, '_shape_seen', shape):
            self.point = [side / 2 for side in shape]      # another size or shape: the cuts go back to its middle
        self._shape_seen = shape
        for panel in getattr(self, 'cuts', []):
            panel.upright = standing(self.settings)
        self.show_walls()
        self.stepper.start()
        if getattr(self, 'params', None):
            self.params.fill()

    def halt(self):
        """End the running world: a last picture, then wait for its step to finish and its notebook to be written.
        The screen says so, because on a large cube this takes a while."""
        s = self.stepper
        if s is None:
            return
        if s.carnet and s.frame is not None and s.isRunning():
            self._grab(s.carnet.image_path(s.facts.get('tick', 0), 'fin'))
        s.stop = True
        if s.isRunning():
            self.text.setText(tr('lab.vivant.fin_de_ce_monde_le_pas_en_cours_se_termi', 'Fin de ce monde : le pas en cours se termine, puis son dossier est écrit. Patience…'))
            self.text.adjustSize()
            self.text.move(14, self.height() - self.text.height() - 14)
            self.text.repaint()
            QGuiApplication.processEvents()
        s.wait(180000)

    def seconds_per_step(self, n):
        """Expected time of one step at side n: from this world's real speed when known, else from the start-up measure."""
        s = self.stepper
        if s is not None and s.ms:
            return s.ms / 1000 * (n / s.n) ** 3
        return self.second * (n / 32) ** 3

    def new_random(self):
        seed = int(time.time() * 1000) % (2 ** 31)
        self.name, self.settings = f'Hasard {seed}', U.draw(np.random.default_rng(seed))
        self.start()

    def paste_world(self, world):
        """Ctrl+V of a copied world (1.22.0): the same settings and seed, from step 0."""
        self.settings, self.n = U.from_json(world['settings']), int(world.get('n') or self.n)
        self.name = f"{world.get('name') or 'Monde collé'} · collé"
        self.start()

    def use_preset(self, i):
        self.name, self.settings = self.presets[i]
        b = self.settings.get('base')
        if isinstance(b, dict) and b.get('essai') or self.settings.get('fixe'):
            self.base_choice = None                                   # a shared world keeps its own base and side
            if fits(bases.TEST_SIDE):
                self.n = bases.TEST_SIDE
        self.start()

    def set_base(self, nom):
        """The base of the world (bases.py): the same world, the same seed, from step 0, on another law."""
        self.base_choice = nom
        if isinstance(self.settings.get('base'), dict) and self.settings['base'].get('essai'):
            self.name = self.name.split(' · ')[0] + ' · ' + tr('lab.vivant.base_changee', 'base changée (plus la base d’essai)')
        self.start()

    def run_test_base(self):
        """The shared test base (bases.test_base), unchanged."""
        self.run_world(*bases.test_base())

    def run_mushroom(self):
        """The first mushroom (champignon.world), unchanged, shown with its soil, its air and its spores."""
        self.run_world(*champignon.world())
        self.set_show('milieu')

    def run_world(self, name, settings, side):
        self.base_choice = None
        self.name, self.settings = name, settings
        if fits(side):
            self.n = side
        self.start()

    def set_size(self, n):
        if not fits(n):
            self._note = (tr('lab.vivant.cube_de_refuse_il_lui_faut_environ_de_me', 'Cube de {n} refusé : il lui faut environ {human} de mémoire, plus que ce que ce PC peut donner ({human2}).').format(n=n, human=size_tr(memory_needed(n)), human2=size_tr(budget.memory_ceiling()[0])))
            if getattr(self, 'params', None):
                self.params.fill()
            return
        if n != self.n:
            self.n = n
            self.start()

    def resize_world(self, way):
        if self.n not in SIZES:                                    # a stack of small cubes: its side is chosen with the stack
            return
        i = SIZES.index(self.n) + way
        if 0 <= i < len(SIZES):
            self.set_size(SIZES[i])

    def retune(self, settings, what):
        self.settings = settings
        self.stepper.retune(settings, what)

    def toggle_pause(self):
        self.stepper.paused = not self.stepper.paused

    def set_level(self, level):
        self.level = self.stepper.level = float(level)

    def set_centring(self, on):
        """Show the cube rolled so its walls fall where there is least matter (bodies are not cut by the
        Pac-Man walls), or as it is stored. The world itself is not moved."""
        self.centring = self.stepper.centre = bool(on)
        if not on:
            self.stepper.shift = (0, 0, 0)
        if getattr(self, 'params', None):
            self.params.centring.setChecked(bool(on))

    def bank_folder(self):
        return self.base_folder.parent / 'banque'

    # ---------- 3D arrows and the film
    def flow3d(self):
        """(flow, matter) as the 3D view holds them (a stack stands upright there), or (None, None)."""
        s = self.stepper
        if s.flow is None or s.frame is None or s.flow.shape[:3] != s.frame.shape[:3]:
            return None, None
        flow, total = s.flow, s.frame[..., 3] / 255.
        if standing(self.settings):
            flow, total = np.moveaxis(flow, 2, 0)[..., [2, 0, 1]], np.moveaxis(total, 2, 0)
        return flow, total

    def paint_arrows(self, painter, width, height):
        if not isinstance(self.view, Volume):
            return 0
        flow, total = self.flow3d()
        if flow is None:
            return 0
        z, y, x = total.shape
        return film.draw_arrows(painter, flow, total, self.view.cam.vectors(), (x, y, z), width, height)

    def film_picture(self):
        """The 3D view alone, sharp, without text, cut or cursor; with the 3D arrows when they are on."""
        img = self.view.clean_picture() if isinstance(self.view, Volume) else self.view.grab().toImage()
        if self.arrows3d:
            img = img.convertToFormat(QImage.Format.Format_RGB32)
            q = QPainter(img)
            self.paint_arrows(q, img.width(), img.height())
            q.end()
        return img

    def film_folder(self):
        c = self.stepper.carnet
        if c:
            return c.folder / 'films'
        return Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MoviesLocation) or str(Path.home())) / 'Atelier primordial'

    def start_film(self, every=1, fps=film.FPS):
        if self.film is None:
            self.film = film.Film(self.film_folder(), fps=fps)
            self.stepper.film_every = max(1, int(every))
            self._note = tr('lab.vivant.film_en_cours', 'Film en cours')

    def stop_film(self):
        if self.film is None:
            return None
        self.stepper.film_every, self.stepper.film_hold = 0, False
        f, self.film = self.film, None
        out = f.stop()
        self._note = (tr('lab.vivant.film_images_s', 'Film : {count} images, {seconds:.1f} s · {out}').format(count=f.count, seconds=f.seconds(), out=out)
                      + (tr('lab.vivant.mp4_impossible_les_images_sont_gardees', ' · mp4 impossible ({error}) : les images sont gardées').format(error=f.error) if f.png else ''))
        self.last_film = out
        return out

    def toggle_film(self):
        if self.film is None:
            p = getattr(self, 'params', None)
            self.start_film(p.film_every.value() if p else 1, p.film_fps.value() if p else film.FPS)
        else:
            self.stop_film()
        if getattr(self, 'params', None):
            self.params.film_button.setText(tr('lab.vivant.arreter_le_film_k', 'Arrêter le film (K)') if self.film else 'Filmer la vue 3D (K)')

    def set_arrows3d(self, on):
        self.arrows3d = bool(on)
        self.overlay.update()
        if getattr(self, 'params', None):
            self.params.arrows3d.setChecked(self.arrows3d)

    def dish_folder(self):
        return self.base_folder.parent / 'boites'

    def show_bench(self, show=True):
        from .paillasse import Paillasse
        if getattr(self, 'bench', None) is None:
            self.bench = Paillasse(self.dish_folder(), self.bank_folder(), live=self, worlds=self.base_folder)
        if show:
            self.bench.show()
            self.bench.raise_()
        return self.bench

    # ---------- memory, chambers, crystals (1.20.0)
    def saves_folder(self):
        return self.base_folder.parent / 'sauvegardes'

    def crystals_folder(self):
        return self.base_folder.parent / 'cristaux'

    def ends(self):
        from .paillasse import LiveEnd
        return [LiveEnd(self)] + (list(self.bench.panels) if getattr(self, 'bench', None) is not None else [])

    def save_states(self, kind):
        """« Garder les 5 dernières minutes » ('5min') or « Tout sauvegarder » ('tout'): this world and every dish."""
        from .paillasse import Saving
        s = Saving(self.ends(), self.saves_folder(), kind, lambda text: setattr(self, '_note', text), self)
        self._savings = getattr(self, '_savings', []) + [s]
        self._note = tr('lab.vivant.ecriture_dans', 'Écriture dans {folder}…').format(folder=s.folder)
        return s

    def show_sterilization(self):
        from .paillasse import LiveEnd
        d = self.show_bench(show=False).show_sterilization([LiveEnd(self)])
        d.finished.connect(lambda _: self.params.fill_crystals() if getattr(self, 'params', None) else None)
        return d

    def show_contamination(self):
        from .paillasse import LiveEnd
        return self.show_bench(show=False).show_contamination([LiveEnd(self)])

    def copy_region(self, side=chambres.REGION):
        """A cube of the world around the cuts' point, copied into a new dish on the bench; the world goes on."""
        job = self.stepper.ask(chambres.do_region(list(self.point), side, f'{self.name} · région'), 'copie')
        self._note = tr('lab.vivant.copie_d_une_region_demandee', 'Copie d\'une région demandée…')

        def ready():
            if not job.done:
                if self.stepper.isRunning():
                    QTimer.singleShot(150, ready)
                return
            dish = (job.result or {}).get('boite')
            if job.error or dish is None:
                self._note = tr('lab.vivant.rien_a_copier_ici', 'Rien à copier ici{v}.').format(v=' : ' + job.error if job.error else '')
                return
            try:
                boite.side_for(dish)
            except ValueError as e:
                self._note = tr('lab.vivant.copie_impossible', 'Copie impossible : {e}').format(e=e)
                return
            panel = self.show_bench().add(dish, 'nu', 'sans')
            self._note = tr('lab.vivant.region_copiee_cases_regles', 'Région copiée : {cases} cases, {len} règles').format(cases=dish['source']['cases'], len=len(dish['P'])) if panel else tr('lab.vivant.la_paillasse_est_pleine', 'La paillasse est pleine.')
        QTimer.singleShot(100, ready)
        return job

    def to_dish(self):
        """The body at the cuts' point (else the largest one) goes into a Petri dish on the bench; the world goes on."""
        self.stepper.dish_asks.append(list(self.point))
        self._note = tr('lab.vivant.mise_en_boite_demandee', 'Mise en boîte demandée…')
        QTimer.singleShot(100, self._dish_ready)

    def _dish_ready(self):
        s = self.stepper
        if not s.dishes:
            if s.dish_asks and s.isRunning():                # still waiting for the end of a step
                QTimer.singleShot(150, self._dish_ready)
            return
        dish = s.dishes.pop(0)
        if dish is None:
            self._note = tr('lab.vivant.pas_de_corps_a_mettre_en_boite_dans_ce_m', 'Pas de corps à mettre en boîte dans ce monde.')
        elif isinstance(dish, str):
            self._note = 'Mise en boîte impossible : ' + dish
        else:
            try:
                boite.side_for(dish)
            except ValueError as e:
                self._note = tr('lab.vivant.mise_en_boite_impossible', 'Mise en boîte impossible : {e}').format(e=e)
                return
            ex, terrain = self.settings.get('echanges'), self.settings.get('terrain')
            panel = self.show_bench().add(dish, 'complet' if terrain else 'nu', 'pauvre' if ex is not None else 'sans')
            self._note = (tr('lab.vivant.mise_en_boite_cases', '{nom} mise en boîte ({cases} cases)').format(nom=dish['nom'], cases=dish['source']['cases']) if panel
                          else tr('lab.vivant.la_paillasse_est_pleine_retire_une_boite', 'La paillasse est pleine : retire une boîte d\'abord.'))

    def plant(self, entry):
        """Plant a banked species where the cuts cross (between two steps)."""
        self.stepper.plants.append((entry, list(self.point)))
        self._note = tr('lab.vivant.plantee_au_point_des_coupes', '{nom} plantée au point des coupes').format(nom=entry['nom'])

    def world_from_bank(self, entries):
        """A new world with the physics of the first species chosen, and every chosen species as a founder."""
        if not entries:
            return
        first = entries[0]
        seed = int(time.time() * 1000) % (2 ** 31)
        settings = U.from_json(dict(first['physique'], P=[e['P'] for e in entries], Q=[e['Q'] for e in entries], seed=seed,
                                    origines=[dict(nom=e['nom'], genre=e['genre'], epithete=e['epithete'],
                                                   banque=Path(e['fichier']).name) for e in entries]))
        self.name = 'Banque · ' + ' + '.join(e['nom'] for e in entries)[:80]
        self.settings = settings
        self.start()

    def add_others(self, kind):
        """Bays life, Chan's creatures or amino acids into the running world."""
        self.stepper.eco_adds.append(kind)

    def show_glider_search(self):
        from .planeurs import PlaneurSearch
        if getattr(self, 'glider_search', None) is None:
            self.glider_search = PlaneurSearch()
        from .onglets import show as on_desk
        return on_desk(self.glider_search, self.glider_search.windowTitle(), 'moitie')

    def show_motif_bank(self):
        """The organites kept by every recorded world (key O)."""
        from .banque_motifs import MotifBank
        if getattr(self, 'motif_bank', None) is None:
            self.motif_bank = MotifBank(self.base_folder)
        else:
            self.motif_bank.reload()
        from .onglets import show as on_desk
        return on_desk(self.motif_bank, self.motif_bank.windowTitle(), 'moitie')

    def show_library(self):
        """The species of every saved world, to browse (key B)."""
        from .bibliotheque import Bibliotheque
        if getattr(self, 'library', None) is None:
            self.library = Bibliotheque(self.base_folder, self.bank_folder())
        else:
            self.library.reload()
        from .onglets import show as on_desk
        return on_desk(self.library, self.library.windowTitle(), 'moitie')

    follow = True

    def locate(self, rule, follow=True):
        """Locate a species (its rule; None: stop): in the 3D view only it stands out, the cuts go through its densest
        cell and follow it, and the pipette takes it rather than the densest matter (1.22.0)."""
        self.stepper.focus = None if rule is None else [int(rule)]
        self.stepper.located = None
        self.follow = bool(follow)
        self._seen = -1

    def set_point(self, pt):
        """Every cut now goes through this cell."""
        self.point = [float(v) % side for v, side in zip(pt, self.world_shape())]
        self._seen = -1

    def move_point(self, axis, step):
        self.point[axis] = (self.point[axis] + step) % self.world_shape()[axis]
        self._seen = -1

    def set_cuts(self, on):
        """Show the three cut panels beside the 3D view, or the 3D view alone."""
        for panel in self.cuts:
            panel.setVisible(bool(on))
        self._seen = -1
        if getattr(self, 'params', None):
            self.params.cuts.setChecked(bool(on))

    def set_show(self, show):
        """What the colour shows: species, channels, energy or movement. Opacity stays the matter."""
        self.colour_mode = self.stepper.show = show
        if getattr(self, 'params', None):
            self.params.colour_by.setCurrentIndex(SHOWS.index(show) if show in SHOWS else 0)

    def set_arrows(self, on):
        """Arrows on the flat cuts: where the matter of each place is going (the longest arrow is the fastest)."""
        for panel in self.cuts:
            panel.arrows = bool(on)
        self._seen = -1
        if getattr(self, 'params', None):
            self.params.arrows.setChecked(bool(on))

    def set_smooth_cuts(self, on):
        for panel in self.cuts:
            panel.smooth = bool(on)
            panel.update()
        if getattr(self, 'params', None):
            self.params.smooth.setChecked(bool(on))

    def set_view_mode(self, mode):
        """1: lit surfaces; 0: see-through fog. The world itself does not change."""
        if isinstance(self.view, Volume):
            self.view.mode = int(mode)
            self.view.update()
            if getattr(self, 'params', None):
                self.params.look.setCurrentIndex(int(mode))

    def set_recording(self, on):
        self.recording = self.stepper.want_carnet = bool(on)

    def current_folder(self):
        c = self.stepper.carnet
        folder = c.folder if c else self.base_folder
        return folder if folder.exists() else folder.parent if folder.parent.exists() else Path.home()

    def _no_gl(self, why):
        """No OpenGL 3.3: fall back to the processor view, and say so."""
        old = self.view
        self.view = CpuVolume(self)
        self.layout().replaceWidget(old, self.view)
        old.hide()
        self._note = tr('lab.vivant.carte_graphique_non_utilisable_vue_de_se', 'Carte graphique non utilisable : vue de secours.')
        self._seen = -1

    # ---------- the display
    def _rims(self):
        """Where the three flat cuts pass, for the 3D view: the point in the texture's axis order, and each axis's
        colour as the cut views draw it (X, Y, Z). None when the cuts are hidden."""
        if not self.cuts or not self.cuts[0].isVisible() or self.point is None:
            return None
        shape = self.world_shape()
        shown = {panel.kind for panel in self.cuts}
        p = [float(np.floor(v + .5) % n) + .5 if 'XYZ'[i] in shown else -1e4
             for i, (v, n) in enumerate(zip(self.point, shape))]
        if max(p) < 0:
            return None
        order = (1, 0, 2) if standing(self.settings) else (2, 1, 0)      # texture x, y, z -> world axes
        rgb = lambda k: tuple(int(TINT[k][i:i + 2], 16) / 255 for i in (1, 3, 5))
        return tuple(p[a] for a in order), tuple(rgb('XYZ'[a]) for a in order)

    def tick(self):
        s = self.stepper
        if isinstance(self.view, Volume) and self.rotate:
            self.view.cam.az += .0016
            self.view.update()
        if isinstance(self.view, Volume):                       # the cuts outlined on the 3D box, each in its colour (1.22.0)
            rims = self._rims()
            if rims != self.view.rims:
                self.view.rims = rims
                self.view.update()
        if s.serial != self._seen and s.frame is not None:
            self._seen = s.serial
            self.view.set_volume(np.ascontiguousarray(np.moveaxis(s.frame, 2, 0)) if standing(self.settings) else s.frame)
            while s.carnet and s.to_view:                       # each confirmed division: its 3D view too
                number = s.to_view.pop(0)
                self._grab(s.carnet.division_view_path(number))
                self._note = tr('lab.vivant.e_division_confirmee_images_dans', '{number}e division confirmée : images dans {v}').format(number=number, v=s.carnet.folder / "divisions")
            if s.focus and s.located and self.follow:          # the cuts follow the located species (1.22.0)
                self.point = list(s.located.get('view_point', s.located['point']))
            if self.cuts[0].isVisible():
                for panel in self.cuts:
                    panel.show_frame(s.frame, self.point, s.flow)
            self._draws += 1
            self.overlay.update()
            if self.film is not None and s.film_hold:           # one picture of the film, then the world goes on
                self.film.add(self.film_picture())
                s.film_hold = False
            t = s.facts.get('tick', 0)
            early = 1 <= t <= self.first_steps and t > self._pictured             # the first steps, each one
            later = t - self._pictured >= self.picture_every and time.time() - self._last_picture >= self.picture_gap
            if s.carnet and (early or later):                   # a fast world is held to one picture per `picture_gap` seconds
                self._pictured, self._last_picture = t, time.time()
                self._grab(s.carnet.image_path(t))
        self.text.setText(self.status())
        self.text.setVisible(self.film is None or not self.film_clean)   # while filming: nothing over the view
        g = self.view.geometry()
        self.overlay.setGeometry(g)
        self.text.setFixedWidth(max(200, g.width() - 28))
        self.text.adjustSize()
        self.text.move(g.x() + 14, g.y() + g.height() - self.text.height() - 14)
        if self.params.isVisible() and self._draws % 5 == 0:
            self.params.refresh()

    def picture_cost(self):
        v = self.view
        if not isinstance(v, Volume) or v.draw_ms is None:
            return ''
        return tr('lab.vivant.image_ms_sur_la_carte_graphique_calculee', "Image : {draw_ms:.0f} ms sur la carte graphique, calculée à {v:.0f} % de la taille de l'écran.").format(draw_ms=v.draw_ms, v=v.scale * 100)

    def status(self):
        s = self.stepper
        if s.error:
            return tr('lab.vivant.le_monde_s_est_arrete_sur_une_erreur', 'Le monde s\'est arrêté sur une erreur : ') + s.error
        f = s.facts
        speed = tr('lab.vivant.pas_par_seconde_2', '{v:.1f} pas par seconde').format(v=1000 / s.ms) if s.ms else tr('lab.vivant.demarrage', 'démarrage')
        line = (tr('lab.vivant.pas_regles_portent_chacune_plus_de_1_de', '{name} · {size_text} · pas {get} · {speed} · {get2} règles portent chacune plus de 1 % de la matière, sur {get3} apparues · {get4} corps · {v} · {get5} fusions · tout conservé à {get6:.0e} près').format(name=self.name, size_text=self.size_text(), get=f.get("tick", 0), speed=speed, get2=f.get("living", 0), get3=f.get("rules", 0), get4=f.get("bodies", "?"), v=screen_divisions(f), get5=f.get("fusions", 0), get6=f.get("drift", 0))
                + (tr('lab.vivant.en_pause', ' · EN PAUSE') if s.paused else '') + (tr('lab.vivant.enregistre', ' · enregistré') if s.carnet else tr('lab.vivant.non_enregistre', ' · non enregistré'))
                + (f' · {self._note}' if self._note else ''))
        if f.get('crispr'):
            line += ' · ' + screen_crispr(f)
        if f.get('light'):
            line += tr('lab.vivant.lumiere_entree_chaleur_sortie_2', ' · lumière entrée {v:.1f}, chaleur sortie {v2:.1f}').format(v=f['light'][0], v2=f['light'][1])
        if f.get('fungi'):
            line += tr('lab.vivant.champignons_actifs_2', ' · champignons actifs')
        if f.get('champignon'):
            c = f['champignon']
            line += ' · ' + tr('lab.vivant.champignon_ligne', 'champignons {n} (mûrs {m}), mycélium {my:.0f}, spores dans l’air {sa}, posées {sp}').format(
                n=c['champignons'], m=c['murs'], my=c['mycelium'], sa=c['spores_air'], sp=c['spores_posees'])
        if f.get('lois'):
            line += ' · ' + tr('lab.vivant.lois_part', 'lois') + ' ' + ', '.join(f'{n} {x:.0%}' for n, (_, x) in zip(LAW_NAMES, f['lois']))
        line += ' · ' + label_tr('vues', s.show, SHOW_LABELS.get(s.show, s.show))
        if not self.full_help:
            return line + tr('lab.vivant.h_aide', ' · H : aide')
        return line + '\n' + HELP + tr('lab.vivant.couleur_la_regle_que_porte_la_matiere_ri', '\nCouleur = la règle que porte la matière. Rien ici n\'est déclaré vivant.')

    def _grab(self, path):
        if path is None:
            return None
        return path if self.picture().save(str(path)) else None

    def picture(self):
        """What the window shows: the 3D view drawn sharp, and the three cuts beside it when they are shown."""
        img = self.view.sharp_picture() if isinstance(self.view, Volume) else self.view.grab().toImage()
        if not self.cuts[0].isVisible():
            return img
        w, h = img.width(), img.height()
        out = QImage(2 * w, 2 * h, QImage.Format.Format_RGB32)
        out.fill(QColor('#0b0c12'))
        q = QPainter(out)
        q.drawImage(0, 0, img)
        for panel, (x, y) in zip(self.cuts, ((w, 0), (0, h), (w, h))):
            pix = panel.grab().scaled(w, h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            q.drawPixmap(x + (w - pix.width()) // 2, y + (h - pix.height()) // 2, pix)
        q.end()
        return out

    def save_picture(self, folder=None):
        """A picture now: in this world's folder when it is recorded, else in the Pictures folder."""
        c = self.stepper.carnet
        if folder is None and c:
            path = c.image_path(self.stepper.facts.get('tick', 0), 'demande')
        else:
            folder = folder or QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation) or str(Path.home())
            path = free_path(folder, 'monde_vivant')
        done = self._grab(path)
        self._note = tr('lab.vivant.image_enregistree', 'Image enregistrée : {done}').format(done=done) if done else tr('lab.vivant.image_non_enregistree', 'Image non enregistrée')
        return done

    def keyPressEvent(self, e):
        k = e.key()
        if k == Qt.Key.Key_Escape:
            self.close()
        elif k in (Qt.Key.Key_F, Qt.Key.Key_F11):
            self.showNormal() if self.isFullScreen() else self.showFullScreen()
        elif k == Qt.Key.Key_Space:
            self.toggle_pause()
        elif k == Qt.Key.Key_P:
            self.params.hide() if self.params.isVisible() else self.show_parameters()
        elif k == Qt.Key.Key_N:
            self.new_random()
        elif Qt.Key.Key_1 <= k <= Qt.Key.Key_9 and k - Qt.Key.Key_1 < len(self.presets):
            self.use_preset(k - Qt.Key.Key_1)
        elif k == Qt.Key.Key_Up:
            self.resize_world(1)
        elif k == Qt.Key.Key_Down:
            self.resize_world(-1)
        elif k in (Qt.Key.Key_Plus, Qt.Key.Key_Equal, Qt.Key.Key_Minus):
            self.set_level(np.clip(self.level * (1.25 if k == Qt.Key.Key_Minus else .8), .15, 6.))
        elif k == Qt.Key.Key_R:
            self.rotate = not self.rotate
        elif k == Qt.Key.Key_E:
            self.to_dish()
        elif k == Qt.Key.Key_K:
            self.toggle_film()
        elif k == Qt.Key.Key_T:
            self.set_arrows3d(not self.arrows3d)
        elif k == Qt.Key.Key_D:
            modes = ('auto', 'grille', 'verticale')
            self.set_layout(modes[(modes.index(self.layout_mode) + 1) % 3])
        elif k == Qt.Key.Key_A:
            self.set_arrows(not self.cuts[0].arrows)
        elif k == Qt.Key.Key_M:
            self.set_show(SHOWS[(SHOWS.index(self.stepper.show) + 1) % len(SHOWS)] if self.stepper.show in SHOWS else SHOWS[0])
        elif k == Qt.Key.Key_L:
            self.set_smooth_cuts(not self.cuts[0].smooth)
        elif k == Qt.Key.Key_B:
            self.show_library()
        elif k == Qt.Key.Key_O:
            self.show_motif_bank()
        elif k == Qt.Key.Key_G:
            self.set_cuts(not self.cuts[0].isVisible())
        elif k == Qt.Key.Key_C:
            self.set_centring(not self.stepper.centre)
        elif k == Qt.Key.Key_V:
            self.set_view_mode(0 if getattr(self.view, 'mode', 0) else 1)
        elif k == Qt.Key.Key_H:
            self.full_help = not self.full_help
        elif k == Qt.Key.Key_S:
            self.save_picture()
        else:
            super().keyPressEvent(e)

    def closeEvent(self, e):
        self.timer.stop()
        self.stop_film()
        self.halt()
        if getattr(self, 'bench', None) is not None:
            self.bench.close()                             # the dishes stop and write their summaries
        super().closeEvent(e)
