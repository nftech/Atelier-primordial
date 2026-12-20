"""Quests (1.25.12): the kits, one by one, as small try-and-see studies, with XP and a log that can become crowd points.

Seb: « launch all the kits one by one as quests with xp … make me try random seeds on kits and write notes or tick
what you saw, how many, how long, when, with add-one and text buttons, after using a kit, to log progress as crowd
points ». A quest is one question asked of one kit. « Launch » opens the kit on the desk with something drawn at
random (a glider, a seed, a set of rules, the live world), and starts it when it can. After looking, the log: ticks
for what you saw, counters with + for how many, the step it happened at and how long it lasted, a note. « Log it »
writes one line to <data folder>/quetes/journal.jsonl (the quest, what was drawn, the kit's own settings, what you
ticked, counted and wrote, the version, the time) and gives XP. Nothing leaves the computer unless you press « Send
my log to the lab… », which opens GitHub with the log written out: you read it, then you send it, or not.

Three kinds of quest per kit (Seb: « some are easy, each also have a third: discovery mode, experimental, just the
model but anything of higher scale »): ★ easy (try it), ★★ study (a question asked more closely), ★★★ discovery (no
fixed question: the kit as it is, at a larger scale — a bigger world, longer runs, more seeds — note anything strange).
XP (PROPOSALS): 10, 15 or 20 a logged quest (easy, study, discovery), 10 more the first time for that quest, 1 a tick
(5 at most), 5 for a counter given, 5 for a note of 30 characters or more. Levels on an easy log scale (« easier »):
each needs about 1.5 times the XP of the one before — 10, 25, 48, 81, 132, 208, 322… — with no last level.
Making room (Seb: « offer to clean and pause any live world for speed … ergonomics, once »): asked once, at the first
launch, then remembered (the box « ⚡ Make room » changes it). When a quest starts it pauses the live world (unless the
quest needs it), the dishes and the other kits' runs, and closes the tabs of the kits that are not running (what they
did is in your data folder).
The questline (1.26.0, Seb: « make the questline with achievements »): the quests are grouped in CHAPTERS, which
open one after the other: a chapter opens once one quest of the chapter before it is logged (a chapter whose kits are
not in this download is skipped). A kit's discovery opens once one other quest of that kit is logged. « Free mode »
opens everything. ACHIEVEMENTS are read from the journal (nothing else is kept, but the sendings): each gives its XP
once, the level counts them. A kit can bring its own quests: a list QUETES in its module, each a dict with id, titre,
question, voir [(key, text)], compter [(key, text)], hasard ('planeur', 'monde', 'recette', 'essai') and niveau
('facile', 'etude').
What you see is an observation of one run, not a result: the crowd's many runs, put together, are what may say
something. Nothing here is declared alive.
"""
import datetime
import json
import random
import urllib.parse
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (QCheckBox, QGridLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPlainTextEdit,
                               QProgressBar, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget)

from .banc_kit import L

GROWTH, FIRST = 1.5, 10.      # PROPOSALS: the XP of each level is GROWTH times the last; the first level-up at FIRST XP
TIERS = dict(facile=(10, '★', L('facile', 'easy')), etude=(15, '★★', L('étude', 'study')), decouverte=(20, '★★★', L('découverte', 'discovery')))
GH = 'https://github.com/nftech/Atelier-primordial'
COMMON = [('rien', L('rien de notable', 'nothing worth noting')), ('surprise', L('quelque chose d’inattendu', 'something unexpected')),
          ('bug', L('un problème de l’outil (pas du monde)', 'a problem of the tool (not of the world)'))]


def q(ident, kit, title, question, ticks, counts=(), draw='planeur', preset=None, tier='facile'):
    return dict(id=ident, kit=kit, titre=title, question=question, voir=list(ticks), compter=list(counts), hasard=draw, preset=preset, niveau=tier)


