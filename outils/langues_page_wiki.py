"""Write the words page (wiki.html) for the website, from the langs/ folder: run it after approved changes.

    python outils/langues_page_wiki.py . wiki.html        (the kit folder, then the page to write)
"""
import json, sys
from pathlib import Path
K, OUT = Path(sys.argv[1]) / 'langs', Path(sys.argv[2])
cat = json.loads((K / 'catalogue.json').read_text(encoding='utf-8'))['ids']
variants = {d.name: dict(meta=json.loads((d / 'meta.json').read_text(encoding='utf-8')), strings=json.loads((d / 'strings.json').read_text(encoding='utf-8')))
            for d in sorted(K.iterdir()) if (d / 'meta.json').exists()}
data = dict(ids=cat, variants=variants, glossary=json.loads((K / 'glossaire.json').read_text(encoding='utf-8')),
            project=json.loads((K / 'projet.json').read_text(encoding='utf-8')), built=__import__('datetime').date.today().isoformat())
tpl = (Path(__file__).parent / 'langues_page_wiki.html').read_text(encoding='utf-8')
OUT.write_text(tpl.replace('__DATA__', json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')), encoding='utf-8')
print(OUT, len(cat), 'IDs,', len(variants), 'variants')
