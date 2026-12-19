"""Noise baseline (kit 'temoin', dev kit 1.2.4, for kit 1.25.9): is a count of membranes or organelles more than
plain noise would give?

The scale ladder found « organelles » in a starting cloud, before any step: the measure calls organelle an enclosed
piece where another channel dominates, and smooth noise has some. So a count alone says little. This tool gives every
count its control. It asks a world that runs (the live world, a dish) for its matter, counts in it, then counts again
in SURROGATES of it: the same matter in every cell (so the same bodies, the same outlines), but which channel it is
made of redrawn as noise with the same grain (each channel's share keeps its spectrum, its phases are drawn at
random). What the surrogates also show is what noise of that grain gives.

A count is said to stand out when it is above the surrogates' mean by more than SIGMAS deviations, and by at least
one (PROPOSALS). The bodies and the hollow ones are the same in every surrogate, by construction: only the membranes
and the organelles are tested. It plugs into: a world that runs.
Saved in <data folder>/temoin/: reglages.json, resultats.csv. Nothing here is declared alive.
"""
import numpy as np

from primordial.app import banc_kit as K

L = K.L
TOOL = dict(key='temoin', nom=L('Témoin de bruit', 'Noise baseline'), prise='monde',
            quoi=L('Les membranes et organites comptés dans un monde dépassent-ils ce que donnerait du simple bruit ?',
                   'Do the membranes and organelles counted in a world exceed what plain noise would give?'))
K.TOOLS['temoin'] = TOOL['nom']
SIGMAS = 2.
KEYS = ('membranes', 'organites')


def surrogate(A, rng):
    """The same matter per cell, its channels redrawn: each channel's share keeps its spectrum, with random phases."""
    A = np.asarray(A, float)
    T = A.sum(axis=0)
    share = A / np.maximum(T, 1e-12)
    share[:, T <= 0] = 1. / A.shape[0]
    out = np.empty_like(share)
    for c in range(A.shape[0]):
        mean = float(share[c].mean())
        size = np.abs(np.fft.fftn(share[c] - mean))
        phase = np.angle(np.fft.fftn(rng.standard_normal(T.shape)))        # the phases of a real field: the result is real
        out[c] = np.fft.ifftn(size * np.exp(1j * phase)).real + mean
    out = np.clip(out, 0, None)
    out /= np.maximum(out.sum(axis=0), 1e-12)
    return out * T


def counts(A):
    from primordial import organites as O
    return O.summary(O.inside(A.sum(axis=0), A)[1])


def reading(real, base, sigmas=SIGMAS):
    """{key: dict(vrai, moyenne, ecart, ressort)} for the tested counts."""
    out = {}
    for k in KEYS:
        v = [b[k] for b in base]
        m, s = float(np.mean(v)), float(np.std(v))
        out[k] = dict(vrai=real[k], moyenne=round(m, 2), ecart=round(s, 2), ressort=bool(real[k] > m + sigmas * s and real[k] >= m + 1))
    return out


class Panel(K.Panel):
    NAME = 'temoin'
    SERIES = [('membranes', L('corps à membrane', 'bodies with a membrane'), False), ('organites', L('organites', 'organelles'), False)]
    GO = L('Compter contre le bruit', 'Count against noise')
    NOTE = L('<b>Témoin de bruit</b><br>Un compte seul dit peu : du bruit lisse a aussi des « organites ». Le monde regardé est compté, puis des '
             'copies où la même matière est faite de canaux tirés au hasard, au même grain. Ce qui dépasse nettement ces copies mérite un regard.',
             '<b>Noise baseline</b><br>A count alone says little: smooth noise has « organelles » too. The world looked at is counted, then copies '
             'where the same matter is made of channels drawn at random, with the same grain. What clearly exceeds those copies is worth a look.')

    def controls(self):
        self.source, self.draws = K.combo([]), K.spin(5, 500, 20)
        self.fill()
        return [(L('Le monde à compter', 'The world to count'), self.source), (L('Copies de bruit', 'Noise copies'), self.draws)]

    def fill(self):
        ends = K.ends(self.main)
        if [e[2] for e in ends] != [self.source.itemData(i) for i in range(self.source.count())]:
            keep = self.source.currentData()
            self.source.clear()
            for name, _, key, _ in ends:
                self.source.addItem(name, key)
            self.source.setCurrentIndex(max(0, self.source.findData(keep)))

    def take(self, what):
        self.fill()
        self.source.setCurrentIndex(max(0, self.source.findData(what[1])))

    def tick(self):
        self.fill()
        super().tick()

    def how(self):
        return dict(monde=self.source.currentText(), copies=self.draws.value(), SIGMAS=SIGMAS)

    def jobs(self, how):
        end = next((e for e in K.ends(self.main) if e[2] == self.source.currentData()), None)
        if end is None:
            return []
        state = {}

        def real(batch, d):
            got = K.wait_for(end[1](lambda u: dict(A=np.array(u.A, float), pas=int(u.tick)), L('témoin', 'baseline')), batch)
            if not got:
                raise ValueError(L('le monde n’a pas répondu', 'the world did not answer'))
            state['A'] = got['A']
            m = counts(got['A'])
            self.show(batch, got['A'], 0, m)
            return dict(tirage=0, pas=got['pas'], **m)

        def copy(k):
            def fn(batch, d):
                B = surrogate(state['A'], np.random.default_rng(1000 + k))
                m = counts(B)
                self.show(batch, B, k, m)
                return dict(tirage=k, **m)
            return fn
        return [(L('le monde lui-même', 'the world itself'), real)] + [(L(f'copie de bruit {k}', f'noise copy {k}'), copy(k)) for k in range(1, how['copies'] + 1)]

    def show(self, batch, A, k, m):
        from primordial.app.regard import shrink_rgba
        batch.t = k
        batch.look.feed(k, rgba=shrink_rgba(K.channels_rgba(A)), measures={key: m[key] for key in KEYS})

    def report(self, rows, done):
        if len(rows) < 3:
            return ''
        v = reading(rows[0], rows[1:])
        names = dict(membranes=L('corps à membrane', 'bodies with a membrane'), organites=L('organites', 'organelles'))
        lines = [f"{names[k]} : <b>{x['vrai']}</b> " + L(f"dans le monde ; {x['moyenne']} ± {x['ecart']} dans le bruit", f"in the world; {x['moyenne']} ± {x['ecart']} in noise")
                 + (' → ' + (L('<b>ressort du bruit</b>', '<b>stands out from noise</b>') if x['ressort'] else L('pas plus que le bruit', 'no more than noise')) if done else '')
                 for k, x in v.items()]
        return L(f"{rows[0]['corps']} corps, {len(rows) - 1} copies de bruit.<br>", f"{rows[0]['corps']} bodies, {len(rows) - 1} noise copies.<br>") + '<br>'.join(lines)


def make(main):
    return Panel(main)
