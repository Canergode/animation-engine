"""Checks for engine13: any angle draws, conversation bodies move smoothly, thinking stays believable, weather and cars draw."""
import os, sys, unittest, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
import cairo, numpy as np
import engine13 as E, engine3
def canvas(): s = cairo.ImageSurface(cairo.FORMAT_ARGB32, E.W, E.H); return s, cairo.Context(s)
def ink(s): s.flush(); return int((np.frombuffer(s.get_data(), np.uint8)[3::4] > 0).sum())
class Acting(unittest.TestCase):
    def test_every_angle(self):
        for who in ('jake', 'david', 'rollins', 'hale'):
            for po in ('stand', 'sit'):
                pose = dict(engine3.POSES['stand']) if po == 'stand' else dict(engine3.POSES['stand'], th_n=1.5, sh_n=-1.45, th_f=1.45, sh_f=-1.4)
                p, J = E.pose_joints(who, 0, 946, 1, 1.0, pose, 1.0, ('relax', 'relax'), dict(blink_ph=.1, look=(.4, 0)))
                for yaw in range(-180, 181, 30): s, c = canvas(); E.draw_yaw(c, p, J, 1.0, yaw, 960, 946); self.assertGreater(ink(s), 25000, (who, po, yaw))
    def test_body_follows_without_jumps(self):
        a, b = dict(engine3.POSES['stand']), dict(engine3.POSES['stand'], ua_n=1.3, la_n=.9, torso=.25); prev = None
        for i in range(90):
            _, J = E.pose_joints('david', 500, 946, 1, 1.0, a if i < 30 else b, i / 30, ('relax', 'relax'), dict(blink_ph=.7))
            if prev is not None:
                for k in ('hn', 'head', 'sh'): self.assertLess(np.hypot(*(J[k] - prev[k])), 100, k)          # the goal itself jumps by more than 200 in one frame
            prev = J
    def test_thinking_keeps_the_eyes_in_range(self):
        E.life('jake', 0, dict(me=[(1, 6, "A long line that has to be thought about before it can be said."), (9, 10, "Who?")], them=[(6.5, 8, "Meaning what?")])); moved = 0
        for i in range(360): ex = E.think('jake', i / 30, 1, dict(look=(.4, 0))); lx, ly = ex['look']; self.assertTrue(-1 <= lx <= 1 and -1 <= ly <= 1); moved = max(moved, abs(lx - .4))
        self.assertGreater(moved, .3)
    def test_stairs_put_feet_on_treads(self):
        p = E.Puppet('jake', 0, 1, 1.0, 946, 'stand'); p.stairs(300, 66, 42, 10).run(0, 9).move(0, 3, 1500, 'lin'); E.World(p, dur=2.4); self.assertGreater(946 - p.at(2.3)['hip'][1], 420 + 150)
    def test_ladder_hands_reach_rungs(self):
        p = E.Puppet('jake', 838, 1, 1.0, 946, 'stand'); p.climb(0, 2, 900, 0, 600); E.World(p, dur=2.2)
        for t in np.arange(.6, 1.9, .1): self.assertLess(min(abs(p.at(t)['hn'][0] - 900), abs(p.at(t)['hf'][0] - 900)), 14)
    def test_weather_and_cars_draw(self):
        s, c = canvas(); E.car_side(c, 900, 900, -1, 1, .3, 900, people=[('jake', 0, {}), ('david', 1, {})]); self.assertGreater(ink(s), 60000)
        s, c = canvas(); E.car_front(c, 960, 900, 1, .3, people=[('jake', -1, {})]); E.wet_floor(c, 800, .5); E.rain13(c, .5, 800); self.assertGreater(ink(s), 60000)
class GripsAndLadder(unittest.TestCase):
    def test_paper_grips_sit_on_opposite_edges(self):
        g = E.paper_grips(dict(f=96, h=230, open=1.0, tilt=40)); self.assertEqual(set(g), {'n', 'f'})
        self.assertGreater(abs(g['n'][1] - g['f'][1]), 40)          # one hand on each side of the sheet

    def test_ladder_and_cigarette_draw(self):
        s, c = canvas(); E.ladder(c, 960, 1000, 100, 1.0); E.lip_cigarette(c, {}, (500, 400), 1, 1.0, .5, 0, 1); self.assertGreater(ink(s), 3000)


if __name__ == '__main__': unittest.main()
