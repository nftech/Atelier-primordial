"""Open-space clip in perspective: a fixed camera over a floor grid, the body as glowing matter with its shadow on the floor,
the start as a grey ghost, the path and its shadow, the computed box as a faint wireframe, a 20-cell ruler on the floor.
  python persp.py CODE B [m]"""
import json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
CODE, B = sys.argv[1], int(sys.argv[2]); TAG = sys.argv[3] if len(sys.argv) > 3 else ''
H = Path('/home/claude/openbox'); OUTD = H / 'clips'; OUTD.mkdir(exist_ok=True)
z = np.load(H / f'vox_{CODE}_{B}{TAG}.npz'); IDX, VAL, NN, OFF, mid = z['idx'], z['val'].astype(np.float32), z['n'], z['off'], int(z['mid'])
path = np.load(H / f'box_{CODE}_{B}{TAG}.npy')
STARTS = np.concatenate([[0], np.cumsum(NN)])
MED = np.zeros(3, np.float32)
for l in open(H / 'openbox.jsonl'):
    j = json.loads(l)
    if j['code'] == CODE and j['mode'] == f'box{B}{TAG}' and j.get('medium'): MED = np.array(j['medium'], np.float32)
cat = {e['code']: e for e in json.load(open('/tmp/e10open/res/resultats.json'))['catalogue']}.get(CODE)
NAME = cat['nom'].rsplit(' (', 1)[0] if cat else f'World {CODE}, two channels'
W, Hh = 1920, 1080
def frame_vox(f):
    a, b = STARTS[f], STARTS[f + 1]
    return OFF[f] + IDX[a:b].astype(float) - mid, VAL[a:b]
# --- scene geometry
net = path[-1] - path[0]; up = int(np.argmin(np.abs(net))); hz = [a for a in range(3) if a != up]
lo_up = min(frame_vox(f)[0][:, up].min() for f in range(0, len(NN), 10)) - 3
centre = (path.min(0) + path.max(0)) / 2; centre[up] = lo_up + 8
d = net.copy(); d[up] = 0; d = d / (np.linalg.norm(d) + 1e-9)
upv = np.zeros(3); upv[up] = 1
side = np.cross(upv, d); side /= np.linalg.norm(side)
el, az = np.radians(28), np.radians(30)           # look across the motion, a bit from behind, from above
back = np.cos(el) * (np.cos(az) * -side + np.sin(az) * -d) + np.sin(el) * upv   # from target towards camera
fwd = -back; right = np.cross(fwd, upv); right /= np.linalg.norm(right); camup = np.cross(right, fwd)
F = 1.05 * W; cx, cy = W / 2, Hh / 2
def floor_pts(P):
    Q = P.copy(); Q[..., up] = lo_up; return Q
r0 = floor_pts(path[0][None])[0] - side * 14
R = np.array([r0 + d * s for s in (0, 5, 10, 15, 20)])
box = np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], float) * (B / 2)
fit = np.concatenate([(path[::25, None, :] + box[None]).reshape(-1, 3), floor_pts(path[::25]), R])
target = (fit.min(0) + fit.max(0)) / 2
def raw(P, cam):
    q = P - cam; return np.stack([F * (q @ right) / (q @ fwd), -F * (q @ camup) / (q @ fwd)], -1), q @ fwd
for dist in np.arange(30, 3000, 5.):
    cam = target + back * dist; xy, zz = raw(fit, cam)
    if (zz > 5).all():
        span = xy.max(0) - xy.min(0)
        if span[0] < 0.86 * W and span[1] < 0.70 * Hh: break
xy, _ = raw(fit, cam); cx = W / 2 - (xy.max(0)[0] + xy.min(0)[0]) / 2; cy = Hh * 0.53 - (xy.max(0)[1] + xy.min(0)[1]) / 2
def proj(P):
    q = P - cam; x, y, zz = q @ right, q @ camup, q @ fwd
    return np.stack([cx + F * x / zz, cy - F * y / zz], -1), zz
cell_px = F / dist
vmax = np.percentile(np.concatenate([VAL[STARTS[f]:STARTS[f + 1]].sum(1) for f in range(0, len(NN), 15)]), 99.5)
def splat(P, C, sigma):
    xy, zz = proj(P); ok = (zz > 1) & (xy[:, 0] > 0) & (xy[:, 0] < W - 1) & (xy[:, 1] > 0) & (xy[:, 1] < Hh - 1)
    buf = np.zeros((Hh, W, C.shape[1]), np.float32); xi = xy[ok].astype(int)
    np.add.at(buf, (xi[:, 1], xi[:, 0]), C[ok])
    out = cv2.GaussianBlur(buf, (0, 0), sigma)
    return out[:, :, None] if out.ndim == 2 else out