QUESTS = [
    q('miroirs-1', 'miroirs', L('Face à son miroir', 'Facing its mirror'),
      L('Un planeur tiré au hasard rencontre son image dans un miroir. Que se passe-t-il ?', 'A glider drawn at random meets its mirror image. What happens?'),
      [('passent', L('ils se croisent', 'they pass')), ('fusion', L('ils fusionnent', 'they merge')), ('un_meurt', L('l’un disparaît', 'one disappears')),
       ('nouvelle', L('une forme nouvelle', 'a new shape')), ('ensemble', L('ils repartent ensemble', 'they leave together'))],
      [('corps', L('corps à la fin', 'bodies at the end'))]),
    q('miroirs-2', 'miroirs', L('Pipette intelligente', 'Smart pipette'),
      L('Mélangez le planeur tiré avec un autre (le second choix du kit). Quelle règle gagne ?', 'Mix the glider drawn with another (the kit\'s second choice). Which rule wins?'),
      [('hote', L('la règle de l’hôte gagne', 'the host\'s rule wins')), ('invite', L('la règle de l’invité gagne', 'the guest\'s rule wins')),
       ('cohabitent', L('elles cohabitent', 'they live side by side')), ('melange', L('un corps mêlé voyage', 'a mixed body travels'))], tier='etude'),
    q('vitesse-1', 'vitesse', L('Vitesse et chemin', 'Speed and path'),
      L('Quelle sorte de chemin prend le planeur tiré ?', 'What kind of path does the glider drawn take?'),
      [('droit', L('tout droit', 'straight')), ('courbe', L('en courbe', 'curving')), ('spirale', L('en spirale', 'spiralling')),
       ('arret', L('il s’arrête', 'it stops'))], [('vitesse10', L('vitesse × 10 (cases / 100 pas)', 'speed × 10 (cells / 100 steps)'))]),
    q('bruit-1', 'bruit', L('Le secouer', 'Shake it'),
      L('Secoué par du bruit, le planeur va-t-il plus vite, pareil, ou casse-t-il ?', 'Shaken by noise, does the glider go faster, the same, or break?'),
      [('plus_vite', L('plus vite', 'faster')), ('pareil', L('pareil', 'the same')), ('moins_vite', L('moins vite', 'slower')),
       ('casse', L('il casse', 'it breaks'))]),
    q('corps_vivant-1', 'corps_vivant', L('Les corps du monde vivant', 'Bodies of the live world'),
      L('Dans le monde vivant tel qu’il tourne : des corps creux, à membrane, avec des pièces dedans ?', 'In the live world as it runs: hollow bodies, with a membrane, with pieces inside?'),
      [('creux', L('des corps creux', 'hollow bodies')), ('membrane', L('des membranes', 'membranes')), ('pieces', L('des pièces enfermées', 'enclosed pieces'))],
      [('corps', L('corps', 'bodies')), ('membranes', L('corps à membrane', 'bodies with a membrane'))], draw='monde'),
    q('corps_vivant-2', 'corps_vivant', L('Les vésicules de la Lagune', 'The vesicles of Lagune'),
      L('Lancez la Lagune, attendez le pas 450 ou plus : de petits corps à membrane apparaissent-ils ?', 'Run Lagune, wait for step 450 or more: do small bodies with a membrane appear?'),
      [('petits_membrane', L('de petits corps à membrane', 'small bodies with a membrane')), ('pieces', L('des pièces enfermées dans de gros corps', 'enclosed pieces in large bodies'))],
      [('membranes', L('corps à membrane', 'bodies with a membrane'))], draw='monde', preset='Lagune', tier='etude'),
    q('vesicule-1', 'vesicule', L('Attraper une vésicule', 'Catch a vesicle'),
      L('Envoyez une vésicule candidate seule dans une boîte. Que devient-elle ?', 'Send a candidate vesicle alone to a dish. What becomes of it?'),
      [('garde', L('elle garde sa membrane', 'it keeps its membrane')), ('divise', L('elle se divise', 'it splits')), ('dissout', L('elle se dissout', 'it dissolves')),
       ('pieces', L('ses pièces restent dedans', 'its pieces stay inside'))], [('pas_tenus', L('pas tenus', 'steps held'))], draw='monde'),
    q('vesicule-2', 'vesicule', L('Une vésicule de la Lagune', 'A vesicle of Lagune'),
      L('Dans la Lagune après le pas 450, attrapez un petit corps à membrane et suivez-le.', 'In Lagune after step 450, catch a small body with a membrane and follow it.'),
      [('garde', L('elle garde sa membrane', 'it keeps its membrane')), ('divise', L('elle se divise', 'it splits')), ('dissout', L('elle se dissout', 'it dissolves'))],
      [('pas_tenus', L('pas tenus', 'steps held'))], draw='monde', preset='Lagune', tier='etude'),
    q('echelle-1', 'echelle', L('Monter l’échelle', 'Climb the ladder'),
      L('La même recette, de plus en plus grande : quelque chose apparaît-il avec la taille ?', 'The same recipe, larger and larger: does something appear with size?'),
      [('nouveau', L('quelque chose de nouveau en grand', 'something new at the larger sizes')), ('pareil', L('pareil à toutes les tailles', 'the same at every size'))],
      draw='recette', tier='etude'),
    q('dessin-1', 'dessin', L('Le dessin sous d’autres lois', 'The drawing under other laws'),
      L('Votre dessin (contour, treillis, pièce) sous des règles tirées au hasard : que garde-t-il ?', 'Your drawing (outline, lattice, piece) under rules drawn at random: what does it keep?'),
      [('contour', L('le contour tient', 'the outline holds')), ('treillis', L('le treillis se fond', 'the lattice melts')),
       ('piece', L('la pièce sort', 'the piece gets out')), ('membrane', L('une membrane reste', 'a membrane stays'))], draw='recette'),
    q('rencontres-1', 'rencontres', L('Une petite table', 'A small table'),
      L('Trois planeurs tirés, les quatre rencontres : quels mots reviennent ?', 'Three gliders drawn, the four meetings: which words come back?'),
      [('fusion', L('des fusions', 'mergers')), ('nouvelle', L('une nouvelle sorte', 'a new kind')), ('devie', L('des déviés', 'deflections')),
       ('passent', L('ils se croisent', 'they pass'))], [('cases', L('cases remplies', 'cells filled'))], draw='planeurs3', tier='etude'),
    q('fondu-1', 'fondu', L('Fondu vers la boule', 'Blend to a ball'),
      L('Mêlé à une boule, où le planeur tiré cesse-t-il de voyager ?', 'Mixed with a ball, where does the glider drawn stop travelling?'),
      [('toujours', L('il voyage à tous les mélanges', 'it travels at every blend')), ('bascule', L('il bascule quelque part', 'it tips somewhere'))],
      [('lambda100', L('λ de la bascule × 100', 'λ where it tips × 100'))], tier='etude'),
    q('naissance-1', 'naissance', L('Chronométrer une naissance', 'Time a birth'),
      L('De sa boule à son voyage : en combien de pas ?', 'From its ball to its travel: how many steps?'),
      [('decolle', L('il décolle', 'it takes off')), ('jamais', L('il ne décolle pas', 'it does not take off'))], [('decollage', L('pas du décollage', 'step of take-off'))]),
    q('invite-1', 'invite', L('Seul chez un autre', 'Alone at another\'s'),
      L('Le planeur tiré, seul dans le monde des autres : voyage-t-il encore, tourne-t-il ?', 'The glider drawn, alone in the others\' worlds: does it still travel, does it turn?'),
      [('voyage', L('il voyage encore', 'it still travels')), ('demi_tour', L('il fait demi-tour', 'it turns round')), ('arret', L('il s’arrête', 'it stops'))], tier='etude'),
    q('temoin-1', 'temoin', L('Plus que du bruit ?', 'More than noise?'),
      L('Les pièces enfermées du monde vivant dépassent-elles le bruit ?', 'Do the live world\'s enclosed pieces exceed noise?'),
      [('pieces', L('les pièces ressortent', 'the pieces stand out')), ('membranes', L('les membranes ressortent', 'the membranes stand out'))], draw='monde'),
    q('temoin-2', 'temoin', L('La Lagune contre le bruit', 'Lagune against noise'),
      L('La Lagune après le pas 450 : ses membranes ressortent-elles du bruit ?', 'Lagune after step 450: do its membranes stand out from noise?'),
      [('pieces', L('les pièces ressortent', 'the pieces stand out')), ('membranes', L('les membranes ressortent', 'the membranes stand out'))], draw='monde', preset='Lagune', tier='etude'),
    q('pouls-1', 'pouls', L('Son pouls', 'Its heartbeat'),
      L('Le planeur tiré bat-il régulièrement ? À quelle période ?', 'Does the glider drawn beat regularly? With what period?'),
      [('regulier', L('régulier', 'regular')), ('irregulier', L('irrégulier', 'irregular'))], [('periode', L('période (pas)', 'period (steps)'))]),
    q('coup_de_pouce-1', 'coup_de_pouce', L('Le coup de pouce', 'The nudge'),
      L('Sa boule ronde ne part pas. La plus petite poussée qui la fait partir ? Et vers où ?', 'Its round ball does not take off. The smallest nudge that does? And which way?'),
      [('suit', L('elle part du côté poussé', 'it goes the way pushed')), ('contre', L('elle part à l’opposé', 'it goes the other way')),
       ('reste', L('elle ne part pas', 'it does not take off'))]),
    q('blessure-1', 'blessure', L('Blessure', 'Wound'),
      L('Coupé devant, derrière, sur le côté : où guérit-il ?', 'Cut at the front, the back, the side: where does it heal?'),
      [('avant', L('guérit coupé devant', 'heals cut at the front')), ('arriere', L('guérit coupé derrière', 'heals cut at the back')),
       ('cote', L('guérit coupé sur le côté', 'heals cut on the side'))]),
    q('masse-1', 'masse', L('Limites de masse', 'Mass limits'),
      L('Moins ou plus de matière : sur quelle plage voyage-t-il ?', 'Less or more matter: over what range does it travel?'),
      [('leger', L('il voyage plus léger', 'it travels lighter')), ('lourd', L('il voyage plus lourd', 'it travels heavier')), ('divise', L('il se divise', 'it splits'))]),
    q('lignee-1', 'lignee', L('Une lignée', 'A family'),
      L('Suivez une boîte : se divise-t-elle ? Combien de filles, de générations ?', 'Follow a dish: does it split? How many daughters, generations?'),
      [('divise', L('elle se divise', 'it splits'))], [('filles', L('filles', 'daughters')), ('generations', L('générations', 'generations'))], draw='monde'),
    q('gaz-1', 'gaz', L('Une foule de planeurs', 'A crowd of gliders'),
      L('Beaucoup de copies du planeur tiré : à partir de combien fusionnent-ils ?', 'Many copies of the glider drawn: from how many do they merge?'),
      [('fusionnent', L('ils fusionnent', 'they merge')), ('passent', L('ils se croisent', 'they pass'))], [('a_partir', L('à partir de … planeurs', 'from … gliders'))]),
    q('confirmer-1', 'confirmer', L('Confirmer une piste', 'Confirm a lead'),
      L('Un de vos essais refait à dt/2 et en grille fine : tient-il ?', 'One of your runs again at dt/2 and on the finer grid: does it hold?'),
      [('tient', L('ça tient', 'it holds')), ('temps', L('ça vient du pas de temps', 'it comes from the time step')),
       ('espace', L('ça vient de la grille', 'it comes from the grid'))], draw='essai', tier='etude'),
]

