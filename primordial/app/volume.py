"""3D view on the graphics card: one 3D texture, ray-marched in a shader.

The camera changes neither the values nor the cuts. If OpenGL 3.3 is not
available the window falls back to a CPU projection (CpuVolume).
"""
import math
from ..i18n import tr

import numpy as np
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QVector3D, QVector4D
from PySide6.QtOpenGL import (QOpenGLBuffer, QOpenGLFramebufferObject, QOpenGLShader, QOpenGLShaderProgram, QOpenGLTexture,
                              QOpenGLVertexArrayObject)
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import QWidget

VERTEX = """#version 330 core
layout(location = 0) in vec2 p;
out vec2 uv;
void main() { uv = p; gl_Position = vec4(p, 0.0, 1.0); }
"""

FRAGMENT = """#version 330 core
uniform sampler3D vol;
uniform vec3 eye, right, up, fwd, dims, cursor;
uniform vec4 cut;            // normal (voxel space) and distance
uniform float aspect, grid, showCut, maxSteps, mode, iso;
uniform vec3 wallZ, wallCol;  // walls between stacked rooms: heights in -1..1 (9: none), and their colour
uniform vec3 rimPoint;       // where the three flat cuts pass, in voxels (negative: not shown) (1.22.0)
uniform vec3 rimA, rimB, rimC; // the colour of the cut across each texture axis: the same as in the cut views
in vec2 uv;
out vec4 frag;

float ring(vec3 p, vec3 h) {  // 1 on a wall's line around the side faces of the box, else 0
    vec3 e = abs(p / h);
    if (max(e.x, e.y) < 0.985) return 0.0;
    float z = p.z / h.z, w = 1.2 / dims.z;
    float d = min(abs(z - wallZ.x), min(abs(z - wallZ.y), abs(z - wallZ.z)));
    return 1.0 - smoothstep(0.5 * w, w, d);
}

vec4 rims(vec3 p, vec3 h) {  // the outline of each flat cut on the box's faces, in that cut's colour
    if (max(rimPoint.x, max(rimPoint.y, rimPoint.z)) < 0.0) return vec4(0.0);   // a hidden cut: far away
    vec3 v = (p + h) / (2.0 * h) * dims;
    float w = max(0.35, max(dims.x, max(dims.y, dims.z)) / 170.0);
    vec3 d = abs(v - rimPoint);
    vec3 k = vec3(1.0) - smoothstep(vec3(0.5 * w), vec3(w), d);
    float a = max(k.x, max(k.y, k.z));
    vec3 c = k.x >= k.y && k.x >= k.z ? rimA : (k.y >= k.z ? rimB : rimC);
    return vec4(c, a);
}

void main() {
    vec3 bg = mix(vec3(0.055, 0.06, 0.085), vec3(0.10, 0.11, 0.15), uv.y * 0.5 + 0.5);
    float m = max(dims.x, max(dims.y, dims.z));
    vec3 h = dims / m * 0.5;
    vec3 dir = normalize(fwd + uv.x * aspect * 0.45 * right + uv.y * 0.45 * up);
    vec3 inv = 1.0 / dir;
    vec3 a = (-h - eye) * inv, b = (h - eye) * inv;
    vec3 lo = min(a, b), hi = max(a, b);
    float t0 = max(max(lo.x, lo.y), max(lo.z, 0.0)), t1 = min(hi.x, min(hi.y, hi.z));
    if (t0 >= t1) { frag = vec4(bg, 1.0); return; }
    if (mode > 0.5) {                    // surfaces: the first place the matter is dense enough, lit
        vec3 en = abs((eye + dir * t0) / h), ef = abs((eye + dir * t1) / h);
        float nearEdge = step(2.0, step(0.985, en.x) + step(0.985, en.y) + step(0.985, en.z));
        float farEdge = step(2.0, step(0.985, ef.x) + step(0.985, ef.y) + step(0.985, ef.z));
        float dss = max(0.5 / m, (t1 - t0) / maxSteps);
        float tp = t0;
        for (int i = 0; i < 1024; i++) {
            float t = t0 + (float(i) + 0.5) * dss;
            if (t > t1) break;
            if (texture(vol, ((eye + dir * t) + h) / (2.0 * h)).a > iso) {
                float a0 = tp, a1 = t;
                for (int k = 0; k < 5; k++) {          // find the surface between the last two samples
                    float tm = 0.5 * (a0 + a1);
                    if (texture(vol, ((eye + dir * tm) + h) / (2.0 * h)).a > iso) a1 = tm; else a0 = tm;
                }
                vec3 q = ((eye + dir * a1) + h) / (2.0 * h);
                vec3 d = 1.0 / dims;
                vec3 g = vec3(texture(vol, q + vec3(d.x, 0.0, 0.0)).a - texture(vol, q - vec3(d.x, 0.0, 0.0)).a,
                              texture(vol, q + vec3(0.0, d.y, 0.0)).a - texture(vol, q - vec3(0.0, d.y, 0.0)).a,
                              texture(vol, q + vec3(0.0, 0.0, d.z)).a - texture(vol, q - vec3(0.0, 0.0, d.z)).a) / h;
                vec3 n = length(g) > 1e-5 ? -normalize(g) : -dir;
                if (dot(n, dir) > 0.0) n = -n;
                vec4 s = texture(vol, q);
                vec3 base = s.rgb / max(max(s.r, s.g), max(s.b, 0.04));
                vec3 L = normalize(up * 0.8 - fwd * 0.5 + right * 0.35);
                float dif = max(dot(n, L), 0.0);
                float spec = pow(max(dot(reflect(-L, n), -dir), 0.0), 28.0);
                float rim = pow(1.0 - max(dot(n, -dir), 0.0), 2.5);
                vec3 at_ = eye + dir * a1;                   // 1.29: what stands between here and the light, and the corners
                float oc = 0.0, ao = 0.0, go = 1.5 / m, w_ = 1.5;
                for (int k = 0; k < 9; k++) {
                    vec3 z_ = (at_ + n * 0.8 / m + L * go + h) / (2.0 * h);
                    if (any(lessThan(z_, vec3(0.0))) || any(greaterThan(z_, vec3(1.0)))) break;
                    oc += smoothstep(iso * 0.4, iso * 1.3, texture(vol, z_).a) * w_;
                    go += w_ / m; w_ *= 1.35;
                }
                for (int k = 1; k <= 4; k++) ao += smoothstep(iso * 0.3, iso * 1.2, texture(vol, (at_ + n * (1.7 * float(k)) / m + h) / (2.0 * h)).a) / float(k);
                float sh = exp(-oc * 0.30);
                ao = clamp(1.0 - 0.42 * ao, 0.25, 1.0);
                vec3 c = base * (0.34 * ao * (0.75 + 0.25 * n.z) + 0.84 * dif * sh) + vec3(0.42) * spec * sh + base * rim * 0.26 * ao;
                c = mix(c, bg, 0.35 * (a1 - t0) / (t1 - t0 + 1e-6));
                c = mix(c, vec3(0.45, 0.5, 0.6), 0.45 * nearEdge);
                vec4 rf = rims(eye + dir * t0, h);
                frag = vec4(mix(mix(c, wallCol, 0.55 * ring(eye + dir * t0, h)), rf.rgb, 0.75 * rf.a), 1.0);
                return;
            }
            tp = t;
        }
        vec3 c = mix(bg, vec3(0.45, 0.5, 0.6), 0.35 * farEdge);
        c = mix(c, wallCol, 0.6 * ring(eye + dir * t1, h));
        vec4 rb = rims(eye + dir * t1, h);
        c = mix(c, rb.rgb, 0.8 * rb.a);
        c = mix(c, vec3(0.45, 0.5, 0.6), 0.45 * nearEdge);
        vec4 rf = rims(eye + dir * t0, h);
        frag = vec4(mix(mix(c, wallCol, 0.55 * ring(eye + dir * t0, h)), rf.rgb, 0.6 * rf.a), 1.0);
        return;
    }
    vec3 col = vec3(0.0);
    float alpha = 0.0;
    vec3 e = abs((eye + dir * t0) / h);
    if (step(0.985, e.x) + step(0.985, e.y) + step(0.985, e.z) >= 2.0) { col = vec3(0.45, 0.5, 0.6) * 0.5; alpha = 0.5; }
    float rn = 0.55 * ring(eye + dir * t0, h);
    col += (1.0 - alpha) * rn * wallCol; alpha += (1.0 - alpha) * rn;
    vec4 rfront = rims(eye + dir * t0, h);
    col += (1.0 - alpha) * 0.6 * rfront.a * rfront.rgb; alpha += (1.0 - alpha) * 0.6 * rfront.a;
    float ds = max(0.5 / m, (t1 - t0) / maxSteps);      // never more than maxSteps samples along a ray
    float prev = 0.0;
    bool first = true;
    for (int i = 0; i < 1024; i++) {
        float t = t0 + (float(i) + 0.5) * ds;
        if (t > t1 || alpha > 0.985) break;
        vec3 v = ((eye + dir * t) + h) / (2.0 * h) * dims;      // voxel coordinates
        vec4 s = texture(vol, v / dims);
        float sa = 1.0 - pow(1.0 - s.a, ds * m);              // same opacity per distance, whatever the step
        vec3 c = s.rgb * mix(1.0, 0.62, (t - t0) / (t1 - t0 + 1e-6));
        if (grid > 0.5) {
            vec3 f = fract(v); f = min(f, 1.0 - f);
            float mid = f.x + f.y + f.z - min(f.x, min(f.y, f.z)) - max(f.x, max(f.y, f.z));
            if (min(f.x, min(f.y, f.z)) < 0.07 && mid < 0.07) c *= 0.55;
        }
        if (distance(floor(v), cursor) < 0.5) { c = vec3(1.0); sa = max(sa, 0.6); }
        if (showCut > 0.5) {
            float d = dot(cut.xyz, v - 0.5) - cut.w;
            if (!first && d * prev < 0.0) { col += (1.0 - alpha) * 0.16 * vec3(0.75, 0.9, 1.0); alpha += (1.0 - alpha) * 0.16; }
            prev = d; first = false;
        }
        col += (1.0 - alpha) * sa * c;
        alpha += (1.0 - alpha) * sa;
    }
    e = abs((eye + dir * t1) / h);
    if (step(0.985, e.x) + step(0.985, e.y) + step(0.985, e.z) >= 2.0) { col += (1.0 - alpha) * 0.35 * vec3(0.45, 0.5, 0.6); alpha += (1.0 - alpha) * 0.35; }
    float rf = 0.6 * ring(eye + dir * t1, h);
    col += (1.0 - alpha) * rf * wallCol; alpha += (1.0 - alpha) * rf;
    vec4 rk = rims(eye + dir * t1, h);
    col += (1.0 - alpha) * 0.85 * rk.a * rk.rgb; alpha += (1.0 - alpha) * 0.85 * rk.a;
    frag = vec4(col + (1.0 - alpha) * bg, 1.0);
}
"""