# --- static layers: floor grid, ruler, ghost of the start
base = np.zeros((Hh, W, 3), np.float32); base[:] = (0.055, 0.06, 0.08)
grid = np.zeros((Hh, W, 3), np.uint8)
g0 = np.floor((path.min(0) - 25) / 10) * 10; g1 = np.ceil((path.max(0) + 25) / 10) * 10
a0, a1 = hz
for v in np.arange(g0[a0], g1[a0] + 1, 10):
    P = np.zeros((2, 3)); P[:, a0] = v; P[:, a1] = (g0[a1], g1[a1]); P[:, up] = lo_up
    xy, zz = proj(P); c = (70, 80, 95) if v % 50 else (105, 118, 135)
    if (zz > 1).all(): cv2.line(grid, tuple(xy[0].astype(int)), tuple(xy[1].astype(int)), c, 1, cv2.LINE_AA)
for v in np.arange(g0[a1], g1[a1] + 1, 10):
    P = np.zeros((2, 3)); P[:, a1] = v; P[:, a0] = (g0[a0], g1[a0]); P[:, up] = lo_up
    xy, zz = proj(P); c = (70, 80, 95) if v % 50 else (105, 118, 135)
    if (zz > 1).all(): cv2.line(grid, tuple(xy[0].astype(int)), tuple(xy[1].astype(int)), c, 1, cv2.LINE_AA)
