"""Every text of the interface by its ID, in the language variant the person chose (1.22.0).

    tr('lab.vivant.lancer_le_plan', 'Lancer le plan')

The second argument is the source text, written in the code: it is shown when no variant has this ID.

A VARIANT is a folder langs/<tag>/ with meta.json and strings.json ({ID: text}). Tags follow BCP-47, the web
standard, with a private part after -x- that says how the text was made:
    fr, en                     the project's own texts
    ko-x-auto                  machine or AI translation, not checked by a native speaker
    ko-x-native                written or checked by native speakers
    ja-x-chan-native           native, using the terms of Bert Chan's AI & ALife Glossary
A variant names its parents in meta.json; a missing ID is looked up along that chain, then in its base language,
then in English, then the source text is shown. Nothing is ever blank.

Variants are read from the kit's langs/ folder and from <data folder>/langues/ (private variants: a clone of your own
repository, public or private). A private variant with the same tag wins over the kit's.

The chosen variant: environment variable ATELIER_VARIANT, else `variante` in config.json, else the launcher's
language (`langue`), else the system's language, else English.
"""
import json
import os
import re
import unicodedata
from pathlib import Path

KIT_LANGS = Path(__file__).resolve().parent.parent / 'langs'
ALIASES = {'de': 'de-x-auto', 'es': 'es-x-auto', 'ja': 'ja-x-auto', 'zh': 'zh-Hans-x-auto'}   # the kit's six languages of 1.21.0

_catalogs, _meta, _chain, _reverse, _seen = {}, {}, None, {}, {}


def private_langs():
    try:
        from .langues import settings
        chosen = settings().get('dossier')
    except Exception:
        chosen = None
    if chosen:
        return Path(chosen) / 'langues'
    return Path.home() / 'Documents' / 'Atelier primordial' / 'langues'


def folders():
    """Every variant folder, the private ones last so they win."""
    out = {}
    for root in (KIT_LANGS, private_langs()):
        if root.is_dir():
            for d in sorted(root.iterdir()):
                if (d / 'meta.json').exists():
                    out[d.name] = d
    return out


def meta(tag):
    if tag not in _meta:
        d = folders().get(tag)
        try:
            _meta[tag] = json.loads((d / 'meta.json').read_text(encoding='utf-8')) if d else {}
        except (OSError, ValueError):
            _meta[tag] = {}
    return _meta[tag]


def catalog(tag):
    if tag not in _catalogs:
        d = folders().get(tag)
        try:
            _catalogs[tag] = json.loads((d / 'strings.json').read_text(encoding='utf-8')) if d else {}
        except (OSError, ValueError):
            _catalogs[tag] = {}
    return _catalogs[tag]


def available():
    """(tag, name shown in the menu) for every variant found, the project's own first."""
    tags = list(folders())
    tags.sort(key=lambda t: (t not in ('en', 'fr'), t))
    return [(t, meta(t).get('name', t)) for t in tags]


def chosen():
    tag = os.environ.get('ATELIER_VARIANT')
    if not tag:
        try:
            from .langues import settings
            s = settings()
        except Exception:
            s = {}
        tag = s.get('variante') or s.get('langue')
    if not tag:
        try:
            from PySide6.QtCore import QLocale
            tag = QLocale.system().name()[:2]
        except Exception:
            tag = 'en'
    tag = ALIASES.get(tag, tag)
    return tag if tag in folders() or tag in ('en', 'fr') else 'en'


def base(tag):
    """The language of a tag: ja-x-chan-native -> ja, zh-Hans-x-auto -> zh-Hans."""
    return tag.split('-x-')[0]


def chain(tag=None):
    """The variants looked up, in order, for a missing ID."""
    out, todo = [], [tag or chosen()]
    while todo:
        t = todo.pop(0)
        if t and t not in out:
            out.append(t)
            todo += list(meta(t).get('parents', []))
    for t in (base(out[0]), ALIASES.get(base(out[0]).split('-')[0], ''), 'en'):
        if t and t not in out:
            out.append(t)
    return out


def reset(tag=None):
    """Forget what was read (after a variant was edited or chosen)."""
    global _chain
    _catalogs.clear(); _meta.clear(); _reverse.clear()
    _chain = chain(tag) if tag else None


def slots(text):
    """The {names} of a template: a translation must keep exactly the same ones."""
    import string
    try:
        return sorted({f for _, f, _, _ in string.Formatter().parse(text) if f is not None})
    except ValueError:
        return None


def tr(key, source):
    """The text of an ID in the chosen variant, or the source text. A text whose {slots} differ from the source's
    is skipped (it would break the window), and the next variant in the chain is used."""
    global _chain
    if _chain is None:
        _chain = chain()
    _seen[key] = source
    text, want = source, None
    for t in _chain:
        s = catalog(t).get(key)
        if s:
            if '{' in source or '{' in s:
                want = slots(source) if want is None else want
                if slots(s) != want:
                    continue
            text = s
            break
    ids = _reverse.setdefault(text, [])
    if key not in ids:
        ids.append(key)
    return text


