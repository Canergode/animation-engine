"""A chase with the action engine: two runners, a stack of barrels, a jump in slow motion and a tackle.

python examples/action/scene.py still 5.0      # one frame
python examples/action/scene.py video          # the whole scene
"""
import os, sys, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from engine12 import *

G = 946                                                    # the ground line
RIM = dict(dir=(-.5, -1), col=(.62, .74, 1.0), k=.7, w=6)
CAST3['thug'] = dict(CAST3['bobby'], coat='2f3542', trousers='1c1e24', shoes='121214', skin='dcb69a', hair='1e1a18', scarf='4a5666',
                     hat='cap', hatcol='262b35', brow='1e1a18', height=1.03, build=1.08, jaw='square', stubble=True, iris='5a665a', coatlen=0.9, buttons=None)
def bricks(c, x0, y0, w, h, base, line, bw=58, bh=24, seed=1):
    c.save(); c.rectangle(x0, y0, w, h); c.clip(); c.rectangle(x0, y0, w, h); fill(c, hexc(base)); r = random.Random(seed)
    for j in range(int(h / bh) + 1):
        for i in range(-1, int(w / bw) + 1):
            x = x0 + i * bw + (j % 2) * bw / 2; y = y0 + j * bh
            if r.random() < 0.22: c.rectangle(x + 1, y + 1, bw - 2, bh - 2); fill(c, (*shade(hexc(base), r.uniform(0.82, 1.14))[:3], 1))
        c.move_to(x0, y0 + j * bh); c.line_to(x0 + w, y0 + j * bh); stroke(c, hexc(line), 2)
        for i in range(-1, int(w / bw) + 2): x = x0 + i * bw + (j % 2) * bw / 2; c.move_to(x, y0 + j * bh); c.line_to(x, y0 + (j + 1) * bh); stroke(c, hexc(line), 1.6)
    c.restore()
_SURF = {}
def bg(k, w, h, f):
    if k not in _SURF: _SURF[k] = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); f(cairo.Context(_SURF[k]))
    return _SURF[k]

LW = 2600
def street_tile(c):
    bricks(c, 0, 0, LW, 800, '4a4650', '2e2c36', 64, 26, 7)
    r = random.Random(5)
    for i, x in enumerate(range(80, LW - 200, 430)):
        if i % 3 == 1:
            c.rectangle(x, 380, 170, 420); ink_fill(c, hexc('2e2620'), 6); c.rectangle(x + 14, 400, 142, 400); ink_fill(c, hexc('4a3426'), 4)
            for k in range(3): c.rectangle(x + 28, 430 + k * 118, 114, 92); ink_fill(c, hexc('3c2a1e'), 3)
            ell(c, x + 140, 620, 7, 7); fill(c, hexc('c0a050'))
        else:
            lit = i % 3 == 2; c.rectangle(x, 300, 190, 270); ink_fill(c, hexc('25222a'), 6)
            for a in (0, 1):
                for b in (0, 1): c.rectangle(x + 12 + a * 86, 312 + b * 126, 80, 120); ink_fill(c, hexc('e8b868') if lit and (a + b) % 2 == 0 else hexc('c89a55' if lit else '39404f'), 3)
            c.rectangle(x - 14, 570, 218, 22); ink_fill(c, hexc('5c5862'), 4)
        c.rectangle(x + 300, 0, 26, 800); ink_fill(c, hexc('33323c'), 4)
    c.rectangle(0, 790, LW, 40); ink_fill(c, hexc('55525c'), 4)
    g = cairo.LinearGradient(0, 830, 0, H); g.add_color_stop_rgba(0, *hexc('3d3d4a')); g.add_color_stop_rgba(1, *hexc('23232e')); c.rectangle(0, 830, LW, 420); c.set_source(g); c.fill()
    for j in range(9):
        y = 836 + j * 14 + j * j * 2.4; h = 13 + j * 4
        for i in range(-1, int(LW / (46 + j * 9)) + 1): w = LW / int(LW / (46 + j * 9)); x = (i + .5 * (j % 2)) * w; rrect(c, x + 2, y, w - 4, h - 2, 5); c.set_source_rgba(.10, .10, .14, .5); c.set_line_width(2.2); c.stroke()
    for x, y, a, b in ((500, 1000, 260, 20), (1400, 930, 200, 13), (2100, 1010, 240, 18)): ell(c, x, y, a, b); fill(c, (.45, .52, .70, .38)); ell(c, x - 30, y - 3, a * .5, b * .3); fill(c, (.95, .85, .6, .25))
LAMPS = [i * LW / 2 + 900 for i in range(-9, 4)]
def lamp(c, x):
    c.rectangle(x - 9, 250, 18, 590); ink_fill(c, hexc('17171e'), 4); c.rectangle(x - 22, 800, 44, 42); ink_fill(c, hexc('17171e'), 4); poly(c, [(x - 34, 250), (x + 34, 250), (x + 24, 168), (x - 24, 168)]); ink_fill(c, hexc('ffe6a8'), 5); poly(c, [(x - 34, 168), (x + 34, 168), (x, 134)]); ink_fill(c, hexc('17171e'), 4)
