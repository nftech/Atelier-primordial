"""Films of gliders (1.25.0 pre-release): one glider or a day's best movers in one MP4, every view side by side.

Each glider is replayed exactly as the tournament's check does (tournoi.measure: open space, box of 48, the same
steps, the same following of the body), and a picture is taken every few steps. A picture holds the views asked for,
side by side, drawn from the engine's own colours (univers3d.rgba):
  canaux     the three channels of matter as red, green and blue
  especes    the rule the matter carries
  energie    the pull the matter feels: orange where it is drawn in, blue where it is pushed out
  rotation   how much the flow turns at each cell
  mouvement  how far the matter moves in a step
  chemin     the body's path seen from above, in the world with no end (the 3D views follow the body)
The 3D views are drawn on the processor (no graphics card needed), the camera turning slowly if asked.

Qualities (PROPOSALS, editable):
  discord    1280x720, at most 20 MB (Discord's free limit since August 2026)
  nitro      1920x1080, at most 50 MB (Nitro Basic)
  hd         1920x1080, high quality, any size
  4k         3840x2160, high quality, any size
With ffmpeg on the PATH the MP4 is written by ffmpeg (libx264), its size aimed at the limit and checked after; without
it, by Qt's own recorder (QtMultimedia, H.264), whose size is aimed at but not guaranteed. If neither can write a film,
the pictures are kept as PNG files. Files are created, never written over. Nothing here is declared alive.
"""
import json
import math
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np

from . import tournoi as T

VIEWS = ('canaux', 'energie', 'rotation', 'chemin', 'mouvement', 'especes')
DEFAULT_VIEWS = ('canaux', 'energie', 'rotation', 'chemin')
PRESETS = {
    'discord': dict(w=1280, h=720, mb=20.),
    'nitro': dict(w=1920, h=1080, mb=50.),
    'hd': dict(w=1920, h=1080, mb=None),
    '4k': dict(w=3840, h=2160, mb=None),
}
FPS, CARD_S, MARGIN, ZOOM = 30, 1.6, .93, 2.2   # ZOOM: the body is followed in the middle, so the views come closer        # pictures a second; seconds of each title card; share of the limit aimed at
BG = (11, 14, 20)
CREDIT = 'Atelier primordial · Rouxel Lenia+ (Flow-Lenia family: Plantec et al.; Lenia: Bert Chan)'


def labels():
    from .i18n import tr
    return {
        'canaux': tr('lab.films.v_canaux', 'Canaux : rouge, vert, bleu'),
        'especes': tr('lab.films.v_especes', 'La règle que porte la matière'),
        'energie': tr('lab.films.v_energie', 'Énergie : orange attire, bleu chasse'),
        'rotation': tr('lab.films.v_rotation', 'Rotation : combien le flot tourne'),
        'mouvement': tr('lab.films.v_mouvement', 'Mouvement : violet immobile, jaune rapide'),
        'chemin': tr('lab.films.v_chemin', 'Le chemin, vu de dessus'),
    }


# ---------- what can be filmed: an entry of the tournament (tournoi.py) and a name
def source_code(code):
    """A public glider or any Study 10 world, by its code."""
    from .espace_ouvert import gliders
    names = dict(gliders())
    return dict(entree=T.entry_of(code), nom=names.get(code, f'Monde {code}'), code=code)


def source_lead(folder):
    """A lead of the register (pistes/Pnnn/reglages.json)."""
    r = json.loads((Path(folder) / 'reglages.json').read_text(encoding='utf-8'))
    e = T.entry_from(r['reglages'], int(r['graine_boule']), int(r['canaux']), int(r.get('canal_vide_au_depart', -1) if r.get('canal_vide_au_depart') is not None else -1))
    nom = r.get('nom')
    if not nom:                                               # the register keeps the names (pistes/pistes.json)
        try:
            reg = json.loads((Path(folder).parent / 'pistes.json').read_text(encoding='utf-8')).get('pistes', [])
            nom = next((L.get('nom') for L in reg if L.get('id') == Path(folder).name), None)
        except (OSError, ValueError):
            nom = None
    return dict(entree=e, nom=f'{Path(folder).name} · {nom}' if nom else Path(folder).name, code=Path(folder).name)


