"""Film the first mushroom (champignon.py): a 3D view of the jar, seen from the side and a little from above.

    python outils/film_champignon.py [--pas 900] [--chaque 6] [--dossier film_champignon]

Writes, in a new folder (never over an existing one): one PNG per kept step, three stills (the first mushroom
standing, its spores in the air, the last step) and facts.json. With ffmpeg on the PATH, also champignon.mp4.
The picture: the soil in faint brown, the free matter in the colour of its rule, the mushrooms (firm tissue) in the
colour of their rule, the spores in yellow. Seen through, as a jar of glass: nothing is cut.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from primordial import champignon as C, pile  # noqa: E402

SIDE_PX = 560
CLOSE = 13                                                           # the close-up's half side, in cells


def view(rgba, tilt=18., turn=35., up=3):
    """Front-to-back compositing of an RGBA volume (axis 0 up), turned and tilted: an (H, W, 3) uint8 picture."""
    from scipy import ndimage
    v = rgba.astype(np.float32) / 255.
    v[..., 3] = np.clip(v[..., 3] * .55, 0, 1)                       # see through
    v = v.repeat(up, 0).repeat(up, 1).repeat(up, 2)                  # finer cells for a sharper picture
    v[..., 3] = 1 - (1 - v[..., 3]) ** (1 / up)                      # the same opacity per cell of the world
    v = ndimage.rotate(v, turn, axes=(1, 2), reshape=True, order=1, mode='constant', cval=0.)
    v = ndimage.rotate(v, tilt, axes=(0, 2), reshape=True, order=1, mode='constant', cval=0.)
    img = np.zeros(v.shape[:2] + (3,))
    left = np.ones(v.shape[:2])
    for k in range(v.shape[2]):                                      # the eye looks along axis 2, from its low side
        a = v[:, :, k, 3]
        img += (left * a)[..., None] * v[:, :, k, :3]
        left *= 1 - a
    bg = np.array([.07, .08, .11])                                   # night
    img += left[..., None] * bg
    img = img[::-1]                                                  # up is up
    seen = left[::-1] < .995                                         # crop to what holds something
    rows, cols = np.where(seen.any(axis=1))[0], np.where(seen.any(axis=0))[0]
    if len(rows) and len(cols):
        pad = 6
        img = img[max(rows[0] - pad, 0):rows[-1] + pad, max(cols[0] - pad, 0):cols[-1] + pad]
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


CREAM = np.array([236, 222, 196], float)


def mushroom_colours(u, rgba):
    """The mushrooms in cream, tinted a little by the colour of their rule, firm."""
    body = u.tissue > 0
    if body.any():
        rule = rgba[body, :3].astype(float)
        rgba[body, :3] = (.72 * CREAM + .28 * rule).astype(np.uint8)
        rgba[body, 3] = 255
    return rgba


def frame(u, tick, facts):
    from PIL import Image, ImageDraw
    from PIL import ImageFont
    rgba = u.rgba(show='milieu')
    soil = u.soil & (rgba[..., 3] <= 22)
    rgba[soil, 3] = 7                                                # the soil, faint: the mycelium shows through
    rgba = mushroom_colours(u, rgba)
    pos = u.spore_pos                                                # spores on top of everything
    if len(pos):
        x, y, z = np.clip(np.rint(pos).astype(int), 0, np.array(u.G.shape) - 1).T
        rgba[x, y, z] = (255, 226, 70, 255)
    g, n = u.ground, np.array(u.G.shape)                             # close up: around the colony and its mushrooms
    if u.mushrooms:                                                  # the close-up follows the latest generation
        m = max(u.mushrooms, key=lambda m: (C.generation(u, m['rule']), -u.mushrooms.index(m)))
        cy, cz = m['y'], m['z']
    else:
        cy, cz = n[1] // 2, n[2] // 2
    r = CLOSE
    box = rgba[max(g - 10, 0):min(g + 14, n[0]), max(cy - r, 0):cy + r + 1, max(cz - r, 0):cz + r + 1]
    pic = Image.fromarray(view(box.copy(), up=5))
    w, h = pic.size
    scale = SIDE_PX / max(w, h)
    pic = pic.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    canvas = Image.new('RGB', (SIDE_PX, SIDE_PX + 72), (18, 20, 28))
    canvas.paste(pic, ((SIDE_PX - pic.size[0]) // 2, (SIDE_PX - pic.size[1]) // 2))
    whole = Image.fromarray(view(rgba, up=2))                         # the whole jar, small, in a corner
    ws = 150 / max(whole.size)
    whole = whole.resize((int(whole.size[0] * ws), int(whole.size[1] * ws)), Image.LANCZOS)
    canvas.paste(whole, (SIDE_PX - whole.size[0] - 8, 8))
    d = ImageDraw.Draw(canvas)
    d.rectangle([SIDE_PX - whole.size[0] - 9, 7, SIDE_PX - 7, whole.size[1] + 9], outline=(70, 75, 90))
    try:
        font = ImageFont.truetype('DejaVuSans.ttf', 15)
        small = ImageFont.truetype('DejaVuSans.ttf', 12)
    except OSError:
        font = small = ImageFont.load_default()
    gens = ', '.join(f"g{g} : {k}" for g, k in facts['murs_par_generation'].items()) or 'aucun'
    myc = ', '.join(f"g{g} {v:.0f}" for g, v in facts['mycelium_par_generation'].items()) or '0'
    d.text((12, SIDE_PX + 6), f"pas {tick}   champignons {facts['champignons']} (mûrs {facts['murs']})   "
                              f"spores dans l'air {facts['spores_air']}", fill=(225, 228, 235), font=font)
    d.text((12, SIDE_PX + 30), f"mycélium par génération {myc}   champignons mûrs par génération {gens}   "
                               f"spores posées {facts['spores_posees']}", fill=(170, 175, 190), font=small)
    d.text((12, SIDE_PX + 50), "Rouxel Lenia+ · Atelier primordial · rien ici n'est déclaré vivant", fill=(120, 125, 140), font=small)
    return canvas


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--pas', type=int, default=900)
    ap.add_argument('--chaque', type=int, default=6)
    ap.add_argument('--dossier', default='film_champignon')
    a = ap.parse_args(argv)
    folder = Path(a.dossier)
    k = 2
    while folder.exists():
        folder = Path(f'{a.dossier}_{k}')
        k += 1
    (folder / 'images').mkdir(parents=True)
    name, settings, side = C.world()
    u = pile.make(settings, n=side)
    m0 = u.total()
    log, stills, first_up, spores_seen = [], {}, None, None
    for t in range(a.pas + 1):
        if t:
            u.step()
        f = C.facts(u)
        if first_up is None and f['murs'] >= 1:
            first_up = t
            stills['1_champignon_debout.png'] = t
        if spores_seen is None and f['spores_air'] >= 60:
            spores_seen = t
            stills['2_spores_dans_l_air.png'] = t
        if f['generation_max'] >= 2 and '4_premier_champignon_ne_de_spores.png' not in stills:
            stills['4_premier_champignon_ne_de_spores.png'] = t
        if t % a.chaque == 0 or t in stills.values():
            img = frame(u, t, f)
            img.save(folder / 'images' / f'{t:05d}.png')
            for still, at in stills.items():
                if at == t:
                    img.save(folder / still)
            log.append(dict(pas=t, **{key: (round(v, 4) if isinstance(v, float) else v) for key, v in f.items()},
                            ecart=abs(u.total() - m0) / m0))
            print(t, f['murs_par_generation'], f['mycelium_par_generation'], flush=True)
    img.save(folder / '3_dernier_pas.png')
    (folder / 'facts.json').write_text(json.dumps(dict(monde=name, cote=side, pas=a.pas, journal=log, champignons=u.mushroom_log),
                                                  ensure_ascii=False, indent=1),
                                       encoding='utf-8')
    if shutil.which('ffmpeg'):
        frames = sorted((folder / 'images').glob('*.png'))
        listing = folder / 'images.txt'
        listing.write_text(''.join(f"file 'images/{p.name}'\nduration {1 / 12}\n" for p in frames), encoding='utf-8')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(listing), '-vf',
                        'format=yuv420p', '-r', '24', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                        str(folder / 'champignon.tmp.mp4')], check=True)
        (folder / 'champignon.tmp.mp4').rename(folder / 'champignon.mp4')
    print(folder)


if __name__ == '__main__':
    main()
