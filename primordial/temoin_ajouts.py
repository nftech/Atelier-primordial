"""The control arm of study 6 (PROTOCOLE_RECHERCHE_6.md): as many new rules as CRISPR made, without CRISPR.

A world run with CRISPR leaves a schedule: for each `ajout` repair, the step and the number of cells. The control
world starts from the same start, without CRISPR, and does at the same steps the same number of insertions, on the
same number of cells:
  a pair of rules that touch (at least MIN_FACES faces, as CRISPR asks) is drawn at random among all such pairs;
  the cells of the touched rule that touch the other are drawn at random, as many as in the CRISPR world (all of them
  when there are fewer; what is missing is counted);
  one letter is added to the touched rule's gene, at a place where Cas9 could cut (a copy of the letter before it,
  as CRISPR's repair does); the gene read again is a new rule whose parent is the touched one, and the same letter
  added to the same gene gives back the same rule.
Matter does not move: only the rule of those cells changes. Nothing is made or lost.
What the control does not have: guides (it aims at no one in particular) and `modele` repairs.
"""
import numpy as np

from . import crispr, immunite

FORMAT = 'primordial-temoin-ajouts/1'


def schedule_of(events):
    """The schedule a CRISPR world leaves: [(step, cells), ...] of its `ajout` repairs, in order."""
    return [(int(e['pas']), int(e['cases'])) for e in events if e.get('quoi') == 'coupe' and e.get('reparation') == 'ajout']


class Insertions:
    """Attached as `u.crispr` (the world calls `step(u)` after each step), so the world needs no change."""

    def __init__(self, schedule, seed=0):
        self.plan = {}
        for tick, cells in schedule:
            self.plan.setdefault(int(tick), []).append(int(cells))
        self.rng = np.random.default_rng(int(seed) + 19)
        self.look = immunite.Immunity()            # only its genes, Cas9 sites, contacts and touching cells are used
        self._made = {}
        self.counts = dict(ajouts_prevus=sum(len(v) for v in self.plan.values()), ajouts_faits=0,
                           cases_prevues=int(sum(sum(v) for v in self.plan.values())), cases_faites=0,
                           regles_nees=0, ajouts_manques=0)

    def step(self, u):
        todo = self.plan.get(int(u.tick))
        if not todo:
            return
        view = self.look._around(u)
        pairs = sorted((i, j) for (i, j), faces in self.look.contacts(u, view).items()
                       if faces >= immunite.MIN_FACES and self.look.sites(u, j))
        for want in todo:
            if not pairs:
                self.counts['ajouts_manques'] += 1
                continue
            i, j = pairs[int(self.rng.integers(len(pairs)))]
            where = np.argwhere(self.look.touching(u, i, j, view))
            if not len(where):
                self.counts['ajouts_manques'] += 1
                continue
            k = min(want, len(where))
            where = where[self.rng.permutation(len(where))[:k]]
            old = self.look.gene(u, j)
            cuts = sorted(set(self.look.sites(u, j).values()))
            cut = cuts[int(self.rng.integers(len(cuts)))]
            gene = crispr.insert(old, cut, old[max(cut - 1, 0)])
            new = self._made.get((j, gene))
            if new is None:
                P, Q = immunite.rule_of(gene, u.P[j], u.Q[j], old)
                new = self._made[(j, gene)] = len(u.P)
                u.P, u.Q = np.vstack([u.P, P]), np.vstack([u.Q, Q])
                u.parent = np.append(u.parent, j)
                if hasattr(u, 'row_room'):
                    u.row_room = np.append(u.row_room, u.row_room[j])
                self.counts['regles_nees'] += 1
            u.G[tuple(where.T)] = new
            self.counts['ajouts_faits'] += 1
            self.counts['cases_faites'] += int(k)

    # the world and the windows may ask these of whatever sits in `u.crispr`
    def take_events(self):
        return []

    def summary(self, u=None):
        c = self.counts
        return (f"Témoin des ajouts : {c['ajouts_faits']} ajouts faits sur {c['ajouts_prevus']} prévus, "
                f"{c['cases_faites']} cases sur {c['cases_prevues']}, {c['regles_nees']} règles nées")

    def record(self, u=None, rules=None):
        return dict(format=FORMAT, comptes=dict(self.counts))