def source_day(date, numero, univers=1, nom=None):
    e = T.day_entry(date, int(numero), univers=int(univers))
    return dict(entree=e, nom=nom or T.auto_name(e), code=f'J{date}-{numero}' + (f'-u{univers}' if int(univers) != 1 else ''))


def best_of_day(date, n=5, registry=None):
    """The day's checked travellers of the registry, furthest first: up to n sources."""
    p = Path(registry) if registry else Path(__file__).resolve().parent.parent / 'planeurs' / 'registre.json'
    if not p.exists():
        return []
    rows = json.loads(p.read_text(encoding='utf-8')).get('lignes', [])
    rows = [r for r in rows if r.get('jour') == date and (r.get('verification') or {}).get('voyage')]
    rows.sort(key=lambda r: -float(r['verification'].get('distance', 0)))
    out = []
    for r in rows[:n]:
        j = r['entree'].get('jour', {})
        code = f"J{j.get('date', date)}-{j.get('numero', '?')}" + (f"-u{j['univers']}" if j.get('univers', 1) != 1 else '')
        out.append(dict(entree=r['entree'], nom=r.get('nom') or r.get('nom_auto') or code, code=code,
                        par=r.get('pseudo') or r.get('par'), verifie=r['verification']))
    return out


# ---------- drawing on the processor
def _rot(yaw, pitch):
    """Rotation turning the camera's frame into the volume's: the camera looks along -z of its own frame."""
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    return Ry @ Rx


def volume_picture(rgba, side, yaw=.6, pitch=-.35, depth=None, zoom=ZOOM):
    """An RGB picture (side, side, 3) uint8 of an rgba volume (n, n, n, 4), seen from outside, front to back,
    each sample's opacity corrected for the step between samples. Axis 0 of the volume is up."""
    n = rgba.shape[0]
    D = int(depth or n)
    vol = rgba.astype(np.float32) / 255.
    R = _rot(yaw, pitch)
    half = n * .5 * math.sqrt(3) / zoom                        # zoom 1: the cube fits whatever the angle
    u = np.linspace(-half, half, side, dtype=np.float32)
    z = np.linspace(-half, half, D, dtype=np.float32)
    # camera frame: x right, y up, z towards the eye. Volume axes (0 up, 1, 2) <- (y, x, z) turned by R
    X, Y = np.meshgrid(u, -u)                                  # (side, side)
    out = np.zeros((side, side, 3), np.float32)
    trans = np.ones((side, side), np.float32)
    step = (2 * half / D) / 1.
    for zz in z[::-1]:                                         # front (near the eye, z large) first
        pc = np.stack([X, Y, np.full_like(X, zz)], axis=-1) @ R.T          # (side, side, 3) in a turned frame
        a0, a1, a2 = pc[..., 1] + n / 2 - .5, pc[..., 0] + n / 2 - .5, pc[..., 2] + n / 2 - .5
        inside = (a0 >= 0) & (a0 <= n - 1) & (a1 >= 0) & (a1 <= n - 1) & (a2 >= 0) & (a2 <= n - 1)
        if not inside.any():
            continue
        i0, i1, i2 = a0[inside], a1[inside], a2[inside]
        f0, f1, f2 = np.floor(i0).astype(int), np.floor(i1).astype(int), np.floor(i2).astype(int)
        g0, g1, g2 = np.minimum(f0 + 1, n - 1), np.minimum(f1 + 1, n - 1), np.minimum(f2 + 1, n - 1)
        t0, t1, t2 = (i0 - f0)[:, None], (i1 - f1)[:, None], (i2 - f2)[:, None]
        s = (vol[f0, f1, f2] * (1 - t0) * (1 - t1) * (1 - t2) + vol[g0, f1, f2] * t0 * (1 - t1) * (1 - t2)
             + vol[f0, g1, f2] * (1 - t0) * t1 * (1 - t2) + vol[f0, f1, g2] * (1 - t0) * (1 - t1) * t2
             + vol[g0, g1, f2] * t0 * t1 * (1 - t2) + vol[g0, f1, g2] * t0 * (1 - t1) * t2
             + vol[f0, g1, g2] * (1 - t0) * t1 * t2 + vol[g0, g1, g2] * t0 * t1 * t2)
        a = 1 - (1 - np.clip(s[:, 3], 0, .999)) ** step
        tr_ = trans[inside]
        out[inside] += (tr_ * a)[:, None] * s[:, :3]
        trans[inside] = tr_ * (1 - a)
    bg = np.array(BG, np.float32) / 255.
    out += trans[..., None] * bg
    return np.clip(out * 255, 0, 255).astype(np.uint8)


