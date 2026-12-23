"""Eclat (1.29): the 3D pictures of the gliders, the kits, the miner and the player, drawn by the graphics card.

Until 1.28 these views were computed on the processor at 200 to 320 pixels, without light, a few times a second, and
the OpenGL view (volume.py) served only the live world. Here a view is a QOpenGLWidget laid over the old one: it
receives the same coloured volume, and the shader (data/eclat.glsl, shared word for word with the universal player)
lights it: soft shadows, corners darkened, a glow for the faint matter, a floor that carries the shadow. It turns by
itself at the screen's pace while the engine computes the next step.

OpenGL 3.3 is enough (Intel Iris Xe, any card since about 2010). Without it, or with « Processor » in the settings,
the old pictures are drawn as before: available() decides once, by trying. The engine computes on the processor
either way and knows nothing of this: no number, seed or seal changes."""
import math
import os
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QMatrix3x3, QVector2D, QVector3D, QVector4D
from PySide6.QtOpenGL import (QOpenGLBuffer, QOpenGLFramebufferObject, QOpenGLShader, QOpenGLShaderProgram, QOpenGLTexture,
                              QOpenGLVertexArrayObject)
from PySide6.QtOpenGLWidgets import QOpenGLWidget

SHADER = Path(__file__).resolve().parent.parent / 'data' / 'eclat.glsl'
VERTEX = '#version 330 core\nlayout(location = 0) in vec2 p;\nout vec2 uv;\nvoid main() { uv = p; gl_Position = vec4(p, 0.0, 1.0); }\n'
BLIT = '#version 330 core\nuniform sampler2D img;\nin vec2 uv;\nout vec4 frag;\nvoid main() { frag = texture(img, uv * 0.5 + 0.5); }\n'
TANH, DIST = .36, 2.75
TRANSFER = (.05, .42, .30, 1.25)
PALETTE = np.array([[255, 78, 64], [64, 232, 124], [74, 128, 255]], np.float32)    # the web player's three matters
# step between samples (small cube, big cube), smallest and largest share of the screen's pixels, shadow
QUALITIES = {'auto': ((.50, .62), .35, 1., .9), 'hd': ((.36, .45), .6, 1.25, 1.), 'ultra': ((.22, .28), 1., 1.6, 1.)}
quality = 'auto'
SOFTWARE = ('llvmpipe', 'softpipe', 'swiftshader', 'swrast', 'gdi generic', 'basic render')     # OpenGL imitated by the processor
_wanted, _tried = True, None


def want(on):
    """The setting « Drawing of the 3D views »: graphics card or processor, for the views made next."""
    global _wanted
    _wanted = bool(on)


def available():
    """Whether this computer gives an OpenGL 3.3 context from a real graphics card. Tried once, off the screen; any
    failure is a no. PRIMORDIAL_GL=1 accepts OpenGL imitated by the processor too (for the tests: it is slow)."""
    global _tried
    if not _wanted or os.environ.get('PRIMORDIAL_CPU'):
        return False
    if _tried is None:
        _tried = False
        from PySide6.QtGui import QGuiApplication, QOffscreenSurface, QOpenGLContext
        app = QGuiApplication.instance()
        if app is None or app.platformName() in ('offscreen', 'minimal'):
            return False
        try:
            c = QOpenGLContext()
            s = QOffscreenSurface()
            s.create()
            if c.create() and c.makeCurrent(s):
                name = str(c.functions().glGetString(0x1F01) or '').lower()
                _tried = c.format().version() >= (3, 3) and (bool(os.environ.get('PRIMORDIAL_GL')) or not any(s in name for s in SOFTWARE))
                c.doneCurrent()
        except Exception:
            _tried = False
    return _tried


