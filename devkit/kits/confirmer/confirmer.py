"""Confirm this lead (kit 'confirmer', dev kit 1.2.4, for kit 1.25.9): run a kit's result again as the lab tests a
glider: at half the time step, and on a grid 1.5 times finer. What holds in both is worth a study; what does not is
an effect of the step or of the grid.

It takes a past run of a kit built on the kit bench (Mass limits, Wound and heal, Steer the birth, Heartbeat), reads
its settings, and runs the very same jobs twice more: dt/2 ('half') and the finer grid ('fine', robustesse's own
settings). For each job, the kit's yes-or-no (does it travel? is the beat regular?) is compared with the first run:
  holds      the same answer in both;         time      it changes at dt/2 only;
  space      it changes on the finer grid only;  artefact  it changes in both.
The finer grid costs about eight times a reference run. It plugs into: a kit's run.
Saved in <data folder>/confirmer/. A lead that holds here is still a lead: the lab's daily run is the check that counts.
"""
import csv
import json
from pathlib import Path

from primordial.app import banc_kit as K

L = K.L
TOOL = dict(key='confirmer', nom=L('Confirmer cette piste', 'Confirm this lead'), prise='essai',
            quoi=L('Refaire l’essai d’un kit à dt/2 et sur une grille plus fine : ce qui tient, ce qui vient du pas ou de la grille',
                   'Run a kit\'s result again at dt/2 and on a finer grid: what holds, what comes from the step or the grid'))
K.TOOLS['confirmer'] = TOOL['nom']
KITS = ('masse', 'blessure', 'coup_de_pouce', 'pouls')
WORDS = dict(tient=L('tient', 'holds'), temps=L('le pas de temps', 'time'), espace=L('la grille', 'space'), artefact=L('artefact', 'artefact'))


def module(kit):
    """A kit as a module: installed beside this one (the all-in-one), or in the dev kit."""
    import importlib
    import importlib.util
    try:
        return importlib.import_module(f'primordial.ajouts.{kit}')
    except ImportError:
        path = Path(__file__).resolve().parent.parent / kit / f'{kit}.py'
        spec = importlib.util.spec_from_file_location(kit, path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m


def past_runs(data):
    """[(folder, label)] of the runs that can be confirmed, newest first."""
    out = []
    for kit in KITS:
        for d in sorted((Path(data) / kit).glob(f'{kit}_*'), reverse=True):
            if (d / 'reglages.json').exists() and (d / 'resultats.csv').exists():
                out.append((str(d), f'{K.TOOLS.get(kit, kit)} · {d.name}'))
    return out


def first_answers(folder, key):
    """{job label: True/False} of a past run."""
    with open(Path(folder) / 'resultats.csv', encoding='utf-8') as f:
        return {r['essai']: r.get(key) == 'True' for r in csv.DictReader(f)}


def verdict(ref, half, fine):
    """One word from the three answers."""
    a, b = half == ref, fine == ref
    return 'tient' if a and b else 'espace' if a else 'temps' if b else 'artefact'


def verdicts(rows, ref):
    """{label: (ref, half, fine, word)} once both modes of a job are in."""
    got = {}
    for r in rows:
        got.setdefault(r['travail'], {})[r['mode']] = r['reponse']
    return {k: (ref.get(k), v.get('half'), v.get('fine'), verdict(ref.get(k), v['half'], v['fine'])) for k, v in got.items() if 'half' in v and 'fine' in v and k in ref}


class Panel(K.Panel):
    NAME = 'confirmer'
    GO = L('Refaire à dt/2 et en grille fine', 'Run again at dt/2 and on the finer grid')
    NOTE = L('<b>Confirmer cette piste</b><br>Un essai passé d’un kit est refait deux fois : au pas de temps divisé par deux, puis sur une grille 1,5 fois '
             'plus fine (environ huit fois plus long). Ce qui tient dans les deux mérite une étude ; le reste vient du pas ou de la grille.',
             '<b>Confirm this lead</b><br>A past run of a kit is run twice more: at half the time step, then on a grid 1.5 times finer (about eight times '
             'longer). What holds in both is worth a study; the rest comes from the step or the grid.')

    def controls(self):
        self.past = K.combo(past_runs(self.main.data_folder()))
        return [(L('L’essai à confirmer (Limites de masse, Blessure, Coup de pouce, Pouls)', 'The run to confirm (Mass limits, Wound and heal, Steer the birth, Heartbeat)'), self.past)]

    def take(self, what):
        self.refresh()
        self.past.setCurrentIndex(max(0, self.past.findData(str(what[1]))))

    def refresh(self):
        runs = past_runs(self.main.data_folder())
        if [r[0] for r in runs] != [self.past.itemData(i) for i in range(self.past.count())]:
            keep = self.past.currentData()
            self.past.clear()
            for d, label in runs:
                self.past.addItem(label, d)
            self.past.setCurrentIndex(max(0, self.past.findData(keep)))

    def tick(self):
        if not (self.run_ and self.run_.isRunning()):
            self.refresh()
        super().tick()

    def how(self):
        d = self.past.currentData()
        if not d:
            return {}
        first = json.loads((Path(d) / 'reglages.json').read_text(encoding='utf-8'))
        return dict(essai=d, kit_refait=first.pop('kit'), reglages=first)

    def jobs(self, how):
        if not how:
            return []
        M = module(how['kit_refait'])
        self.ref = first_answers(how['essai'], M.VERDICT)
        out = []
        for mode in ('half', 'fine'):
            for label, fn in M.jobs(how['reglages'], mode):
                if label in self.ref:
                    out.append((f"{label} · {'dt/2' if mode == 'half' else L('grille fine', 'finer grid')}",
                                lambda batch, d, fn=fn, label=label, mode=mode, key=M.VERDICT: (lambda r: None if r is None else dict(travail=label, mode=mode, reponse=bool(r[key])))(fn(batch, d))))
        return out

    def report(self, rows, done):
        v = verdicts(rows, getattr(self, 'ref', {}))
        if not v:
            return L('La grille fine vient après dt/2 : les verdicts arrivent à la fin.', 'The finer grid comes after dt/2: the verdicts come at the end.') if rows else ''
        lines = [dict(travail=k, ref=a, half=b, fine=c, mot=WORDS[w]) for k, (a, b, c, w) in v.items()]
        text = K.table(lines, [('travail', ''), ('ref', L('référence', 'reference')), ('half', 'dt/2'), ('fine', L('grille fine', 'finer grid')), ('mot', L('verdict', 'verdict'))])
        hold = sum(1 for x in v.values() if x[3] == 'tient')
        return text + '<br>' + L(f'{hold} sur {len(v)} tiennent.', f'{hold} of {len(v)} hold.')


def make(main):
    return Panel(main)