def cube_lines(n, side, yaw, pitch, zoom=None):
    """The box's 12 edges in the picture of volume_picture: ((x0, y0), (x1, y1), near) for each."""
    R = _rot(yaw, pitch)
    half = n * .5 * math.sqrt(3) / (zoom or ZOOM)
    c = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)], float) * n - n / 2   # volume axes (0, 1, 2)
    cam = np.stack([c[:, 1], c[:, 0], c[:, 2]], axis=-1) @ R                                     # back to camera frame
    px = (cam[:, 0] + half) / (2 * half) * side
    py = (half - cam[:, 1]) / (2 * half) * side
    lines = []
    for a in range(8):
        for b in range(a + 1, 8):
            if bin(a ^ b).count('1') == 1:
                lines.append(((px[a], py[a]), (px[b], py[b]), float(cam[a, 2] + cam[b, 2]) / 2 > 0))
    return lines


# ---------- one glider, replayed as the check replays it
def replay(source, steps=T.STEPS, every=6, views=DEFAULT_VIEWS, side=T.SIDE, stop=None):
    """Yield (t, frame) every `every` steps: frame = dict(views={view: rgba or None}, chemin=[(t, x, y, z)...],
    distance, cases). The body is followed as tournoi.measure follows it."""
    u, sp = T.start(source['entree'], side)
    pos, prev, path = np.zeros(3), sp.position(), [(0, 0., 0., 0.)]
    shows = [v for v in views if v != 'chemin']

    def frame(t):
        T_ = sp.density()
        level = max(float(np.percentile(T_[T_ > 1e-3], 99)) if (T_ > 1e-3).any() else 1., 1e-6)
        return dict(views={v: u.rgba(level=level, show=v) for v in shows}, chemin=list(path),
                    distance=float(np.linalg.norm(pos)), cases=int(sp.mask.sum()) if sp.mask is not None else 0)

    yield 0, frame(0)
    for t in range(1, steps + 1):
        if stop and stop():
            return
        u.step()
        sp.clear_edge()
        if t % T.LOOK == 0 or t == steps:
            sp.look()
            p = sp.position()
            if p is not None and prev is not None:
                d = p - prev
                if np.linalg.norm(d) <= T.HOP:
                    pos = pos + d
            prev = p
            if sp.leaving():
                sp.follow()
                prev = sp.position()
            path.append((t, *[float(v) for v in pos]))
        if t % every == 0 or t == steps:
            yield t, frame(t)


