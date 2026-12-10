"""Write the models page (models.html) for the website, from the kit's modeles/ folder: run it after a model changes.

    python outils/page_modeles.py . SITE_FOLDER        (the kit folder, then the website's folder)

It writes models.html, models_worker.js, models_driver.py, models_compare.py and one models_<name>.py per model,
beside the Pyodide files the website already has (pyodide.js, the NumPy wheel...). The browser runs the same files
as the desktop window.
"""
import json
import shutil
import sys
from pathlib import Path

KIT, SITE = Path(sys.argv[1]), Path(sys.argv[2])
HERE = Path(__file__).parent / 'page_modeles'
FIRST = ('rouxel_lenia', 'lenia', 'asymptotic_lenia', 'flow_lenia', 'mace', 'gray_scott', 'metaordial')
models = sorted((p.stem for p in (KIT / 'modeles').glob('*.py') if p.name not in ('compare.py', 'check_model.py', 'monde_partage.py')),
                key=lambda s: (FIRST.index(s) if s in FIRST else len(FIRST), s))
if not (SITE / 'pyodide.js').exists():
    sys.exit(f'{SITE} has no pyodide.js: this page needs the Pyodide files of the website (play.html uses the same).')
files = [('models_compare.py', 'compare.py'), ('models_driver.py', 'models_driver.py')] + [(f'models_{m}.py', f'{m}.py') for m in models]
shutil.copyfile(KIT / 'modeles' / 'compare.py', SITE / 'models_compare.py')
shutil.copyfile(HERE / 'models_driver.py', SITE / 'models_driver.py')
shutil.copyfile(HERE / 'models_worker.js', SITE / 'models_worker.js')
for m in models:
    shutil.copyfile(KIT / 'modeles' / f'{m}.py', SITE / f'models_{m}.py')
p = json.loads((KIT / 'langs' / 'projet.json').read_text(encoding='utf-8'))
config = dict(repo=p.get('repo', ''), branch=p.get('branch', 'main'), files=files)
chan = json.loads((KIT / 'langs' / 'glossaire.json').read_text(encoding='utf-8')).get('chan_link', '')
page = (HERE / 'models_template.html').read_text(encoding='utf-8').replace('__CONFIG__', json.dumps(config)).replace('__CHAN__', chan)
(SITE / 'models.html').write_text(page, encoding='utf-8')
print(SITE / 'models.html', len(models), 'models:', ', '.join(models))
