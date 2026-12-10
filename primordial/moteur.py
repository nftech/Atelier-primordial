"""A paddle motor in the middle of the world (1.15.0).

The owner: "In the middle I want a molecular rotating infinite motor that can be switched on and off and
directed. A molecular rectangle paddle."

settings['moteur'] = dict(marche, axe, sens, vitesse, longueur, hauteur, epaisseur):
- a flat rectangular paddle (a blade), solid, its centre at the middle of the world, turning about the axis `axe`
  (0: the vertical of the 3D view; in a stack, axis 2 is the vertical), `vitesse` degrees per step, `sens` +1 or -1;
- `marche` switches it on or off (it stays where it stopped);
- longueur and hauteur: shares of the world's side; epaisseur: cells (at least 2, so nothing slips through between
  two diagonal steps).
Each step, if it is on, the paddle turns: its cells are solid (nothing enters them, light stops on them; matter
already in a cell it sweeps over is not removed, it can only leave). The matter right around the blade (up to
TOUCH cells from it) is carried along at the blade's own speed there (a turning body: the farther from the axis, the
faster), so the paddle stirs. Nothing is made or lost: the paddle only changes where matter can go and how it moves.
The rock of the world's terrain stays as it was under the paddle's path.
PROPOSALS: every number in MOTEUR and TOUCH.
"""
import numpy as np

MOTEUR = dict(marche=True, axe=0, sens=1, vitesse=2., longueur=.5, hauteur=.3, epaisseur=2)
TOUCH = 2.


def settings_of(u):
    m = (u.settings or {}).get('moteur')
    return dict(MOTEUR, **m) if m else None


def _frame(axe):
    """The axis of turning and two directions across it."""
    a = np.eye(3)[int(axe)]
    b = np.eye(3)[(int(axe) + 1) % 3]
    c = np.cross(a, b)
    return a, b, c


def blade(shape, angle, m):
    """The paddle's cells at this angle (degrees), and for every cell its offset from the middle (X, Y, Z, 3)."""
    shape = np.array(shape)
    centre = (shape - 1) / 2
    r = np.moveaxis(np.indices(tuple(shape)).astype(float), 0, -1) - centre
    a, b, c = _frame(m['axe'])
    th = np.radians(angle)
    e1 = np.cos(th) * b + np.sin(th) * c                         # along the blade
    e2 = -np.sin(th) * b + np.cos(th) * c                        # across it
    side = float(min(shape))
    half = (m['longueur'] * side / 2, m['hauteur'] * side / 2, max(float(m['epaisseur']), 2.) / 2)
    x1, xa, x2 = r @ e1, r @ a, r @ e2
    inside = (np.abs(x1) <= half[0]) & (np.abs(xa) <= half[1]) & (np.abs(x2) <= half[2])
    near = (np.abs(x1) <= half[0] + 1) & (np.abs(xa) <= half[1] + 1) & (np.abs(x2) <= half[2] + TOUCH) & ~inside
    return inside, near, r, a


def turn(u):
    """Before each step: the paddle turns (when on) and its cells become solid."""
    m = settings_of(u)
    if not m:
        if getattr(u, 'S_terrain', None) is not None:              # the motor was taken away: the rock as it was
            if not np.array_equal(u.S, u.S_terrain):
                u.S = u.S_terrain.copy()
                u._links()
            u.S_terrain = None
        return
    if getattr(u, 'S_terrain', None) is None or u.S_terrain.shape != u.G.shape:
        u.S_terrain = u.S.copy()
        u.motor_angle = float(getattr(u, 'motor_angle', 0.))
    if m['marche']:
        u.motor_angle = (u.motor_angle + float(m['sens']) * float(m['vitesse'])) % 360.
    inside, near, _, _ = blade(u.G.shape, u.motor_angle, m)
    S = u.S_terrain | inside
    if not np.array_equal(S, u.S):
        u.S = S
        u._links()


def add_to_moves(u, d, move):
    """The matter around the blade is carried at the blade's speed there."""
    m = settings_of(u)
    if not m or not m['marche']:
        return d
    _, near, r, a = blade(u.G.shape, getattr(u, 'motor_angle', 0.), m)
    if not near.any():
        return d
    w = np.radians(float(m['sens']) * float(m['vitesse'])) * a     # turning speed, radians per step
    v = np.cross(w, r[near])                                       # the blade's speed at those cells
    d = d.copy()
    d[:, near, :] = v[None]
    return np.clip(d, -move, move)