def barrel(c, x, y, r, k=1.0):
    c.save(); c.translate(x, y); c.rotate(r); c.scale(k, k); c.move_to(-40, -58); c.curve_to(-60, -20, -60, 20, -40, 58); c.line_to(40, 58); c.curve_to(60, 20, 60, -20, 40, -58); c.close_path(); ink_fill(c, hexc('7a5636'), 4)
    for y_ in (-36, 36): c.rectangle(-52, y_ - 6, 104, 12); ink_fill(c, hexc('4a4a54'), 3)
    for x_ in (-18, 0, 18): c.move_to(x_, -56); c.curve_to(x_ * 1.3, -20, x_ * 1.3, 20, x_, 56)
    c.set_source_rgba(*INK[:3], .5); c.set_line_width(2); c.stroke(); c.restore()
XB = -1560; TB = 2.12; TK = 4.50                                     # the barrels
j2 = Puppet('jake', 900, -1, 1.0, G, 'stand', 'hard', seed=.6, hat=False); t2 = Puppet('thug', 330, -1, 1.0, G, 'stand', 'alert', seed=2.7)
V = 900
t2.run(0, TK + .24, .1).move(-.01, 4.9, 330 - V * 4.9, 'lin').face(0, 'alert').look(0, (-.6, 0)).hold('n', TB - .18, TB + .10, spot(XB + 4, 742)).face(TB - .2, 'rage').face(TB + .4, 'alert').fist(0, 'fist')
j2.run(0, 2.66, .4).move(-.01, 3.0, 900 - (V + 0) * 3.0, 'lin').face(0, 'strain').look(0, (-.6, 0)).fist(0, 'fist')
JV = (900 - (XB - 40)) / V                                # when Jake reaches them
j2.runs = [(0, JV - .30, .4), (JV + .34, 4.42, .1)]; j2.jump(JV - .30, JV + .34, 118).pose(JV - .30, 'vault', 6.4, .72).face(JV - .3, 'rage').hold('n', JV - .07, JV + .05, spot(XB - 30, 820)).face(JV + .4, 'strain')
XJ3 = 900 - V * 3.0; j2.move(3.0, 4.50, 330 - V * 4.50 + 250, 'lin')
TK = 4.50
j2.pose(TK - .08, 'charge', 6, .7).pose(TK + .06, 'dive', 5.4, .62).jump(TK, TK + .42, 40).move(TK, TK + .44, 330 - V * 4.94 + 250, 'lin').face(TK - .1, 'rage').hold('n', TK + .20, TK + 1.25, joint('thug', 'kn', 6, -36)).hold('f', TK + .20, TK + 1.25, joint('thug', 'kf', 0, -30))
XE = 330 - V * 4.9
t2.jolt(TK + .22, 0, 0, 6.5, -6).face(TK + .24, 'shock').pose(TK + .24, 'dive', 4.4, .6, hn=(170, -40), hf=(178, -10)).pose(TK + .56, 'prone', 4.6, .5).move(4.9, 5.85, XE - 330, 'out').face(TK + .62, 'pain').fist(TK + .3, 'open')
j2.pose(TK + .50, 'prone', 4.6, .5).move(TK + .44, 5.85, XE - 330 + 296, 'out').face(TK + .56, 'pain').face(TK + 1.1, 'strain')
UP = 5.95
j2.pose(UP, 'plant', 3.0, .75).pose(UP + .45, 'kneelpin', 3.2, .7, h=124).move(UP, UP + .5, XE - 330 + 176, 'io').hold('n', UP + .45, 99, lapel('thug', .52, 0)).hold('f', UP + .5, 99, lapel('thug', .86, 0)).face(UP + .4, 'breath').look(UP + .4, (-.4, .7)).face(UP + 1.5, 'hard')
t2.strain(UP + .5, UP + 1.6, .45).face(UP + .9, 'daze')
D2 = 9.6; WB = World(j2, t2, dur=D2 + .4)
class Barrels:
    def __init__(self):
        self.o = []; r = random.Random(3)
        for i, (x, y) in enumerate(((XB - 6, G - 58 - 116), (XB + 40, G - 58), (XB - 66, G - 58))):
            P = []; vx, vy, w, a = (330, -120, 7, 0) if i == 0 else ((190, 0, 3.2, 0) if i == 1 else (0, 0, 0, 0)); xx, yy = x, y
            for k in range(int(9 * HZ)):
                if vx or vy or i == 0:
                    vy += 2300 / HZ; xx += vx / HZ; yy += vy / HZ; a += w / HZ
                    if yy > G - 52: yy = G - 52; vy *= -.3; w = vx / 56; vx *= .9965
                if i == 1: a = min(a, math.pi / 2) if k < 60 else a
                P.append((xx, yy, a))
            self.o.append(P)
    def draw(self, c, t):
        for P in self.o: barrel(c, *(P[0] if t < TB else P[min(int((t - TB) * HZ), len(P) - 1)]))