BLIT = """#version 330 core
uniform sampler2D img;
in vec2 uv;
out vec4 frag;
void main() { frag = texture(img, uv * 0.5 + 0.5); }
"""

SCALES = (1.0, 0.75, 0.5, 0.35, 0.25)


class _Camera:
    def __init__(self):
        self.az, self.el, self.dist, self._last = math.radians(-58), math.radians(24), 2.6, None

    def vectors(self):
        ce = math.cos(self.el)
        eye = np.array([ce * math.cos(self.az), ce * math.sin(self.az), math.sin(self.el)]) * self.dist
        fwd = -eye / np.linalg.norm(eye)
        right = np.cross(fwd, [0, 0, 1.])
        right /= np.linalg.norm(right)
        return eye, right, np.cross(right, fwd), fwd

    def press(self, e):
        self._last = e.position()

    def move(self, e):
        if self._last is None:
            return False
        d = e.position() - self._last
        self._last = e.position()
        self.az -= d.x() * .008
        self.el = min(1.5, max(-1.5, self.el + d.y() * .008))
        return True

    def wheel(self, e):
        self.dist = min(8., max(.9, self.dist * (.9 if e.angleDelta().y() > 0 else 1.1)))


class Volume(QOpenGLWidget):
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cam = _Camera()
        self._rgba = None
        self._dirty = False
        self._tex = None
        self._shape = None
        self.ok = None
        self.cut = (0., 0., 1., 0.)
        self.show_cut = True
        self.cursor = (0, 0, 0)
        self.grid = None          # None: grid lines on small worlds; False: never
        self.smooth = False       # True: blend between voxels (set before the first picture)
        self.max_steps = 1024     # most samples along one ray
        self.mode = 0             # 0: matter as see-through fog; 1: lit surfaces where it is dense enough
        self.iso = .3             # how dense matter must be to show as a surface (share of full opacity)
        self.scale = 1.0          # the picture is computed at this share of the window's size, then enlarged
        self.adaptive = False     # True: scale follows the time a picture really takes on this graphics card
        self.draw_ms, self._fbo = None, None
        self.walls = ()           # walls between stacked rooms: (height as a share of the third side, (r, g, b))
        self.rims = None          # where the flat cuts pass: ((3 voxel coordinates, texture order), (3 colours, 0..1)) (1.22.0)
        self.setMinimumSize(240, 200)

    def set_volume(self, rgba):
        self._rgba, self._dirty = rgba, True
        self.update()

    def set_overlay(self, cut, cursor):
        self.cut, self.cursor = cut, cursor
        self.update()

    def initializeGL(self):
        try:
            self.gl = self.context().functions()
            self.prog = QOpenGLShaderProgram(self)
            if not (self.prog.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Vertex, VERTEX)
                    and self.prog.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Fragment, FRAGMENT)
                    and self.prog.link()):
                raise RuntimeError(self.prog.log() or 'shader refusé')
            self.vao = QOpenGLVertexArrayObject(self)
            self.vao.create()
            self.vao.bind()
            self.vbo = QOpenGLBuffer(QOpenGLBuffer.Type.VertexBuffer)
            self.vbo.create()
            self.vbo.bind()
            quad = np.array([-1, -1, 1, -1, -1, 1, 1, 1], np.float32).tobytes()
            self.vbo.allocate(quad, len(quad))
            self.prog.bind()
            self.prog.enableAttributeArray(0)
            self.prog.setAttributeBuffer(0, 0x1406, 0, 2)
            self.vao.release()
            self.blit = QOpenGLShaderProgram(self)
            if not (self.blit.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Vertex, VERTEX)
                    and self.blit.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Fragment, BLIT)
                    and self.blit.link()):
                raise RuntimeError(self.blit.log() or 'shader refusé')
            self.context().aboutToBeDestroyed.connect(self._cleanup)
            self.ok = True
        except Exception as e:                       # no OpenGL 3.3 on this PC
            self.ok = False
            self.failed.emit(str(e))

    def _cleanup(self):
        if self.context() is not None and (self._tex is not None or self._fbo is not None):
            self.makeCurrent()
            if self._tex is not None:
                self._tex.destroy()
            self._tex = self._fbo = None
            self.doneCurrent()

    def _upload(self):
        z, y, x = self._rgba.shape[:3]
        if self._tex is None or self._shape != (z, y, x):
            if self._tex is not None:
                self._tex.destroy()
            t = QOpenGLTexture(QOpenGLTexture.Target.Target3D)
            t.setSize(x, y, z)
            t.setFormat(QOpenGLTexture.TextureFormat.RGBA8_UNorm)
            f = QOpenGLTexture.Filter.Linear if self.smooth else QOpenGLTexture.Filter.Nearest
            t.setMinMagFilters(f, f)
            t.setWrapMode(QOpenGLTexture.WrapMode.ClampToEdge)
            t.allocateStorage(QOpenGLTexture.PixelFormat.RGBA, QOpenGLTexture.PixelType.UInt8)
            self._tex, self._shape = t, (z, y, x)
        self._tex.setData(QOpenGLTexture.PixelFormat.RGBA, QOpenGLTexture.PixelType.UInt8, self._rgba.tobytes())
        self._dirty = False

    def paintGL(self):
        if not self.ok:
            return
        gl = self.gl
        gl.glClearColor(.06, .06, .09, 1)
        gl.glClear(0x4000)
        if self._rgba is None:
            return
        if self._dirty:
            self._upload()
        z, y, x = self._shape
        import time as _time
        t0 = _time.perf_counter()
        dpr = self.devicePixelRatioF()
        W, H = max(1, int(self.width() * dpr)), max(1, int(self.height() * dpr))
        small = self.scale < 1
        if small:
            w, h = max(64, int(W * self.scale)), max(64, int(H * self.scale))
            if self._fbo is None or (self._fbo.width(), self._fbo.height()) != (w, h):
                self._fbo = QOpenGLFramebufferObject(w, h)
            self._fbo.bind()
            gl.glViewport(0, 0, w, h)
        p = self.prog
        p.bind()
        self.vao.bind()
        self._tex.bind(0)
        loc = p.uniformLocation
        p.setUniformValue1i(loc('vol'), 0)
        for name, v in zip(('eye', 'right', 'up', 'fwd'), self.cam.vectors()):
            p.setUniformValue(loc(name), QVector3D(*[float(c) for c in v]))
        p.setUniformValue(loc('dims'), QVector3D(x, y, z))
        p.setUniformValue(loc('cursor'), QVector3D(*[float(c) for c in self.cursor]))
        p.setUniformValue(loc('cut'), QVector4D(*[float(c) for c in self.cut]))
        p.setUniformValue1f(loc('aspect'), self.width() / max(1, self.height()))
        p.setUniformValue1f(loc('grid'), 1. if (max(x, y, z) <= 48 if self.grid is None else self.grid) else 0.)
        p.setUniformValue1f(loc('showCut'), 1. if self.show_cut else 0.)
        p.setUniformValue1f(loc('maxSteps'), float(self.max_steps))
        p.setUniformValue1f(loc('mode'), float(self.mode))
        p.setUniformValue1f(loc('iso'), float(self.iso))
        heights = [2 * f - 1 for f, _ in self.walls][:3] + [9.] * 3
        p.setUniformValue(loc('wallZ'), QVector3D(*heights[:3]))
        rp, rc = self.rims if self.rims else ((-9., -9., -9.), ((0., 0., 0.),) * 3)
        p.setUniformValue(loc('rimPoint'), QVector3D(*[float(c) for c in rp]))
        for name, col in zip(('rimA', 'rimB', 'rimC'), rc):
            p.setUniformValue(loc(name), QVector3D(*[float(c) for c in col]))
        p.setUniformValue(loc('wallCol'), QVector3D(*[c / 255 for c in (self.walls[0][1] if self.walls else (0, 0, 0))]))
        gl.glDrawArrays(5, 0, 4)
        if small:                                     # enlarge the small picture to the window
            self._fbo.release()
            gl.glViewport(0, 0, W, H)
            self.blit.bind()
            gl.glActiveTexture(0x84C0)
            gl.glBindTexture(0x0DE1, self._fbo.texture())
            gl.glTexParameteri(0x0DE1, 0x2801, 0x2601)
            gl.glTexParameteri(0x0DE1, 0x2800, 0x2601)
            self.blit.setUniformValue1i(self.blit.uniformLocation('img'), 0)
            gl.glDrawArrays(5, 0, 4)
        if self.adaptive:                             # how long this picture really took, and the next size from it
            gl.glFinish()
            self.draw_ms = (_time.perf_counter() - t0) * 1000
            i = SCALES.index(self.scale) if self.scale in SCALES else 0
            if self.draw_ms > 45 and i < len(SCALES) - 1:
                self.scale = SCALES[i + 1]
            elif self.draw_ms < 9 and i > 0:
                self.scale = SCALES[i - 1]
        self.vao.release()

    def mousePressEvent(self, e):
        self.cam.press(e)

    def mouseMoveEvent(self, e):
        if self.cam.move(e):
            self.update()

    def wheelEvent(self, e):
        self.cam.wheel(e)
        self.update()


    def clean_picture(self, max_steps=600):
        """A sharp picture with nothing added: no cut plane, no cursor, no grid. For films."""
        keep = self.show_cut, self.cursor, self.grid, self.rims
        self.show_cut, self.cursor, self.grid, self.rims = False, (-9., -9., -9.), False, None
        try:
            return self.sharp_picture(max_steps)
        finally:
            self.show_cut, self.cursor, self.grid, self.rims = keep

    def sharp_picture(self, max_steps=600):
        """One picture at the window's full size and finer sampling, whatever the live view is set to;
        the live settings come back afterwards. One frame: costs a fraction of a second, once."""
        keep = self.scale, self.max_steps, self.adaptive
        self.scale, self.max_steps, self.adaptive = 1.0, max_steps, False
        try:
            return self.grabFramebuffer()
        finally:
            self.scale, self.max_steps, self.adaptive = keep
            self.update()


