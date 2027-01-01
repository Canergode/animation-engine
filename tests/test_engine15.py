"""Checks for engine15: breaking floors, hanging and being pulled up, ropes, the silhouette and the macro shots."""
import os, sys, unittest
import numpy as np, cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine15 as E
from engine12 import Puppet, World
def canvas(): s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1080); return s, cairo.Context(s)
def px(s): s.flush(); return np.ndarray((1080, 1920, 4), np.uint8, s.get_data())
class Floor(unittest.TestCase):
    def test_boards_stay_until_their_time_and_then_fall_ever_faster(self):
        P = E.Planks(0, 800, 500, 8, {3: 1.0}); self.assertEqual(P.state(3, .2)[1], 500); self.assertEqual(P.state(4, 9)[3], 0); y = [P.state(3, t)[1] for t in (1.3, 1.6, 1.9)]; self.assertGreater(y[2] - y[1], y[1] - y[0]); self.assertTrue(P.gone(350, 1.5)); self.assertFalse(P.gone(350, .5))
class Rescue(unittest.TestCase):
    @classmethod
    def setUpClass(k):
        G, EX, D = 880, 1000, 900; a, b = Puppet('jake', EX + 100, -1, 1.0, G + D, 'stand', seed=1), Puppet('david', EX - 118, 1, 1.0, G, 'stand', seed=2); a.lift(-1, 0, D, D); E.fall_and_hang(a, .5, EX, D); E.edge_hold(a, 'n', .84, 2.0, EX, G); E.edge_hold(a, 'f', .78, 2.6, EX, G, d=20); b.pose(1.0, 'kneelreach', 4); M = E.pull_up(a, b, 2.6, EX, G, D)
        a.hold('n', 2.0, 4.1, lambda W_: M(W_['t'])); b.hold('n', 1.9, 4.1, lambda W_: M(W_['t'])); World(a, b, dur=5); k.a, k.b, k.G = a, b, G
    def test_he_hangs_below_the_floor_with_his_hand_on_the_edge(self): J = self.a.at(1.8); self.assertGreater(J['head'][1], self.G - 40); self.assertLess(abs(J['hn'][1] - self.G), 30)
    def test_the_grip_holds_while_he_is_pulled(self):
        for t in np.arange(2.5, 3.6, .1): self.assertLess(np.hypot(*(self.a.at(t)['hn'] - self.b.at(t)['hn'])), 45)
    def test_he_ends_on_the_floor(self): self.assertLess(self.a.at(4.8)['hip'][1], self.G)
class Pictures(unittest.TestCase):
    def test_macro_shots_fill_the_picture(self):
        for f in (lambda c: E.ins_coin(c, 1.5, 1.5), lambda c: E.ins_watch(c, 2, 2), lambda c: E.ins_envelope(c, 1, 1), lambda c: E.ins_glove(c, 1, 1), lambda c: E.court_outside(c, 1, 1), lambda c: E.car_inside(c, 1, [('rollins', 'driver', -5, {}), ('jake', 'left', 8, {})])):
            s, c = canvas(); f(c); self.assertGreater((px(s)[:, :, 3] > 0).mean(), .99)
    def test_the_silhouette_shows_no_face(self): s, c = canvas(); E.silhouette(c, 960, 1000, -1, 1.2, .5, yaw=-30); a = px(s); m = a[:, :, 3] > 200; self.assertGreater(m.sum(), 20000); self.assertLess(a[m][:, :3].max(), 60)


class Collapse(unittest.TestCase):
    def test_collapse_opens_the_wall_and_drops_the_floor(self):
        G = 880; F = E.Collapse(1000, 1900, G, 10, [(5, 9, .5, 1), (0, 4, 2.0, -1)], (1130, 1925, -430, G - 60, .7, 1.6), .4)
        assert F.state(F.slabs[0], 0)[1] - G < 4
        ys = [F.state(F.slabs[0], t)[1] for t in (.6, .9, 1.2, 4.0)]
        assert ys == sorted(ys) and ys[-1] <= G + F.deep                    # it falls, and comes to rest on the storey below
        assert abs(F.state(F.slabs[1], 1.0)[1] - G) < 4                     # the other slab still holds
        assert all(.5 < p['T'] < 2.5 and p['y1'] < G + F.deep for p in F.P)
        S = E.cairo.ImageSurface(E.cairo.FORMAT_ARGB32, 1920, 1080); c = E.cairo.Context(S); c.scale(.5, .5); c.translate(-300, 200)
        E.ruin_back(c, 0, G, fall=F, ft=3.0); E.storey_below(c, G); F.rubble(c, 3.0, *F.surf); F.beam(c, 3.0); F.floor(c, 1.0); F.dusty(c, 1.0); F.chips(c, 1.0, True)


if __name__ == '__main__': unittest.main()
