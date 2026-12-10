"""Rotation and spirals, read from made-up movements whose answer is known."""
import unittest

import numpy as np

from primordial import corps, tourbillons as T, univers3d as U


def disc(n=24, centre=None, radius=7):
    """A flat disc of matter in the plane of axes 1 and 2, turning around axis 0."""
    c = np.array(centre if centre is not None else (n // 2,) * 3, float)
    g = np.stack(np.meshgrid(*[np.arange(n)] * 3, indexing='ij'), axis=-1).astype(float)
    r = g - c
    mask = (np.abs(r[..., 0]) <= 1) & (r[..., 1] ** 2 + r[..., 2] ** 2 <= radius ** 2)
    return g, r, mask


def flow_of(r, mask, turn=0., inwards=0.):
    """Rigid turn around axis 0 (radians per step) and a radial movement (cells per step, + inwards)."""
    f = np.zeros(r.shape)
    rho = np.sqrt(r[..., 1] ** 2 + r[..., 2] ** 2)
    e1, e2 = r[..., 1] / np.maximum(rho, 1e-9), r[..., 2] / np.maximum(rho, 1e-9)
    f[..., 1] = -turn * r[..., 2] - inwards * e1
    f[..., 2] = turn * r[..., 1] - inwards * e2
    f[~mask] = 0
    return f


class Spirals(unittest.TestCase):
    def test_a_circle_a_spiral_and_a_tightening(self):
        g, r, mask = disc()
        total = mask.astype(float)
        circle = T.spiral(flow_of(r, mask, turn=.02), total, mask)
        self.assertEqual(circle['mot'], 'tourne')
        self.assertAlmostEqual(circle['tour'], np.degrees(.02), places=3)
        self.assertLess(abs(circle['pas']), 1)
        self.assertEqual(abs(circle['axe'][0]), 1.)
        speed = .02 * 4.6                                       # about the average turning speed of the disc
        spiral = T.spiral(flow_of(r, mask, turn=.02, inwards=speed), total, mask)
        self.assertEqual(spiral['mot'], 'spirale vers le centre')
        self.assertLess(spiral['radial'], 0)
        self.assertTrue(-60 < spiral['pas'] < -30)
        out = T.spiral(flow_of(r, mask, turn=.02, inwards=-speed), total, mask)
        self.assertEqual(out['mot'], 'spirale vers le bord')
        tight = T.spiral(flow_of(r, mask, inwards=.05), total, mask)
        self.assertEqual(tight['mot'], 'tire vers le centre')
        self.assertEqual(T.spiral(flow_of(r, mask), total, mask)['mot'], 'immobile')

    def test_a_body_across_an_open_wall_is_read_whole(self):
        n = 24
        g, r, mask = disc(n, centre=(12, 12, 0))                # centred on the wall: half of it on each side
        r[..., 2] = np.where(r[..., 2] > n / 2, r[..., 2] - n, r[..., 2])
        mask = (np.abs(r[..., 0]) <= 1) & (r[..., 1] ** 2 + r[..., 2] ** 2 <= 49)
        f = flow_of(r, mask, turn=.02)
        reading = T.spiral(f, mask.astype(float), mask, closed=(0, 0, 0))
        self.assertEqual(reading['mot'], 'tourne')
        self.assertAlmostEqual(reading['tour'], np.degrees(.02), places=3)

    def test_curl_of_a_rigid_turn_is_twice_the_turn(self):
        g, r, mask = disc(radius=9)
        w = T.curl(flow_of(r, np.ones_like(mask), turn=.03))
        self.assertAlmostEqual(float(w[12, 12, 12, 0]), .06, places=6)
        self.assertAlmostEqual(float(np.abs(w[12, 12, 12, 1:]).max()), 0., places=9)

    def test_the_skin_of_a_ball_a_folded_body_a_sheet_and_sliding(self):
        n = 30
        g = np.stack(np.meshgrid(*[np.arange(n)] * 3, indexing='ij'), axis=-1).astype(float) - n // 2
        ball = (g ** 2).sum(axis=-1) <= 64
        b = T.skin(None, ball.astype(float), ball)
        self.assertTrue(.85 < b['plis'] < 1.15)                 # a smooth ball: about 1
        self.assertTrue(.2 < b['film'] < .5)
        bumpy = ball | ((g[..., 0] % 4 == 0) & ((g ** 2).sum(axis=-1) <= 121) & (np.abs(g[..., 1]) < 2))
        self.assertGreater(T.skin(None, bumpy.astype(float), bumpy)['plis'], b['plis'] * 1.2)    # folds raise it
        hollow = ball & ((g ** 2).sum(axis=-1) > 36)
        self.assertGreater(T.skin(None, hollow.astype(float), hollow)['film'], .8)                # a 2-cell film: nearly all skin
        flow = np.zeros(g.shape)
        flow[..., 1] = -.01 * g[..., 2]                          # turning around axis 0: along the ball's skin
        flow[..., 2] = .01 * g[..., 1]
        slide = T.skin(flow, ball.astype(float), ball)['glissement']
        out = g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9) * .05
        across = T.skin(out, ball.astype(float), ball)['glissement']
        self.assertGreater(slide, .85)
        self.assertLess(across, .2)

    def test_breathing_and_the_average(self):
        base = dict(tour=1., tangentiel=2., axe=(1., 0., 0.))
        rows = [dict(base, radial=x, pas=0., mot='') for x in (.5, -.5, .5, -.5)]
        avg = T.average(rows)
        self.assertTrue(avg['respire'])
        self.assertEqual(avg['mot'], 'tourne')
        steady = T.average([dict(base, radial=-1.5, pas=0., mot='') for _ in range(4)])
        self.assertFalse(steady['respire'])
        self.assertEqual(steady['mot'], 'spirale vers le centre')

    def test_a_body_round_the_world_has_no_centre_and_the_size_is_measured(self):
        n = 20
        slab = np.zeros((n, n, n), bool)
        slab[:, :, 8:12] = True                                  # a sheet that goes all the way round two open walls
        f = np.zeros((n, n, n, 3))
        f[..., 0] = .01
        self.assertTrue(T.wraps(slab))
        self.assertEqual(T.spiral(f, slab.astype(float), slab)['mot'], 'réseau')
        self.assertFalse(T.wraps(slab, closed=(1, 1, 0)))         # between closed walls it has a centre
        self.assertIn('rayon', T.spiral(f, slab.astype(float), slab, closed=(1, 1, 0)))
        net = T.average([dict(mot='réseau', reseau=True, peau=dict(plis=2., film=.6, glissement=None))] * 3)
        self.assertEqual(net['mot'], 'réseau')
        self.assertAlmostEqual(net['peau']['plis'], 2.)
        g, r, _ = disc(n=30)
        rows = []
        for t, radius in enumerate((6, 7, 8)):                   # a disc that really grows, one cell every 10 steps
            mask = (np.abs(r[..., 0]) <= 1) & (r[..., 1] ** 2 + r[..., 2] ** 2 <= radius ** 2)
            reading = T.spiral(flow_of(r, mask, inwards=.01), mask.astype(float), mask)
            reading['pas_monde'] = 10 * t
            rows.append(reading)
        avg = T.average(rows)
        self.assertEqual(avg['mot'], 'tire vers le centre')       # its arrows point inwards ...
        self.assertEqual(avg['grandeur'], 'grandit')              # ... and yet it grows
        self.assertTrue(5 < avg['taille'] < 9)                    # its matter's distance from the centre: about 0.7 per 10 steps

    def test_bodies_keep_their_readings_and_the_view(self):
        s = U.draw(np.random.default_rng(4))
        s['R'], s['rate'] = 4., 0.
        u = U.Universe(s, n=24)
        b = corps.Bodies(every=1)
        for _ in range(4):
            u.step()
            b.look(u)
        moving = b.motions()
        self.assertGreaterEqual(len(moving), 1)
        self.assertIn(moving[0]['mot'], ('tourne', 'spirale vers le centre', 'spirale vers le bord', 'tire vers le centre', 'pousse vers le bord', 'immobile', 'réseau'))
        self.assertEqual(moving[0]['regards'], 4)
        from primordial.app.vivant import motion_line
        self.assertTrue(motion_line(moving[0]).startswith(f"corps {moving[0]['corps']}"))
        self.assertIn('réseau', motion_line(dict(corps=3, cases=900, reseau=True, peau=None)))
        img = u.rgba(show='rotation')
        self.assertEqual(img.shape, (24, 24, 24, 4))
        self.assertIn('rotation', U.SHOWS)


if __name__ == '__main__':
    unittest.main()