CHAPTERS = [   # (id, title, what it is about, its kits): the order of the questline
    ('premiers_pas', L('Premiers pas', 'First steps'), L('Un planeur, sa vitesse, sa naissance, son pouls.', 'A glider, its speed, its birth, its heartbeat.'),
     ('vitesse', 'naissance', 'pouls', 'bruit')),
    ('rencontres', L('Rencontres', 'Meetings'), L('Deux planeurs, ou beaucoup : ce qui se passe quand ils se croisent.', 'Two gliders, or many: what happens when they meet.'),
     ('miroirs', 'rencontres', 'invite', 'gaz')),
    ('corps', L('Corps et vésicules', 'Bodies and vesicles'), L('Le monde vivant, ses corps, ce qu’il y a dedans.', 'The live world, its bodies, what is inside them.'),
     ('corps_vivant', 'vesicule', 'temoin', 'lignee')),
    ('epreuves', L('À l’épreuve', 'Put to the test'), L('Blesser, alléger, pousser, mélanger : ce qui tient.', 'Wound, lighten, push, blend: what holds.'),
     ('blessure', 'masse', 'coup_de_pouce', 'fondu')),
    ('echelles', L('Échelles', 'Scales'), L('Plus grand, d’autres lois, votre dessin.', 'Larger, other laws, your drawing.'), ('echelle', 'dessin')),
    ('confirmer', L('Confirmer', 'Confirm'), L('Refaire une piste à dt/2 et en grille fine.', 'Run a lead again at dt/2 and on a finer grid.'), ('confirmer',)),
]
OTHERS = ('autres', L('Autres kits', 'Other kits'), L('Les kits ajoutés après la quête.', 'The kits added after the questline.'), ())

DISCOVERY_TICKS = [('jamais_vu', L('quelque chose que je n’avais jamais vu', 'something I had never seen')),
                   ('seulement_grand', L('seulement en grand (pas en petit)', 'only at the larger scale (not in small)')),
                   ('revu', L('revu avec une autre graine', 'seen again with another seed')),
                   ('a_suivre', L('à suivre de près (une piste)', 'worth following closely (a lead)'))]
DISCOVERY_COUNTS = [('cote', L('côté du monde utilisé', 'side of the world used')), ('graines', L('graines essayées', 'seeds tried'))]


