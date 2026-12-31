"""Checks for engine14 and qa14: mouths, feelings, inserts, extras, and the checker itself."""
import os, sys, tempfile, unittest
import numpy as np, cairo, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine14 as E, engine3, qa14
def canvas(): s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1080); return s, cairo.Context(s)
def ink(s): s.flush(); return int((np.ndarray((1080, 1920, 4), np.uint8, s.get_data())[:, :, 3] > 0).sum())
class Mouth(unittest.TestCase):
    def test_hiss_is_found_where_it_is_heard(self):
        sr = 24000; t = np.arange(int(.3 * sr)) / sr; r = np.random.default_rng(1); vowel = .4 * np.sin(2 * np.pi * 160 * t); n = r.standard_normal(len(t)); hiss = .2 * (n - np.convolve(n, np.ones(5) / 5, 'same')); f = tempfile.mktemp('.wav'); sf.write(f, np.concatenate([vowel, hiss, vowel]), sr)
        tr = E.mouth_track(f, 'ɑːsɑː'); self.assertGreater(tr[15][0], .5); self.assertLess(tr[45][0], .4); self.assertGreater(tr[45][4], .5); self.assertGreater(tr[72][0], .5)
    def test_shapes_have_equal_length(self): self.assertEqual({len(v) for v in E.SHAPES.values()}, {8})
class Feelings(unittest.TestCase):
    def test_amounts_add_up_and_fade(self): self.assertEqual(E.mood({}, fear=0)['wide'], 0); self.assertAlmostEqual(E.mood(E.mood({}, cry=.5), cry=.5)['tears'], 1.0)
class Drawing(unittest.TestCase):
    def test_inserts_fill_the_picture(self):
        for f in (lambda c: E.ins_clock(c, 1.2, 1.2), lambda c: E.ins_photo(c, 1.1, 1.1, 'rollins', '8a7d66', 'e9c3a2'), lambda c: E.ins_knob(c, .8, .8, '8a7d66', 'e9c3a2'), lambda c: E.ins_note(c, 1.0, 1.0, ['one', 'two']), lambda c: E.ins_cuffs(c, 1.0, 1.0, 'e9c3a2', '5e5a4c', 'efcaae', '1c2236')):
            s, c = canvas(); f(c); self.assertGreater(ink(s), 1920 * 1080 * .99)
    def test_extras_and_corridor(self):
        names = E.make_extras(4, 3); s, c = canvas()
        for i, a in enumerate(('wait', 'talk', 'read', 'walk')): E.extra(c, names[i], 300 + 400 * i, 950, 1, .9, .5, a, i)
        self.assertGreater(ink(s), 60000); s, c = canvas(); self.assertTrue(E.corridor(c, 0, 500))
class Sitting(unittest.TestCase):
    def test_hands_rest_on_the_legs_and_elbows_hang(self):
        for yaw in (62, -62, 40):
            s, c = canvas(); d = 1 if yaw > 0 else -1; J = E.toon_figure13(c, 'jake', 960, 990, d, 1.0, dict(E.POSES['stand'], th_n=1.5, sh_n=-1.45, th_f=1.45, sh_f=-1.4), .5, blink_ph=yaw * .01, yaw=yaw, mindless=True, rest3='lap')
            for q in 'nf': self.assertLess(abs(J['got_' + q][1] - (J['hip'][1] * .34 + J['k' + q][1] * .66)), 70); self.assertGreater((J['got_' + q][0] - 960) * d, 0)
    def test_lapels_reach_the_fists(self): a, b = E.grab_collar((900, 500), 1); self.assertLess(a[0], 900); self.assertGreater(a[1], b[1]); s, c = canvas(); E.pulled_lapel(c, (900, 500), a, 1.0, '5e5a4c'); self.assertGreater(ink(s), 1500)
class Checker(unittest.TestCase):
    def _run(self, xs):
        def frame(t):
            s, c = canvas(); c.set_source_rgb(.3, .3, .3); c.paint(); [engine3.toon_head(c, dict(head=(x(t), 500), head_ang=0.0), 1, 1.0, {**E.CAST3[w], 'who': w}, {}, 0) for w, x in xs]; return s
        return {k for _, k, _, _ in qa14.check(frame, 1.0)}
    def test_finds_overlap_and_jump_only_when_there_is_one(self):
        self.assertEqual(self._run([('jake', lambda t: 600), ('rollins', lambda t: 1100)]), set()); self.assertIn('overlap', self._run([('jake', lambda t: 600), ('rollins', lambda t: 650)])); self.assertIn('jump', self._run([('jake', lambda t: 600 if t < .5 else 900)]))
if __name__ == '__main__': unittest.main()