# ---------- the coloured volume, ready for the card
def lively(vol, channels=False, soft=False):
    """An engine's picture (n, n, n, 4) uint8 as the card wants it: the colour multiplied by the opacity (no dark
    fringe between cells). The engine darkens thin matter; here the light does that, so its darkening is taken back.
    channels: the three matters in the player's softer red, green and blue, instead of the pure ones; soft: the same
    softening for a picture whose colours may be others too (a kit's), each hue kept."""
    a = vol[..., 3:4].astype(np.float32) / 255.
    c = vol[..., :3].astype(np.float32) / (.35 + .65 * a ** (1 / 1.2))
    if channels:
        c = c @ PALETTE / 255.
        c *= 255. / np.maximum(c.max(axis=-1, keepdims=True), 1.)
    c *= 255. / np.maximum(c.max(axis=-1, keepdims=True), 255.)     # too bright: all three down together, the hue kept
    if soft and not channels:
        top = c.max(axis=-1, keepdims=True)
        k = .24 * (1. - c.min(axis=-1, keepdims=True) / np.maximum(top, 1.)) ** 3     # only what is almost pure is softened
        c = c * (1. - k) + k * top
    out = np.empty(vol.shape, np.uint8)
    out[..., :3] = np.clip(np.minimum(c, 255.) * a, 0, 255)
    out[..., 3] = vol[..., 3]
    return out


def picture_of(A):
    """Matter (channels, n, n, n) as an engine's picture in channels: for worlds watched from outside. The colour is
    the shares of the three matters, the opacity the matter, a haze kept faint."""
    A = np.asarray(A, np.float32)
    T = A.sum(axis=0)
    top = float(T.max()) if T.size else 0.
    level = max(float(np.percentile(T[T > .1 * top], 90)), 1e-6) if top > 0 else 1.
    light = np.clip(T / level, 0, 1)
    out = np.zeros(T.shape + (4,), np.uint8)
    share = A[:3] / np.maximum(A[:3].max(axis=0), 1e-9)
    for k in range(3):
        out[..., k] = share[k if A.shape[0] > 1 else 0] * (.35 + .65 * light) * 255 if k < A.shape[0] or A.shape[0] == 1 else 0
    out[..., 3] = light ** 1.2 * 255
    return out