base = np.maximum(base, grid[:, :, ::-1].astype(np.float32) / 255 * 0.9)
P0, V0 = frame_vox(0); V0 = np.clip(V0 - MED, 0, None)
ghost = splat(P0, (V0.sum(1, keepdims=True) / vmax) * np.array([[1., 1., 1.05]], np.float32), max(1., cell_px * .6))
Pm, Vm = frame_vox(len(NN) // 2); em_m = splat(Pm, np.clip(Vm / vmax * 1.4, 0, None), max(1., cell_px * .55))
GAIN = -np.log(0.08) / (np.percentile(em_m.max(2), 99.95) + 1e-9)
ghost = (1 - np.exp(-ghost * GAIN)) * 0.42
ghost_sh = splat(floor_pts(P0), V0.sum(1, keepdims=True) / vmax, max(1., cell_px * 1.2))[:, :, 0]
# ruler: 20 cells along the motion direction, on the floor, beside the start
FB, FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
f_t, f_s, f_m, f_b = ImageFont.truetype(FB, 34), ImageFont.truetype(FR, 22), ImageFont.truetype(FR, 20), ImageFont.truetype(FB, 26)
gl = frame_vox(len(NN) - 1); m = gl[1].sum(1) > .05 * gl[1].sum(1).max(); width = int(np.ptp(gl[0][m], axis=0).max()) + 1
FRD = Path(f'/tmp/persp_{CODE}{TAG}'); FRD.mkdir(exist_ok=True); k = 0; gc = 1.
edges = [(i, j) for i in range(8) for j in range(i + 1, 8) if bin(i ^ j).count('1') == 1]
for fr in range(len(NN) + 30):
    f = min(fr, len(NN) - 1); t = f * 20
    P, V = frame_vox(f); dens = V.sum(1, keepdims=True) / vmax
    sh = splat(floor_pts(P), np.clip(V - MED, 0, None).sum(1, keepdims=True) / vmax, max(1., cell_px * 1.2))[:, :, 0]
    img = base * (1 - np.clip(0.55 * sh / (sh.max() + 1e-9), 0, .55))[:, :, None]
    img = img * (1 - np.clip(0.25 * ghost_sh / (ghost_sh.max() + 1e-9), 0, .25))[:, :, None]
    img = img + ghost
    em = splat(P, np.clip(V / vmax * 1.4, 0, None), max(1., cell_px * .55))
    img = img + 1 - np.exp(-em * GAIN)
    out = (np.clip(img, 0, 1) * 255).astype(np.uint8)[:, :, ::-1].copy()
    # close-up inset: same viewing direction, camera following the body
    IW, IH, IX, IY = 520, 390, 40, 140
    camc = path[t] + back * 38.; Fc = 1.05 * IW
    q = P - camc; zc = q @ fwd; ok = zc > 1
    xc = IW / 2 + Fc * (q @ right)[ok] / zc[ok]; yc = IH / 2 - Fc * (q @ camup)[ok] / zc[ok]
    inb = (xc > 0) & (xc < IW - 1) & (yc > 0) & (yc < IH - 1)
    bufc = np.zeros((IH, IW, 3), np.float32); np.add.at(bufc, (yc[inb].astype(int), xc[inb].astype(int)), np.clip(V[ok][inb] / vmax * 1.4, 0, None))
    cpx = Fc / 38.; bufc = cv2.GaussianBlur(bufc, (0, 0), max(1., cpx * .5))
    gc = -np.log(0.08) / (np.percentile(bufc.max(2), 99.9) + 1e-9) if fr == 0 else gc
    inset = (np.clip(1 - np.exp(-bufc * gc), 0, 1) * 255).astype(np.uint8)[:, :, ::-1]
    inset = np.maximum(inset, np.array([24, 20, 17], np.uint8))
    out[IY:IY + IH, IX:IX + IW] = inset
    cv2.rectangle(out, (IX, IY), (IX + IW, IY + IH), (90, 95, 105), 1)
    L = 10 * cpx; cv2.line(out, (IX + 16, IY + IH - 18), (IX + 16 + int(L), IY + IH - 18), (230, 230, 236), 2)
    # path and its floor shadow
    pp, _ = proj(path[:t + 1]); ps, _ = proj(floor_pts(path[:t + 1]))
    if t > 0:
        cv2.polylines(out, [ps.astype(np.int32)], False, (60, 70, 80), 1, cv2.LINE_AA)
        cv2.polylines(out, [pp.astype(np.int32)], False, (90, 200, 250), 2, cv2.LINE_AA)
    cxy_, _ = proj(path[t][None]); sxy_, _ = proj(floor_pts(path[t][None]))
    cv2.line(out, tuple(cxy_[0].astype(int)), tuple(sxy_[0].astype(int)), (90, 100, 110), 1, cv2.LINE_AA)
    # computed box wireframe
    c0 = OFF[f] - mid; corners = np.array([[c0[0] + B * (i & 1), c0[1] + B * (i >> 1 & 1), c0[2] + B * (i >> 2 & 1)] for i in range(8)], float)
    cxy, _ = proj(corners)
    for i, j in edges:
        p, q = cxy[i], cxy[j]
        for s in np.arange(0, 1, .08): cv2.line(out, tuple((p + (q - p) * s).astype(int)), tuple((p + (q - p) * min(s + .04, 1)).astype(int)), (120, 120, 125), 1, cv2.LINE_AA)
    # ruler
    rxy, _ = proj(R); cv2.line(out, tuple(rxy[0].astype(int)), tuple(rxy[-1].astype(int)), (235, 235, 240), 3, cv2.LINE_AA)
    for q in rxy: cv2.circle(out, tuple(q.astype(int)), 3, (235, 235, 240), -1, cv2.LINE_AA)
    im = Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB)); dr = ImageDraw.Draw(im)
    dr.text(tuple((rxy[-1] + (10, -12)).astype(int)), '20 cells', font=f_m, fill=(235, 235, 240))
    dr.text((IX + 10, IY + 8), 'close-up, the camera follows the body', font=f_m, fill=(200, 202, 210))
    dr.text((IX + 24 + int(L), IY + IH - 30), '10 cells', font=f_m, fill=(230, 230, 236))
    gxy, _ = proj(path[0][None]); dr.text(tuple((gxy[0] + (-25, -cell_px * 8 - 30)).astype(int)), 'start', font=f_m, fill=(200, 200, 206))
    dr.text((40, 26), f'{NAME} in open space', font=f_t, fill=(240, 240, 246))
    sub = 'No walls. Only the dashed box around the body is computed; matter that leaves it is no longer followed.'
    if TAG == 'm': sub = 'No walls, a thin blue medium everywhere. Only the dashed box is computed; outside it the medium is held constant.'
    if TAG.startswith('d'): sub = f"No walls. {['Red', 'Green', 'Blue'][int(TAG[1])]} emptied at the start: a body of two channels only. Only the dashed box around it is computed."
    dr.text((40, 74), sub, font=f_s, fill=(165, 170, 185))
    dist_ = float(np.linalg.norm(path[t] - path[0]))
    dr.text((W - 40, 26), f'step {t:,}', font=f_b, fill=(255, 214, 140), anchor='ra')
    dr.text((W - 40, 66), f'{dist_:,.0f} cells from the start = {dist_ / width:.1f} body widths', font=f_s, fill=(255, 214, 140), anchor='ra')
    dr.text((40, Hh - 80), f'floor grid: 10 cells · body about {width} cells wide · computed box {B}³ cells · grey: the body at the start · the thin line drops from the body to its shadow', font=f_m, fill=(165, 170, 185))
    dr.text((40, Hh - 44), ('Rouxel Lenia+ · Study 10 world, two-channel start, exploratory unplanned run, 17 Dec 2026 · engine unchanged' if TAG.startswith('d') else 'Rouxel Lenia+ · Study 10 traveller, exploratory open-space run, 16 Dec 2026 · engine unchanged, box re-centred on the body each step'), font=f_m, fill=(120, 125, 140))
    im.save(FRD / f'{k:05d}.jpg', quality=90); k += 1
dst = OUTD / f"open_space_3D_{CODE}{TAG}_{NAME.replace(' ', '_')}.mp4"; tmp = OUTD / f'{CODE}{TAG}.tmp.mp4'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '15', '-i', str(FRD / '%05d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(tmp)], check=True)
tmp.rename(dst)
for name, i in (('a', int(len(NN) * .3)), ('b', len(NN) - 1)): subprocess.run(['cp', str(FRD / f'{i:05d}.jpg'), str(OUTD / f'{CODE}{TAG}_persp_{name}.jpg')])
subprocess.run(['rm', '-rf', str(FRD)]); print(dst, k)
