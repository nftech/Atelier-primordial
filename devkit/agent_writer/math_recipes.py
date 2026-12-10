"""The math of a model, written in Python: twelve small recipes, each one checked against a value worked by hand.

    python math_recipes.py

Read this file next to 0_THE_MATH_IN_PYTHON.md. Every recipe is a few lines of NumPy with the math written above it,
and a check that prints what was expected and what was found. Copy the lines you need into your model's `step`.

Conventions used everywhere in the kit:
  - a world is one NumPy array of floats, one number per cell; it can have 1, 2 or 3 axes;
  - the world wraps around: the cell after the last one is the first one;
  - a step never changes the array it reads: it builds a new one.

NumPy only. MIT licence.
"""
import numpy as np


# ----------------------------------------------------------------------------- 1. a cell's neighbours
def before(a, axis=0):
    """The value of the cell just before each cell:  result[i] = a[i - 1].

    np.roll(a, 1) moves every value one place forward, so what arrives in place i is what was in i - 1.
    The last value comes round to the front: this is the wrap-around, for free.
    """
    return np.roll(a, 1, axis)


def after(a, axis=0):
    """The value of the cell just after each cell:  result[i] = a[i + 1]."""
    return np.roll(a, -1, axis)


# ----------------------------------------------------------------------------- 2. the slope (first derivative)
def slope(a, axis=0, dx=1.0):
    """da/dx  ~  (a[i + 1] - a[i - 1]) / (2 dx)        the central difference: looks one cell each way.

    Use it for "matter moves up the slope of ...". One call per axis; a gradient is the list of them.
    """
    return (after(a, axis) - before(a, axis)) / (2 * dx)


# ----------------------------------------------------------------------------- 3. the Laplacian (diffusion)
def laplacian(a, dx=1.0):
    """lap(a)  ~  sum over the axes of  (a[i - 1] + a[i + 1] - 2 a[i]) / dx^2

    "How much lower am I than my neighbours?" Positive in a hollow, negative on a peak.
    The loop over `range(a.ndim)` is what makes the same line work in 1D, 2D and 3D.
    Its sum over the whole world is exactly 0: diffusion moves matter, it creates none.
    """
    return sum(before(a, ax) + after(a, ax) - 2 * a for ax in range(a.ndim)) / dx ** 2


# ----------------------------------------------------------------------------- 4. one step of time
def euler(a, rate, dt):
    """da/dt = rate(a)   becomes   a(t + dt) = a(t) + dt * rate(a(t))       forward Euler, the simplest scheme.

    `rate` is a function: give it the world, it returns the change per unit of time.
    The error of one step shrinks like dt^2, the error after a fixed time like dt: halve dt, halve the error.
    """
    return a + dt * rate(a)


# ----------------------------------------------------------------------------- 5. when diffusion blows up
def diffusion_is_stable(d, dt, dx, dim):
    """Forward Euler with diffusion is stable only if   d * dt / dx^2  <=  1 / (2 * dim).

    Above it, a zigzag between neighbours doubles at each step and the numbers overflow.
    The limit gets tighter with the dimension: 1/2 on a line, 1/4 on a plane, 1/6 in a cube.
    """
    return d * dt / dx ** 2 <= 1 / (2 * dim)


# ----------------------------------------------------------------------------- 6. a sum over a neighbourhood (convolution)
def kernel_hat(shape, radius):
    """Prepare a neighbourhood for fast sums: here, every cell within `radius`, with weights that add up to 1.

    The kernel is an array of the same shape as the world, with the neighbourhood drawn AROUND INDEX 0, wrapping:
    distance along an axis of n cells is min(i, n - i). This centring is the usual source of a shifted result.
    rfftn takes its Fourier transform once; keep the result, do not recompute it at each step.
    """
    axes = [np.minimum(np.arange(n), n - np.arange(n)) for n in shape]          # 0 1 2 ... 2 1 along each axis
    dist = np.sqrt(sum(g.astype(float) ** 2 for g in np.meshgrid(*axes, indexing='ij')))
    k = (dist <= radius).astype(float)
    return np.fft.rfftn(k / k.sum())                                            # weights add up to 1


