"""The same four models, written so that they can run on an accelerator, on many worlds at once, and much larger.

    python scale.py check                 the scalable versions give the same worlds as compare.py (NumPy, then JAX)
    python scale.py bench                 time per step against the size of the world, on this machine
    python scale.py bench --sizes 64 128 256 --batch 100

compare.py is written to be read: one class per model, a world held inside an object. That is right for teaching
and for small worlds. To scale, three things change, and nothing in the math:

  1. A step is a pure function:  new_world = step(world, ring, settings).  No object, nothing changed in place.
  2. The array library is a parameter (`xp`): NumPy on a processor, JAX on a GPU or TPU. Same lines for both.
  3. Many worlds are one array with a leading axis: a hundred seeds run as one computation (jax.vmap), and a whole
     run is compiled as one loop (jax.lax.scan) instead of a Python loop.

NumPy is enough for `check` and `bench`; JAX is used if it is installed (pip install jax). MIT licence.
"""
import argparse
import itertools
import sys
import time

import numpy as np

import compare as C


# ----------------------------------------------------------------------------- the math, for any array library
def ring_hat(xp, shape, radius=8, peak=0.5, width=0.15):
    """The ring, ready for a fast sum. Built once with NumPy (it is small work), then handed to `xp`."""
    return xp.asarray(np.asarray(C.ring_hat(shape, radius, peak, width)))


def affinity(xp, a, khat, mu=0.15, sigma=0.03):
    """How much each cell likes what it sees in its ring, from -1 to +1. The last a.ndim-of-the-world axes are space."""
    axes = tuple(range(-khat.ndim, 0))                                   # the space axes: works with a leading axis of worlds too
    seen = xp.fft.irfftn(xp.fft.rfftn(a, axes=axes) * khat, s=a.shape[-khat.ndim:], axes=axes)
    return 2 * xp.exp(-((seen - mu) ** 2) / (2 * sigma ** 2)) - 1


def lenia(xp, a, khat, dt=0.1, **likes):
    return xp.clip(a + dt * affinity(xp, a, khat, **likes), 0, 1)


def asymptotic(xp, a, khat, dt=0.1, **likes):
    return a + dt * ((affinity(xp, a, khat, **likes) + 1) / 2 - a)


def flow(xp, a, khat, dt=0.2, crowd=2.0, spread=0.65, **likes):
    dim = khat.ndim
    u = affinity(xp, a, khat, **likes)
    push = xp.clip((a / crowd) ** 2, 0, 1)
    move = []
    for ax in range(-dim, 0):
        slope_u = (xp.roll(u, -1, ax) - xp.roll(u, 1, ax)) / 2
        slope_a = (xp.roll(a, -1, ax) - xp.roll(a, 1, ax)) / 2
        move.append(xp.clip(dt * ((1 - push) * slope_u - push * slope_a), -(1.5 - spread), 1.5 - spread))
    new = xp.zeros_like(a)
    for o in itertools.product((-1, 0, 1), repeat=dim):                  # the 3, 9 or 27 cells a deposit can reach
        share = xp.ones_like(a)
        for i in range(dim):
            x = move[i] - o[i]
            share = share * xp.clip(xp.minimum(x + spread, .5) - xp.maximum(x - spread, -.5), 0, None) / (2 * spread)
        new = new + xp.roll(a * share, o, axis=tuple(range(-dim, 0)))    # `new = new + ...`, never `new += ...`: no array is changed in place
    return new


def mace(xp, a, khat, beta=8.0, **likes):
    dim = khat.ndim
    off, axes = list(itertools.product((-1, 0, 1), repeat=dim)), tuple(range(-dim, 0))
    u = affinity(xp, a, khat, **likes)
    e = xp.exp(beta * (u - u.max(axis=axes, keepdims=True)))             # the largest of each world, not of the whole batch
    z = sum(xp.roll(e, o, axis=axes) for o in off)
    return e * sum(xp.roll(a / z, o, axis=axes) for o in off)


STEPS = dict(lenia=(lenia, C.Lenia), asymptotic=(asymptotic, C.Asymptotic), flow=(flow, C.Flow), mace=(mace, C.MaCE))


# ----------------------------------------------------------------------------- JAX: compile a whole run, and run many worlds at once
def jax_or_none():
    try:
        import jax
        jax.config.update('jax_enable_x64', True)                        # 64-bit floats, as NumPy: needed to compare the two
        import jax.numpy as jnp
        return jax, jnp
    except Exception:
        return None, None


def compiled_run(jax, jnp, step, khat, steps):
    """One compiled function that plays `steps` steps. It accepts one world, or a stack of worlds (leading axis)."""
    def run(a):
        def one(a, _):
            return step(jnp, a, khat), None
        return jax.lax.scan(one, a, None, length=steps)[0]
    return jax.jit(run)


