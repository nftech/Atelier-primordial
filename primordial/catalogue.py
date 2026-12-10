"""The written side of a tour: one row per creature, a CSV and a page that
shows every picture with its measures. Plain files, no script in the page."""
import html
import re

COLUMNS = ('n', 'code', 'nom', 'dim', 'R', 'T', 'b', 'm', 's', 'exemplaires', 'monde', 'pas', 'etat', 'masse_depart', 'masse_min',
           'masse_max', 'masse_fin', 'trajet_voxels', 'trajet_en_R', 'image')


def file_name(n, code):
    return f"{n:03d}_{re.sub(r'[^A-Za-z0-9_-]', '_', code) or 'sans_code'}.png"


def write_csv(path, rows):
    with open(path, 'x', encoding='utf-8-sig', newline='') as f:
        f.write(';'.join(COLUMNS) + '\n')
        for r in rows:
            f.write(';'.join(str(r.get(c, '')).replace(';', ',') for c in COLUMNS) + '\n')
    return path


def write_html(path, rows, title, note=''):
    e = html.escape
    cards = []
    for r in rows:
        state = r['etat']
        cards.append(
            f'<figure class="{"gone" if state != "présent" else ""}"><img loading="lazy" src="{e(r["image"])}" alt="">'
            f'<figcaption><b>{e(str(r["nom"]) or "(sans nom)")}</b> <span>{e(str(r["code"]))}</span><br>'
            f'R {r["R"]} · T {r["T"]} · b {e(str(r["b"]))} · m {r["m"]} · s {r["s"]}<br>'
            f'{e(state)} après {r["pas"]} pas · masse {r["masse_depart"]} → {r["masse_fin"]}<br>'
            f'trajet {r["trajet_voxels"]} voxels ({r["trajet_en_R"]} R)</figcaption></figure>')
    present = sum(r['etat'] == 'présent' for r in rows)
    page = f'''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<style>
body {{ background:#14151c; color:#e6e6ea; font:14px/1.45 system-ui, sans-serif; margin:24px; }}
h1 {{ font-size:20px; margin:0 0 4px; }} p {{ color:#9a9cab; margin:0 0 18px; max-width:70em; }}
main {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(250px, 1fr)); gap:14px; }}
figure {{ margin:0; background:#1b1c24; border:1px solid #2a2c38; border-radius:6px; overflow:hidden; }}
figure.gone {{ opacity:.55; }} img {{ width:100%; display:block; image-rendering:pixelated; background:#0e0f14; }}
figcaption {{ padding:8px 10px; font-size:12.5px; color:#b9bbc8; }} figcaption b {{ color:#ffbe3c; font-size:14px; }}
figcaption span {{ color:#7f8291; }}
</style>
<h1>{e(title)}</h1>
<p>{len(rows)} créature(s), dont {present} encore présente(s) à la fin de leur passage. {e(note)}
Lenia ne conserve pas la masse ; rien ici n’est déclaré vivant. Créatures et règle : Bert Wang-Chak Chan, licence MIT.</p>
<main>
{chr(10).join(cards)}
</main></html>'''
    with open(path, 'x', encoding='utf-8') as f:
        f.write(page)
    return path