def discovery(kit):
    """The third quest of a kit: no fixed question, the kit at a larger scale."""
    from .prises import kits
    m = kits().get(kit)
    name = m.TOOL['nom'] if m is not None else kit
    sock = m.TOOL.get('prise') if m is not None else 'planeur'
    draw = dict(planeur='planeur', monde='monde', recette='recette', essai='essai').get(sock, 'planeur')
    return q(f'{kit}-decouverte', kit, L(f'Découverte : {name}', f'Discovery: {name}'),
             L('Mode découverte, expérimental : le kit tel qu’il est, mais en plus grand (un monde plus grand, plus de pas, '
               'plus de graines). Pas de question fixée : notez tout ce qui est étrange.',
               'Discovery mode, experimental: the kit as it is, but larger (a bigger world, more steps, more seeds). '
               'No fixed question: note anything strange.'),
             DISCOVERY_TICKS, DISCOVERY_COUNTS, draw=draw, tier='decouverte')


def chapter_of(kit):
    for c in CHAPTERS:
        if kit in c[3]:
            return c[0]
    return OTHERS[0]


def kit_quests(module, kit):
    """The quests a kit brings itself (its QUETES), made whole; bad ones are left out."""
    out = []
    for d in getattr(module, 'QUETES', None) or []:
        try:
            out.append(q(f"{kit}-{d['id']}", kit, d['titre'], d['question'], [tuple(x) for x in d.get('voir', [])], [tuple(x) for x in d.get('compter', [])],
                         d.get('hasard', 'planeur'), d.get('preset'), d.get('niveau', 'facile') if d.get('niveau') in ('facile', 'etude') else 'facile'))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def all_quests():
    """The questline: chapter by chapter, kit by kit, easy then study then discovery; the quests a kit brings itself
    with that kit; a kit of the download that no chapter names goes to « Other kits », with its discovery at least."""
    from .prises import kits
    here = kits()
    out = []
    for ch in CHAPTERS + [OTHERS]:
        names = list(ch[3]) if ch is not OTHERS else [k for k in list(dict.fromkeys(x['kit'] for x in QUESTS)) + list(here)
                                                       if chapter_of(k) == OTHERS[0]]
        for k in dict.fromkeys(names):
            mine = [qd for qd in QUESTS if qd['kit'] == k] + (kit_quests(here[k], k) if k in here else [])
            mine = sorted(mine, key=lambda qd: list(TIERS).index(qd['niveau']))
            if k in here or mine:
                for qd in mine + [discovery(k)]:
                    out.append(dict(qd, chapitre=ch[0]))
    return out


def opened(quests, log, free=False):
    """{quest id: None when open, else the reason it is still closed}."""
    from .prises import kits
    here = kits()
    done = {e['quete'] for e in log}
    out = {}
    order = [c[0] for c in CHAPTERS + [OTHERS]]
    present = [c for c in order if any(qd['chapitre'] == c and qd['kit'] in here for qd in quests)]
    titles = {c[0]: c[1] for c in CHAPTERS + [OTHERS]}
    for qd in quests:
        why = None
        if not free:
            i = present.index(qd['chapitre']) if qd['chapitre'] in present else 0
            if i > 0 and qd['chapitre'] != OTHERS[0]:
                before = present[i - 1]
                if not any(x['id'] in done for x in quests if x['chapitre'] == before):
                    why = L(f's’ouvre après une quête de « {titles[before]} »', f'opens after one quest of « {titles[before]} »')
            if why is None and qd['niveau'] == 'decouverte':
                others = [x for x in quests if x['kit'] == qd['kit'] and x['niveau'] != 'decouverte']
                if others and not any(x['id'] in done for x in others):
                    why = L('s’ouvre après une autre quête de ce kit', 'opens after another quest of this kit')
        out[qd['id']] = why
    return out


def achievements(quests, log, sent=0):
    """[dict(id, titre, quoi, fait, n, sur, xp)] read from the journal (and how many times it was sent)."""
    done = {e['quete'] for e in log}
    kits_done = {e.get('kit') for e in log}
    kits_all = {qd['kit'] for qd in quests}
    disc = [e for e in log if e.get('niveau') == 'decouverte']
    notes = sum(len((e.get('note') or '').strip()) >= 30 for e in log)
    counts = sum(sum(1 for v in (e.get('compte') or {}).values() if v) for e in log)
    draws = {json.dumps(e.get('tire') or {}, sort_keys=True) for e in log if e.get('tire')}
    days = {(e.get('quand') or '')[:10] for e in log}
    lagune = [qd['id'] for qd in quests if qd.get('preset') == 'Lagune']
    unexpected = sum('surprise' in (e.get('vu') or []) for e in log)
    lead = any('a_suivre' in (e.get('vu') or []) for e in disc) and any(e.get('kit') == 'confirmer' for e in log)

    def a(ident, title, what, n, of, xp):
        return dict(id=ident, titre=title, quoi=what, n=min(n, of), sur=of, fait=n >= of, xp=xp)
    out = [a('premier_pas', L('Premier pas', 'First step'), L('Noter une première quête', 'Log a first quest'), len(log), 1, 10),
           a('cinq_kits', L('Touche-à-tout', 'Jack of all kits'), L('Des quêtes dans 5 kits', 'Quests in 5 kits'), len(kits_done), 5, 20),
           a('tous_les_kits', L('Tout l’atelier', 'The whole workshop'), L('Une quête dans chaque kit', 'A quest in every kit'), len(kits_done & kits_all), len(kits_all), 100),
           a('decouvreur', L('Découvreur', 'Discoverer'), L('3 quêtes de découverte', '3 discovery quests'), len(disc), 3, 30),
           a('explorateur', L('Explorateur', 'Explorer'), L('10 quêtes de découverte', '10 discovery quests'), len(disc), 10, 60),
           a('carnet', L('Le carnet', 'The notebook'), L('10 notes de 30 caractères ou plus', '10 notes of 30 characters or more'), notes, 10, 20),
           a('compteur', L('Compteur', 'Counter'), L('25 nombres donnés', '25 numbers given'), counts, 25, 15),
           a('graines', L('Semeur', 'Sower'), L('10 tirages différents', '10 different draws'), len(draws), 10, 20),
           a('lagune', L('La Lagune', 'Lagune'), L('Les quêtes de la Lagune', 'The quests of Lagune'), len([x for x in lagune if x in done]), max(len(lagune), 1), 25),
           a('inattendu', L('L’œil ouvert', 'Eyes open'), L('« Quelque chose d’inattendu » 3 fois', '« Something unexpected » 3 times'), unexpected, 3, 15),
           a('piste', L('De la découverte à la preuve', 'From discovery to proof'), L('Une piste notée en découverte, puis une quête « Confirmer »',
                                                                                       'A lead noted in a discovery, then a « Confirm » quest'), int(lead), 1, 40),
           a('fidele', L('Fidèle', 'Faithful'), L('Des quêtes sur 3 jours', 'Quests on 3 days'), len(days - {''}), 3, 20),
           a('foule', L('Point de foule', 'Crowd point'), L('Envoyer son journal au labo une fois', 'Send your log to the lab once'), sent, 1, 15)]
    for c in CHAPTERS:
        mine = [qd['id'] for qd in quests if qd['chapitre'] == c[0]]
        if mine:
            out.append(a(f'chapitre_{c[0]}', L(f'Chapitre : {c[1]}', f'Chapter: {c[1]}'), L('Chaque quête du chapitre, une fois', 'Every quest of the chapter, once'),
                         len([x for x in mine if x in done]), len(mine), 30))
    return out


