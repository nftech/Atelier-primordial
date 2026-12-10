"""The Atelier's own step, ported so that it can run on an accelerator and on many worlds at once.

    python atelier_scale.py check --kit PATH_TO_THE_ATELIER_KIT      the port against the kit's engine, step by step
    python atelier_scale.py sealed --kit PATH_TO_THE_ATELIER_KIT     the port alone replays the two published sealed worlds
    python atelier_scale.py bench --kit PATH_TO_THE_ATELIER_KIT      time for a step: the engine, the port, the port compiled
    python atelier_scale.py many  --kit PATH_TO_THE_ATELIER_KIT      many seeds at once, compiled, with their own random draws

The kit's engine (primordial/univers3d.py, primordial/vite.py, release 1.21.0) is the reference. Nothing in it is
changed and nothing here replaces it: every sealed study was run on the engine. This file rewrites the same math as
pure functions of arrays, for any array library (`xp`: NumPy, or JAX on a GPU or TPU).

WHAT IS PORTED: the plain world of the nine kept universes. Channels, shell kernels, growth, the flow with its
crowding term, the deposit on 27 cells, the choice of a rule by score and chance, and mutations.
WHAT IS NOT: the simulated CRISPR, closed walls, terrain, food and heat, light, gravity, the motor, kingdoms, and
the body tracker. A world that uses any of these is refused, not approximated.

The math of one step (MATHS.md, section 1), with the function that computes each line:

    U_k = K_k * A[c0_k]                                   fields     each kernel over its source channel
    G_k = 2 exp(-((U_k - m_k) / s_k)^2 / 2) - 1           fields     growth, from -1 to +1
    U_c = sum over k going to channel c of P[rule, k] G_k fields     what pulls each channel, by the rule of the cell
    V   = sum over k of Q[rule, k] G_k                    fields     how hard a cell defends its rule
    alpha = clip((total / theta)^2, 0, 1)                 moves      0: follow U. 1: flee the crowd
    d = clip(dt ((1 - alpha) grad U - alpha grad total), -0.85, 0.85)      moves
    deposit: each cell's matter lands on the 27 cells around where it moves, in a box of half-width 0.65    deposit
    rule of a cell = the rule of the sender with the best  beta * sent * V + chance                         deposit
    mutation, with a chance `rate` per step: in a cube of side 8, every rule found becomes a new rule,
    its P and Q rows nudged by one draw of N(0, 0.15) per kernel                                            mutate

Two things differ from the engine, and only in form:
  - Randomness comes IN as arrays (the chance of each cell, the corner of the cube, the nudges). With the engine's
    own draws the port gives the engine's worlds; at scale each world draws its own (function `run_compiled`).
  - The table of rules has a FIXED number of rows (`capacity`), with a count of the rows in use: a compiled
    function needs arrays whose size does not change. A mutation that would not fit is counted, not applied.

NumPy for `check` and `bench`; JAX is used when installed. MIT licence. Nothing here is declared alive.
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np

SIGMA, MOVE = 0.65, 0.85                         # half-width of the deposit; the farthest matter moves in a step (1.5 - SIGMA)
SPACE = (-3, -2, -1)                             # the three axes of space, counted from the end


# ----------------------------------------------------------------------------- the step, for any array library
def fields(xp, A, G, P, Q, c):
    """What each cell feels. A: matter (C, X, Y, Z). G: the rule of each cell (X, Y, Z). P, Q: one row per rule.

    U (C, X, Y, Z): the pull on each channel.   V (X, Y, Z): how hard the cell defends its rule.
    """
    fA = [xp.fft.rfftn(A[i], axes=SPACE) for i in range(A.shape[0])]         # each channel, once
    Uk = xp.stack([xp.fft.irfftn(c['fK'][k] * fA[c['source'][k]], s=A.shape[1:], axes=SPACE)     # U_k = K_k * A[c0_k]   (K, X, Y, Z)
                   for k in range(len(c['source']))])                        # one transform per kernel, as the engine does: same digits
    Gk = xp.exp(-((Uk - c['m']) / c['s']) ** 2 / 2) * 2 - 1                  # G_k                             (K, X, Y, Z)
    Pk = xp.moveaxis(P[G], -1, 0)                                            # the cell's own weights          (K, X, Y, Z)
    U = xp.tensordot(c['to'], Pk * Gk, axes=1)                               # sum the kernels that feed each channel
    V = (xp.moveaxis(Q[G], -1, 0) * Gk).sum(axis=0)
    return U, V


def slope(xp, x):
    """The 3D Sobel slope divided by 4, on a world that wraps: shape x.shape + (3,). A difference along one axis,
    smoothed (1, 2, 1) along the two others."""
    out = []
    for ax in SPACE:
        d = xp.roll(x, -1, ax) - xp.roll(x, 1, ax)
        for other in SPACE:
            if other != ax:
                d = xp.roll(d, 1, other) + 2 * d + xp.roll(d, -1, other)
        out.append(d * .25)
    return xp.stack(out, axis=-1)


def moves(xp, A, U, c):
    """Where the matter of each cell goes this step: (C, X, Y, Z, 3), never more than 0.85 cell."""
    total = A.sum(axis=0)
    alpha = xp.clip((total / c['theta']) ** 2, 0, 1)[None, ..., None]        # crowded cells flee, the others follow U
    gU = xp.stack([slope(xp, U[i]) for i in range(U.shape[0])])              # grad U, per channel
    gT = slope(xp, total)                                                    # grad of the total matter
    return xp.clip(c['dt'] * (gU * (1 - alpha) - gT[None] * alpha), -MOVE, MOVE)


def shares(xp, d):
    """For a move d along one axis: the share of a cell's matter that lands one cell back, in place, one cell on.
    The overlap of a box of half-width SIGMA centred on d with each of the three cells. The three add up to 1."""
    return [xp.clip(xp.minimum(s + .5, d + SIGMA) - xp.maximum(s - .5, d - SIGMA), 0, None) / (2 * SIGMA) for s in (-1, 0, 1)]


def deposit(xp, A, G, w, V, luck, beta):
    """Move the matter, and settle whose rule each cell takes.

    w[axis][i]: the shares of `shares` for the three axes. A cell receives matter from up to 27 senders; it takes the
    rule of the sender with the best score  beta * (matter sent) * V + luck.  A cell nothing reaches keeps its rule.
    The 27 directions are taken in the engine's order and summed in its three groups, so that NumPy gives its numbers.
    """
    wx, wy, wz = w
    best, newG, groups = xp.full(V.shape, -xp.inf), G, []
    for i in range(3):
        acc, ax = xp.zeros_like(A), A * wx[i]
        for j in range(3):
            axy = ax * wy[j]
            for k in range(3):
                part = axy * wz[k]                                           # what each cell sends in this direction
                shift = (i - 1, j - 1, k - 1)
                acc = acc + xp.roll(part, shift, axis=SPACE)                 # ... arrives one cell further
                sent = part.sum(axis=0)
                score = xp.roll(xp.where(sent > 0, beta * sent * V + luck, -xp.inf), shift, axis=SPACE)
                win = score > best                                           # strictly better: the first of two equals keeps the cell
                best = xp.where(win, score, best)
                newG = xp.where(win, xp.roll(G, shift, axis=SPACE), newG)
        groups.append(acc)
    return groups[0] + groups[1] + groups[2], newG


def step(xp, A, G, P, Q, luck, c):
    """One step of the world without its mutation. Matter is conserved: nothing is created, cut off or rescaled."""
    U, V = fields(xp, A, G, P, Q, c)
    d = moves(xp, A, U, c)
    return deposit(xp, A, G, [shares(xp, d[..., a]) for a in range(3)], V, luck, c['beta'])


def mutate(xp, G, P, Q, parent, used, fire, corner, eP, eQ, c):
    """A mutation, written for arrays of fixed size. In a cube of side `mut_side` at `corner` (wrapping), every rule
    found becomes a new rule: its rows of P and Q plus the nudges eP and eQ. The new rules take the next free rows, in
    the order of the old ones. `fire` (True or False) says whether the mutation happens at all this step.

    Returns G, P, Q, parent, used (rows in use), and how many new rules did not fit in the table (0 when all is well).
    """
    n, cap, side = G.shape[0], P.shape[0], c['mut_side']
    axes = xp.arange(n)
    inside = [((axes - corner[a]) % n) < side for a in range(3)]
    cube = inside[0][:, None, None] & inside[1][None, :, None] & inside[2][None, None, :]
    count = xp.zeros(cap).at[G.ravel()].add(cube.ravel() * 1.0) if hasattr(xp.zeros(1), 'at') else np.bincount(G.ravel(), weights=cube.ravel(), minlength=cap)
    present = count > 0                                                      # the rules found in the cube
    rank = xp.cumsum(present) - 1                                            # 0 for the first rule found, 1 for the next...
    born = present.sum()
    fits = fire & (used + born <= cap)
    new_of = xp.where(present, used + rank, axes_of(xp, cap))                # the new row of each rule found
    G2 = xp.where(cube, new_of[G], G)
    row = axes_of(xp, cap)
    slot = row - used                                                        # 0 for the first new row
    fresh = (slot >= 0) & (slot < born)
    source = xp.searchsorted(xp.cumsum(present), xp.clip(slot, 0, cap - 1) + 1)     # the old rule that each new row copies
    source = xp.clip(source, 0, cap - 1)
    P2 = xp.where(fresh[:, None], P[source] + eP, P)
    Q2 = xp.where(fresh[:, None], Q[source] + eQ, Q)
    parent2 = xp.where(fresh, source, parent)
    lost = xp.where(fire & ~fits, born, 0)
    pick = lambda new, old: xp.where(fits, new, old)
    return pick(G2, G), pick(P2, P), pick(Q2, Q), pick(parent2, parent), pick(used + born, used), lost


def axes_of(xp, n):
    return xp.arange(n)


# ----------------------------------------------------------------------------- from the kit's engine to arrays, and back
PORTED = {'R', 'r', 'm', 's', 'a', 'b', 'w', 'c0', 'c1', 'theta', 'rate', 'P', 'Q', 'seed', 'beta', 'dt', 'mut_side', 'mut_sigma', 'crispr', 'nom', 'name'}


def engine(kit):
    """Import the kit's engine, with NumPy's Fourier transform (SciPy's differs in the last digits)."""
    sys.modules['scipy'] = None
    if str(Path(kit).resolve()) not in sys.path:
        sys.path.insert(0, str(Path(kit).resolve()))
    from primordial import univers3d
    from primordial.app import vivant
    return univers3d, vivant


def universe(kit, world, seed, n):
    univers3d, vivant = engine(kit)
    presets = vivant.presets()
    settings = dict(presets[world][1], seed=seed, crispr=None)
    return univers3d.Universe(settings, n=n), presets[world][0]


def from_engine(u, capacity=None, xp=np):
    """The state and the constants of a world of the engine, as plain arrays. Refuses what is not ported."""
    s = u.settings
    extra = sorted(k for k in s if k not in PORTED and s[k] not in (None, False, 0) and not (hasattr(s[k], '__len__') and len(s[k]) == 0))
    if extra or u.crispr is not None or any(u.closed) or u.ex or u.S.any() or u.outside is not None:
        raise ValueError(f'this world uses parts of the engine that are not ported: {extra or "CRISPR, walls, exchanges or terrain"}')
    used = len(u.P)
    cap = capacity or used
    pad = lambda X: np.concatenate([X, np.zeros((cap - used,) + X.shape[1:], X.dtype)])
    state = dict(A=xp.asarray(u.A), G=xp.asarray(u.G), P=xp.asarray(pad(u.P)), Q=xp.asarray(pad(u.Q)),
                 parent=xp.asarray(np.concatenate([u.parent, np.full(cap - used, -1)])), used=used)
    c = dict(fK=xp.asarray(u.fK), source=[int(i) for i in u.c0], to=xp.asarray(u.to), m=xp.asarray(u.m), s=xp.asarray(u.s),
             theta=u.theta, dt=u.dt, beta=u.beta, rate=u.rate, mut_side=u.mut_side, mut_sigma=u.mut_sigma, K=u.K)
    return state, c


class Port:
    """The port, driven as the engine is: one object, one `step()`, the engine's own order of random draws.
    With NumPy and the same seed it must give the engine's worlds exactly. This is the reference use; at scale, use
    `run_compiled`."""

    def __init__(self, u, capacity=4096, xp=np, jit=None):
        self.xp, self.rng = xp, np.random.default_rng(u.settings['seed'])     # the engine's generator, at its start
        self.rng.bit_generator.state = u.rng.bit_generator.state               # ... and at the engine's present point
        self.state, self.c = from_engine(u, capacity, xp)
        self.lost = 0
        self._step = jit(lambda A, G, P, Q, luck: step(xp, A, G, P, Q, luck, self.c)) if jit else (lambda A, G, P, Q, luck: step(xp, A, G, P, Q, luck, self.c))
        self._mutate = jit(lambda G, P, Q, parent, used, corner, eP, eQ: mutate(xp, G, P, Q, parent, used, True, corner, eP, eQ, self.c)) if jit else None

    def step(self):
        s, c, xp = self.state, self.c, self.xp
        luck = self.rng.gumbel(size=s['G'].shape)                              # draw 1: the chance of each cell
        s['A'], s['G'] = self._step(s['A'], s['G'], s['P'], s['Q'], xp.asarray(luck))
        if c['rate'] > 0 and self.rng.random() < c['rate']:                    # draw 2: does a mutation happen?
            corner = self.rng.integers(0, s['G'].shape[0], 3)                  # draw 3: where
            eP, eQ = self.rng.normal(0, c['mut_sigma'], c['K']), self.rng.normal(0, c['mut_sigma'], c['K'])   # draws 4, 5: the nudges
            if self._mutate:
                s['G'], s['P'], s['Q'], s['parent'], s['used'], lost = self._mutate(s['G'], s['P'], s['Q'], s['parent'], s['used'], xp.asarray(corner), xp.asarray(eP), xp.asarray(eQ))
            else:
                s['G'], s['P'], s['Q'], s['parent'], s['used'], lost = mutate_numpy(s['G'], s['P'], s['Q'], s['parent'], s['used'], corner, eP, eQ, c)
            self.lost += int(lost)


def mutate_numpy(G, P, Q, parent, used, corner, eP, eQ, c):
    """`mutate` with NumPy only (np.bincount in place of an indexed add). Same result."""
    n, cap, side = G.shape[0], P.shape[0], c['mut_side']
    axes = np.arange(n)
    inside = [((axes - corner[a]) % n) < side for a in range(3)]
    cube = inside[0][:, None, None] & inside[1][None, :, None] & inside[2][None, None, :]
    present = np.bincount(G.ravel(), weights=cube.ravel(), minlength=cap) > 0
    born = int(present.sum())
    if used + born > cap:
        return G, P, Q, parent, used, born
    old = np.flatnonzero(present)                                              # the rules found, in order
    new_of = np.arange(cap); new_of[old] = used + np.arange(born)
    P, Q, parent = P.copy(), Q.copy(), parent.copy()
    P[used:used + born], Q[used:used + born], parent[used:used + born] = P[old] + eP, Q[old] + eQ, old
    return np.where(cube, new_of[G], G).astype(G.dtype), P, Q, parent, used + born, 0


# ----------------------------------------------------------------------------- at scale: a whole run compiled, many worlds at once
def jax_or_none():
    try:
        import jax
        jax.config.update('jax_enable_x64', True)
        import jax.numpy as jnp
        return jax, jnp
    except Exception:
        return None, None


def run_compiled(jax, jnp, c, steps):
    """One compiled function: (state, key) -> state after `steps` steps, each world drawing its own chance from its
    key. Wrap it in jax.vmap to run a stack of worlds. The draws are JAX's, not NumPy's: the worlds are other worlds
    of the same model, to be compared with the engine's by their measures, not cell by cell."""
    def mutate_j(G, P, Q, parent, used, fire, corner, eP, eQ):
        n, cap, side = G.shape[0], P.shape[0], c['mut_side']
        ax = jnp.arange(n)
        inside = [((ax - corner[a]) % n) < side for a in range(3)]
        cube = inside[0][:, None, None] & inside[1][None, :, None] & inside[2][None, None, :]
        present = jnp.zeros(cap).at[G.ravel()].add(cube.ravel() * 1.0) > 0
        cum = jnp.cumsum(present)
        born = cum[-1]
        fits = fire & (used + born <= cap)
        row = jnp.arange(cap)
        new_of = jnp.where(present, used + cum - 1, row)
        slot = row - used
        fresh = (slot >= 0) & (slot < born)
        source = jnp.clip(jnp.searchsorted(cum, jnp.clip(slot, 0, cap - 1) + 1), 0, cap - 1)
        pick = lambda new, old: jnp.where(fits, new, old)
        return (pick(jnp.where(cube, new_of[G], G).astype(G.dtype), G), pick(jnp.where(fresh[:, None], P[source] + eP, P), P),
                pick(jnp.where(fresh[:, None], Q[source] + eQ, Q), Q), pick(jnp.where(fresh, source, parent), parent),
                pick(used + born, used).astype(used.dtype), jnp.where(fire & ~fits, born, 0))

    def one(carry, key):
        A, G, P, Q, parent, used, lost = carry
        k1, k2, k3, k4, k5 = jax.random.split(key, 5)
        A, G = step(jnp, A, G, P, Q, jax.random.gumbel(k1, G.shape), c)
        fire = jax.random.uniform(k2) < c['rate']
        G, P, Q, parent, used, miss = mutate_j(G, P, Q, parent, used, fire, jax.random.randint(k3, (3,), 0, G.shape[0]),
                                               c['mut_sigma'] * jax.random.normal(k4, (c['K'],)), c['mut_sigma'] * jax.random.normal(k5, (c['K'],)))
        return (A, G, P, Q, parent, used, lost + miss), None

    def run(A, G, P, Q, parent, used, key):
        carry = (A, G, P, Q, parent, jnp.asarray(used, jnp.int64), jnp.asarray(0, jnp.int64))
        return jax.lax.scan(one, carry, jax.random.split(key, steps))[0]
    return run


def effective_rules(A, G, cap):
    """The lab's measure of variety: exp(-sum p ln p), p = the share of the matter carried by each rule."""
    p = np.bincount(np.asarray(G).ravel(), weights=np.asarray(A).sum(axis=0).ravel(), minlength=cap)
    p = p[p > 0] / p.sum()
    return float(np.exp(-(p * np.log(p)).sum()))


# ----------------------------------------------------------------------------- check, bench, many
def check(kit, n=24, steps=120, worlds=(0, 4), seed=7):
    jax, jnp = jax_or_none()
    ok = True
    for world in worlds:
        u, name = universe(kit, world, seed, n)
        ports = {'NumPy': Port(universe(kit, world, seed, n)[0])}
        if jax:
            ports['JAX'] = Port(universe(kit, world, seed, n)[0], xp=jnp, jit=jax.jit)
        print(f'\n{name} (world {world}), seed {seed}, cube of {n}, {steps} steps. Against the engine:')
        first, same_rule = {k: None for k in ports}, {k: None for k in ports}
        for t in range(1, steps + 1):
            u.step()
            for k, p in ports.items():
                p.step()
                dA = float(abs(np.asarray(p.state['A']) - u.A).max())
                dG = int((np.asarray(p.state['G']) != u.G).sum())
                if t == 1:
                    first[k] = (dA, dG)
                if dG and same_rule[k] is None:
                    same_rule[k] = t
        for k, p in ports.items():
            s = p.state
            used = int(s['used'])
            dA, dG = float(abs(np.asarray(s['A']) - u.A).max()), int((np.asarray(s['G']) != u.G).sum())
            dP = float(abs(np.asarray(s['P'])[:used] - u.P).max()) if used == len(u.P) else float('nan')
            drift = abs(float(np.asarray(s['A']).sum()) / float(u.A.sum()) - 1)
            print(f'  {k:<6} after 1 step: matter differs by {first[k][0]:.0e}, {first[k][1]} cells with another rule.'
                  f'  After {steps}: matter {dA:.0e}, {dG} cells, rules {used} vs {len(u.P)}, their weights {dP:.0e}, total matter {drift:.0e}'
                  + (f'  (first cell to differ: step {same_rule[k]})' if same_rule[k] else ''))
            if k == 'NumPy':
                ok = ok and dA == 0 and dG == 0 and used == len(u.P) and dP == 0 and p.lost == 0
            else:
                ok = ok and first[k][0] < 1e-12 and first[k][1] == 0
    print('\nNumPy must give the engine\'s world exactly, at every step. JAX must give it to rounding after one step; later, a\n'
          'score that two senders nearly share can go the other way, a cell takes another rule, and the two worlds part.')
    print('The port gives the engine\'s worlds.' if ok else 'THE PORT DIFFERS FROM THE ENGINE.')
    return ok


SEALED = [('random', 4, 867850547, {0: '940fddcd967231f2c226cf9000364559eac3424243ed111d7234d4922b6cc13c',
                                    100: '95e179d3a4facda50626a06bda9709359c8038635fa443a96ed6aa560d63666e',
                                    800: 'd29ef0829efa7bcb6b0efae67f21be9fd75aa7fb22826d16cc24596355f9e55b'}),
          ('picked', 0, 20261209, {0: '2151a535ff5410db708a5919972f90509938690ded4b4f1052282a3fa905c7e0',
                                   100: 'ec42ce51af7930ef1d13b6eb1d3d925eed1118659d29dfc933df8119095cf41d',
                                   800: '93b5390f3941387147cff17a671d228da6274d1b4e33cda4e268ea87d6d0ebc8'})]


def sealed(kit, upto=800):
    """The strongest check: the two worlds sealed and published on 9 December 2026 (dataset "Two sealed worlds").
    The engine only builds the start; the port alone plays the steps; its worlds must have the published SHA-256."""
    import hashlib
    ok = True
    for name, world, seed, want in SEALED:
        u, title = universe(kit, world, seed, 40)
        p = Port(u)
        sha = lambda: hashlib.sha256(np.ascontiguousarray(p.state['A']).tobytes() + np.ascontiguousarray(p.state['G']).tobytes()).hexdigest()
        for t in range(upto + 1):
            if t in want:
                same = sha() == want[t]
                ok = ok and same
                print(f'  {name} ({title}, seed {seed}) step {t:>3}: {"the published fingerprint" if same else "ANOTHER FINGERPRINT"}  {want[t][:16]}...', flush=True)
            p.step()
    print('The port alone replays the two sealed worlds, bit for bit.' if ok else 'THE PORT DOES NOT REPLAY THE SEALED WORLDS.')
    return ok


def clock(f, repeat=3):
    best = float('inf')
    for _ in range(repeat):
        t = time.perf_counter(); f(); best = min(best, time.perf_counter() - t)
    return best


def bench(kit, sizes=(16, 32, 48), world=0, steps=5):
    jax, jnp = jax_or_none()
    print(f'World {world}. Time for one step, in milliseconds (best of 3, {steps} steps each).\n')
    print(f'  {"cube":>6}{"cells":>10}{"engine":>10}{"port NumPy":>12}' + (f'{"port JAX compiled":>19}' if jax else ''))
    for n in sizes:
        u, _ = universe(kit, world, 1, n)
        t_e = clock(lambda: [u.step() for _ in range(steps)]) / steps
        p = Port(universe(kit, world, 1, n)[0])
        t_p = clock(lambda: [p.step() for _ in range(steps)]) / steps
        line = f'  {n:>6}{n ** 3:>10,}{1e3 * t_e:>10.1f}{1e3 * t_p:>12.1f}'
        if jax:
            state, c = from_engine(universe(kit, world, 1, n)[0], 1024, jnp)
            run = jax.jit(run_compiled(jax, jnp, c, steps))
            args = (state['A'], state['G'], state['P'], state['Q'], state['parent'], state['used'], jax.random.key(0))
            run(*args)[0].block_until_ready()
            line += f'{1e3 * clock(lambda: run(*args)[0].block_until_ready()) / steps:>19.1f}'
        print(line)


def many(kit, world=0, n=24, steps=200, seeds=8):
    """The same world from `seeds` seeds: the engine one by one, and the compiled port all at once. Compared by measures."""
    jax, jnp = jax_or_none()
    if not jax:
        print('JAX is not installed.'); return False
    cap, eng = 2048, []
    for seed in range(1, seeds + 1):
        u, name = universe(kit, world, seed, n)
        m0 = u.A.sum()
        for _ in range(steps):
            u.step()
        eng.append((effective_rules(u.A, u.G, len(u.P)), len(u.P), abs(u.A.sum() / m0 - 1)))
    starts = [from_engine(universe(kit, world, seed, n)[0], cap, jnp) for seed in range(1, seeds + 1)]
    c = starts[0][1]
    stack = lambda key: jnp.stack([s[0][key] for s in starts])
    run = jax.jit(jax.vmap(run_compiled(jax, jnp, c, steps), in_axes=(0, 0, 0, 0, 0, None, 0)))
    t = time.perf_counter()
    A, G, P, Q, parent, used, lost = run(stack('A'), stack('G'), stack('P'), stack('Q'), stack('parent'), starts[0][0]['used'], jax.random.split(jax.random.key(2026), seeds))
    A.block_until_ready()
    took = time.perf_counter() - t
    port = [(effective_rules(A[i], G[i], cap), int(used[i]), abs(float(A[i].sum()) / float(starts[i][0]['A'].sum()) - 1)) for i in range(seeds)]
    show = lambda rows, i: f'{np.mean([r[i] for r in rows]):.2f} (from {min(r[i] for r in rows):.2f} to {max(r[i] for r in rows):.2f})'
    print(f'{name} (world {world}), cube of {n}, {steps} steps, {seeds} seeds. Same starts; the port draws its own chance.\n')
    print(f'  {"":<28}{"effective rules at the end":<32}{"rules born":<32}largest change of the total matter')
    print(f'  {"engine, one world at a time":<28}{show(eng, 0):<32}{show([(0, r[1] - 4) for r in eng], 1):<32}{max(r[2] for r in eng):.0e}')
    print(f'  {"port, all at once":<28}{show(port, 0):<32}{show([(0, r[1] - 4) for r in port], 1):<32}{max(r[2] for r in port):.0e}')
    print(f'\n  The {seeds} worlds of the port ran as one computation in {took:.1f} s (compiling included). Rules that did not fit the table: {int(lost.sum())}.')
    print('  Two sets of worlds of the same model, with different chance: they should look alike, not be equal. This is a look, not a test.')
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('what', choices=('check', 'sealed', 'bench', 'many'))
    p.add_argument('--kit', required=True)
    p.add_argument('--n', type=int, default=24)
    p.add_argument('--steps', type=int, default=None)
    p.add_argument('--world', type=int, default=None)
    a = p.parse_args()
    np.seterr(all='ignore')
    if a.what == 'check':
        return 0 if check(a.kit, a.n, a.steps or 120, (a.world,) if a.world is not None else (0, 4)) else 1
    if a.what == 'sealed':
        return 0 if sealed(a.kit, a.steps or 800) else 1
    if a.what == 'bench':
        bench(a.kit, world=a.world or 0); return 0
    return 0 if many(a.kit, a.world or 0, a.n, a.steps or 200) else 1


if __name__ == '__main__':
    sys.exit(main())
