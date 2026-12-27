"""Checks for engine10 arms: smooth joints, sensible limits, gestures land on the beat."""
import os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
import cairo
import engine10 as E
LINES = [(1.0, 9.0, "People leave traces, David. Everyone does.", [1.6, 2.7, 4.0, 6.5, 8.0], None), (12.0, 15.0, "I don't know.", [12.5, 13.6], 'both')]
class Arms(unittest.TestCase):
    def test_joints_never_jump(self):
        for who in E.MANNER:
            plan = E.arm_plan(who, LINES, 's'); prev = E.arm_state(who, plan, 0)
            for i in range(1, 540):
                cur = E.arm_state(who, plan, i / 30)
                for a, b in zip(prev[:2], cur[:2]):
                    for j in range(3): self.assertLess(abs(a[j] - b[j]), 0.24, (who, i / 30, j))
                    self.assertTrue(-0.7 < b[0] < 1.4 and -0.1 < b[1] < 2.7, (who, b))
                prev = cur
    def test_hand_is_up_on_the_beat_and_down_after(self):
        plan = E.arm_plan('david', LINES[1:], 's'); n, f, lift = E.arm_state('david', plan, 12.62); self.assertGreater(n[1], 0.8); self.assertGreater(f[1], 0.8)
        n, f, lift = E.arm_state('david', plan, 17.5); self.assertLess(n[1], 0.4); self.assertLess(lift, 0.01)
    def test_none_means_no_gesture(self): self.assertEqual(E.arm_plan('hale', [LINES[0][:4] + ('none',)], 's'), ([], []))
    def test_same_scene_same_motion(self): self.assertEqual(E.arm_plan('jake', LINES, 's04'), E.arm_plan('jake', LINES, 's04'))
    def test_every_shape_draws(self):
        c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, E.W, E.H))
        for who in E.MANNER:
            for sh in E.SHAPES:
                n, f = E._target(who, sh, 0), E._target(who, sh, 1)
                E.toon_figure(c, who, 900, 990, 1, 1.0, dict(E.POSES['stand'], ua_n=n[0], la_n=n[1], ua_f=f[0], la_f=f[1]), hands=(n[3], f[3]), wr_n=n[2], wr_f=f[2])
if __name__ == '__main__': unittest.main()
