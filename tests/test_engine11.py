"""Checks for engine11: hands draw in every shape and size, the walk swings opposite to the legs and stays smooth."""
import os, sys, unittest, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
import cairo, numpy as np
import engine11 as E, engine3
class E11(unittest.TestCase):
    def test_every_hand(self):
        for k in list(E.HANDS11) + ['fist', 'unknown']:
            for d in (1, -1):
                s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 200, 200); c = cairo.Context(s); E.hand11(c, (100, 100), (70, 100), d, 1.2, k, (0.9, 0.75, 0.6, 1)); s.flush()
                self.assertGreater((np.frombuffer(s.get_data(), np.uint8)[3::4] > 0).sum(), 600, k)
    def test_arm_against_leg(self):
        n = 64; P = [E.walk11(math.tau * i / n, 0.7) for i in range(n)]
        for side in 'nf': self.assertLess(np.corrcoef([p['ua_' + side] for p in P], [p['th_' + side] for p in P])[0, 1], -0.85)
        for a, b in zip(P, P[1:] + P[:1]):
            for j in ('ua_n', 'la_n', 'wr_n', 'ua_f'): self.assertLess(abs(a[j] - b[j]), 0.08)
    def test_feet_unchanged(self):
        for i in range(12):
            a, b = E.walk11(i, 0.7), E._walk3(i, 0.7)
            for j in ('th_n', 'sh_n', 'th_f', 'sh_f'): self.assertEqual(a[j], b[j])
if __name__ == '__main__': unittest.main()
