"""Your view, online, hosted by you: a film capture turned into one web page that any static host can serve.

    python -m primordial web DOSSIER_CAPTURE [--taille 640]     makes DOSSIER_CAPTURE/site_web_<time>/
    python -m primordial servir DOSSIER_SITE [--port 8000]      serves it on this computer (and your local network)

The page needs no server program, no database and no account: it is HTML, a little JavaScript and pictures.
Put the folder on GitHub Pages, Netlify, Cloudflare Pages, your own web server or a NAS (HEBERGER.md says how).
The pictures take the look set in the launcher (Settings). Nothing is sent anywhere by the kit.
"""
import csv
import json
import sys
import time
from functools import partial
from pathlib import Path

import numpy as np

from . import VERSION, rendu

TOOLS = ('regnes', 'crispr', 'matiere', 'dessus', 'ouvert')


def _load(path, side):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage
    img = QImage(str(path)).convertToFormat(QImage.Format.Format_RGB888)
    img = img.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    w, h, bpl = img.width(), img.height(), img.bytesPerLine()
    a = np.frombuffer(img.constBits(), np.uint8, count=bpl * h).reshape(h, bpl)[:, :w * 3].reshape(h, w, 3).copy()
    return a


def _save_jpg(a, path):
    from PySide6.QtGui import QImage
    h, w, _ = a.shape
    a = np.ascontiguousarray(a)
    QImage(a.data, w, h, 3 * w, QImage.Format.Format_RGB888).save(str(path), 'JPG', 88)


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    src = Path(argv[0])
    side = int(argv[argv.index('--taille') + 1]) if '--taille' in argv else 640
    worlds = [d for d in sorted(src.iterdir()) if (d / 'images.csv').exists()]
    if not worlds:
        raise SystemExit(f'No film capture in {src} (folders with images.csv): make one with "film" first.')
    out = src / f'site_web_{time.strftime("%Y%m%d_%H%M%S")}'
    out.mkdir()
    look = rendu.current()
    data = dict(format='primordial-web/1', kit=VERSION, cree=time.strftime('%Y-%m-%d %H:%M'), mondes=[])
    total = sum(sum(1 for _ in open(d / 'images.csv', encoding='utf-8')) - 1 for d in worlds)
    done, t0 = 0, time.time()
    for d in worlds:
        rows = list(csv.DictReader(open(d / 'images.csv', encoding='utf-8')))
        fiche = json.loads((d / 'fiche.json').read_text(encoding='utf-8')) if (d / 'fiche.json').exists() else {}
        (out / 'images' / d.name).mkdir(parents=True)
        w = dict(nom=d.name, montre=fiche.get('montre', d.name), graine=fiche.get('graine'), cote=fiche.get('cote'),
                 run=[], outils={}, coupe=[], tours=[])
        for r in rows:
            name = Path(r['image']).with_suffix('.jpg').name
            _save_jpg(rendu.apply(_load(d / r['image'], side), look), out / 'images' / d.name / name)
            item = dict(f=f'images/{d.name}/{name}', pas=int(r['pas']), regles=int(r['regles_presentes']),
                        d=float(r['diversite']), coupes=int(r['coupes']))
            if r['outil'] == 'especes':
                w['run'].append(item)
            elif r['outil'] in TOOLS:
                w['outils'].setdefault(r['outil'], []).append(item)
            elif r['outil'] == 'coupe':
                w['coupe'].append(item)
            elif r['outil'] == 'tour':
                w['tours'].append(item)
            done += 1
            if done % 50 == 0:
                left = (time.time() - t0) / done * (total - done)
                print(f'  {done} of {total} pictures (about {left / 60:.0f} min left)', flush=True)
        data['mondes'].append(w)
    (out / 'donnees.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    (out / 'index.html').write_text(PAGE.replace('__KIT__', VERSION), encoding='utf-8')
    (out / 'HEBERGER.md').write_text(HOSTING, encoding='utf-8')
    print(f'\nThe page is ready: {out}\nLook at it here: python -m primordial servir "{out}"\nTo put it online: see HEBERGER.md in that folder.', flush=True)
    return out


def serve(argv):
    import http.server
    import socket
    if not argv:
        raise SystemExit('python -m primordial servir DOSSIER_SITE [--port 8000]')
    folder = Path(argv[0])
    port = int(argv[argv.index('--port') + 1]) if '--port' in argv else 8000
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
    try:
        here = socket.gethostbyname(socket.gethostname())
    except OSError:
        here = 'this-computer'
    print(f'Serving {folder}\n  on this computer:   http://localhost:{port}/\n  on your network:    http://{here}:{port}/\n'
          'Stop with Ctrl+C (or Stop in the launcher). This is for looking and showing, not a public server.', flush=True)
    http.server.ThreadingHTTPServer(('', port), handler).serve_forever()


HOSTING = """# Put your view online (you host it, nobody else)

This folder is a complete web page: `index.html`, `donnees.json` and the `images` folder. It needs no server
program, no database and no account. Any host that serves files works. Keep the folder as it is.

## Look at it first, on your computer

    python -m primordial servir "<this folder>"

then open http://localhost:8000/ . (Opening index.html directly from the disk may not load the pictures in some
browsers; a local server avoids that.)

## GitHub Pages (free)

1. Create a repository on github.com, for example `my-atelier-view`.
2. Upload everything in this folder to it (Add file > Upload files), with `index.html` at the top.
3. Settings > Pages > Source: "Deploy from a branch", branch `main`, folder `/ (root)`. Save.
4. After a minute the page is at https://<your-name>.github.io/my-atelier-view/

## Netlify or Cloudflare Pages (free)

Drag this folder onto the "deploy" area of app.netlify.com/drop (Netlify), or create a Pages project and upload it
(Cloudflare). They give you an address at once.

## Your own server, a NAS, a school or lab web space

Copy the folder anywhere the web server publishes files (for example /var/www/html/atelier/ with nginx or Apache).
Nothing to configure.

## What to write beside it

Say which kit made it (the page shows it), which world and seed, and link the paper:
https://doi.org/10.5281/zenodo.24926102 . One world, one seed: an observation, not a result.
Nothing here is declared alive.
"""

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atelier primordial · a 3D Flow-Lenia world</title>
<style>
:root{--bg:#f6f4ee;--ink:#1b1e27;--soft:#565d70;--line:#dcdfe6;--teal:#0f7f72;--panel:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#0f1117;--ink:#e9ecf4;--soft:#a3abbe;--line:#2a2f3d;--teal:#4fd1c0;--panel:#161a24}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:900px;margin:0 auto;padding:16px}
h1{font-size:1.4rem;margin:.2rem 0}.soft{color:var(--soft)}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}
select,button{font:inherit;padding:6px 10px;border-radius:8px;border:1px solid var(--line);background:var(--panel);color:var(--ink);cursor:pointer}
button.on{background:var(--teal);color:var(--bg);border-color:var(--teal)}
.stage{position:relative;background:var(--panel);border:1px solid var(--line);border-radius:14px;overflow:hidden;touch-action:none}
.stage img{display:block;width:100%;height:auto;user-select:none;-webkit-user-drag:none}
.counters{display:flex;gap:24px;flex-wrap:wrap;margin:10px 0;font-variant-numeric:tabular-nums}
.big{font-size:1.8rem;font-weight:750}
input[type=range]{width:100%}
footer{margin-top:24px;font-size:.85rem;color:var(--soft)}
</style>
</head>
<body>
<main>
<h1>Atelier primordial · a 3D Flow-Lenia world</h1>
<div class="soft" id="what"></div>
<div class="bar">
<select id="world"></select>
<button id="play">Pause</button>
<span class="soft">View:</span>
<span id="views"></span>
</div>
<div class="stage" id="stage"><img id="img" alt="The world, drawn by the jar"></div>
<input type="range" id="time" min="0" max="0" value="0" aria-label="Step">
<div class="counters">
<div><div class="soft">step</div><div class="big" id="pas">0</div></div>
<div><div class="soft">rules present</div><div class="big" id="regles">0</div></div>
<div><div class="soft">effective number of rules</div><div class="big" id="d">0</div></div>
<div id="cutsbox"><div class="soft">CRISPR cuts so far</div><div class="big" id="coupes">0</div></div>
</div>
<div class="soft">Drag sideways on the picture to scrub through time. The views show the same instant through the lab's tools.</div>
<footer>Made with the Atelier primordial open kit __KIT__ · paper: <a href="https://doi.org/10.5281/zenodo.24926102">doi:10.5281/zenodo.24926102</a> ·
built on Lenia (Bert Chan) and Flow-Lenia (Plantec et al.) · one world, one seed: an observation, not a result. Nothing here is declared alive.</footer>
</main>
<script>
const NAMES={run:'by rule',regnes:'by kingdom',crispr:'by CRISPR',matiere:'by matter',dessus:'from above',ouvert:'opened',coupe:'cut plane',tours:'turn'};
let D,W,view='run',i=0,playing=true,timer=null;
const $=id=>document.getElementById(id);
fetch('donnees.json').then(r=>r.json()).then(d=>{D=d;
  d.mondes.forEach((w,k)=>{const o=document.createElement('option');o.value=k;o.textContent=w.montre+(w.graine?' · seed '+w.graine:'');$('world').appendChild(o)});
  $('world').onchange=()=>pick(+$('world').value);pick(0);loop();});
function frames(){if(view==='run')return W.run;if(view==='coupe')return W.coupe;if(view==='tours')return W.tours;return W.outils[view]||[]}
function pick(k){W=D.mondes[k];$('what').textContent=W.montre+(W.cote?' · cube of '+W.cote+' cells a side':'');
  const v=$('views');v.innerHTML='';['run','regnes','crispr','matiere','dessus','ouvert','coupe','tours'].forEach(n=>{
    const f=n==='run'?W.run:n==='coupe'?W.coupe:n==='tours'?W.tours:W.outils[n];if(!f||!f.length)return;
    const b=document.createElement('button');b.textContent=NAMES[n];b.onclick=()=>setView(n);b.dataset.v=n;v.appendChild(b)});
  $('cutsbox').style.display=W.run.some(f=>f.coupes>0)?'':'none';setView('run');}
function setView(n){const pas=(frames()[i]||{}).pas||0;view=n;const f=frames();
  i=f.reduce((best,x,k)=>Math.abs(x.pas-pas)<Math.abs(f[best].pas-pas)?k:best,0);
  if(n==='coupe'||n==='tours')i=0;$('time').max=f.length-1;
  document.querySelectorAll('#views button').forEach(b=>b.classList.toggle('on',b.dataset.v===n));show();}
function show(){const f=frames()[i];if(!f)return;$('img').src=f.f;$('time').value=i;$('pas').textContent=f.pas;
  $('regles').textContent=f.regles;$('d').textContent=f.d.toFixed(1);$('coupes').textContent=f.coupes;}
function loop(){clearInterval(timer);timer=setInterval(()=>{if(!playing)return;const f=frames();i=(i+1)%f.length;show()},view==='run'?90:260);}
$('play').onclick=()=>{playing=!playing;$('play').textContent=playing?'Pause':'Play'};
$('time').oninput=e=>{i=+e.target.value;show()};
let x0=null;$('stage').onpointerdown=e=>{x0=e.clientX;playing=false;$('play').textContent='Play'};
window.onpointerup=()=>x0=null;$('stage').onpointermove=e=>{if(x0===null)return;const f=frames(),dx=e.clientX-x0;
  if(Math.abs(dx)>6){i=Math.max(0,Math.min(f.length-1,i+Math.sign(dx)));x0=e.clientX;show()}};
document.querySelectorAll('#views').forEach(()=>0);new MutationObserver(loop).observe($('views'),{childList:true});
</script>
</body>
</html>
"""


if __name__ == '__main__':
    main(sys.argv[1:])
