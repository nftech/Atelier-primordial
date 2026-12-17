"""Perspective clip of one medium-map run: a glider in a slope of one channel, seen from above and behind.
The floor is the plane of the turn (its heading in empty space, and the way the slope rises), tinted by the medium.
The grey line on the floor is the path in empty space from the same start; the bright line is the path in the slope.
  python persp_med.py CODE COND [test]"""
import json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/claude/openspace')
import medium_runs as MR
CODE, COND = sys.argv[1], sys.argv[2]; TEST = len(sys.argv) > 3
H = Path('/home/claude/openspace'); OUTD = H / 'clips'
NAME = {e['code']: e['nom'].rsplit(' (', 1)[0] for e in json.load(open('/tmp/e10open/res/resultats.json'))['catalogue']}[CODE]
kind, ch = COND.split('_'); ch = int(ch)
p0, h = MR.heading(CODE); u = MR.uphill(CODE, kind); w = np.cross(h, u); E = np.stack([h, u, w], 1)   # columns: forward, uphill, up
mapf = MR.make_map(CODE, COND)
z = np.load(H / f'med_{CODE}_{COND}.npz'); IDX, VAL, NN, ORG = z['idx'], z['val'].astype(np.float32), z['n'], z['origin']
ST = np.concatenate([[0], np.cumsum(NN)]); NF = len(NN)
path = (z['path'] - p0) @ E
ctrl = (np.load(H / f'ko_{CODE}_none.npz')['path'] - p0) @ E
B = 48


def frame(f):
    a, b = ST[f], ST[f + 1]
    X = ORG[f] + IDX[a:b].astype(float)
    M = mapf(X[:, 0], X[:, 1], X[:, 2]).T.astype(np.float32)
    return (X - p0) @ E, np.clip(VAL[a:b] - M, 0, None)


W, Hh = 1920, 1080
def body_low(f):
    P, V = frame(f); T = V.sum(1); return P[T > .05 * T.max(), 2].min()
lo = min(body_low(f) for f in range(0, NF, 10)) - 3
fl = lambda P: np.concatenate([P[..., :2], np.full(P.shape[:-1] + (1,), lo)], -1)
upv = np.array([0, 0, 1.]); el, az = np.radians(34), np.radians(24)          # from the poor side, a bit from behind
back = np.cos(el) * (np.cos(az) * np.array([0, -1, 0.]) + np.sin(az) * np.array([-1, 0, 0.])) + np.sin(el) * upv
fwd = -back; right = np.cross(fwd, upv); right /= np.linalg.norm(right); camup = np.cross(right, fwd)
F = 1.05 * W
ok_ = ~np.isnan(path[:, 0])
x0, x1 = np.floor(min(np.nanmin(path[:, 0]), 0) / 10) * 10 - 10, np.ceil(max(np.nanmax(path[:, 0]), ctrl[:, 0].max()) / 10) * 10 + 10
y0 = np.floor(min(np.nanmin(path[:, 1]), ctrl[:, 1].min(), -20) / 10) * 10 - 10; y1 = np.ceil(max(np.nanmax(path[:, 1]), ctrl[:, 1].max(), 20) / 10) * 10 + 10
ext = np.concatenate([path[ok_], ctrl, fl(path[ok_]), fl(ctrl), [[x0, y0, lo], [x1, y1, lo], [x0, y1, lo], [x1, y0, lo]]])
target = (ext.min(0) + ext.max(0)) / 2
def raw(P, cam):
    q = P - cam; return np.stack([F * (q @ right) / (q @ fwd), -F * (q @ camup) / (q @ fwd)], -1), q @ fwd
for dist in np.arange(30, 3000, 5.):
    cam = target + back * dist; xy, zz = raw(ext, cam)
    if (zz > 5).all() and (xy.max(0)[0] - xy.min(0)[0]) < 0.84 * W and (xy.max(0)[1] - xy.min(0)[1]) < 0.66 * Hh: break