def total_xp(quests, log, sent=0):
    """The quests' XP and the achievements'."""
    return sum(int(e.get('xp', 0)) for e in log) + sum(x['xp'] for x in achievements(quests, log, sent) if x['fait'])


def make_room(main, keep_kit=None, keep_live=False):
    """Pause what runs and close the idle kits' tabs, for a quest to run faster. Returns what was done (a list)."""
    done = []
    st = getattr(getattr(main, '_live', None), 'stepper', None)
    if st is not None and not keep_live and st.isRunning() and not st.paused:
        st.paused = True
        done.append(L('monde vivant en pause', 'live world paused'))
    bench = getattr(main, '_bench', None)
    if bench is not None and bench.panels and not bench.pause_all.isChecked():
        bench.pause_all.setChecked(True)
        done.append(L(f'{len(bench.panels)} boîte(s) en pause', f'{len(bench.panels)} dish(es) paused'))
    try:
        from .prises import kits
        here = kits()
    except Exception:
        here = {}
    for key, w in list(getattr(main, 'widgets', {}).items()):
        if key == keep_kit or key not in here:
            continue
        r = getattr(w, 'run_', None)
        try:
            busy = r is not None and r.isRunning()
        except RuntimeError:
            busy = False
        if busy and hasattr(r, 'paused') and not r.paused:
            r.paused = True
            done.append(L(f'{key} en pause', f'{key} paused'))
        elif not busy and key not in getattr(main, 'windows', {}):
            pane = main.pane_of(w) if hasattr(main, 'pane_of') else None
            if pane is not None:
                main.close_tab(pane.indexOf(w), pane)
                done.append(L(f'onglet {key} fermé', f'tab {key} closed'))
    return done


def level_of(xp):
    """(level from 1, XP where it starts, XP of the next): each level needs GROWTH times the XP of the one before."""
    k, lo, step = 1, 0., FIRST
    while xp >= lo + step:
        lo += step
        step *= GROWTH
        k += 1
    return k, int(round(lo)), int(round(lo + step))


def scale_up(w):
    """A kit opened for discovery: its largest world, four times its steps (100 000 at most), more draws."""
    done = {}
    side = getattr(w, 'side', None)
    if side is not None and hasattr(side, 'count') and side.count():
        datas = [side.itemData(i) for i in range(side.count())]
        nums = [(d, i) for i, d in enumerate(datas) if isinstance(d, int) and d > 0]
        if nums:
            side.setCurrentIndex(max(nums)[1])
            done['cote'] = max(nums)[0]
    steps = getattr(w, 'steps', None)
    if steps is not None and hasattr(steps, 'setValue'):
        steps.setValue(min(steps.maximum(), max(steps.value() * 4, steps.value())))
        done['pas'] = steps.value()
    sides = getattr(w, 'sides', None)
    if sides is not None and hasattr(sides, 'setText'):
        sides.setText('48 64 96 128')
        done['cotes'] = '48 64 96 128'
    for name in ('tries', 'draws'):
        sp = getattr(w, name, None)
        if sp is not None and hasattr(sp, 'setValue'):
            sp.setValue(min(sp.maximum(), max(sp.value() * 3, 5)))
            done[name] = sp.value()
    return done


def xp_for(entry, first):
    """The XP a logged quest gives (PROPOSALS, as said at the top)."""
    xp = TIERS.get(entry.get('niveau', 'facile'), TIERS['facile'])[0] + (10 if first else 0) + min(5, len(entry.get('vu') or []))
    if any(v for v in (entry.get('compte') or {}).values()):
        xp += 5
    if len((entry.get('note') or '').strip()) >= 30:
        xp += 5
    return xp


def read_log(folder):
    f = Path(folder) / 'journal.jsonl'
    out = []
    if f.exists():
        for line in f.read_text(encoding='utf-8').splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def crowd_text(entries, most=6000):
    """The log as text to send: a line a quest, then the lines as JSON; cut to `most` characters, newest kept."""
    from .. import VERSION
    keep = list(entries)
    while True:
        lines = [f"- {e['quand'][:16]} · {e['quete']} · {', '.join(e.get('vu') or []) or '—'}"
                 + (f" · {', '.join(f'{k}={v}' for k, v in (e.get('compte') or {}).items() if v)}" if any((e.get('compte') or {}).values()) else '')
                 + (f" · « {e['note'][:120]} »" if e.get('note') else '') for e in keep]
        block = json.dumps([{k: v for k, v in e.items() if k != 'reglages'} for e in keep], ensure_ascii=False)
        text = (f'Quests logged with kit {VERSION}: {len(keep)}. Observations of single runs, not results; nothing here is declared alive.\n\n'
                + '\n'.join(lines) + '\n\n```atelier-quetes\n' + block + '\n```')
        if len(text) <= most or len(keep) <= 1:
            return text[:most]
        keep = keep[1:]


