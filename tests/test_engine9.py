"""Checks for engine9 / stage9 (fast layers, acting, reaction shots, hands)."""
import os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
import cairo, numpy as np
import engine, engine9 as E

def picture():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, E.W, E.H); c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, E.W, E.H); g.add_color_stop_rgb(0, .1, .3, .6); g.add_color_stop_rgb(1, 1, .8, .5); c.set_source(g); c.paint(); return s, c
def px(s): s.flush(); return np.ndarray((E.H, E.W, 4), np.uint8, s.get_data()).astype(int)

class Engine9(unittest.TestCase):
    def test_fast_layers_match_old(self):
        out = []
        for m in (engine, E):
            s, c = picture(); m.apply_light(c, m.lightmap([(500, 300, 700, (1, .8, .5), .8)])); m.grade(c, (1, .93, .82), .45); m.vignette(c, .45); m.grain(c, .2, .03)
            m.fog_band(c, 1.0, 700, 260, 0.12, (.6, .7, .75)); out.append(px(s))
        d = np.abs(out[0] - out[1]); self.assertLessEqual(d.max(), 6); self.assertLess(d.mean(), 0.6); self.assertEqual(out[1][..., 3].min(), 255)
    def test_faces_move_smoothly(self):
        keys = [(1.0, 'surprised', 0.3), (3.0, 'sad', 0.4), (5.0, None, 0.8)]
        prev = E.face_at('david', keys, 0)
        for i in range(1, 240):
            f = E.face_at('david', keys, i / 30); self.assertLess(max(abs(f[q] - prev[q]) for q in E.FACE_KEYS), 0.45); prev = f
        self.assertAlmostEqual(prev['brow'], E.EMO['neutral']['brow'], places=3)
    def test_max_barely_shows_feelings(self):
        k = [(0, 'surprised', 0.3)]; self.assertLess(E.face_at('max', k, 2)['brow'], 0.3); self.assertGreater(E.face_at('david', k, 2)['brow'], 1.5)
    def test_auto_emotion(self):
        self.assertEqual(E.auto_emotion("Why would anyone do that?"), 'curious'); self.assertEqual(E.auto_emotion("I had a wife. Margaret."), 'sad'); self.assertIsNone(E.auto_emotion("Good evening."))
    def test_hands_draw(self):
        for p in ('point', 'pinch'):
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, E.W, E.H); c = cairo.Context(s); E.hand_close(c, 900, 800, 1.2, pose=p); self.assertGreater((px(s)[..., 3] > 0).sum(), 50000)

class Stage9(unittest.TestCase):
    def test_example_scene_plans_and_draws(self):
        sys.path.insert(0, ROOT + '/examples/mini_episode')
        import scene
        st = scene.build(); cuts = [p[0] for p in st.plan()]
        self.assertEqual(cuts, sorted(cuts)); self.assertGreater(len(cuts), 2)
        self.assertGreater(px(scene.S.render_frame(st, 2.0))[..., :3].std(), 10)
if __name__ == '__main__': unittest.main()