xy, _ = raw(ext, cam); cx = W / 2 - (xy.max(0)[0] + xy.min(0)[0]) / 2; cy = Hh * 0.55 - (xy.max(0)[1] + xy.min(0)[1]) / 2
def proj(P):
    q = P - cam; zz = q @ fwd
    return np.stack([cx + F * (q @ right) / zz, cy - F * (q @ camup) / zz], -1), zz
cell = F / dist
vmax = np.percentile(np.concatenate([frame(f)[1].sum(1) for f in range(0, NF, 15)]), 99.5)
def splat(P, C, sigma):
    xy, zz = proj(P); ok = (zz > 1) & (xy[:, 0] > 0) & (xy[:, 0] < W - 1) & (xy[:, 1] > 0) & (xy[:, 1] < Hh - 1)
    buf = np.zeros((Hh, W, C.shape[1]), np.float32); xi = xy[ok].astype(int)
    np.add.at(buf, (xi[:, 1], xi[:, 0]), C[ok]); out = cv2.GaussianBlur(buf, (0, 0), sigma)
    return out[:, :, None] if out.ndim == 2 else out
# --- static: floor tinted by the medium, grid, control path, start ghost
gx, gy = np.meshgrid(np.arange(x0, x1, .5), np.arange(y0, y1, .5))
G = np.stack([gx.ravel(), gy.ravel(), np.full(gx.size, lo)], 1); dens = np.clip(MR.D * (1 + G[:, 1] / 20), 0, 2 * MR.D) / (2 * MR.D)
col = np.array([[.85, .25, .30], [.25, .70, .35], [.25, .45, .95]][ch], np.float32)
cnt = splat(G, np.ones((len(G), 1), np.float32), max(1., cell * .35))[:, :, 0]
avg = splat(G, (dens[:, None] * col[None]).astype(np.float32), max(1., cell * .35)) / np.maximum(cnt, 1e-9)[:, :, None]
inside = np.clip(cnt / (np.percentile(cnt[cnt > 0], 50) + 1e-9), 0, 1)
base = np.zeros((Hh, W, 3), np.float32); base[:] = (0.05, 0.055, 0.075)
base = base + avg * .32 * inside[:, :, None]
grid = np.zeros((Hh, W, 3), np.uint8)
for v in np.arange(x0, x1 + 1, 10):
    p, _ = proj(np.array([[v, y0, lo], [v, y1, lo]])); cv2.line(grid, tuple(p[0].astype(int)), tuple(p[1].astype(int)), (80, 90, 105), 1, cv2.LINE_AA)
for v in np.arange(y0, y1 + 1, 10):
    p, _ = proj(np.array([[x0, v, lo], [x1, v, lo]])); cv2.line(grid, tuple(p[0].astype(int)), tuple(p[1].astype(int)), (80, 90, 105), 1, cv2.LINE_AA)