class Board(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main, self.current, self.drawn = main, None, None
        self.quests = all_quests()
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        self.level = QLabel()
        left.addWidget(self.level)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setMaximumHeight(8)
        left.addWidget(self.bar)
        self.free = QCheckBox(L('Mode libre (tout ouvert)', 'Free mode (everything open)'))
        self.free.setToolTip(L('Ouvre toutes les quêtes, sans suivre les chapitres', 'Opens every quest, without following the chapters'))
        self.free.setChecked(bool((getattr(main, 'settings', None) or {}).get('quetes_libre')))
        self.free.toggled.connect(self.set_free)
        left.addWidget(self.free)
        self.list = QListWidget()
        self.list.currentRowChanged.connect(lambda r: self.choose(self.list.item(r).data(Qt.ItemDataRole.UserRole) if r >= 0 and self.list.item(r) else -1))
        left.addWidget(self.list, 1)
        self.badges = QPushButton()
        self.badges.clicked.connect(self.show_achievements)
        left.addWidget(self.badges)
        send = QPushButton(L('Envoyer mon journal au labo…', 'Send my log to the lab…'))
        send.setToolTip(L('Ouvre GitHub avec votre journal écrit : vous le lisez, puis vous l’envoyez, ou non. Rien ne part tout seul.',
                          'Opens GitHub with your log written out: you read it, then you send it, or not. Nothing leaves by itself.'))
        send.clicked.connect(self.send)
        left.addWidget(send)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(360)
        lay.addWidget(box)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.card = QWidget()
        self.form = QVBoxLayout(self.card)
        scroll.setWidget(self.card)
        lay.addWidget(scroll, 1)
        self.fill()
        self.select(self.next_quest())

    def select(self, i):
        for r in range(self.list.count()):
            if self.list.item(r).data(Qt.ItemDataRole.UserRole) == i:
                self.list.setCurrentRow(r)
                return

    def set_free(self, on):
        st = getattr(self.main, 'settings', None)
        if st is not None:
            st['quetes_libre'] = bool(on)
            try:
                from ..langues import save_settings
                save_settings(poste=st)
            except Exception:
                pass
        self.fill()
        if self.current is not None:
            self.choose(self.quests.index(self.current))

    def sent(self):
        f = self.folder() / 'envois.jsonl'
        return len(f.read_text(encoding='utf-8').splitlines()) if f.exists() else 0

    def badges_now(self):
        return achievements(self.quests, self.log(), self.sent())

    def show_achievements(self):
        """The achievements, got and to get, in place of the quest card."""
        self.current = None
        self.clear_form()
        got = self.badges_now()
        head = QLabel(L(f'<h3>🏆 Succès : {sum(a["fait"] for a in got)} / {len(got)}</h3>', f'<h3>🏆 Achievements: {sum(a["fait"] for a in got)} / {len(got)}</h3>'))
        self.form.addWidget(head)
        for a in got:
            lab = QLabel(('🏆 ' if a['fait'] else '🔒 ') + f"<b>{a['titre']}</b> · {a['quoi']} · " + (f"+{a['xp']} XP" if a['fait'] else f"{a['n']} / {a['sur']} · +{a['xp']} XP"))
            lab.setWordWrap(True)
            if not a['fait']:
                lab.setStyleSheet('color:#8a92a8')
            self.form.addWidget(lab)
        self.form.addStretch(1)
        return got

    # ---------- the journal
    def folder(self):
        d = Path(self.main.data_folder()) / 'quetes'
        d.mkdir(parents=True, exist_ok=True)
        return d

    def log(self):
        return read_log(self.folder())

    def xp(self):
        return total_xp(self.quests, self.log(), self.sent())

    def done_counts(self):
        out = {}
        for e in self.log():
            out[e['quete']] = out.get(e['quete'], 0) + 1
        return out

    def installed(self, kit):
        try:
            from .prises import kits
            return kit in kits()
        except Exception:
            return False

    def openings(self):
        return opened(self.quests, self.log(), self.free.isChecked())

    def next_quest(self):
        done, why = self.done_counts(), self.openings()
        for i, qd in enumerate(self.quests):
            if not done.get(qd['id']) and self.installed(qd['kit']) and why[qd['id']] is None:
                return i
        return 0

    def fill(self):
        done, xp = self.done_counts(), self.xp()
        lvl, lo, hi = level_of(xp)
        tried = len([k for k in done if k in {qd['id'] for qd in self.quests}])
        self.level.setText(L(f'<b>Niveau {lvl}</b> · {xp} XP (le suivant à {hi}) · {tried} / {len(self.quests)} quêtes essayées',
                             f'<b>Level {lvl}</b> · {xp} XP (next at {hi}) · {tried} / {len(self.quests)} quests tried'))
        self.bar.setRange(0, hi - lo)
        self.bar.setValue(xp - lo)
        keep = self.list.currentItem().data(Qt.ItemDataRole.UserRole) if self.list.currentItem() else None
        why = self.openings()
        self.list.blockSignals(True)
        self.list.clear()
        titles = {c[0]: (c[1], c[2]) for c in CHAPTERS + [OTHERS]}
        chapter = None
        for i, qd in enumerate(self.quests):
            if qd['chapitre'] != chapter:
                chapter = qd['chapitre']
                mine = [x for x in self.quests if x['chapitre'] == chapter]
                head = QListWidgetItem(f"— {titles[chapter][0]} ({sum(1 for x in mine if done.get(x['id']))} / {len(mine)})")
                head.setFlags(Qt.ItemFlag.NoItemFlags)
                head.setToolTip(titles[chapter][1])
                head.setData(Qt.ItemDataRole.UserRole, -1)
                self.list.addItem(head)
            n = done.get(qd['id'], 0)
            locked = why[qd['id']]
            mark = '✓ ' if n else ('🔒 ' if locked else '○ ')
            it = QListWidgetItem('   ' + mark + TIERS[qd['niveau']][1] + ' ' + qd['titre'] + (f'  ×{n}' if n > 1 else ''))
            it.setData(Qt.ItemDataRole.UserRole, i)
            it.setToolTip(locked or TIERS[qd['niveau']][2])
            if not self.installed(qd['kit']) or locked:
                it.setForeground(Qt.GlobalColor.gray)
            if not self.installed(qd['kit']):
                it.setToolTip(L('Ce kit vient avec le téléchargement « tout en un ».', 'This kit comes with the all-in-one download.'))
            self.list.addItem(it)
        self.list.blockSignals(False)
        got = self.badges_now()
        self.badges.setText(L(f'🏆 Succès : {sum(a["fait"] for a in got)} / {len(got)}', f'🏆 Achievements: {sum(a["fait"] for a in got)} / {len(got)}'))
        if keep is not None and keep >= 0:
            self.select(keep)

    # ---------- a quest
    def clear_form(self, lay=None):
        """Empty the card, the rows inside it too: a row's widgets belong to the board, not to the row, so they are
        hidden and deleted one by one (1.26.0: two cards were drawn over each other)."""
        lay = self.form if lay is None else lay
        while lay.count():
            it = lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()
            elif it.layout() is not None:
                self.clear_form(it.layout())
                it.layout().deleteLater()

    def choose(self, i):
        if i < 0 or i >= len(self.quests):
            return
        self.current, self.drawn = self.quests[i], None
        qd = self.current
        self.clear_form()
        tier = TIERS[qd['niveau']]
        locked = self.openings()[qd['id']]
        title = QLabel(f"<h3>{qd['titre']}</h3><p>{tier[1]} {tier[2]} · {tier[0]} XP</p><p>{qd['question']}</p>"
                       + (f"<p style='color:#d9822b'>🔒 {locked}</p>" if locked else ''))
        title.setWordWrap(True)
        self.form.addWidget(title)
        self.room = QCheckBox(L('⚡ Faire de la place au lancement (mettre en pause le monde vivant, les boîtes et les autres kits ; fermer les kits au repos)',
                                '⚡ Make room at launch (pause the live world, the dishes and the other kits; close the idle kits)'))
        self.room.setChecked(self.setting_room() is True)
        self.room.toggled.connect(lambda on: self.set_room(on))
        self.drawn_label = QLabel(L('Rien de tiré encore.', 'Nothing drawn yet.'))
        self.drawn_label.setWordWrap(True)
        row = QHBoxLayout()
        go = QPushButton(L('▶ Lancer (tirage au hasard)', '▶ Launch (drawn at random)'))
        go.clicked.connect(self.launch)
        go.setEnabled(self.installed(qd['kit']) and not locked)
        row.addWidget(go)
        again = QPushButton(L('Tirer encore', 'Draw again'))
        again.clicked.connect(self.launch)
        again.setEnabled(self.installed(qd['kit']) and not locked)
        row.addWidget(again)
        self.form.addLayout(row)
        self.form.addWidget(self.room)
        self.form.addWidget(self.drawn_label)
        self.form.addWidget(QLabel(L('<b>Ce que vous avez vu</b>', '<b>What you saw</b>')))
        self.ticks = {}
        for key, text in qd['voir'] + COMMON:
            c = QCheckBox(text)
            self.ticks[key] = c
            self.form.addWidget(c)
        grid = QGridLayout()
        self.counts = {}
        for r, (key, text) in enumerate(list(qd['compter']) + [('pas', L('au pas (quand)', 'at step (when)')), ('duree', L('pendant (pas)', 'for (steps)'))]):
            grid.addWidget(QLabel(text), r, 0)
            s = QSpinBox()
            s.setRange(0, 10 ** 7)
            grid.addWidget(s, r, 1)
            plus = QPushButton('+1')
            plus.setMaximumWidth(48)
            plus.clicked.connect(lambda _=False, s=s: s.setValue(s.value() + 1))
            grid.addWidget(plus, r, 2)
            self.counts[key] = s
        self.form.addLayout(grid)
        self.note = QPlainTextEdit()
        self.note.setPlaceholderText(L('Une note : ce que vous avez vu, à quel endroit, ce que vous essaieriez ensuite…',
                                       'A note: what you saw, where, what you would try next…'))
        self.note.setMaximumHeight(110)
        self.form.addWidget(self.note)
        keep = QPushButton(L('Noter cette quête (+XP)', 'Log this quest (+XP)'))
        keep.clicked.connect(self.keep)
        self.form.addWidget(keep)
        self.said = QLabel()
        self.said.setWordWrap(True)
        self.form.addWidget(self.said)
        self.form.addStretch(1)

    def setting_room(self):
        return (getattr(self.main, 'settings', None) or {}).get('quetes_place')

    def set_room(self, on):
        st = getattr(self.main, 'settings', None)
        if st is None:
            return
        st['quetes_place'] = bool(on)
        try:
            from ..langues import save_settings
            save_settings(poste=st)
        except Exception:
            pass

    def ask_room_once(self):
        """The first launch only: make room for the quests? The answer is kept."""
        if self.setting_room() is not None:
            return self.setting_room()
        from PySide6.QtWidgets import QMessageBox
        yes = QMessageBox.question(self, L('Faire de la place ?', 'Make room?'),
                                   L('Pour que les quêtes aillent plus vite : à chaque lancement, mettre en pause le monde vivant (sauf '
                                     'si la quête en a besoin), les boîtes et les autres kits, et fermer les onglets des kits au repos ?\n\n'
                                     'Demandé une seule fois ; la case « ⚡ Faire de la place » le change quand vous voulez.',
                                     'So the quests run faster: at each launch, pause the live world (unless the quest needs it), the '
                                     'dishes and the other kits, and close the tabs of the idle kits?\n\nAsked once only; the box '
                                     '« ⚡ Make room » changes it whenever you like.')) == QMessageBox.StandardButton.Yes
        self.set_room(yes)
        self.room.blockSignals(True)
        self.room.setChecked(yes)
        self.room.blockSignals(False)
        return yes

    def draw(self, qd, rng=random):
        """What is drawn for a quest: dict(kind, value, name)."""
        from ..espace_ouvert import gliders
        gl = list(gliders())
        if qd['hasard'] == 'planeur':
            code, name = rng.choice(gl)
            return dict(genre='planeur', code=code, nom=name)
        if qd['hasard'] == 'planeurs3':
            picks = rng.sample(gl, min(3, len(gl)))
            return dict(genre='planeurs', codes=[c for c, _ in picks], nom=', '.join(n for _, n in picks))
        if qd['hasard'] == 'recette':
            return dict(genre='recette', graine=rng.randint(1, 999999), nom=L('règles et graine tirées', 'rules and seed drawn'))
        if qd['hasard'] == 'monde':
            return dict(genre='monde', preset=qd.get('preset'), nom=qd.get('preset') or L('le monde vivant tel qu’il est', 'the live world as it is'))
        return dict(genre='essai', nom=L('votre dernier essai', 'your last run'))

    def launch(self):
        from .prises import plug
        qd = self.current
        if qd is None or not self.installed(qd['kit']) or self.openings()[qd['id']]:
            return None
        d = self.draw(qd)
        w = None
        made = make_room(self.main, qd['kit'], keep_live=d['genre'] == 'monde') if self.ask_room_once() else []
        if made:
            d['place_faite'] = made
        if d['genre'] == 'planeur':
            w = plug(self.main, qd['kit'], ('planeur', d['code'], d['nom']))
        elif d['genre'] == 'planeurs':
            from .banc_kit import tick_only
            w = plug(self.main, qd['kit'])
            if getattr(w, 'list', None) is not None:
                tick_only(w.list, d['codes'][0])
                from PySide6.QtCore import Qt as _Qt
                for i in range(w.list.count()):
                    if w.list.item(i).data(_Qt.ItemDataRole.UserRole) in d['codes']:
                        w.list.item(i).setCheckState(_Qt.CheckState.Checked)
        elif d['genre'] == 'recette':
            w = plug(self.main, qd['kit'])
            rules = getattr(w, 'rules', None)
            if rules is not None and rules.count():
                rules.setCurrentIndex(random.randrange(rules.count()))
                d['regles'] = rules.currentText()
            if getattr(w, 'seed', None) is not None and hasattr(w.seed, 'setValue'):
                w.seed.setValue(d['graine'])
        elif d['genre'] == 'monde':
            live = self.main.live()
            self.main.show_tool('vivant')
            if d.get('preset'):
                names = [n for n, _ in getattr(live, 'presets', [])]
                if d['preset'] in names:
                    live.use_preset(names.index(d['preset']))
            w = plug(self.main, qd['kit'], ('monde', 'vivant'))
        else:
            w = plug(self.main, qd['kit'])
        if qd['niveau'] == 'decouverte' and w is not None:
            d['plus_grand'] = scale_up(w)
        self.drawn = dict(d, reglages=self.settings_of(w))
        self.drawn_label.setText((L('Place faite : ', 'Room made: ') + ', '.join(made) + '<br>' if made else '') + L('Tiré : ', 'Drawn: ') + f"<b>{d['nom']}</b>" + (f" · {d['regles']}" if d.get('regles') else '')
                                 + (L(' · en plus grand : ', ' · larger: ') + ', '.join(f'{k} {v}' for k, v in d['plus_grand'].items()) if d.get('plus_grand') else '')
                                 + L(' — le kit est ouvert sur le bureau. Lancez-le si besoin, regardez, puis revenez noter.',
                                     ' — the kit is open on the desk. Start it if needed, watch, then come back to log.'))
        return w

    def settings_of(self, w):
        try:
            h = w.how() if hasattr(w, 'how') else None
            json.dumps(h)
            return h
        except Exception:
            return None

    def keep(self):
        from .. import VERSION
        qd = self.current
        if qd is None:
            return None
        e = dict(quete=qd['id'], kit=qd['kit'], niveau=qd['niveau'], quand=datetime.datetime.now().isoformat(timespec='seconds'), version=VERSION,
                 tire={k: v for k, v in (self.drawn or {}).items() if k != 'reglages'}, reglages=(self.drawn or {}).get('reglages'),
                 vu=[k for k, c in self.ticks.items() if c.isChecked()], compte={k: s.value() for k, s in self.counts.items()},
                 note=self.note.toPlainText().strip())
        first = not self.done_counts().get(qd['id'])
        e['xp'] = xp_for(e, first)
        before = {a['id'] for a in self.badges_now() if a['fait']}
        level_before = level_of(self.xp())[0]
        with open(self.folder() / 'journal.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(e, ensure_ascii=False) + '\n')
        new = [a for a in self.badges_now() if a['fait'] and a['id'] not in before]
        self.fill()
        lvl = level_of(self.xp())[0]
        self.said.setText(L(f"+{e['xp']} XP. Noté dans votre journal ({self.folder() / 'journal.jsonl'}).",
                            f"+{e['xp']} XP. Logged in your journal ({self.folder() / 'journal.jsonl'}).")
                          + ''.join(f"<br>🏆 <b>{a['titre']}</b> (+{a['xp']} XP)" for a in new)
                          + (L(f'<br>⬆ Niveau {lvl} !', f'<br>⬆ Level {lvl}!') if lvl > level_before else ''))
        e['nouveaux_succes'] = [a['id'] for a in new]
        for c in self.ticks.values():
            c.setChecked(False)
        for s in self.counts.values():
            s.setValue(0)
        self.note.clear()
        return e

    def send(self):
        entries = self.log()
        if not entries:
            return None
        title = urllib.parse.quote(f'Quest log: {len(entries)} quests')
        url = f'{GH}/issues/new?title={title}&body={urllib.parse.quote(crowd_text(entries))}'
        QDesktopServices.openUrl(QUrl(url))
        with open(self.folder() / 'envois.jsonl', 'a', encoding='utf-8') as f:    # opened, not necessarily sent: GitHub decides
            f.write(json.dumps(dict(quand=datetime.datetime.now().isoformat(timespec='seconds'), quetes=len(entries))) + '\n')
        self.fill()
        return url

    def running(self):
        return []

    def stop_all(self):
        pass