def ids_of(text):
    """The IDs whose text, as shown now, is this text (for Ctrl+C on a field)."""
    if not text:
        return []
    clean = text.replace('&', '')
    return list(dict.fromkeys(_reverse.get(text, []) + _reverse.get(clean, [])))


def slug(text, size=40):
    """A readable ASCII piece of an ID from a text: 'Créer ce monde' -> 'creer_ce_monde'."""
    t = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()
    t = re.sub(r'[^a-z0-9]+', '_', t).strip('_')
    return (t[:size].rstrip('_') or 'texte')


def kit_id(english):
    """The ID of a kit text, from its English source (the kit's texts are keyed by their English)."""
    import hashlib
    return f"kit.{slug(english, 36)}.{hashlib.sha1(english.encode('utf-8')).hexdigest()[:4]}"


# Tables of labels kept by the engine (keys are saved in files, labels only shown). Each label gets the ID
# lab.label.<table>.<key>; the catalogue tool lists them, so contributors see them like any other text.
LABEL_TABLES = {
    'regnes': ('primordial.regnes', 'LABELS'),
    'vues': ('primordial.app.vivant', 'SHOW_LABELS'),     # the engine's views and the laws per spot (1.22.0)
    'bases': ('primordial.app.vivant', 'BASE_LABELS'),    # the base of the world (bases.py, 1.22.0)
    'barrieres': ('primordial.pile', 'BARRIER_LABELS'),
    'surfaces': ('primordial.surfaces', 'LABELS'),
    'faces': ('primordial.app.vivant', 'WORLD_FACES'),      # the key is the shown word
    'mots': ('primordial.i18n', 'ENGINE_WORDS'),             # words the engine gives to movements and pairs
    'reparations': ('primordial.immunite', 'REPAIR_WORDS'),   # how a CRISPR cut is repaired
    'substrats': ('primordial.boite', 'SUBSTRATS'),           # the Petri dishes: substrates, media, places, gaps,
    'milieux': ('primordial.boite', 'MILIEUX'),               # things to lay, sizes, states of a body
    'places': ('primordial.boite', 'PLACES'),
    'ecarts': ('primordial.boite', 'GAPS'),
    'objets': ('primordial.boite', 'ITEMS'),
    'tailles': ('primordial.boite', 'SIZES'),
    'etats': ('primordial.boite', 'STATES'),
}

# the engine names what bodies do with these words (tourbillons.name, corps pairs); shown through label('mots', word)
ENGINE_WORDS = ('immobile', 'tourne', 'spirale vers le centre', 'spirale vers le bord', 'tire vers le centre',
                'pousse vers le bord', "s'approche", "s'éloigne", 'réseau',
                'onde', 'porté par le courant', 'entre les deux',                                   # motifs
                'planeur', 'vers la nourriture', 'fuit la nourriture', 'vers la chaleur', 'fuit la chaleur',
                'vers où va la lumière', 'vers la fenêtre',                                         # gliders
                'plante', 'champignon', 'mangeur')                                                 # kingdoms


def label_id(table, key):
    return f'lab.label.{table}.{slug(str(key))}'


def label(table, key, text=None):
    """The shown label of a key of an engine table, in the chosen language (the key itself never changes)."""
    return tr(label_id(table, key), key if text is None else text)


def label_sources():
    """{id: (source, module)} for every label of LABEL_TABLES."""
    import importlib
    out = {}
    for table, (module, name) in LABEL_TABLES.items():
        table_ = getattr(importlib.import_module(module), name)
        for key, value in (table_.items() if isinstance(table_, dict) else ((k, k) for k in table_)):
            shown = value if isinstance(value, str) else value[0] if isinstance(value, tuple) and value and isinstance(value[0], str) else key
            out[label_id(table, key)] = (shown, module)
    return out


def tr_for(tag, key, source):
    """The text of an ID in a given variant, without changing the chosen one (the welcome window shows each choice)."""
    for t in chain(tag):
        text = catalog(t).get(key)
        if text and (('{' not in source and '{' not in text) or slots(text) == slots(source)):
            return text
    return source


def size(n):
    """A size in bytes, with units in the chosen language (budget.human keeps its units for the saved files)."""
    units = (tr('lab.unite.octets', 'o'), tr('lab.unite.kio', 'Kio'), tr('lab.unite.mio', 'Mio'), tr('lab.unite.gio', 'Gio'))
    for k, unit in enumerate(units):
        if n < 1024 or k == 3:
            return f'{n:.0f} {unit}' if k == 0 else f'{n:.1f} {unit}'
        n /= 1024