base = np.maximum(base, grid[:, :, ::-1].astype(np.float32) / 255 * .9)
P0, V0 = frame(0)
Pm, Vm = frame(NF // 2); GAIN = -np.log(0.08) / (np.percentile(splat(Pm, np.clip(Vm / vmax * 1.4, 0, None), max(1., cell * .55)).max(2), 99.95) + 1e-9)
ghost = (1 - np.exp(-splat(P0, V0.sum(1, keepdims=True) / vmax * np.array([[1, 1, 1.05]], np.float32), max(1., cell * .6)) * GAIN)) * .38
FB, FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
f_t, f_s, f_m, f_b = ImageFont.truetype(FB, 34), ImageFont.truetype(FR, 22), ImageFont.truetype(FR, 20), ImageFont.truetype(FB, 26)
CW = ['red', 'green', 'blue'][ch]
FRD = Path(f'/tmp/pm_{CODE}_{COND}'); FRD.mkdir(exist_ok=True); k = 0
frames = [NF // 2, NF - 1] if TEST else list(range(NF)) + [NF - 1] * 30
for f in frames:
    t = 20 * f; P, V = frame(f)
    sh = splat(fl(P), V.sum(1, keepdims=True) / vmax, max(1., cell * 1.2))[:, :, 0]
    img = base * (1 - np.clip(.55 * sh / (sh.max() + 1e-9), 0, .55))[:, :, None] + ghost
    img = img + 1 - np.exp(-splat(P, np.clip(V / vmax * 1.4, 0, None), max(1., cell * .55)) * GAIN)
    out = (np.clip(img, 0, 1) * 255).astype(np.uint8)[:, :, ::-1].copy()
    cp, _ = proj(fl(ctrl[:f + 1]))
    for i in range(0, len(cp) - 1, 2): cv2.line(out, tuple(cp[i].astype(int)), tuple(cp[i + 1].astype(int)), (170, 170, 175), 2, cv2.LINE_AA)
    ok = ~np.isnan(path[:f + 1, 0]); pp, _ = proj(path[:f + 1][ok]); ps, _ = proj(fl(path[:f + 1][ok]))
    if len(pp) > 1:
        cv2.polylines(out, [ps.astype(np.int32)], False, (70, 78, 90), 1, cv2.LINE_AA)
        cv2.polylines(out, [pp.astype(np.int32)], False, (90, 210, 255), 3, cv2.LINE_AA)
    c1, _ = proj(path[f][None]); c2, _ = proj(fl(path[f][None]))
    cv2.line(out, tuple(c1[0].astype(int)), tuple(c2[0].astype(int)), (95, 105, 115), 1, cv2.LINE_AA)
    im = Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB)); dr = ImageDraw.Draw(im)
    a, _ = proj(np.array([[x1 + 10, -20, lo], [x1 + 10, 20, lo]]))
    dr.line([tuple(a[0]), tuple(a[1])], fill=(235, 235, 240), width=3)
    dr.text(tuple((a[1] + (12, -14)).astype(int)), f'more {CW}', font=f_m, fill=(235, 235, 240))
    dr.text(tuple((a[0] + (12, -4)).astype(int)), f'no {CW}', font=f_m, fill=(200, 200, 205))
    e, _ = proj(fl(ctrl[-1][None])); dr.text(tuple((e[0] + (14, -10)).astype(int)), 'empty space', font=f_m, fill=(185, 185, 190))
    dr.text((40, 26), f'{NAME} in a slope of {CW}', font=f_t, fill=(240, 240, 246))
    dr.text((40, 74), f'Open space. The floor shows the {CW} matter: none near you, 0.04 far away. Dashed: the same start in empty space.', font=f_s, fill=(165, 170, 185))
    d = path[f] - path[0]
    dr.text((W - 40, 26), f'step {600 + t:,}', font=f_b, fill=(255, 214, 140), anchor='ra')
    dr.text((W - 40, 66), f'{d[0]:.0f} cells forward · {d[1]:+.0f} cells towards more {CW}', font=f_s, fill=(255, 214, 140), anchor='ra')
    dr.text((40, Hh - 80), 'floor grid: 10 cells · grey: the body at the start · bright line: its path · dashed: its path in empty space', font=f_m, fill=(165, 170, 185))
    dr.text((40, Hh - 44), 'Rouxel Lenia+ · Study 10 traveller, exploratory unplanned run, 17 Dec 2026 · engine unchanged · medium drawn on the floor, not in the air', font=f_m, fill=(120, 125, 140))
    im.save(FRD / f'{k:05d}.jpg', quality=90); k += 1
if TEST: print(FRD); sys.exit()
dst = OUTD / f'slope_{CW}_{CODE}_{COND}_{NAME.replace(" ", "_")}.mp4'; tmp = OUTD / f'{CODE}_{COND}.tmp.mp4'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '12', '-i', str(FRD / '%05d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(tmp)], check=True)
tmp.rename(dst); subprocess.run(['cp', str(FRD / f'{NF - 1:05d}.jpg'), str(OUTD / f'{CODE}_{COND}_persp.jpg')]); subprocess.run(['rm', '-rf', str(FRD)]); print(dst, k)
