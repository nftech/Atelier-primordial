"""2 x 2 clip of one traveller after removing each channel: control, red, green, blue emptied (exploratory).
Each panel: a camera at a fixed angle following the body, a ghost of where the branch started, the distance so far.
  python ko_clip.py CODE"""
import json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
CODE = sys.argv[1]; H = Path('/home/claude/openspace'); OUTD = H / 'clips'; OUTD.mkdir(exist_ok=True)
NAME = {e['code']: e['nom'].rsplit(' (', 1)[0] for e in json.load(open('/tmp/e10open/res/resultats.json'))['catalogue']}[CODE]
CONDS = [('none', 'nothing removed'), (0, 'red removed'), (1, 'green removed'), (2, 'blue removed')]
D = {}
for c, _ in CONDS:
    z = np.load(H / f'ko_{CODE}_{c}.npz'); D[c] = (z['path'], z['idx'], z['val'].astype(np.float32), np.concatenate([[0], np.cumsum(z['n'])]))
B = 48; PW, PH = 900, 400
el, az = np.radians(25), np.radians(40)
back = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
fwd = -back; upv = np.array([0, 0, 1.]); right = np.cross(fwd, upv); right /= np.linalg.norm(right); camup = np.cross(right, fwd)
DIST, F = 36., 1.1 * PH
DEPTH = np.array([1, 8, 12, 16, 20, 25, 31, 38, 46, 56, 80.])
vmax = np.percentile(D['none'][2].sum(1), 99.5)
FB, FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
f_t, f_s, f_m = ImageFont.truetype(FB, 34), ImageFont.truetype(FR, 22), ImageFont.truetype(FR, 22)
def panel(c, f):
    path, idx, val, st = D[c]
    P = idx[st[f]:st[f + 1]].astype(float); V = val[st[f]:st[f + 1]]
    centre = np.full(3, B / 2.); cam = centre + back * DIST
    q = P - cam; z = q @ fwd; ok = z > 1
    x = PW / 2 + F * (q @ right)[ok] / z[ok]; y = PH / 2 - F * (q @ camup)[ok] / z[ok]
    inb = (x > 0) & (x < PW - 1) & (y > 0) & (y < PH - 1)
    yy, xx, dd, VV = y[inb].astype(int), x[inb].astype(int), z[ok][inb], np.clip(V[ok][inb] / vmax * 1.4, 0, None)
    out = np.zeros((PH, PW, 3), np.float32)
    for lo, hi in zip(DEPTH[:-1], DEPTH[1:]):        # each cell blurred to its own size on screen, so the grid never shows
        m = (dd >= lo) & (dd < hi)
        if not m.any(): continue
        buf = np.zeros((PH, PW, 3), np.float32); np.add.at(buf, (yy[m], xx[m]), VV[m])
        out += cv2.GaussianBlur(buf, (0, 0), .5 * F / ((lo + hi) / 2))
    return out
G0 = -np.log(0.08) / (np.percentile(panel('none', 0).max(2), 99.9) + 1e-9)
nfr = len(D['none'][3]) - 1
FRD = Path(f'/tmp/ko_{CODE}'); FRD.mkdir(exist_ok=True); k = 0
for f in list(range(nfr)) + [nfr - 1] * 25:
    canvas = np.full((1080, 1920, 3), (21, 15, 14), np.uint8)
    im = Image.fromarray(canvas); dr = ImageDraw.Draw(im)
    for i, (c, label) in enumerate(CONDS):
        x0, y0 = 40 + (i % 2) * (PW + 40), 140 + (i // 2) * (PH + 40)
        pan = (np.clip(1 - np.exp(-panel(c, f) * G0), 0, 1) * 255).astype(np.uint8)
        pan = np.maximum(pan, np.array([20, 17, 24], np.uint8))
        im.paste(Image.fromarray(pan), (x0, y0))
        path = D[c][0]; p0 = path[0]; pf = path[f]
        d = float(np.linalg.norm(pf - p0)) if not np.isnan(pf).any() else float('nan')
        dr.rectangle([x0, y0, x0 + PW, y0 + PH], outline=(80, 85, 95))
        dr.text((x0 + 14, y0 + 10), label, font=f_m, fill=(235, 235, 240))
        dr.text((x0 + PW - 14, y0 + 10), f'{d:.0f} cells' if d == d else 'no body', font=f_m, fill=(255, 214, 140), anchor='ra')
    dr.text((40, 26), f'{NAME}: which channels does it need to travel?', font=f_t, fill=(240, 240, 246))
    dr.text((40, 74), 'Open space. After 600 steps, one channel is emptied and the run goes on for 1,400 steps. The camera follows the body.', font=f_s, fill=(165, 170, 185))
    dr.text((1880, 26), f'step {600 + 20 * f:,}', font=f_t, fill=(255, 214, 140), anchor='ra')
    dr.text((40, 1040), 'Rouxel Lenia+ · Study 10 traveller, exploratory unplanned run, 17 Dec 2026 · engine unchanged', font=f_m, fill=(120, 125, 140))
    im.save(FRD / f'{k:05d}.jpg', quality=90); k += 1
dst = OUTD / f'channels_{CODE}_{NAME.replace(" ", "_")}.mp4'; tmp = OUTD / f'{CODE}.tmp.mp4'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '12', '-i', str(FRD / '%05d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(tmp)], check=True)
tmp.rename(dst); subprocess.run(['cp', str(FRD / f'{nfr - 1:05d}.jpg'), str(OUTD / f'{CODE}_channels.jpg')]); subprocess.run(['rm', '-rf', str(FRD)]); print(dst, k)
