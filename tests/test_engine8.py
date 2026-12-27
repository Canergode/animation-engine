"""Quick checks for engine7/8 + fight8. Run: python3 -m unittest discover -s tests -v."""
import os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
import cairo
import engine8 as E
import fight8 as F

def blank():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, E.W, E.H); return s, cairo.Context(s)

def ink(s):
    data = bytes(s.get_data()); return sum(1 for i in range(3, len(data), 4 * 97) if data[i] > 0)

class Engine8(unittest.TestCase):
    def test_separate_positions_keeps_gap(self):
        xs = E.separate_positions([500, 540, 560], min_gap=130)
        self.assertGreaterEqual(min(b - a for a, b in zip(sorted(xs), sorted(xs)[1:])), 129.9)

    def test_kinetic_blend_endpoints_and_limits(self):
        a, b = E.POSES['stand'], E.POSES['point']
        for style in ('natural', 'strike', 'recoil', 'dodge'):
            p1 = E.kinetic_blend(a, b, 1.0, style)
            self.assertAlmostEqual(p1['ua_n'], b['ua_n'], places=2)
            mid = E.kinetic_blend(a, b, 0.5, style)
            self.assertLessEqual(mid['la_n'], 2.65); self.assertGreaterEqual(mid['la_n'], -0.16)

    def test_figure_draws_with_fight_extras(self):
        s, c = blank()
        E.toon_figure(c, 'jake', 900, 990, 1, 1.0, E.POSES['stand'], t=0.3, hat_jolt=0.8, bruise=0.7)
        self.assertGreater(ink(s), 200)

    def test_fold_ik_and_props_still_work(self):     # engine7 features must survive the engine8 import
        s, c = blank()
        E.toon_figure(c, 'jake', 900, 990, 1, 1.0, E.POSES['stand'], t=0.0, fold=1.0)
        E.toon_figure(c, 'david', 600, 990, 1, 1.0, E.POSES['stand'], t=0.0, ik_n=(700, 640))
        self.assertGreater(ink(s), 200)

class Fight8(unittest.TestCase):
    def test_reach_lands_near_target(self):
        for mv, (_, p, j, _) in F.MOVE_SPECS.items():
            J = E.fk3(0, 990, 1, E.sanitize_pose(F.COMBAT_POSES[p]), 1.0)
            ext = J[j][0] - J['hip'][0]
            self.assertTrue(0 < F.MOVE_REACH[mv] - ext < 90, mv)

    def test_choreo_never_merges(self):
        beats = [F.Beat(t0=1.0, t_hit=1.4, t1=1.9, attacker='a', move='cross', defense='hit_head', knockback=50)]
        ch = F.FightChoreographer(beats, x_a0=760, x_b0=1080, dir_a=1, dir_b=-1, min_gap=215)
        for k in range(60):
            st = ch.evaluate(k / 20); self.assertGreater(st['b']['x'] - st['a']['x'], 200)

    def test_fight_frame_renders(self):
        s, c = blank()
        beats = [F.Beat(t0=0.2, t_hit=0.5, t1=1.0, attacker='a', move='jab', defense='block_high', knockback=10)]
        ch = F.FightChoreographer(beats, x_a0=760, x_b0=1080, dir_a=1, dir_b=-1, min_gap=215)
        F.draw_fight(c, ch, 'jake', 'bobby', ground=990, t=0.5, reflection=False)
        self.assertGreater(ink(s), 300)

if __name__ == '__main__':
    unittest.main()
