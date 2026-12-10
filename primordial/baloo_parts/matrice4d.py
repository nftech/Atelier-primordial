"""Baloo Matrice Heuristique 4D, experimental read-only foundation.

A concept has its own named local 3D chart; every point in that chart carries
four independent pole measures. Connections link points across charts and
produce typed primitives; no assumption that different local charts share axes.

No external calls, no model inference, no vault I/O and no unattended actions.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict, deque
from dataclasses import dataclass, field, replace
from itertools import combinations
from math import isfinite
from typing import Mapping

POLES = ('arts', 'sciences', 'savoirs', 'techniques')
POLE_PAIRS = tuple(combinations(POLES, 2))
# One proposed *example* of a signed axis per pole; axes may be redefined by task.
POLARITY_AXES = {
    'arts': ('tradition','experimentation'),
    'sciences': ('theorique','empirique'),
    'savoirs': ('tacite','explicite'),
    'techniques': ('manuel','automatise'),
}
RELATION_TYPES = frozenset(('analogie', 'transfert', 'contradiction', 'complementarite', 'dependance', 'validation', 'traduction', 'transformation'))


@dataclass(frozen=True)
class Measure:
    """Independently valued pole with signed polarity and epistemic confidence.

    intensity: unknown is None, never auto-interpreted as zero.
    polarity: signed axis -1..1; no claim that +1 is better than -1.
    confidence: evidence/calibration reliability, never automatically "truth".
    """
    intensity: float | None
    polarity: float | None = None
    confidence: float = 0.0
    provenance: tuple[str, ...] = ()

    def __post_init__(self):
        for name, value, low, high in [('intensity', self.intensity, 0., 1.), ('polarity', self.polarity, -1., 1.), ('confidence', self.confidence, 0., 1.)]:
            if value is not None and (not isinstance(value, (float, int)) or not isfinite(value) or not low <= value <= high):
                raise ValueError(f'{name} must be in [{low},{high}]')
        if self.intensity is None and self.confidence:
            raise ValueError('Unknown intensity cannot have positive confidence')


@dataclass(frozen=True)
class Point3D:
    ident: str
    label: str
    xyz: tuple[float, float, float]
    profile: Mapping[str, Measure]
    weight: float = 1.

    def __post_init__(self):
        if not self.ident or not self.label or len(self.xyz) != 3 or any(not isfinite(v) or not -1. <= v <= 1. for v in self.xyz):
            raise ValueError('A point needs a name and three normalized coordinates')
        if set(self.profile) != set(POLES) or not 0 < self.weight <= 100 or not isfinite(self.weight):
            raise ValueError('Each 3D point needs all four pole measurements and a positive weight')


@dataclass(frozen=True)
class Concept4D:
    ident: str
    title: str
    axes: tuple[str, str, str]
    points: tuple[Point3D, ...]
    hypothesis: bool = True
    description: str = ''

    def __post_init__(self):
        if not self.ident or not self.title or len(self.axes) != 3 or len(set(self.axes)) != 3 or not all(self.axes):
            raise ValueError('Concept requires a title and three distinct local axis names')
        if not self.points or len({p.ident for p in self.points}) != len(self.points):
            raise ValueError('Concept requires unique 3D points')


@dataclass(frozen=True)
class Primitive:
    ident: str
    pair: tuple[str, str]
    action: str
    tools: tuple[str, ...]
    output: str
    cost_units: int = 1

    def __post_init__(self):
        if self.pair not in POLE_PAIRS or not self.tools or self.cost_units < 1:
            raise ValueError('Primitive needs a canonical pole pair and at least one tool')


@dataclass(frozen=True)
class DerivedOperation:
    """A *proposed* derivative of a typed primitive, not a performed tool call.

    Every candidate specifies conceptual input/output poles. Numeric changes
    are *unknown* until a task-specific observation measures them.
    """
    ident: str
    primitive: str
    kind: str
    description: str
    input_poles: tuple[str, ...]
    output_poles: tuple[str, ...]
    requires_observation: bool = True

    def __post_init__(self):
        if self.primitive not in PRIMITIVES or not self.input_poles or not self.output_poles:
            raise ValueError('Derivative must refer to an existing primitive')
        if not set(self.input_poles + self.output_poles) <= set(POLES):
            raise ValueError('Derivative uses unknown poles')
        if not self.requires_observation:
            raise ValueError('Provisional derivatives must be validated')





@dataclass(frozen=True)
class Connection:
    ident: str
    source: tuple[str, str]
    target: tuple[str, str]
    pair: tuple[str, str]
    kind: str
    primitive: str
    confidence: float
    provenance: tuple[str, ...] = ()
    status: str = 'hypothesis'
    profile: Mapping[str, Measure] = field(default_factory=lambda:{p:Measure(None) for p in POLES})

    def __post_init__(self):
        if not self.ident or self.source == self.target or self.pair not in POLE_PAIRS or self.kind not in RELATION_TYPES:
            raise ValueError('Connection must be typed, non-reflexive, and have a canonical pole pair')
        if not isfinite(self.confidence) or not 0 <= self.confidence <= 1:
            raise ValueError('Invalid relation confidence')
        if self.status not in ('hypothesis', 'verified', 'rejected'):
            raise ValueError('Unknown relation status')
        if set(self.profile) != set(POLES):
            raise ValueError('Every relation also has four pole measurements, even if unknown')
        if self.status == 'verified' and not self.provenance:
            raise ValueError('Cannot verify a connection without provenance')


PRIMITIVES = {
    p.ident: p for p in (
        Primitive('formaliser', ('arts','sciences'), 'visualiser et formaliser', ('studio', 'atlas'), 'schema + criteres'),
        Primitive('transmettre', ('arts','savoirs'), 'raconter et transmettre', ('studio', 'collections'), 'representation + contexte'),
        Primitive('incarner', ('arts','techniques'), 'materialiser une intention', ('studio','projects'), 'prototype local'),
        Primitive('verifier', ('sciences','savoirs'), 'confronter une connaissance a des observations', ('research','memory'), 'preuve et limite'),
        Primitive('experimenter', ('sciences','techniques'), 'tester un modele ou une hypothese', ('testing','workboard'), 'plan de test mesurable'),
        Primitive('operationaliser', ('savoirs','techniques'), 'transformer un savoir en procedure', ('projects','workboard'), 'procedures + transfert'),
    )
}


DERIVATIVES = {
    d.ident: d for d in (
        DerivedOperation('diagramme_testable', 'formaliser', 'traduction', 'Transformer une forme en diagramme falsifiable', ('arts',), ('sciences',)),
        DerivedOperation('preuve_visuelle', 'formaliser', 'variation', 'Comparer deux visualisations sous hypothèses explicites', ('sciences',), ('arts',)),
        DerivedOperation('histoire_situee', 'transmettre', 'contextualisation', 'Rattacher une création au savoir et à sa source', ('arts',), ('savoirs',)),
        DerivedOperation('variation_culturelle', 'transmettre', 'variation', 'Créer une variation documentée sans effacer la tradition', ('savoirs',), ('arts',)),
        DerivedOperation('prototype_visuel', 'incarner', 'materialisation', 'Produire une maquette locale réversible', ('arts',), ('techniques',)),
        DerivedOperation('retour_usage', 'incarner', 'iteration', 'Étudier le retour technique sur la forme', ('techniques',), ('arts',)),
        DerivedOperation('contradiction_source', 'verifier', 'falsification', 'Rechercher une preuve qui contredit une affirmation', ('savoirs',), ('sciences',)),
        DerivedOperation('memoire_controlee', 'verifier', 'tracabilite', 'Conserver résultat, limites et contexte de preuve', ('sciences',), ('savoirs',)),
        DerivedOperation('test_modele', 'experimenter', 'experience', 'Établir un essai local mesurable', ('sciences',), ('techniques',)),
        DerivedOperation('mesure_retour', 'experimenter', 'observation', 'Rattacher le retour du prototype au modèle', ('techniques',), ('sciences',)),
        DerivedOperation('procedure_explicite', 'operationaliser', 'procedure', 'Rendre reproductible un savoir contextualisé', ('savoirs',), ('techniques',)),
        DerivedOperation('apprentissage_usage', 'operationaliser', 'retour', 'Transformer les erreurs de pratique en savoir transmissible', ('techniques',), ('savoirs',)),
    )
}


class Matrice4D:
    """Sparse, bounded graph with explicit uncertainty and independently scored poles."""
    def __init__(self, concepts: tuple[Concept4D, ...], connections: tuple[Connection, ...]):
        self.concepts = {c.ident: c for c in concepts}
        if len(self.concepts) != len(concepts):
            raise ValueError('Duplicate concepts')
        self.connections = connections
        self.adjacency: dict[str, list[Connection]] = defaultdict(list)
        point_ids = {(c.ident, p.ident) for c in concepts for p in c.points}
        if len({r.ident for r in connections}) != len(connections):
            raise ValueError('Duplicate connections')
        for r in connections:
            if r.source not in point_ids or r.target not in point_ids:
                raise ValueError(f'Dangling connection {r.ident}')
            if r.primitive not in PRIMITIVES or r.pair != PRIMITIVES[r.primitive].pair:
                raise ValueError('Connection primitive incompatible with its pole pair')
            if r.status == 'verified' and r.confidence < .5:
                raise ValueError('Verified connection requires at least .5 confidence')
            self.adjacency[r.source[0]].append(r)
            if r.target[0] != r.source[0]:
                self.adjacency[r.target[0]].append(r)
        # Inverted, sorted per-pole index. Building: O(4n log n); bounded
        # retrieval with bisect: O(log n + scanned candidates), not magic O(log n) end-to-end.
        self.index: dict[str, list[tuple[float, str]]] = {pole: [] for pole in POLES}
        self._profiles = {c.ident: self.profile(c.ident) for c in concepts}
        for ident, profile in self._profiles.items():
            for pole, m in profile.items():
                if m['intensity'] is not None:
                    self.index[pole].append((m['intensity'], ident))
        for pole in POLES:
            self.index[pole].sort()

    def profile(self, ident: str) -> dict[str, dict]:
        concept = self.concepts[ident]
        result = {}
        for pole in POLES:
            measurements = [(pt.profile[pole], pt.weight) for pt in concept.points if pt.profile[pole].intensity is not None]
            if not measurements:
                result[pole] = {'intensity': None, 'polarity': None, 'confidence': 0., 'coverage': 0.}
                continue
            denom = sum(w for _, w in measurements)
            intensity = sum(m.intensity * w for m, w in measurements) / denom
            known_polarity = [(m, w) for m, w in measurements if m.polarity is not None]
            signed = sum(m.polarity * w for m, w in known_polarity) / sum(w for _,w in known_polarity) if known_polarity else None
            coverage = denom / sum(pt.weight for pt in concept.points)
            conf = coverage * (sum(m.confidence * w for m,w in measurements) / denom)
            result[pole] = {'intensity': round(intensity, 4), 'polarity': round(signed, 4) if signed is not None else None,
                            'confidence': round(conf, 4), 'coverage': round(coverage, 4)}
        return result

    def density(self, ident: str) -> dict:
        """Local structural density is not activation nor information excess."""
        c = self.concepts[ident]
        n = len(c.points)
        internal = {tuple(sorted((r.source[1], r.target[1]))) for r in self.connections
                    if r.source[0] == r.target[0] == ident and r.status != 'rejected'}
        possible = n * (n - 1) // 2
        return {'local_points': n, 'observed_links': len(internal), 'possible_links': possible,
                'structural_density': round(len(internal) / possible, 4) if possible else None,
                'status': 'measured' if possible else 'insufficient_points',
                'note': 'Structural link density only; not a measure of truth, value, or excess.'}

    def diagnose(self, ident: str, goals: Mapping[str, tuple[float, float]]) -> list[dict]:
        """Gaps/excess only relative to explicitly supplied task-dependent goals."""
        profile = self._profiles[ident]
        findings = []
        for pole, bounds in goals.items():
            if pole not in POLES or len(bounds) != 2 or not 0 <= bounds[0] <= bounds[1] <= 1:
                raise ValueError('Goal intervals must be explicit and valid')
            m = profile[pole]
            value = m['intensity']
            if value is None:
                findings.append({'pole': pole, 'kind': 'unknown', 'reason': 'No calibrated observation', 'priority': 1.})
                continue
            if value < bounds[0]:
                kind, distance, primitive = 'gap', bounds[0]-value, ('verifier' if pole=='savoirs' else 'experimenter')
            elif value > bounds[1]:
                kind, distance, primitive = 'surplus_relative_to_goal', value-bounds[1], ('operationaliser' if pole=='savoirs' else 'formaliser')
            else:
                continue
            findings.append({'pole': pole, 'kind': kind, 'difference': round(distance,4),
                             'uncertainty': round(1-m['confidence'],4),
                             'priority': round(distance*m['confidence'],4),
                             'primitive_suggestion': primitive,
                             'reason': 'Relative to this specific goal, not an absolute good/bad judgement'})
        return sorted(findings, key=lambda x: x['priority'], reverse=True)

    def neighbor_candidates(self, ident: str, *, radius: float=.30, limit: int=8, budget: int=256) -> dict:
        """Bounded indexed similarity on calibrated 4D profiles. No invented links."""
        if ident not in self.concepts or not 0 <= radius <= 1 or not 0 < limit <= 50 or not 0 < budget <= 2000:
            raise ValueError('Invalid query / resource budget')
        p = self._profiles[ident]
        candidate_ids: set[str] = set()
        examined=0
        active_poles=[pole for pole in POLES if p[pole]['intensity'] is not None]
        # Budget shares are assigned before search: no dimension may consume
        # all resources simply because its index happens to be visited first.
        per_pole=[budget//len(active_poles)+(i<budget%len(active_poles)) for i in range(len(active_poles))] if active_poles else []
        for pole, quota in zip(active_poles, per_pole):
            v=p[pole]['intensity']
            index=self.index[pole]
            right=bisect_left(index,(v,''));left=right-1
            used=0
            while used<quota:
                li=left>=0 and abs(index[left][0]-v)<=radius
                ri=right<len(index) and abs(index[right][0]-v)<=radius
                if not li and not ri:break
                # Visit closest keys first, independently for each of the 4 poles.
                if li and (not ri or abs(index[left][0]-v)<=abs(index[right][0]-v)):
                    cid=index[left][1];left-=1
                else:
                    cid=index[right][1];right+=1
                used+=1;examined+=1
                if cid!=ident:candidate_ids.add(cid)
        scored=[]
        for cid in candidate_ids:
            other=self._profiles[cid]
            both=[pole for pole in POLES if p[pole]['intensity'] is not None and other[pole]['intensity'] is not None]
            if len(both)<2: continue
            mean=sum(abs(p[k]['intensity']-other[k]['intensity']) for k in both)/len(both)
            epistemic=min(p[k]['confidence'] for k in both)
            epistemic=min(epistemic, min(other[k]['confidence'] for k in both))
            scored.append({'concept_id':cid, 'title':self.concepts[cid].title,
                           'similarity': round(1-mean,4), 'confidence_floor': round(epistemic,4),
                           'status':'candidate_not_verified',
                           'reason':'4D affinity only; local 3D charts have incompatible axes until a transform is defined'})
        scored.sort(key=lambda x:(-x['similarity'], -x['confidence_floor'], x['concept_id']))
        return {'candidates':scored[:limit], 'scanned_index_entries':min(examined,budget), 'budget':budget,
                'truncated': examined>=budget, 'index_complexity':'O(log N + scanned bucket) per pole; not end-to-end logarithmic'}

    def paths(self, ident: str, *, depth: int=3, budget: int=64, limit: int=10) -> dict:
        """Breadth-limited hypothesis search. Never publishes, edits or performs external tools."""
        if ident not in self.concepts or not 1 <= depth <= 5 or not 1 <= budget <= 1000 or not 1 <= limit <= 100:
            raise ValueError('Invalid bounded exploration')
        queue=deque([(ident, (ident,), ())]); found=[]; expanded=0
        while queue and expanded < budget and len(found) < limit:
            current, nodes, relations=queue.popleft()
            if len(nodes)-1 >= depth:continue
            for rel in self.adjacency.get(current, ()):
                if expanded>=budget:break
                expanded+=1
                if rel.status == 'rejected' or rel.confidence < .4:continue
                nxt = rel.target[0] if rel.source[0] == current else rel.source[0]
                if nxt in nodes:continue
                new_nodes=nodes+(nxt,); new_rels=relations+(rel.ident,)
                found.append({'concepts':list(new_nodes), 'links':list(new_rels),
                              'status':'path_hypothesis', 'requires_review':True})
                if len(found)>=limit:break
                queue.append((nxt,new_nodes,new_rels))
        return {'paths':found, 'expanded':expanded, 'budget':budget, 'truncated':bool(queue) or expanded>=budget,
                'theoretical_walks_upper_bound':'O(b^depth), bounded here by explicit expansion budget'}

    def describe(self) -> dict:
        return {'status':'experimental_calibration_only','poles':list(POLES),'polarity_axes':{k:list(v) for k,v in POLARITY_AXES.items()}, 'pairs':[list(p) for p in POLE_PAIRS],
                'primitives':[{'id':p.ident,'pair':list(p.pair),'action':p.action,'tools':list(p.tools),'output':p.output} for p in PRIMITIVES.values()],
                'concepts':[{'id':c.ident,'title':c.title,'axes':list(c.axes),'description':c.description,
                             'hypothesis':c.hypothesis,'profile':self._profiles[c.ident], 'density':self.density(c.ident),
                             'points':[{'id':p.ident,'label':p.label,'xyz':list(p.xyz)} for p in c.points]} for c in self.concepts.values()],
                'derivatives':[{'id':d.ident,'primitive':d.primitive,'kind':d.kind,'description':d.description,
                                'input_poles':list(d.input_poles),'output_poles':list(d.output_poles),
                                'requires_observation':d.requires_observation} for d in DERIVATIVES.values()],
                'connections':[{'id':r.ident,'source':list(r.source),'target':list(r.target),'pair':list(r.pair),
                                'kind':r.kind,'primitive':r.primitive,'confidence':r.confidence,
                                'status':r.status,'provenance':list(r.provenance),
                                'profile':{pole:{'intensity':m.intensity,'polarity':m.polarity,
                                                 'confidence':m.confidence,'provenance':list(m.provenance)}
                                           for pole,m in r.profile.items()}} for r in self.connections],
                'limits':['Demo scores are illustrative, not inferred facts', '3D coordinates have concept-local meanings',
                          'Indexes limit retrieval work but cannot enumerate exponential paths logarithmically',
                          'No automatic code changes or external actions']}


def demonstration() -> Matrice4D:
    """Illustrative, manually seeded concepts; never copied from personal vaults."""
    def point(pid, label, xyz, a,s,k,t,polarities=None):
        # No field is a measured assertion. Confidence .45 expresses trial calibration.
        vals=(a,s,k,t); polarities=polarities or {}
        return Point3D(pid,label,xyz,{pole:Measure(v,polarities.get(pole),.45,('illustrative_model',)) for pole,v in zip(POLES,vals)})
    concepts=(
        Concept4D('math','Mathématiques',('abstraction','generalisation','constructibilite'),(
            point('axiome','Axiomes',(-.8,-.3,-.5),.30,.91,.86,.36,{'arts':-.5,'sciences':-.9,'savoirs':.7,'techniques':-.8}),
            point('preuve','Démonstrations',(-.2,.6,.1),.62,.97,.91,.71,{'arts':.1,'sciences':-.7,'savoirs':.95,'techniques':.2}),
            point('modele','Modèles',(.7,.7,.45),.67,.98,.81,.88,{'arts':.3,'sciences':.1,'savoirs':.6,'techniques':.55}),
            point('calcul','Calculs et logiciels',(.9,.1,.95),.69,.90,.85,.97,{'arts':.5,'sciences':.75,'savoirs':.9,'techniques':.95})),
            description='Dense test case: aesthetic structure, science, knowledge and calculable technique.'),
        Concept4D('amok','Amok et cuisine khmère',('sensorialite','transmission','reproductibilite'),(
            point('kroeung','Préparer le kroeung',(-.4,.3,.6),.74,.39,.78,.89),
            point('cuisson','Cuisson',(.3,-.3,.9),.59,.56,.62,.93),
            point('tradition','Variantes et transmission',(.4,.9,-.1),.82,.29,.95,.49)),
            description='Recipe techniques, cultural transmission, food chemistry and sensory aesthetics.'),
        Concept4D('baloo','Baloo — assistant familial',('valeur_usage','verifiabilite','implementation'),(
            point('bridge','Pont entre outils',(.65,.2,.75),.66,.73,.74,.83),
            point('vault','Coffres et permissions',(.25,.9,.8),.34,.84,.84,.93),
            point('atelier','Atelier de création',(.85,.4,.7),.95,.62,.58,.79)),
            description='Architecture of a private family assistant; no access to real vault data.'),
        Concept4D('calendar','Calendrier familial',('lisibilite','contexte','automatisation'),(
            point('interface','Vue calendrier',(.8,.3,.4),.81,.53,.69,.73),
            point('model','Règles temporelles',(-.2,.5,.9),.42,.87,.83,.91),
            point('rappel','Routines et rappels',(.3,.7,.8),.35,.74,.86,.96)),
            description='Calendar as a designed, temporal, contextual and operational object.'),
        Concept4D('art','Installation artistique interactive',('perception','interpretation','interactivite'),(
            point('forme','Forme sensible',(.95,.2,.1),.99,.43,.52,.48),
            point('algorithme','Algorithmes génératifs',(.2,.1,.91),.85,.86,.67,.94),
            point('sens','Lecture du public',(.8,.93,.2),.95,.46,.87,.40)),
            description='Experimentally bridging creative expression, algorithm, cultural context and devices.'),
    )
    # Each edge must declare one of six pair relations plus its primitive.
    edges=(
        Connection('m1',('math','axiome'),('math','preuve'),('sciences','savoirs'),'validation','verifier',.7),
        Connection('m2',('math','preuve'),('math','modele'),('sciences','techniques'),'transformation','experimenter',.65),
        Connection('m3',('math','modele'),('math','calcul'),('savoirs','techniques'),'transfert','operationaliser',.65),
        Connection('a1',('amok','kroeung'),('amok','cuisson'),('savoirs','techniques'),'transfert','operationaliser',.75),
        Connection('a2',('amok','cuisson'),('amok','tradition'),('arts','savoirs'),'complementarite','transmettre',.65),
        Connection('b1',('baloo','bridge'),('baloo','vault'),('sciences','savoirs'),'dependance','verifier',.70),
        Connection('b2',('baloo','bridge'),('baloo','atelier'),('arts','techniques'),'transformation','incarner',.62),
        Connection('c1',('calendar','interface'),('calendar','model'),('arts','sciences'),'traduction','formaliser',.64),
        Connection('c2',('calendar','model'),('calendar','rappel'),('sciences','techniques'),'transformation','experimenter',.66),
        Connection('ar1',('art','forme'),('art','algorithme'),('arts','sciences'),'traduction','formaliser',.64),
        Connection('ar2',('art','algorithme'),('art','sens'),('arts','savoirs'),'complementarite','transmettre',.56),
        Connection('x1',('math','modele'),('baloo','bridge'),('sciences','techniques'),'analogie','experimenter',.55),
        Connection('x2',('amok','tradition'),('baloo','atelier'),('arts','savoirs'),'transfert','transmettre',.48),
        Connection('x3',('calendar','model'),('baloo','vault'),('savoirs','techniques'),'dependance','operationaliser',.57),
        Connection('x4',('math','calcul'),('art','algorithme'),('arts','sciences'),'analogie','formaliser',.50),
    )
    # Demo-only *relationship* profiles: 4D geometry belongs to the edge as
    # well as both nodes. These are derived from endpoint arithmetic means
    # purely to exercise the schema; provenance explicitly says so. They
    # are NOT independent evidence or measured relation strengths.
    points={(c.ident,pt.ident):pt for c in concepts for pt in c.points}
    calibrated=[]
    for rel in edges:
        u,v=points[rel.source],points[rel.target]
        estimates={}
        for pole in POLES:
            a=u.profile[pole].intensity; b=v.profile[pole].intensity
            mean=(a+b)/2 if a is not None and b is not None else None
            pu,pv=u.profile[pole].polarity,v.profile[pole].polarity
            signed=(pu+pv)/2 if pu is not None and pv is not None else None
            estimates[pole]=Measure(mean,signed,.25 if mean is not None else 0.,('illustrative_endpoint_mean_not_evidence',))
        calibrated.append(replace(rel, profile=estimates))
    return Matrice4D(concepts,tuple(calibrated))