def neighbourhood_sum(a, khat):
    """U(x) = sum over y of K(x - y) a(y)     for every cell x at once.

    A product in Fourier space is a convolution in real space, on a world that wraps around.
    Cost: about N log N for N cells, whatever the radius. A loop over neighbours costs N times their number.
    `s=a.shape` gives back exactly the world's shape (needed when a side is odd).
    """
    return np.fft.irfftn(np.fft.rfftn(a) * khat, s=a.shape, axes=tuple(range(a.ndim)))


# ----------------------------------------------------------------------------- 7. a preference (growth function)
def bump(u, mu, sigma):
    """G(u) = 2 exp( -(u - mu)^2 / (2 sigma^2) ) - 1         +1 when u is exactly mu, towards -1 far from it.

    Lenia's growth. NumPy applies it to every cell at once: no loop, `u` is the whole array.
    """
    return 2 * np.exp(-((u - mu) ** 2) / (2 * sigma ** 2)) - 1


# ----------------------------------------------------------------------------- 8. keeping values in a range
def cut(a, low=0.0, high=1.0):
    """clip(a, low, high): values below `low` become `low`, values above `high` become `high`.

    This is a rule of the model (Lenia has it), never a safety net. If your math has no cut-off and your numbers
    leave their range, the step is too large or the code is wrong: fix that. A cut-off creates and destroys matter.
    """
    return np.clip(a, low, high)


# ----------------------------------------------------------------------------- 9. moving matter without losing any
def move_right(a, share, axis=0):
    """Each cell sends a share (0 to 1) of its matter to the next cell:

        leaving[i] = share[i] * a[i]
        new[i]     = a[i] - leaving[i] + leaving[i - 1]

    Conservation by construction: every amount subtracted from one cell is added to another, by the same line.
    Write every transport like this (what leaves, then where it arrives) and the total cannot drift.
    """
    leaving = share * a
    return a - leaving + before(leaving, axis)


# ----------------------------------------------------------------------------- 10. sharing in proportion to a weight
def share_out(a, weight):
    """Each cell splits its matter among itself and its two neighbours, in proportion to the receivers' weights:

        new[x] = weight[x] * sum over senders y next to x of  a[y] / (sum of the weights of y's receivers)

    This is MaCE's rule on a line. Each sender's shares add up to 1, so the total is kept exactly.
    The division is safe as long as weights are positive; exp(...) always is.
    """
    receivers = before(weight) + weight + after(weight)                         # for each sender: the weights it shares among
    per_weight = a / receivers                                                  # what each sender gives per unit of weight
    return weight * (before(per_weight) + per_weight + after(per_weight))       # each receiver collects from its three senders


# ----------------------------------------------------------------------------- 11. randomness you can repeat
def noise(shape, seed, size=0.01):
    """Random numbers between -size and +size, the same every time for the same seed.

    Always make your own generator with np.random.default_rng(seed) and keep the seed as a setting of the model.
    Never call np.random.rand() and friends: they share one hidden generator, and two runs will differ.
    """
    rng = np.random.default_rng(seed)
    return size * (2 * rng.random(shape) - 1)


# ----------------------------------------------------------------------------- 12. the classic mistake: updating in place
def spread_wrong(a):
    """WRONG. Averaging each cell with its left neighbour, written as a loop that changes `a` as it goes:
    cell 2 is computed from the NEW cell 1, not from the old one. The result depends on the order of the loop."""
    a = a.copy()
    for i in range(1, len(a)):
        a[i] = (a[i] + a[i - 1]) / 2
    return a


def spread_right(a):
    """RIGHT. Every new value is computed from the old world, all at once, into a new array."""
    return (a + before(a)) / 2


# ----------------------------------------------------------------------------- the checks
def check(name, expected, found, tol=1e-12):
    expected, found = np.asarray(expected, dtype=float), np.asarray(found, dtype=float)
    ok = bool(np.allclose(found, expected, atol=tol, rtol=0))
    show = lambda x: np.array2string(x, precision=6, suppress_small=True, threshold=8) if abs(x).max() < 1e6 else f'{x:.6g}'
    print(f'  {"ok  " if ok else "FAIL"} {name}: expected {show(expected)}, found {show(found)}')
    return ok


