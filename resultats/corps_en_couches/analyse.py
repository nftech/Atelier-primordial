"""Sealed predictions P1-P5 (PROTOCOLE_CORPS_EN_COUCHES.md) on the owner's dishes, then exploratory checks."""
import csv, json, sys
import numpy as np
R = '/home/claude/recu/boites_1/'
RUNS = dict(r20=R + '2026-12-04_12h24m23_Riloara_indigescens_nu_sans', r60=R + '2026-12-04_12h27m39_Riloara_indigescens_nu_pauvre',
            rimp=R + '2026-12-04_12h42m22_Riloara_indigescens_imprime_sans', m_avec=R + '2026-12-04_12h27m46_Moraome_viridula_nu_pauvre',
            m_sans=R + '2026-12-04_12h27m54_Moraome_viridula_nu_pauvre_sans_Riloara_indigescens')


def load(path):
    rows = list(csv.DictReader(open(path + '/etude.csv', encoding='utf-8'), delimiter=';'))
    num = lambda k: np.array([float(r[k]) if r.get(k, '') not in ('', None) else np.nan for r in rows])
    return rows, num


def periodogram(x):
    x = x - np.polyval(np.polyfit(np.arange(len(x)), x, 1), np.arange(len(x)))
    p = np.abs(np.fft.rfft(x)) ** 2
    per = np.full(len(p), np.inf)
    per[1:] = len(x) / np.arange(1, len(p))
    return p, per


def peak_in(x, lo, hi):
    p, per = periodogram(x)
    band = (per >= lo) & (per <= hi)
    if not band.any():
        return None, None, p, per
    i = np.flatnonzero(band)[np.argmax(p[band])]
    return p[i], per[i], p, per


def phase_test(x, lo, hi, n=1000, seed=20261204):
    """The sealed test: surrogates with the same spectrum, phases drawn at random."""
    rng = np.random.default_rng(seed)
    obs, per_obs, _, _ = peak_in(x, lo, hi)
    if obs is None:
        return None
    x0 = x - np.polyval(np.polyfit(np.arange(len(x)), x, 1), np.arange(len(x)))
    F = np.fft.rfft(x0)
    peaks = []
    for _ in range(n):
        ph = rng.uniform(0, 2 * np.pi, len(F))
        ph[0] = 0
        if len(x0) % 2 == 0:
            ph[-1] = 0
        s = np.fft.irfft(np.abs(F) * np.exp(1j * ph), len(x0))
        peaks.append(peak_in(s, lo, hi)[0])
    return obs, per_obs, float(np.percentile(peaks, 95)), bool(obs > np.percentile(peaks, 95))


def red_test(x, lo, hi, n=1000, seed=20261204):
    """Exploratory: red noise of the same lag-1 autocorrelation and variance (AR(1))."""
    rng = np.random.default_rng(seed)
    x0 = x - np.polyval(np.polyfit(np.arange(len(x)), x, 1), np.arange(len(x)))
    a = float(np.corrcoef(x0[:-1], x0[1:])[0, 1]) if x0.std() > 0 else 0.
    a = min(max(a, 0.), .999)
    obs, per_obs, _, _ = peak_in(x, lo, hi)
    if obs is None:
        return None
    sd = x0.std() * np.sqrt(1 - a * a)
    peaks = []
    for _ in range(n):
        e = rng.normal(0, sd, len(x0))
        s = np.empty(len(x0)); s[0] = rng.normal(0, x0.std())
        for t in range(1, len(s)):
            s[t] = a * s[t - 1] + e[t]
        peaks.append(peak_in(s, lo, hi)[0])
    p = float((np.array(peaks) >= obs).mean())
    return dict(pic=round(float(obs), 1), periode=round(float(per_obs), 1), centile95=round(float(np.percentile(peaks, 95)), 1), p=p, a=round(a, 3))


out = {}
data = {k: load(v) for k, v in RUNS.items()}
Y, P = 'part Ithaara flavoides', 'profondeur Riloara indigescens'
# P1
p1 = {}
for k in ('r20', 'r60', 'rimp'):
    rows, num = data[k]
    y, dr, dy = num(Y), num(P), num('profondeur Ithaara flavoides')
    m = (y >= .10) & np.isfinite(dr) & np.isfinite(dy)
    p1[k] = dict(pas=int(m.sum()), part_ordre=round(float((dr[m] < dy[m]).mean()), 3) if m.any() else None)
out['P1'] = dict(p1, tenue=all(v['part_ordre'] is not None and v['part_ordre'] >= .8 for v in p1.values() if v['pas'] > 0))
# P2
rows, num = data['r60']
t, y, T = num('pas'), num(Y), num('temperature_C')
slope = lambda tt, yy: float(np.polyfit(tt, yy, 1)[0] * 100)
before = (T <= 20.01); after = (T >= 59.99)
s_b, s_a = slope(t[before], y[before]), slope(t[after], y[after])
rows20, num20 = data['r20']
s20 = slope(num20('pas'), num20(Y))
out['P2'] = dict(pente_avant_20C=round(s_b, 4), pas_avant=int(before.sum()), pente_apres_60C=round(s_a, 4), pente_boite_20C=round(s20, 4),
                 tenue=bool(s_a < s_b and s20 > s_a))
# P3, P4 (sealed test) and the same on red noise (exploratory)
corps = num('corps')
gone = np.flatnonzero(y < .02)
after_gone = slice(int(gone[0]), None) if len(gone) else slice(0, 0)
with_m = y >= .10
out['P3'] = dict(debut=int(t[after_gone][0]) if len(gone) else None, n=int(len(corps[after_gone])),
                 test_scelle=phase_test(corps[after_gone], 96, 160), bruit_rouge=red_test(corps[after_gone], 96, 160))
idx = np.flatnonzero(with_m)
seg = corps[idx[0]:idx[-1] + 1] if len(idx) else corps[:0]
out['P4'] = dict(n=int(len(seg)), test_scelle=phase_test(seg, 32, 256), bruit_rouge=red_test(seg, 32, 256))
p5 = {}
for k in ('m_avec', 'm_sans'):
    rows, num = data[k]
    c = num('corps')
    p5[k] = dict(n=len(c), test_scelle=phase_test(c, 16, 128), bruit_rouge=red_test(c, 16, 128))
out['P5'] = p5
# the dish's own detector, as it ran at step 644 of the 60 C dish (last 256 rows of the largest body's size)
cases = data['r60'][1]('cases_du_plus_grand')
w = cases[389:645]
p, per = periodogram(w)
p[0] = 0
k = int(p.argmax())
out['detecteur_boite_pas_644'] = dict(n=len(w), k=k, periode=round(len(w) / k, 1) if k else None, part_du_pic=round(float(p[k] / p.sum()), 3),
                                      bruit_rouge_taille=red_test(w, 64, 200))
print(json.dumps(out, ensure_ascii=False, indent=1, default=float))