BR = Barrels(); HB = [(TB, .8), (JV + .36, .7), (TK + .26, 1.0), (TK + .74, 1.9)]
mid2 = lambda t: (WB.p['jake'].at(t)['hip'][0] * .5 + WB.p['thug'].at(t)['hip'][0] * .5); tk = lambda t: WB.p['thug'].at(t)['hip'][0]; jk = lambda t: WB.p['jake'].at(t)['hip'][0]
def track(t):
    if t < 1.05: return mid2(t)
    if t < 1.75: return jk(t)
    if t < 2.44: return tk(t)
    if t < 3.22: return XB + (jk(t) - XB) * .35
    return mid2(t)
CB = ActionCam([(0, 1.02, -30, 610, .03, .8), (1.05, 2.15, -60, 470, -.05, None), (1.4, 2.3, -70, 470, -.06, .8), (1.75, 1.36, 60, 640, .05, None), (2.44, 1.16, -40, 590, -.05, None), (2.9, 1.24, -70, 590, -.03, 1),
                (3.22, 1.10, -40, 625, .03, None), (3.9, 1.22, -40, 640, .05, .8), (4.45, 1.34, -60, 660, .06, 1.4), (TK + .7, 1.55, 0, 760, .02, 2.2), (UP + .1, 1.62, 10, 742, 0, .8), (UP + 1.35, 1.95, 30, 720, -.03, None), (UP + 2, 2.05, 28, 716, -.03, .4)], HB, dur=D2 + 1, track=track)
WARP_B = Warp([(JV - .24, 1), (.80, .42), (TK + .24 - JV + .24 - .336, 1), (.09, 0), (.50, .5), (.10, 0), (D2 - TK - .24 - .25, 1)])
def film_b(c, u):
    t, v = WARP_B(u); z, x, y, r = CB.at(t); _, x1, _, _ = CB.at(max(0, t - 1 / 30)); pan = abs(x - x1) * z * max(v, .3); pan = 0 if pan > 300 else pan; pan = min(pan, 60)
    c.save(); CB.apply(c, t); S = bg('street', LW, 1250, street_tile)
    for i in range(int((x - 1300) // LW), int((x + 1300) // LW) + 1): c.set_source_surface(S, i * LW, 0); c.rectangle(i * LW - .5, -300, LW + 1, 1700); c.get_source().set_extend(cairo.EXTEND_PAD); c.fill()
    for q in LAMPS: lamp(c, q)
    if pan > 5:                                            # the street streaks past, the runners stay sharp
        s = c.get_target(); s.flush(); a = np.ndarray((H, W, 4), np.uint8, s.get_data()); k = int(pan * .55) | 1; a[:] = cv2.blur(a, (k, 1)); s.mark_dirty()
    BR.draw(c, t); bodies(c, [t2, j2], t, cam=CB, rim=RIM, shadow=dict(ground=G + 6, k=.45, sx=.3, sy=.13), warp=max(v, .3)); c.restore()
    apply_light(c, lightmap(CB.lights([(q, 260, 820, (1.0, .84, .56), .85) for q in LAMPS if abs(q - x) < 1700], t) + [(960, 420, 1300, (.55, .66, 1.0), .30)], (.46, .49, .66)))
    c.save(); CB.apply(c, t); [bloom(c, q, 210, 210, (1, .86, .55), .5) for q in LAMPS if abs(q - x) < 1300]; c.restore()
    engine5.flush_rims(c)
    c.save(); c.translate(W / 2, H / 2); c.rotate(r); c.scale(z * 1.5, z * 1.5); c.translate(-x * 1.5, -650)          # something close to the lens, whipping past
    for i in range(int((x * 1.5 - 900) // 1500), int((x * 1.5 + 900) // 1500) + 1):
        if t < 4.3 and not 2.40 < t < 3.24:
            q = i * 1500 + 300; b = 10 + pan * .8; g = cairo.LinearGradient(q - 22 - b, 0, q + 22 + b, 0); g.add_color_stop_rgba(0, .02, .02, .04, 0); g.add_color_stop_rgba(.4, .02, .02, .04, .9); g.add_color_stop_rgba(.6, .02, .02, .04, .9); g.add_color_stop_rgba(1, .02, .02, .04, 0); c.rectangle(q - 90, -200, 180, 1800); c.set_source(g); c.fill()
    c.restore(); vignette(c, .5)

def frame(u):
    S = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(S); c.set_source_rgb(0, 0, 0); c.paint(); film_b(c, u); grain(c, u, .03); letterbox(c); return S
if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'still': frame(float(sys.argv[2])).write_to_png('chase.png')
    elif len(sys.argv) > 1 and sys.argv[1] == 'video':
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', 'chase.mp4'], stdin=subprocess.PIPE)
        for i in range(int(WARP_B.film * 30)): p.stdin.write(bytes(frame(i / 30).get_data()))
        p.stdin.close(); p.wait()
    else: print(__doc__)
