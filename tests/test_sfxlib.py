"""Checks for sfxlib: every effect starts at once, dies away, and leaves nothing hissing behind."""
import os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import numpy as np, sfxlib as F
class Sounds(unittest.TestCase):
    def test_all(self):
        for n in dict.fromkeys(o.split('_')[0] for o in F.ORDER):
            x = F.get(n); a = np.abs(x); self.assertTrue(np.isfinite(x).all(), n); self.assertLessEqual(a.max(), 1, n); self.assertLess(len(x) / F.SR, 3, n)
            self.assertGreater(a[:int(.02 * F.SR)].max(), .25 * a.max(), n); self.assertLess(np.sqrt(np.mean(x[-int(.03 * F.SR):] ** 2)), .06, n)
if __name__ == '__main__': unittest.main()
