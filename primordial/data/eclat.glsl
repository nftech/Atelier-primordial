// Eclat (1.29): the one light of every displayer. This text is compiled as it is by the Atelier (OpenGL 3.3,
// app/eclat.py) and by the universal player (WebGL 2, data/lecteur_universel.html): each puts its own two header
// lines in front. Built on the web player's shader (nftech, MIT).
//
// What is measured and what is light: the volume's alpha is how much matter a cell holds and its colour what the
// chosen view measures (channels, energy, rotation, movement, rule). The light only shades that colour, brighter or
// darker, and adds a white glint: it never turns one hue into another. The floor is not in the world: it is there to
// carry the shadow and to show the travel, its lines pass under the body as the body moves.
//
// textureLod, never texture: inside a loop Direct3D (Chrome and Edge on Windows) cannot compile automatic levels.
in vec2 uv;
out vec4 frag;
uniform sampler3D tA, tB;            // two steps of the world, colour multiplied by opacity
uniform float mixf;                  // how far between them (0: A)
uniform vec3 offA, offB;             // each one's centre, in texture shares: the body followed stays in the middle
uniform float n, stepV;              // cells a side; cells between two samples
uniform float tanh_, zoom, D;        // the lens, how close, the distance of the eye
uniform vec2 asp;
uniform float pixel;                 // how wide a pixel is, one unit away: thin lines are never thinner
uniform mat3 R;
uniform vec3 bmin, bmax;             // the part of the cube that holds matter
uniform vec4 xf;                     // surface from, to, share of haze, gain
uniform float shadows, glow;         // 0: none
uniform vec4 floor_;                 // height, lines per cube, how the floor slid (two numbers); height < -5: no floor
uniform float box;                   // 1: the cube's edges
uniform vec4 mark0, mark1;           // a plane: axis (-1: none), where, 0, 0 (camera frame)

float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

vec4 at(vec3 tc, float lod) { return mix(textureLod(tA, tc + offA, lod), textureLod(tB, tc + offB, lod), mixf); }

vec3 tex(vec3 p) { return vec3(p.z, p.x, p.y) + .5; }          // camera frame (x, y up, z) -> texture

float inside(vec3 p) { vec3 q = step(abs(p), vec3(.5)); return q.x * q.y * q.z; }

float dense(float a) { return min(1., (smoothstep(xf.x, xf.y, a) + xf.z * a) * xf.w); }

// how much light reaches p along L: a cone, wider and blurrier with distance, so the shadow is soft where it is far
float lit(vec3 p, vec3 L, float reach) {
    if (shadows <= 0.) return 1.;
    float oc = 0., d = 1.6 / n, e = 1.6;
    for (int k = 0; k < 9; k++) {
        vec3 q = p + L * d;
        if (d > reach) break;
        float a = at(tex(q), clamp(log2(e * .7), 0., 3.)).a * inside(q);
        oc += dense(a) * e;
        d += e / n;
        e *= 1.32;
    }
    return exp(-oc * .34 * shadows);
}

vec3 slope(vec3 p, float h, float lod) {
    float e = h / n;
    return vec3(at(tex(p + vec3(e, 0, 0)), lod).a - at(tex(p - vec3(e, 0, 0)), lod).a,
                at(tex(p + vec3(0, e, 0)), lod).a - at(tex(p - vec3(0, e, 0)), lod).a,
                at(tex(p + vec3(0, 0, e)), lod).a - at(tex(p - vec3(0, 0, e)), lod).a) / h;
}

float line(float x, float w) { float f = abs(fract(x - .5) - .5); return 1. - smoothstep(w * .5, w, f); }

vec3 backdrop() {
    float r = length(uv * asp * vec2(1., 1.08) - vec2(0., .10));
    return mix(vec3(.088, .108, .150), vec3(.020, .026, .042), smoothstep(0., 1.30, r));
}

vec3 ground(vec3 ro, vec3 rd, vec3 L, vec3 bg, float t) {      // the floor: its lines, the light on it, the shadow
    vec3 p = ro + rd * t;
    float far = 1. - smoothstep(.35, 1.45, length(p.xz));
    if (far <= 0.) return bg;
    float s = lit(p, L, 1.5);
    vec2 g = (p.xz + floor_.zw) * floor_.y;
    float w = max(.012, 1.5 * pixel * t * floor_.y / sqrt(max(abs(rd.y), .02)));
    float l = max(line(g.x, w), line(g.y, w)) * .11 * min(1., sqrt(.03 / w));
    vec3 near_ = at(tex(vec3(p.x, p.y + 5. / n, p.z)), 3.).rgb * inside(p + vec3(0., 5. / n, 0.));   // colour the body sends down
    vec3 c = bg + vec3(.050, .057, .070) + vec3(l) * vec3(.8, .9, 1.1);
    c = c * mix(.30, 1., s) + near_ * .35;
    return mix(bg, c, far);
}

float edges(vec3 q, float t) {                                 // 1 on an edge of the cube
    vec3 e = step(vec3(.5 - max(.0035, .9 * pixel * t)), abs(q));
    return step(2., e.x + e.y + e.z);
}