# ---------- the encoders
class Encoder:
    """Pictures in, an MP4 out: ffmpeg when it is there, else Qt's recorder, else PNG files."""

    def __init__(self, path, w, h, fps=FPS, seconds=None, mb=None, say=print, prefer_qt=False):
        self.path, self.w, self.h, self.fps, self.mb, self.say = Path(path), w, h, fps, mb, say
        self.kbps = int(mb * 8e3 * MARGIN / max(seconds, 1.)) if mb and seconds else None
        self.count, self.proc, self.film, self.how = 0, None, None, None
        self.part = self.path.with_name(self.path.stem + '_en_cours.mp4')   # renamed when finished: a stopped film is never taken for a whole one
        if shutil.which('ffmpeg') and not prefer_qt:
            rate = (['-b:v', f'{self.kbps}k', '-maxrate', f'{int(self.kbps * 1.25)}k', '-bufsize', f'{self.kbps * 2}k']
                    if self.kbps else ['-crf', '18'])
            self.proc = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}',
                                          '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', *rate, '-pix_fmt', 'yuv420p',
                                          '-movflags', '+faststart', '-f', 'mp4', str(self.part)], stdin=subprocess.PIPE)
            self.how = 'ffmpeg'
        else:
            from .app.film import Film
            self.film = Film(self.path.parent, self.path.stem.rsplit('_', 1)[0], fps=fps, bitrate=self.kbps * 1000 if self.kbps else None)
            self.path = self.film.path
            self.how = 'qt'

    def add(self, rgb):
        """rgb: (h, w, 3) uint8."""
        self.count += 1
        if self.proc:
            self.proc.stdin.write(np.ascontiguousarray(rgb).tobytes())
        else:
            from PySide6.QtGui import QImage
            from PySide6.QtCore import QCoreApplication
            img = QImage(np.ascontiguousarray(rgb).data, self.w, self.h, 3 * self.w, QImage.Format.Format_RGB888).copy()
            t0 = time.time()
            while len(self.film.queue) > self.fps and not self.film.png and time.time() - t0 < 20:   # let the recorder take them
                QCoreApplication.processEvents()
                time.sleep(.002)
            self.film.add(img)
            QCoreApplication.processEvents()

    def close(self):
        if self.proc:
            self.proc.stdin.close()
            code = self.proc.wait()
            out = self.path
            if code == 0 and self.part.exists() and not out.exists():
                self.part.rename(out)
            else:
                return self.part
            if self.mb and out.exists() and out.stat().st_size > self.mb * 1e6:   # over the limit: once more, smaller
                over = out.stat().st_size / (self.mb * 1e6)
                kb = int(self.kbps / over * .9)
                smaller = out.with_name(out.stem + '_petit.mp4')
                subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(out), '-c:v', 'libx264', '-preset', 'fast', '-b:v', f'{kb}k',
                                '-maxrate', f'{int(kb * 1.25)}k', '-bufsize', f'{kb * 2}k', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                                str(smaller)], check=False)
                if smaller.exists() and smaller.stat().st_size <= self.mb * 1e6:
                    out.unlink()
                    smaller.rename(out)
            return out
        from PySide6.QtCore import QCoreApplication
        t0 = time.time()
        while self.film.queue and not self.film.png and time.time() - t0 < 60:   # the last pictures first
            QCoreApplication.processEvents()
            self.film._flush()
            time.sleep(.005)
        out = Path(self.film.stop())
        rec = self.film.rec
        if rec is not None and not self.film.png:                 # the recorder finishes the file on its own time
            from PySide6.QtMultimedia import QMediaRecorder
            t0 = time.time()
            while rec.recorderState() != QMediaRecorder.RecorderState.StoppedState and time.time() - t0 < 120:
                QCoreApplication.processEvents()
                time.sleep(.01)
        if self.film.png and self.film.path.exists() and self.film.path.stat().st_size == 0:   # the empty file it began
            self.film.path.unlink()
        return out


def free_path(folder, stem):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    k = 1
    while (folder / f'{stem}_{k:03d}.mp4').exists() or (folder / f'{stem}_{k:03d}_images').exists():
        k += 1
    return folder / f'{stem}_{k:03d}.mp4'


# ---------- the film
def grid(k, w, h):
    """Columns and rows for k square panels in a w x h space, as large as can be (the wider layout when within 3 %)."""
    best = None
    for c in range(1, k + 1):
        r = math.ceil(k / c)
        s = min(w / c, h / r)
        if best is None or s > best[0] * 1.03 or (s >= best[0] * .97 and c > best[1] and r * c - k <= best[1] * best[2] - k):
            best = (s, c, r)
    return best[1], best[2]


