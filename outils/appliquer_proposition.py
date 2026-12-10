"""Apply one approved proposal from the words page to the language files.

    python outils/appliquer_proposition.py ISSUE_BODY_FILE      (the GitHub workflow passes the issue's text)

The issue text holds one fenced block ```atelier-proposition ... ``` with JSON, written by the words page:
  {"variant": "ko-x-native", "id": "lab.window.lancer_le_plan", "text": "...", ...}     one text
  {"new_variant": {"tag": "ko-x-native", "language": "ko", "method": "native", "name": "...", "parents": ["en"]}}
Everything in the issue is treated as data. The script checks the ID exists, the tag is well formed, the text is
plain (no markup, under 2,000 characters), then writes langs/<variant>/strings.json (or the new variant's folder)
and prints one line for the commit message. It refuses anything else, and says why.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGS = ROOT / 'langs'
TAG = re.compile(r'^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*(-x-[a-z0-9]{1,8}(-[a-z0-9]{1,8})*)?$')
METHODS = {'native', 'auto', 'chan-native', 'source'}


class Refused(Exception):
    pass


def block(body):
    m = re.findall(r'```atelier-proposition\s*\n(.*?)\n```', body, flags=re.S)
    if len(m) != 1:
        raise Refused('the issue must hold exactly one ```atelier-proposition``` block')
    try:
        data = json.loads(m[0])
    except ValueError as e:
        raise Refused(f'the block is not valid JSON: {e}')
    if not isinstance(data, dict):
        raise Refused('the block must be one JSON object')
    return data


def plain(text, size=2000):
    if not isinstance(text, str) or not text.strip():
        raise Refused('the text is empty')
    if len(text) > size:
        raise Refused(f'the text is longer than {size} characters')
    if re.search(r'<\s*/?\s*[a-zA-Z]|[\x00-\x08\x0b\x0c\x0e-\x1f]', text):
        raise Refused('the text holds markup or control characters')
    return text


def write_json(path, data):
    path.write_text(json.dumps(dict(sorted(data.items())) if path.name == 'strings.json' else data, ensure_ascii=False, indent=1) + '\n',
                    encoding='utf-8')


def apply(data):
    ids = json.loads((LANGS / 'catalogue.json').read_text(encoding='utf-8'))['ids']
    if 'new_variant' in data:
        nv = data['new_variant']
        tag = str(nv.get('tag', ''))
        if not TAG.match(tag):
            raise Refused(f'{tag!r} is not a language tag (examples: ko-x-native, pt-BR-x-auto)')
        if (LANGS / tag).exists():
            raise Refused(f'{tag} already exists')
        method = nv.get('method')
        if method not in METHODS:
            raise Refused(f'method must be one of {sorted(METHODS)}')
        parents = [p for p in nv.get('parents') or ['en'] if isinstance(p, str)]
        for p in parents:
            if not (LANGS / p / 'meta.json').exists():
                raise Refused(f'parent {p} does not exist')
        (LANGS / tag).mkdir()
        write_json(LANGS / tag / 'meta.json', dict(tag=tag, name=plain(str(nv.get('name') or tag), 80), language=str(nv.get('language') or tag.split('-x-')[0]),
                                                   method=method, notes='Created from the words page.', parents=parents, authors=[],
                                                   licence='CC BY 4.0', visibility='public'))
        write_json(LANGS / tag / 'strings.json', {})
        return f'langs: new variant {tag}'
    tag, key = str(data.get('variant', '')), str(data.get('id', ''))
    if not TAG.match(tag) or not (LANGS / tag / 'meta.json').exists():
        raise Refused(f'variant {tag!r} does not exist: propose it as a new variant first')
    if key not in ids:
        raise Refused(f'ID {key!r} is not in langs/catalogue.json')
    text = plain(data.get('text'))
    import string

    def slots(t):
        try:
            return sorted({f for _, f, _, _ in string.Formatter().parse(t) if f is not None})
        except ValueError:
            return None
    if slots(text) != slots(ids[key]['source']):
        raise Refused(f"the text must keep exactly the slots of the source: {slots(ids[key]['source'])} (it has {slots(text)})")
    path = LANGS / tag / 'strings.json'
    strings = json.loads(path.read_text(encoding='utf-8'))
    if strings.get(key) == text:
        raise Refused('the variant already has exactly this text')
    strings[key] = text
    write_json(path, strings)
    return f'langs({tag}): {key}'


def main():
    body = Path(sys.argv[1]).read_text(encoding='utf-8')
    try:
        print(apply(block(body)))
        return 0
    except Refused as e:
        print(f'REFUSED: {e}')
        return 2


if __name__ == '__main__':
    sys.exit(main())