def span(vol, centre=None, low=16):
    """(centre, lo, hi): the matter's centre in cells (circular mean) and how far it reaches from it on each axis."""
    n = vol.shape[0]
    a = vol[..., 3]
    T = a.astype(np.float32)
    if centre is None:
        ang = 2 * np.pi * np.arange(n) / n
        z = [np.exp(1j * ang) @ T.sum(axis=tuple(j for j in range(3) if j != i)) for i in range(3)]
        centre = [float(np.angle(v) * n / (2 * np.pi) % n) for v in z]
    lo, hi = [], []
    solid = a > min(low, int(a.max()) // 2)
    for i in range(3):
        on = np.flatnonzero(solid.any(axis=tuple(j for j in range(3) if j != i)))
        d = (on - centre[i] + n * 1.5) % n - n / 2 if len(on) else np.zeros(1)
        lo.append(float(d.min()))
        hi.append(float(d.max()))
    return np.array(centre), np.array(lo), np.array(hi)


class Frame:
    """One step of a world, ready to be drawn: made in the thread that has the volume, not in the window's."""
    __slots__ = ('data', 'n', 'centre', 'lo', 'hi', 'travel', 't')

    def __init__(self, vol, channels=False, centre=None, travel=None, t=None, ready=False, soft=False):
        self.data = np.ascontiguousarray(vol if ready else lively(vol, channels, soft))
        self.n, self.t = vol.shape[0], t
        self.centre, self.lo, self.hi = span(vol, centre)
        self.travel = None if travel is None else np.asarray(travel, float)


class Eclat(QOpenGLWidget):
    """The view. look: anything with yaw, pitch, zoom, follow, turning, dragging (regard.Camera, regard.Regard)."""
    failed = Signal(str)
    TURN_S = 40.

    def __init__(self, look, parent=None):
        super().__init__(parent)
        self.look, self.ok, self.marks = look, None, []
        self.frames, self.mix, self.came, self.pace = [None, None], 0., 0., .3
        self._tex, self._held = [None, None], [None, None]
        self._fbo, self.scale, self.draw_ms, self.quality = None, .75, None, None
        self._last, self._slow, self._quick, self._stale = time.time(), 0, 0, True
        self._ended = 0.
        self.blend, self.floor, self.glow, self.cut = True, True, .9, False
        self._low = None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)        # the view underneath takes the mouse
        self.timer = QTimer(self, interval=16)
        self.timer.timeout.connect(self._beat)
        self.timer.start()

    # ---------- what is shown
    def show_frame(self, frame):
        """The newest step. The picture slides from the one before to it, in the time that separated them."""
        now = time.time()
        last = self.frames[1]
        if last is not None and last.n == frame.n and self.blend and self.came is not None:
            self.pace = min(max(now - self.came, .03), .6)
            self.frames = [last, frame]
        else:
            self.frames, self.pace = [frame, frame], .03
        self.came, self._stale = now, True

    def show_pair(self, a, b, mix):
        """Two steps of a recorded run and how far between them (the player keeps the time)."""
        if self.frames[0] is not a or self.frames[1] is not b or self.mix != mix:
            self.frames, self.mix, self.came, self._stale = [a, b], mix, None, True

    def _beat(self):
        now = time.time()
        dt, self._last = min(now - self._last, .1), now
        if not self.isVisible() or self.frames[1] is None:
            return
        lk = self.look
        if lk.turning and not lk.dragging:
            lk.yaw += dt * 2 * math.pi / self.TURN_S
            lk.shown_yaw = lk.yaw
            self._stale = True
        if self.came is not None:
            m = min((now - self.came) / self.pace, 1.) if self.frames[0] is not self.frames[1] else 0.
            if m != self.mix:
                self.mix, self._stale = m, True
        key = (lk.yaw, lk.pitch, lk.zoom, lk.follow, self.cut, self.glow, self.floor)
        if key != getattr(self, '_key', None):
            self._key, self._stale = key, True
        if self._stale and now - self._ended > (self.draw_ms or 0.) / 1000. * .7:     # a slow card never holds the window
            self.update()

    # ---------- OpenGL
    def _program(self, fragment):
        p = QOpenGLShaderProgram(self)
        if not (p.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Vertex, VERTEX)
                and p.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Fragment, fragment) and p.link()):
            raise RuntimeError(p.log() or 'shader refused')
        return p

    def initializeGL(self):                                    # again after a tab is pulled out: a new context
        try:
            self.gl = self.context().functions()
            self.prog = self._program('#version 330 core\n' + SHADER.read_text(encoding='utf-8'))
            self.blit = self._program(BLIT)
            self.vao = QOpenGLVertexArrayObject(self)
            self.vao.create()
            self.vao.bind()
            self.vbo = QOpenGLBuffer(QOpenGLBuffer.Type.VertexBuffer)
            self.vbo.create()
            self.vbo.bind()
            quad = np.array([-1, -1, 3, -1, -1, 3], np.float32).tobytes()
            self.vbo.allocate(quad, len(quad))
            self.prog.bind()
            self.prog.enableAttributeArray(0)
            self.prog.setAttributeBuffer(0, 0x1406, 0, 2)
            self.vao.release()
            self._tex, self._held, self._fbo = [None, None], [None, None], None
            self.context().aboutToBeDestroyed.connect(self._cleanup, Qt.ConnectionType.DirectConnection)
            self.ok = True
        except Exception as e:
            self.ok = False
            self.failed.emit(str(e))

    def _cleanup(self):
        if self.context() is None:
            return
        self.makeCurrent()
        for t in self._tex:
            if t is not None:
                t.destroy()
        self._tex, self._held, self._fbo = [None, None], [None, None], None
        self.doneCurrent()

    def _upload(self, k, frame):
        t = self._tex[k]
        if t is None or self._held[k] is None or self._held[k].n != frame.n:
            if t is not None:
                t.destroy()
            t = QOpenGLTexture(QOpenGLTexture.Target.Target3D)
            t.setSize(frame.n, frame.n, frame.n)
            t.setFormat(QOpenGLTexture.TextureFormat.RGBA8_UNorm)
            t.setMipLevels(t.maximumMipLevels())
            t.setMinMagFilters(QOpenGLTexture.Filter.LinearMipMapLinear, QOpenGLTexture.Filter.Linear)
            t.setWrapMode(QOpenGLTexture.WrapMode.Repeat)
            t.setAutoMipMapGenerationEnabled(False)
            t.allocateStorage(QOpenGLTexture.PixelFormat.RGBA, QOpenGLTexture.PixelType.UInt8)
            self._tex[k] = t
        t.setData(0, QOpenGLTexture.PixelFormat.RGBA, QOpenGLTexture.PixelType.UInt8, frame.data.tobytes())
        t.generateMipMaps()
        self._held[k] = frame

    def _textures(self):
        a, b = self.frames
        if self._held[1] is a and self._held[0] is not a:      # the step that was next is now the one before
            self._tex.reverse()
            self._held.reverse()
        for k, f in enumerate((a, b)):
            if self._held[k] is not f:
                self._upload(k, f)

    def _set(self, w, h):
        a, b = self.frames
        n, lk, f, p = a.n, self.look, self.mix, self.prog
        q = QUALITIES[self.quality or quality]
        loc = p.uniformLocation
        one = lambda name, v: p.setUniformValue1f(loc(name), float(v))                      # noqa: E731
        vec = lambda name, v: p.setUniformValue(loc(name), QVector3D(*[float(x) for x in v]))   # noqa: E731
        four = lambda name, v: p.setUniformValue(loc(name), QVector4D(*[float(x) for x in v]))  # noqa: E731
        cy, sy, cp, sp = math.cos(lk.yaw), math.sin(lk.yaw), math.cos(lk.pitch), math.sin(lk.pitch)
        p.setUniformValue(loc('R'), QMatrix3x3([cy, sy * sp, sy * cp, 0., cp, -sp, -sy, cy * sp, cy * cp]))
        off = lambda c: [(c[2] + .5) / n - .5, (c[1] + .5) / n - .5, (c[0] + .5) / n - .5] if lk.follow else (0, 0, 0)  # noqa: E731
        vec('offA', off(a.centre))
        vec('offB', off(b.centre))
        if lk.follow:
            lo, hi = np.minimum(a.lo, b.lo), np.maximum(a.hi, b.hi)
        else:
            lo, hi = np.full(3, -n / 2.), np.full(3, n / 2.)
        pad = 5.
        l3, h3 = np.clip((lo - pad) / n, -.5, .5), np.clip((hi + 1 + pad) / n, -.5, .5)
        if self.cut:
            h3[2] = min(h3[2], 0.)
        vec('bmin', (l3[1], l3[0], l3[2]))
        vec('bmax', (h3[1], h3[0], h3[2]))
        size = float(max(np.abs(np.concatenate([lo, hi])).max() * 2 + 4, 12.)) if lk.follow else n
        want = n / min(size, n)                                # zoom 1 frames the matter (regard.framed), whatever the cube
        self._frame = getattr(self, '_frame', None) or want
        self._frame += (want - self._frame) * .06              # and the framing changes slowly
        near = lk.zoom * (self._frame if lk.follow else 1.) * .98
        one('zoom', near)
        one('pixel', 2 * TANH / near / min(w, h))
        low = (lo[0] - 3.) / n if lk.follow else -.5
        self._low = low if self._low is None else self._low + (low - self._low) * .06
        if self.floor:
            tr = [0., 0., 0.]
            if a.travel is not None and b.travel is not None:
                tr = (a.travel + (b.travel - a.travel) * f) / n
            four('floor_', (max(self._low, -.5) if lk.follow else -.501, n / 8., tr[1], tr[2]))
        else:
            four('floor_', (-9., 1., 0., 0.))
        one('box', 0. if lk.follow and self._frame > 1.15 else 1.)
        for k in (0, 1):
            m = self.marks[k] if k < len(self.marks) else None
            v = (-1., 0., 0., 0.)
            if m is not None:
                ax = int(m['axis'])
                at_ = (float(m['at']) + .5) / n - .5
                if lk.follow:
                    at_ = (at_ - (a.centre[ax] + .5) / n + 1.) % 1. - .5
                v = ({0: 1., 1: 0., 2: 2.}[ax], at_, 0., 0.)
            four(f'mark{k}', v)
        p.setUniformValue1i(loc('tA'), 0)
        p.setUniformValue1i(loc('tB'), 1)
        one('mixf', f)
        one('n', n)
        one('stepV', q[0][1 if n > 40 else 0])
        one('tanh_', TANH)
        one('D', DIST)
        p.setUniformValue(loc('asp'), QVector2D(w / h, 1.) if w >= h else QVector2D(1., h / w))
        four('xf', TRANSFER)
        one('shadows', q[3])
        one('glow', self.glow)

    def paintGL(self):
        gl = self.gl
        gl.glClearColor(.02, .026, .042, 1.)
        gl.glClear(0x4000)
        if not self.ok or self.frames[0] is None:
            return
        t0 = time.perf_counter()
        dpr = self.devicePixelRatioF()
        W, H = max(1, int(self.width() * dpr)), max(1, int(self.height() * dpr))
        q = QUALITIES[self.quality or quality]
        self.scale = min(max(self.scale, q[1]), q[2])
        w, h = max(48, int(W * self.scale)), max(48, int(H * self.scale))
        self._textures()
        gl.glDisable(0x0BE2)
        gl.glDisable(0x0B71)
        if self._fbo is None or (self._fbo.width(), self._fbo.height()) != (w, h):
            self._fbo = QOpenGLFramebufferObject(w, h)
        self._fbo.bind()
        gl.glViewport(0, 0, w, h)
        self.prog.bind()
        self.vao.bind()
        self._tex[0].bind(0)
        self._tex[1].bind(1)
        self._set(w, h)
        gl.glDrawArrays(4, 0, 3)
        gl.glBindFramebuffer(0x8D40, self.defaultFramebufferObject())
        gl.glViewport(0, 0, W, H)
        self.blit.bind()
        gl.glActiveTexture(0x84C0)
        gl.glBindTexture(0x0DE1, self._fbo.texture())
        gl.glTexParameteri(0x0DE1, 0x2801, 0x2601)
        gl.glTexParameteri(0x0DE1, 0x2800, 0x2601)
        self.blit.setUniformValue1i(self.blit.uniformLocation('img'), 0)
        gl.glDrawArrays(4, 0, 3)
        self.vao.release()
        self.blit.release()
        gl.glFinish()                                          # how long the card really took: fewer or more pixels next
        self.draw_ms = (time.perf_counter() - t0) * 1000
        self._ended = time.time()
        self._stale = abs(self._frame - getattr(self, '_was', 0.)) > 1e-3
        self._was = self._frame
        self._slow, self._quick = (self._slow + 1 if self.draw_ms > 30 else 0), (self._quick + 1 if self.draw_ms < 11 else 0)
        if self._slow > 3 and self.scale > q[1]:
            self.scale, self._slow = max(q[1], self.scale * .85), 0
        elif self._quick > 12 and self.scale < q[2]:
            self.scale, self._quick = min(q[2], self.scale * 1.12), 0

    def sharp(self):
        """One picture at the finest settings, whatever the view is set to (for « Picture » and for the thumbnails)."""
        keep = self.scale, self.quality
        self.quality, self.scale = 'ultra', 1.6
        try:
            return self.grabFramebuffer()
        finally:
            self.scale, self.quality = keep
            self._stale = True
