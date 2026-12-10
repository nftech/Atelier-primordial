"""Air and wet soil: the room each cell has (1.22.0).

The owner: "the denser side of things take over fast and that is why I think air as a medium is still missing";
"like a substrate can be saturated, here water or something". Until now an empty cell was vacuum: nothing pushed
back, so matter could pile up without end where a law gathers it. Here every cell is full: air, or soil whose pores
are full of water. Matter has to make its own room.

- The world has a floor: the soil, the lowest `sol` of the cube along the axis of gravity (axis 0; up is the high side,
  as for gravity and light). Above it, air.
- Each cell has a room: `place_air` in the air (the air gives way), `place_sol` in the soil (the grains and the water
  take the rest), none in rock (terrain walls).
- After each step, the matter over a cell's room is pushed into the six cells around it, in proportion to the room
  they have left, through open walls only, in `passes` rounds. Nothing is made or lost: matter only moves. Where
  there is no room left around, the extra stays.
- A fruiting body (champignon.py) takes room too, but does not move: free matter makes way for it.
- Matter pushed into an empty cell takes the rule of the cell that gave it the most (as in the engine, the matter that
  arrives decides); in a cell that already holds matter, the resident rule stays.
- The soil is wet and rich: `nourriture_sol` units of food in each soil cell at the start (eaten through the engine's
  exchanges, when they are on). The owner: "the mycelium functions are eating up soil". So with `ouvre`, eaten soil
  makes room: a soil cell's room goes from `place_sol` (all its food there) to `place_air` (none left), in proportion
  to the food eaten; food coming back (matter breaking down) fills it again.
The same limit holds for every law (Rouxel Lenia+, Lenia, MaCE, the laws per spot...): none gets its own advantage.
PROPOSALS, all of it: the numbers, a flat floor, the rule taken by an empty cell. Not yet: air that carries heat,
storms (wind that changes), soil that dries.
"""
import numpy as np

AIR = dict(sol=.33, place_sol=.6, place_air=1., passes=8, nourriture_sol=.5, ouvre=True)
EMPTY = 1e-6


def config(settings):
    a = (settings or {}).get('air')
    if not a:
        return None
    return dict(AIR, **(a if isinstance(a, dict) else {}))


def soil_mask(shape, sol):
    """True in the soil: the lowest `sol` of axis 0."""
    h = int(round(float(sol) * shape[0]))
    m = np.zeros(shape, bool)
    m[:h] = True
    return m


def prepare(u, fresh=True):
    """Lay the soil and the air, and give each cell its room. fresh: also put the food in the soil."""
    cfg = config(u.settings)
    u.air_cfg = cfg
    u.soil = soil_mask(u.G.shape, cfg['sol']) & ~u.S
    u.room = np.where(u.soil, float(cfg['place_sol']), float(cfg['place_air']))
    u.room[u.S] = 0.
    u.ground = int(round(float(cfg['sol']) * u.G.shape[0]))           # the first layer of air
    if fresh and float(cfg['nourriture_sol']) > 0:
        u.F = u.F.copy()
        u.F[u.soil] += float(cfg['nourriture_sol'])


def _links(u):
    """For each of the six directions (axis, step): the open links from each cell to its neighbour that way."""
    out = []
    for ax in range(3):
        fwd = u.link[ax]                                  # link[ax][i]: between i and i + 1 along ax
        out.append((ax, 1, fwd))
        out.append((ax, -1, np.roll(fwd, 1, axis=ax)))   # between i - 1 and i
    return out


def soil_room(u):
    """Each cell's room now: eaten soil opens (see `ouvre`)."""
    cfg = u.air_cfg
    if not cfg.get('ouvre') or float(cfg['nourriture_sol']) <= 0:
        return u.room
    eaten = np.clip(1. - u.F / float(cfg['nourriture_sol']), 0, 1)
    room = np.where(u.soil, float(cfg['place_sol']) + (float(cfg['place_air']) - float(cfg['place_sol'])) * eaten, u.room)
    room[u.S] = 0.
    return room


def make_room(u):
    """Push the matter over each cell's room into the cells around it. Returns how much matter moved."""
    cfg = u.air_cfg
    u.room = soil_room(u)
    moved = 0.
    links = _links(u)
    for _ in range(int(cfg['passes'])):
        tot = u.A.sum(axis=0)
        held = tot + getattr(u, 'tissue', 0.)                    # a fruiting body takes room too (champignon.py)
        over = np.minimum(np.clip(held - u.room, 0, None), tot)  # only free matter moves
        if float(over.max()) <= 1e-12:
            break
        free = np.clip(u.room - held, 0, None)
        offers = [np.roll(free, -step, axis=ax) * link for ax, step, link in links]
        Z = sum(offers)
        give = np.minimum(over, Z)
        go = give > 0
        if not go.any():
            break
        frac = np.where(tot > 0, 1. / np.maximum(tot, 1e-300), 0.)[None] * u.A      # each channel's share
        newA = u.A - frac * give[None]
        best = np.zeros(tot.shape)
        newG = u.G.copy()
        empty = tot <= EMPTY
        for (ax, step, _), offer in zip(links, offers):
            part = np.where(go, give * offer / np.maximum(Z, 1e-300), 0.)
            if not part.any():
                continue
            arriving = np.roll(part, step, axis=ax)
            newA += np.roll(frac * part[None], step, axis=(ax + 1))
            win = empty & (arriving > best)
            np.copyto(best, arriving, where=win)
            np.copyto(newG, np.roll(u.G, step, axis=ax), where=win)
        moved += float(give.sum())
        u.A, u.G = newA, newG
    return moved
