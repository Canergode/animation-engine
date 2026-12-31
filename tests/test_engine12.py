"""Checks for engine12: bodies keep their bones, feet stay planted, hands keep their grip, heads never overlap."""
import os, sys, unittest, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
import cairo, numpy as np
import engine12 as E

def struggle():
    a = E.Puppet('jake', 960, -1, 1.0, 946, 'wary'); b = E.Puppet('bobby', 700, 1, 1.0, 946, 'wary')
    b.pose(.3, 'drive', 3.4).move(.3, 1.4, 980, 'in').hold('n', .3, 2.4, E.lapel('jake', .7)); a.pose(.35, 'driven', 3.4).move(.35, 1.4, 1190, 'in').jolt(.35, -200, 0, -4, 7)
    a.pose(2.4, 'airback', 3.6).pose(2.8, 'land', 4.4).pose(3.3, 'lie', 2.6); return E.World(a, b, dur=4.5)
W_ = struggle()
class Action(unittest.TestCase):
    def test_every_pose_and_face_draws(self):
        for i, k in enumerate(E.ACT):
            p = E.Puppet('jake', 900, 1 if i % 2 else -1, 1.0, 946, k, list(E.FACES)[i % len(E.FACES)]); E.World(p, dur=.3); s = cairo.ImageSurface(cairo.FORMAT_ARGB32, E.W, E.H); E.draw_body(cairo.Context(s), p, .2); s.flush()
            self.assertGreater((np.frombuffer(s.get_data(), np.uint8)[3::4] > 0).sum(), 30000, k)
    def test_motion_is_continuous(self):
        for p in W_.p.values():
            for A, B in zip(p.log, p.log[1:]):
                for k in ('hip', 'sh', 'head', 'hn', 'hf'): self.assertLess(np.hypot(*(A[k] - B[k])), 40, k)
    def test_nothing_sinks_into_the_ground(self):
        for p in W_.p.values():
            for J in p.log:
                for k in ('hip', 'sh', 'head', 'hn', 'hf', 'kn', 'kf', 'an', 'af'): self.assertLessEqual(J[k][1], p.ground + 1, k)
    def test_planted_feet_do_not_slide(self):
        p = E.Puppet('jake', 500, 1, 1.0, 946, 'stand'); p.move(.2, 1.6, 800).pose(.2, 'drive', 3); E.World(p, dur=2.4); slid = 0
        for A, B in zip(p.log, p.log[1:]):
            planted = [q for q in 'nf' if B['a' + q][1] > 946 - 13 and A['a' + q][1] > 946 - 13]; slid = max([slid] + [abs(A['a' + q][0] - B['a' + q][0]) for q in planted])
        self.assertLess(slid, 3.0); self.assertGreater(p.log[-1]['an'][0] - p.log[0]['an'][0], 100)
    def test_grip_stays_on_the_coat(self):
        a, b = W_.p['jake'], W_.p['bobby']
        for t in np.arange(.8, 2.3, .1):
            J = a.at(t); goal = E.lapel('jake', .7)({'jake': J}); self.assertLess(np.hypot(*(b.at(t)['hn'] - goal)), 40, t)
    def test_heads_keep_apart(self):
        a, b = W_.p['jake'], W_.p['bobby']
        for t in np.arange(.7, 2.3, .05): self.assertGreater(np.hypot(*(a.at(t)['head'] - b.at(t)['head'])), 95, t)
    def test_slow_motion_maps_back(self):
        w = E.Warp([(1.0, 1), (.2, 0), (1.0, .3), (1.0, 1)])
        for t in (.4, 1.1, 1.29, 1.8): self.assertAlmostEqual(w(w.film_time(t))[0], t, places=6)
    def test_blur_keeps_the_body(self):
        p = E.Puppet('jake', 200, 1, 1.0, 946, 'stand'); p.run(0, 2).move(0, 1.5, 1500, 'lin'); E.World(p, dur=2); s = cairo.ImageSurface(cairo.FORMAT_ARGB32, E.W, E.H); E.bodies(cairo.Context(s), [p], .8); s.flush()
        self.assertGreater((np.frombuffer(s.get_data(), np.uint8)[3::4] > 250).sum(), 20000)
    def test_run_has_flight_and_no_sliding(self):
        p = E.Puppet('jake', 0, 1, 1.0, 946, 'stand'); p.run(0, 9).move(0, 3, 3300, 'lin'); E.World(p, dur=2.8); air = 0; slip = []
        for A, B in zip(p.log[120:300], p.log[121:301]):
            on = [q for q in 'nf' if p.ground - B['a' + q][1] < 16 and p.ground - A['a' + q][1] < 16]; air += not on; slip += [abs(B['a' + q][0] - A['a' + q][0]) for q in on]
        self.assertGreater(air, 15); self.assertLess(np.median(slip), 2.5)
    def test_every_punch_reaches_its_target(self):
        for kind, gap in (('straight', 430), ('hook', 400), ('upper', 300), ('body', 410)):
            a = E.Puppet('bobby', 0, 1, 1.0, 946, 'ready'); b = E.Puppet('jake', gap, -1, 1.0, 946, 'ready'); goal = (lambda W_: W_['jake']['mid'] + np.array([-52, 0])) if kind == 'body' else (lambda W_: W_['jake']['head'] + np.array([-50, 40]))
            a.punch(.8, kind, 'n', goal); E.World(a, b, dur=1.0); self.assertLess(np.hypot(*(a.at(.8)['hn'] - goal({'jake': b.at(.8)}))), 45, kind)
            self.assertLess(a.at(.72)['tw'], a.at(.82)['tw'], kind)                      # the shoulder comes through with the fist
    def test_front_and_back_views_draw(self):
        p = E.Puppet('jake', 0, 1, 1.0, 946, 'stand'); p.run(0, 3).move(0, 2, 2200, 'lin'); E.World(p, dur=1.5)
        for back in (False, True):
            for t in (.4, .7, 1.1): s = cairo.ImageSurface(cairo.FORMAT_ARGB32, E.W, E.H); E.draw_front(cairo.Context(s), p, t, 960, 946, back=back); s.flush(); self.assertGreater((np.frombuffer(s.get_data(), np.uint8)[3::4] > 0).sum(), 30000)
if __name__ == '__main__': unittest.main()