def layout(k, w, h, big=True):
    """Square boxes (x, y, side) for k views in a w x h space. big: the first view large on the left, the others
    small, each in its own box, in a grid on the right (from 3 views); else all the same size."""
    if big and k >= 3:
        L = min(h, w * .62)
        c, r = grid(k - 1, (w - L) * .98, h)
        s = min((w - L) / c, h / r)
        x0 = (w - L - c * s) / 2
        y1 = (h - r * s) / 2
        return [(x0, (h - L) / 2, L)] + [(x0 + L + (i % c) * s, y1 + (i // c) * s, s) for i in range(k - 1)]
    c, r = grid(k, w * .98, h)
    s = min(w / c, h / r)
    x0, y0 = (w - c * s) / 2, (h - r * s) / 2
    return [(x0 + (i % c) * s, y0 + (i // c) * s, s) for i in range(k)]


def plan(sources, steps, seconds_each, fps=FPS):
    """(every, pictures per glider, film seconds) for these sources."""
    every = max(1, int(round(steps / max(seconds_each * fps, 1))))
    per = steps // every + 1
    return every, per, len(sources) * (per + int(CARD_S * fps)) / fps


def make(sources, folder, preset='discord', views=DEFAULT_VIEWS, steps=T.STEPS, seconds_each=15., turn=True, mb=None,
         stem='planeurs', progress=None, stop=None, prefer_qt=False, size=None, big=True, by=None):
    """Film the sources one after another into one MP4 in `folder`. progress(done, total, text) is called often.
    Returns dict(path, how, seconds, pictures, sources)."""
    from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen
    from PySide6.QtCore import QPointF, QRectF, Qt
    p = dict(PRESETS[preset])
    if size:
        p['w'], p['h'] = size
    if mb is not None:
        p['mb'] = mb
    W, H = p['w'] // 2 * 2, p['h'] // 2 * 2
    views = [v for v in views if v in VIEWS] or list(DEFAULT_VIEWS)
    every, per, seconds = plan(sources, steps, seconds_each)
    path = free_path(folder, stem)
    enc = Encoder(path, W, H, FPS, seconds, p['mb'], prefer_qt=prefer_qt)
    from .i18n import tr
    names = labels()
    head = int(H * .07)
    boxes = layout(len(views), W, H - head - int(H * .04), big)
    boxes = [(x, y + head, s) for x, y, s in boxes]
    total, done, t_start = len(sources) * (per + int(CARD_S * FPS)), 0, time.time()
    font = QFont()

    def painter_on(img):
        q = QPainter(img)
        q.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        return q

    def text(q, x, y, s, size, colour=(230, 232, 238), bold=False, align=Qt.AlignmentFlag.AlignLeft, w=None):
        font.setPixelSize(max(9, int(size)))
        font.setBold(bold)
        q.setFont(font)
        q.setPen(QColor(*colour))
        q.drawText(QRectF(x, y, w or W, size * 1.5), int(align | Qt.AlignmentFlag.AlignVCenter), s)

    def blank():
        img = QImage(W, H, QImage.Format.Format_RGB888)
        img.fill(QColor(*BG))
        return img

    def emit(img):
        nonlocal done
        b = img.constBits()
        arr = np.frombuffer(b, np.uint8, img.sizeInBytes()).reshape(H, img.bytesPerLine())[:, :W * 3].reshape(H, W, 3)
        enc.add(arr)
        done += 1
        if progress and done % 5 == 0:
            el = time.time() - t_start
            progress(done, total, el / done * (total - done))

    def card(src, k):
        img = blank()
        q = painter_on(img)
        text(q, 0, H * .36, src['nom'], H * .07, bold=True, align=Qt.AlignmentFlag.AlignHCenter)
        sub = src['code'] + (f" · {src['par']}" if src.get('par') else '')
        v = src.get('verifie')
        if v:
            sub += tr('lab.films.carte_verifie', ' · vérifié : {d:g} cases en {p} pas, rectitude {r:g}').format(d=v['distance'], p=v['pas'], r=v['rectitude'])
        text(q, 0, H * .48, sub, H * .032, (170, 178, 196), align=Qt.AlignmentFlag.AlignHCenter)
        text(q, 0, H * .9, f'{k} / {len(sources)}' + (' · ' + tr('lab.films.par', 'film : {n}').format(n=by) if by else ''), H * .025, (120, 128, 146), align=Qt.AlignmentFlag.AlignHCenter)
        q.end()
        for _ in range(int(CARD_S * FPS)):
            emit(img)

    def path_panel(q, rx, ry, s, chemin, t):
        P = np.array(chemin, float)
        q.setPen(QPen(QColor(60, 66, 80), 1))
        q.drawRect(QRectF(rx + 1, ry + 1, s - 2, s - 2))
        if len(P) < 2:
            return
        xy = P[:, [3, 2]]                                         # seen from above: the two flat axes of the world
        lo, hi = xy.min(axis=0), xy.max(axis=0)
        span = max(float((hi - lo).max()), 10.)
        mid = (lo + hi) / 2
        def at(v):
            return QPointF(rx + s / 2 + (v[0] - mid[0]) / span * s * .8, ry + s / 2 - (v[1] - mid[1]) / span * s * .8)
        q.setPen(QPen(QColor(110, 190, 255), max(1.5, s / 220)))
        for a, b in zip(xy[:-1], xy[1:]):
            q.drawLine(at(a), at(b))
        q.setBrush(QColor(255, 200, 90))
        q.setPen(Qt.PenStyle.NoPen)
        r = max(3., s / 70)
        q.drawEllipse(at(xy[-1]), r, r)
        q.setBrush(QColor(200, 200, 210))
        q.drawEllipse(at(xy[0]), r * .6, r * .6)
        bar = 10 / span * s * .8                                  # a 10-cell scale bar
        q.setPen(QPen(QColor(150, 156, 170), max(1., s / 300)))
        q.drawLine(QPointF(rx + s * .06, ry + s * .93), QPointF(rx + s * .06 + bar, ry + s * .93))
        text(q, rx + s * .06, ry + s * .86, tr('lab.films.dix_cases', '10 cases'), s * .035, (150, 156, 170))

    for k, src in enumerate(sources, 1):
        if stop and stop():
            break
        card(src, k)
        for t, fr in replay(src, steps, every, views, stop=stop):
            yaw = .6 + (2 * math.pi * t / steps * (seconds_each / 20.) if turn else 0.)   # a turn every 20 s of film
            img = blank()
            q = painter_on(img)
            for i, v in enumerate(views):
                rx, ry, cell = boxes[i]
                pad = cell * .03
                inner = cell - 2 * pad
                q.setPen(QPen(QColor(44, 50, 64), max(1., cell / 300)))
                q.setBrush(Qt.BrushStyle.NoBrush)
                q.drawRoundedRect(QRectF(rx + pad * .4, ry + pad * .4, cell - pad * .8, cell - pad * .8), pad, pad)
                px = max(64, min(int(inner * .5), 360))              # each 3D view drawn at this size, then smoothed up
                q.setClipRect(QRectF(rx + pad, ry + pad, inner, inner))
                if v == 'chemin':
                    path_panel(q, rx + pad, ry + pad, inner, fr['chemin'], t)
                else:
                    rgb = volume_picture(fr['views'][v], px, yaw=yaw)
                    pic = QImage(rgb.data, px, px, 3 * px, QImage.Format.Format_RGB888)
                    q.drawImage(QRectF(rx + pad, ry + pad, inner, inner), pic)
                    for (a, b, near) in cube_lines(fr['views'][v].shape[0], inner, yaw, -.35):
                        q.setPen(QPen(QColor(90, 98, 116, 150 if near else 70), max(1., inner / 400)))
                        q.drawLine(QPointF(rx + pad + a[0], ry + pad + a[1]), QPointF(rx + pad + b[0], ry + pad + b[1]))
                q.setClipping(False)
                text(q, rx + pad * 1.5, ry + pad * 1.3, names[v], max(11, cell * .035), (200, 205, 216), w=inner)
            text(q, W * .02, head * .2, src['nom'], head * .42, bold=True)
            text(q, W * .02, head * .2, tr('lab.films.entete', 'pas {t} / {n} · {d:.1f} cases depuis le départ · {c} cases').format(t=t, n=steps, d=fr['distance'], c=fr['cases']),
                 head * .3, (170, 178, 196), align=Qt.AlignmentFlag.AlignRight, w=W * .96)
            text(q, W * .02, H - H * .04, (tr('lab.films.par', 'film : {n}').format(n=by) + ' · ' if by else '') + CREDIT, H * .018, (110, 118, 136), w=W * .96)
            text(q, W * .02, H - H * .04, src['code'], H * .018, (110, 118, 136), align=Qt.AlignmentFlag.AlignRight, w=W * .96)
            q.end()
            emit(img)
    out = enc.close()
    return dict(path=str(out), how=enc.how, seconds=round(enc.count / FPS, 1), pictures=enc.count,
                sources=[s['code'] for s in sources], bytes=out.stat().st_size if out.is_file() else None)


def main(argv=None):
    """python -m primordial films [--qualite discord|nitro|hd|4k] [--vues canaux,energie,rotation,chemin]
    [--codes Y015,Y140] [--pistes P020] [--meilleurs-du-jour N] [--jour DATE] [--secondes 15] [--pas 3000] [--fixe] [dossier]"""
    import argparse
    import os
    import sys
    ap = argparse.ArgumentParser(prog='python -m primordial films')
    ap.add_argument('dossier', nargs='?')
    ap.add_argument('--qualite', default='discord', choices=list(PRESETS))
    ap.add_argument('--mo', type=float)
    ap.add_argument('--vues', default=','.join(DEFAULT_VIEWS))
    ap.add_argument('--codes', default='')
    ap.add_argument('--pistes', default='')
    ap.add_argument('--meilleurs-du-jour', type=int, default=0)
    ap.add_argument('--jour', default=T.today())
    ap.add_argument('--secondes', type=float, default=15.)
    ap.add_argument('--pas', type=int, default=T.STEPS)
    ap.add_argument('--fixe', action='store_true', help='the camera does not turn')
    ap.add_argument('--qt', action='store_true', help="Qt's recorder even when ffmpeg is there")
    a = ap.parse_args(argv)
    from PySide6.QtGui import QGuiApplication
    if QGuiApplication.instance() is None:
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        app = QGuiApplication(sys.argv[:1])   # noqa: F841 (QPainter needs it)
    kit = Path(__file__).resolve().parent.parent
    src = best_of_day(a.jour, a.meilleurs_du_jour) if a.meilleurs_du_jour else []
    src += [source_code(c) for c in a.codes.split(',') if c]
    src += [source_lead(kit / 'pistes' / p) for p in a.pistes.split(',') if p]
    if not src:
        print('rien à filmer : --codes, --pistes ou --meilleurs-du-jour')
        return 2
    folder = Path(a.dossier) if a.dossier else Path.home() / 'Atelier primordial' / 'films'
    last = [0.]

    def say(done, total, left):
        if time.time() - last[0] > 5:
            last[0] = time.time()
            print(f'  {done}/{total} images, encore environ {left / 60:.0f} min', flush=True)
    r = make(src, folder, a.qualite, a.vues.split(','), a.pas, a.secondes, not a.fixe, a.mo, progress=say, prefer_qt=a.qt)
    print(json.dumps(r, ensure_ascii=False))
    return 0