void main() {
    vec3 rd = normalize(R * vec3(uv * asp * tanh_ / zoom, -1.)), ro = R * vec3(0., 0., D);
    vec3 L = normalize(R * vec3(-.42, .55, .42) + vec3(0., .75, 0.));     // from above and the camera's left
    vec3 V = -rd, bg = backdrop();
    float tf_ = floor_.x > -5. && rd.y < -1e-4 ? (floor_.x - ro.y) / rd.y : 1e9;
    if (tf_ > 0. && tf_ < 1e8) bg = ground(ro, rd, L, bg, tf_);

    vec3 inv = 1. / rd, t0 = (bmin - ro) * inv, t1 = (bmax - ro) * inv, a = min(t0, t1), b = max(t0, t1);
    float tn = max(max(max(a.x, a.y), a.z), 0.), tf = min(min(min(b.x, b.y), b.z), tf_);
    vec3 col = vec3(0.), glo = vec3(0.);
    float tr = 1.;
    vec2 cube = vec2(1e9, -1e9);
    if (box > .5) {
        vec3 c0 = (vec3(-.5) - ro) * inv, c1 = (vec3(.5) - ro) * inv, ca = min(c0, c1), cb = max(c0, c1);
        cube = vec2(max(max(ca.x, ca.y), ca.z), min(min(cb.x, cb.y), cb.z));
        if (cube.x < cube.y) {
            bg = mix(bg, vec3(.50, .57, .70), .30 * edges(ro + rd * cube.y, cube.y));
            float f = .45 * edges(ro + rd * cube.x, cube.x);
            col += f * vec3(.50, .57, .70); tr *= 1. - f;
        }
    }
    float m0 = mark0.x < -.5 ? 1e9 : (mark0.y - ro[int(mark0.x)]) / rd[int(mark0.x)];
    float m1 = mark1.x < -.5 ? 1e9 : (mark1.y - ro[int(mark1.x)]) / rd[int(mark1.x)];
    float haze = stepV * min(1., 32. / n);                      // a bigger cube is longer to cross, not foggier
    float dt = stepV / n, t = tn + dt * hash(gl_FragCoord.xy);
    for (int i = 0; i < 900; i++) {
        if (t > tf || tr < .008) break;
        if (m0 < t) { if (inside(ro + rd * m0) > .5) { col += tr * .10 * vec3(.95, .89, .63); tr *= .90; } m0 = 1e9; }
        if (m1 < t) { if (inside(ro + rd * m1) > .5) { col += tr * .10 * vec3(.95, .89, .63); tr *= .90; } m1 = 1e9; }
        vec3 p = ro + rd * t, tc = tex(p);
        vec4 s = at(tc, 0.);
        vec3 far_ = abs(p);                                    // a body followed: its haze fades out before the cube's faces,
        float veil = box > .5 ? 1. : 1. - smoothstep(.30, .49, max(far_.x, max(far_.y, far_.z)));     // which are no wall
        if (glow > 0.) {                                       // faint matter, as light: it shines, it hides nothing
            vec4 h = at(tc, 2.);
            glo += veil * (tr * h.rgb * h.a * haze * .055 + tr * s.rgb * (1. - smoothstep(.05, .5, s.a)) * haze * .35);
        }
        if (s.a > .003) {
            float d = min(1., (smoothstep(xf.x, xf.y, s.a) + xf.z * s.a * veil) * xf.w);
            vec3 base = s.rgb / s.a;
            if (d > .02) {
                vec3 g = slope(p, 1., 0.) * .62 + slope(p, 2., 1.) * .38;    // two scales: the cells' steps are smoothed
                float steep = length(g);
                vec3 N = steep > 1e-4 ? -g / steep : V;
                float df = dot(N, L), wrap = max((df + .28) / 1.28, 0.), sh = lit(p + N * .6 / n, L, .9);
                float occ = clamp(1. - .62 * at(tex(p + N * 2.6 / n), 1.4).a - .38 * at(tex(p + N * 5.5 / n), 2.4).a, 0., 1.);
                vec3 H = normalize(L + V);
                float nh = max(dot(N, H), 0.), nv = max(dot(N, V), 0.), fr = .04 + .96 * pow(1. - nv, 5.);
                float sp = (.55 * pow(nh, 70.) + .16 * pow(nh, 14.)) * step(0., df) * sh;
                float back = pow(max(dot(-L, V) * .5 + .5, 0.), 2.) * exp(-6. * s.a) * .55;    // light through a thin edge
                float sky = mix(.55, 1., N.y * .5 + .5);
                vec3 shaded = base * (.36 * sky * occ + 1.02 * wrap * sh + back) + vec3(.9, .95, 1.) * (sp + fr * .16 * occ);
                base = mix(base * .92, shaded, clamp(steep * 5., 0., 1.));
            }
            float al = 1. - pow(1. - min(d, .995), stepV);
            col += tr * al * base;
            tr *= 1. - al;
        }
        t += dt;
    }
    vec3 c = col + tr * bg + glo * glow;
    float x = max(c.r, max(c.g, c.b));                         // brightness rolled off, the hue kept as it is
    if (x > .72) c *= (.72 + .28 * (1. - exp(-(x - .72) / .28))) / x;
    c += (hash(gl_FragCoord.xy + 7.) - .5) / 255.;             // no bands in the dark
    frag = vec4(c, 1.);
}