def main():
    line = np.array([0., 1., 4., 9., 16., 25.])                                 # x squared, for x = 0 to 5
    results = [
        check('1. before: a[i - 1], the last comes round', [25, 0, 1, 4, 9, 16], before(line)),
        check('1. after: a[i + 1], the first comes round', [1, 4, 9, 16, 25, 0], after(line)),
        check('2. slope of x^2 at x = 1 to 4 is 2x', [2, 4, 6, 8], slope(line)[1:5]),
        check('3. Laplacian of x^2 at x = 1 to 4 is 2', [2, 2, 2, 2], laplacian(line)[1:5]),
        check('3. the Laplacian adds up to 0 over the world', 0, laplacian(line).sum()),
        check('3. in 2D, a single 1 gives -4 at its cell', -4, laplacian(np.pad([[1.]], 2))[2, 2]),
    ]

    a, b = 1.0, 1.0                                                              # da/dt = -a from a = 1: exactly exp(-1) at t = 1
    for _ in range(100):
        a = euler(a, lambda x: -x, 0.01)
    for _ in range(200):
        b = euler(b, lambda x: -x, 0.005)
    exact = np.exp(-1)
    results.append(check('4. Euler, 100 steps of 0.01: (1 - 0.01)^100', 0.99 ** 100, a))
    results.append(check('4. halving the step halves the error (ratio 2)', 2.0, (exact - a) / (exact - b), tol=0.02))

    results.append(check('5. d dt / dx^2 = 0.21 is stable on a plane (limit 0.25)', True, diffusion_is_stable(0.21, 1, 1, 2)))
    results.append(check('5. and unstable in a cube (limit 0.1667)', False, diffusion_is_stable(0.21, 1, 1, 3)))
    zig = np.array([1., -1.] * 8)
    for _ in range(50):
        zig = euler(zig, laplacian, 0.6)                                         # 0.6 > 1/2: the zigzag grows by 1.4 a step
    results.append(check('5. above the limit a zigzag grows by 1.4 a step: 50 steps give 1.4^50 (ratio)', 1.0, abs(zig[0]) / 1.4 ** 50, tol=1e-9))

    world = np.zeros(9); world[4] = 3.0                                          # one cell holding 3
    seen = neighbourhood_sum(world, kernel_hat(world.shape, 1))                  # radius 1 on a line: 3 cells, weight 1/3 each
    results.append(check('6. a 3 seen through 3 cells of weight 1/3', [0, 0, 0, 1, 1, 1, 0, 0, 0], seen))
    grid = np.arange(35.).reshape(5, 7)
    by_hand = (grid + sum(np.roll(grid, s, ax) for ax in (0, 1) for s in (1, -1))) / 5
    results.append(check('6. in 2D, radius 1 is the cell and its 4 neighbours (sum of all cells)', by_hand.sum(), neighbourhood_sum(grid, kernel_hat(grid.shape, 1)).sum(), tol=1e-9))
    results.append(check('6. and it matches the sum written with rolls, cell by cell (largest difference)', 0, abs(by_hand - neighbourhood_sum(grid, kernel_hat(grid.shape, 1))).max(), tol=1e-9))

    results.append(check('7. bump at u = mu, and one sigma away: 2 exp(-1/2) - 1', [1, 2 * np.exp(-0.5) - 1], bump(np.array([0.15, 0.18]), 0.15, 0.03)))
    results.append(check('8. cut to 0..1', [0, 0.5, 1], cut(np.array([-0.2, 0.5, 1.7]))))

    m = np.array([4., 0., 0., 2.])
    moved = move_right(m, np.array([0.5, 0, 0, 1.0]))                            # cell 0 sends half, cell 3 sends everything (it wraps to 0)
    results.append(check('9. half of 4 goes right, all of 2 wraps to the front', [4, 2, 0, 0], moved))
    results.append(check('9. the total is the same', m.sum(), moved.sum()))

    s = share_out(np.array([0., 6., 0., 0.]), np.array([1., 1., 2., 1.]))        # 6 shared among weights 1, 1, 2
    results.append(check('10. 6 shared in proportion 1 : 1 : 2', [1.5, 1.5, 3, 0], s))

    results.append(check('11. the same seed gives the same noise', noise(5, 7), noise(5, 7)))
    results.append(check('11. and stays within +-0.01', True, bool(abs(noise(1000, 7)).max() <= 0.01)))

    w = np.array([0., 8., 0., 0.])
    results.append(check('12. right: computed from the old world', [0, 4, 4, 0], spread_right(w)))
    results.append(check('12. wrong: the loop reuses new values (it finds 2, 1 where 4, 0 belong)', [0, 4, 2, 1], spread_wrong(w)))

    print(f'\n{sum(results)} of {len(results)} recipes give the value worked by hand.')
    return 0 if all(results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