# ----------------------------------------------------------------------------- check: the same worlds as compare.py
def check(steps=50):
    """One step must agree to rounding (1e-12). After many steps a model that amplifies small differences drifts apart:
    that is reported, not failed. It is why a seal names the library and the machine."""
    jax, jnp = jax_or_none()
    ok = True
    print(f'Largest difference in any cell against compare.py, from the same start: after 1 step, then after {steps} steps.\n')
    for shape in ((96,), (48, 48), (20, 20, 20)):
        start = C.first_world(shape, 1)
        for name, (step, cls) in STEPS.items():
            m, ref = cls(start), {}
            for t in range(1, steps + 1):
                m.step()
                if t in (1, steps):
                    ref[t] = m.field().copy()
            a, khat, d_np = start.copy(), ring_hat(np, shape), {}
            for t in range(1, steps + 1):
                a = step(np, a, khat)
                if t in ref:
                    d_np[t] = float(abs(a - ref[t]).max())
            line = f'  {len(shape)}D {name:<11} NumPy {d_np[1]:.0e}, {d_np[steps]:.0e}'
            good = d_np[1] == 0 and d_np[steps] == 0
            if jax:
                kj, sj = ring_hat(jnp, shape), jnp.asarray(start)
                two = jnp.stack([sj, jnp.asarray(C.first_world(shape, 2))])
                d1 = float(abs(np.asarray(compiled_run(jax, jnp, step, kj, 1)(sj)) - ref[1]).max())
                dn = float(abs(np.asarray(compiled_run(jax, jnp, step, kj, steps)(sj)) - ref[steps]).max())
                db = float(abs(np.asarray(compiled_run(jax, jnp, step, kj, 1)(two))[0] - ref[1]).max())
                line += f'   JAX {d1:.0e}, {dn:.0e}   JAX, as one of two worlds at once {db:.0e}'
                good = good and d1 < 1e-12 and db < 1e-12
            print(line + ('' if good else '   <-- DIFFERENT'))
            ok = ok and good
    print('\nNumPy must match exactly (0). JAX must match to rounding after one step (below 1e-12). After many steps the last'
          '\ndigits drift, most in MaCE, which amplifies small differences: the two libraries order their sums differently.'
          if jax else '\nJAX is not installed: only the NumPy versions were checked.')
    print('All the same.' if ok else 'SOMETHING DIFFERS.')
    return ok


# ----------------------------------------------------------------------------- bench: how the time grows with the world
def clock(f, repeat=3):
    best = float('inf')
    for _ in range(repeat):
        t = time.perf_counter(); f(); best = min(best, time.perf_counter() - t)
    return best


def bench(sizes, dim, model, batch, steps=20):
    jax, jnp = jax_or_none()
    step, cls = STEPS[model]
    print(f'{model}, {dim}D, {steps} steps per measure, best of 3. Time for ONE step of ONE world, in milliseconds.\n')
    print(f'  {"size":>10}{"cells":>12}{"compare.py":>12}{"scale NumPy":>13}' + (f'{"JAX compiled":>14}{f"JAX x{batch} worlds":>18}' if jax else ''))
    rows = []
    for n in sizes:
        shape = (n,) * dim
        start = C.first_world(shape, 1)
        m = cls(start)
        t_ref = clock(lambda: [m.step() for _ in range(steps)]) / steps
        khat = ring_hat(np, shape)

        def loop():
            a = start
            for _ in range(steps):
                a = step(np, a, khat)
        t_np = clock(loop) / steps
        row = [n, start.size, t_ref, t_np]
        if jax:
            kj, sj = ring_hat(jnp, shape), jnp.asarray(start)
            run = compiled_run(jax, jnp, step, kj, steps)
            run(sj).block_until_ready()                                  # the first call compiles: not timed
            row.append(clock(lambda: run(sj).block_until_ready()) / steps)
            if batch * start.size * 8 * 12 < 2e9:                        # keep the stack of worlds under about 2 GB of working memory
                stack = jnp.stack([jnp.asarray(C.first_world(shape, s)) for s in range(1, batch + 1)])
                run(stack).block_until_ready()
                row.append(clock(lambda: run(stack).block_until_ready(), 2) / steps / batch)
            else:
                row.append(None)
        rows.append(row)
        print(f'  {"x".join([str(n)] * dim):>10}{start.size:>12,}{1e3 * t_ref:>12.2f}{1e3 * t_np:>13.2f}'
              + (f'{1e3 * row[4]:>14.2f}' + (f'{1e3 * row[5]:>18.3f}' if row[5] else f'{"(too large)":>18}') if jax else ''))
    if len(rows) > 1:
        slope = np.polyfit(np.log([r[1] for r in rows]), np.log([r[3] for r in rows]), 1)[0]
        print(f'\n  Time grows as cells^{slope:.2f} (1.00 would be exactly in proportion; the Fourier transform adds a little).')
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('what', choices=('check', 'bench'))
    p.add_argument('--model', default='flow', choices=list(STEPS))
    p.add_argument('--dim', type=int, default=2)
    p.add_argument('--sizes', type=int, nargs='+', default=[64, 128, 256, 512])
    p.add_argument('--batch', type=int, default=100)
    a = p.parse_args()
    if a.what == 'check':
        return 0 if check() else 1
    bench(a.sizes, a.dim, a.model, a.batch)
    return 0


if __name__ == '__main__':
    sys.exit(main())