class CpuVolume(QWidget):
    """Fallback without a graphics card: brightest value seen from the front
    (along y), computed with NumPy. No orbit; the cuts stay exact."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._img = None
        self.walls = ()
        self.setMinimumSize(240, 200)

    def set_volume(self, rgba):
        lit = rgba[..., :3].astype(np.float32) * (rgba[..., 3:4].astype(np.float32) / 255)
        img = np.ascontiguousarray(np.clip(lit.max(axis=1) * 1.6 + 14, 0, 255).astype(np.uint8)[::-1])
        self._keep = img
        self._img = QImage(img.data, img.shape[1], img.shape[0], img.shape[1] * 3, QImage.Format.Format_RGB888)
        self.update()

    def set_overlay(self, cut, cursor):
        pass

    def paintEvent(self, _):
        q = QPainter(self)
        q.fillRect(self.rect(), Qt.GlobalColor.black)
        if self._img is not None:
            k = min(self.width() / self._img.width(), (self.height() - 22) / self._img.height())
            w, h = self._img.width() * k, self._img.height() * k     # a stack stays tall
            r = QRectF((self.width() - w) / 2, (self.height() - 22 - h) / 2, w, h)
            q.drawImage(r, self._img)
            for f, rgb in self.walls:
                q.setPen(QPen(QColor(*rgb), 2))
                y = r.bottom() - f * h
                q.drawLine(int(r.x()), int(y), int(r.right()), int(y))
        q.setPen(Qt.GlobalColor.gray)
        q.drawText(8, self.height() - 5, tr('lab.volume.rendu_de_secours_sur_le_processeur_openg', 'Rendu de secours sur le processeur (OpenGL 3.3 indisponible) · vue de face'))
