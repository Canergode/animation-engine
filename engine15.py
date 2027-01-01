"""engine15: the climax kit. Floors that break up plank by plank, a man who hangs from an edge and another who pulls him up, somebody tied to a chair,
a figure that stays a silhouette, a bombed courtroom, the inside of a moving car, and macro shots of a coin, a watch, an envelope and a gloved hand."""
import math, random, cairo, cv2
import numpy as np
import engine13, engine3, engine12, engine5, engine4
from engine14 import *
from engine14 import _band, _lamp, _wood
from engine12 import _chain as _chain0, Puppet, World, ActionCam, bodies, dust, spot, ACT

CAST3['sov'] = dict(skin='14141a', hair='0c0c10', coat='17181f', trousers='101116', shoes='0a0a0c', scarf=None, hat='fedora', hatcol='101116', band='17181f', brow='0c0c10', height=1.04, build=1.06, jaw='square', iris='14141a', coatlen=1.28, who='sov')
CAST3['finch'] = dict(skin='ecc8ae', hair='d8d4cc', coat='6a5c48', trousers='3c3834', shoes='241c18', scarf=None, hat='none', hairstyle='short', hatcol='000000', brow='cfcac0', height=.92, build=.92, jaw='round', iris='5a7a8a', coatlen=.85, vest='7a4038', tired=True, mustache=True, glasses=True, who='finch')
CAST3['ruth'] = dict(skin='edc6aa', hair='5a3a2c', coat='2f4a4e', trousers='3a3a44', shoes='1c1a1a', scarf='d8c8a0', hat='none', hairstyle='short', hatcol='000000', brow='4a2e22', height=.91, build=.88, jaw='round', iris='5a7a5a', coatlen=1.15, flare=.8, lashes=True, lips='a8444a', bun=True, legw=.76, who='ruth')

def script(c, L, x, y, size, col, center=True):
    """words cut into metal or written with a pen: slanted letters."""
    c.select_font_face('Crimson Text', cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size); w = c.text_extents(L).x_advance; c.move_to(x - w / 2 if center else x, y); c.set_source_rgba(*col); c.show_text(L); c.new_path()
def _chain(c, pts, col, s): _chain0(c, [(np.array(p, float), w) for p, w in pts], col, s)

# ================================================================== 1. a floor that gives way
class Planks:
    """boards side by side between x0 and x1. break_at = {index: time}; a board first drops at one end, hangs for a moment, then goes."""
    def __init__(self, x0, x1, y, n, break_at, col='6a4a30', seed=3):
        self.x0, self.y, self.n, self.w = x0, y, n, (x1 - x0) / n; self.at, self.col, self.seed = break_at, col, seed
    def state(self, i, t):
        r = random.Random(self.seed * 50 + i); T = self.at.get(i, 1e9); u = t - T; side = r.choice((-1, 1)); cx = self.x0 + (i + .5) * self.w
        if u < -.5: return cx, self.y, 0.0, 0
        if u < 0: return cx, self.y + 2.5 * math.sin(u * 70) * (u + .5) * 2, .012 * math.sin(u * 61) * (u + .5) * 2, 0      # it trembles before it goes
        hinge = .13 + r.random() * .08; a = side * (min(u, hinge) / hinge) ** 2 * .38
        if u < hinge: return cx, self.y + abs(a) * self.w * .4, a, 1
        v = u - hinge; return cx + side * 46 * v, self.y + .38 * self.w * .4 + 120 * v + 1050 * v * v, a + side * r.uniform(1.6, 3.4) * v, 1
    def gone(self, x, t): i = int((x - self.x0) // self.w); return 0 <= i < self.n and t >= self.at.get(i, 1e9)
    def draw(self, c, t, top=46, th=30, falling=None):
        k = hexc(self.col)
        for i in range(self.n):
            x, y, a, loose = self.state(i, t)
            if falling is not None and bool(loose) != falling or y > self.y + 1500: continue
            w = self.w / 2; r = random.Random(i * 7 + 1); c.save(); c.translate(x, y); c.rotate(a); j = [r.uniform(4, 17) for _ in range(8)] if loose else [0] * 8
            c.move_to(-w - j[0], -top); c.line_to(w + j[1], -top)
            if loose: c.line_to(w - j[2], -top * .6); c.line_to(w + j[3], -top * .3)
            c.line_to(w, 0); c.line_to(-w, 0)
            if loose: c.line_to(-w - j[4], -top * .35); c.line_to(-w + j[5], -top * .7)
            c.close_path(); ink_fill(c, shade(k, 1.0 + .10 * ((i * 37) % 5 - 2) / 2), 4); c.rectangle(-w, 0, 2 * w, th); ink_fill(c, shade(k, .58), 4)
            for q in (-.5, .1, .55): c.move_to(w * q, -top + 5); c.line_to(w * q + 6, -6); c.set_source_rgba(*shade(k, .62)[:3], .6); c.set_line_width(2); c.stroke()
            [(ell(c, sx * (w - 12), -top * .5, 2.6, 2.6), fill(c, INK)) for sx in (-1, 1)]; c.restore()
    def debris(self, c, t, k=1.0):
        """dust that puffs up and splinters that fly when a board goes."""
        for i, T in self.at.items():
            u = t - T
            if 0 <= u < 1.5:
                cx = self.x0 + (i + .5) * self.w; dust(c, cx, self.y + 8, u * .8, 1.5 * k, 1, i + 1, (.60, .55, .50)); dust(c, cx, self.y + 8, u * .8, 1.3 * k, -1, i + 9, (.55, .50, .46)); r = random.Random(i * 13)
                for j in range(9): vx, vy, sz = r.uniform(-260, 260), r.uniform(-420, -90), r.uniform(5, 17); x, y = cx + vx * u, self.y - 20 + vy * u + 900 * u * u; c.save(); c.translate(x, y); c.rotate(r.uniform(0, 6) + u * r.uniform(-9, 9)); poly(c, [(-sz, -2.4), (sz, -1), (sz * .7, 2.6), (-sz * .8, 2)]); ink_fill(c, shade(hexc(self.col), 1.15), 1.8); c.restore()
def crack_times(first, n, t0, gap=.16, seed=2):
    """board numbers in the order they go, a little irregular."""
    r = random.Random(seed); t, out = t0, {}
    for i in range(n): out[first + i if first >= 0 else -first - i] = t; t += gap * r.uniform(.6, 1.5)
    return out

# ================================================================== 2. hanging, and the hand that holds
ACT['hang'] = {**ACT['climb'], 'h': 236, 'hx': -4, 'ta': .05, 'bd': -.10, 'hd': -.16, 'hn': (30, 180), 'hf': (20, 180)}
ACT['kneelreach'] = {**ACT['plant'], 'h': 112, 'hx': -34, 'ta': .92, 'bd': .20, 'hd': .34, 'hn': (120, -130), 'hf': (20, -150), 'fn': (-128, 0), 'ff': (46, 0)}
ACT['heave'] = {**ACT['plant'], 'h': 150, 'hx': -70, 'ta': .30, 'bd': .24, 'hd': .22, 'hn': (110, -60), 'hf': (104, -70), 'fn': (-60, 0), 'ff': (74, 0)}
ACT['sitback'] = {**ACT['propped'], 'h': 40, 'hx': -90, 'ta': -.34, 'bd': .36, 'hd': -.02, 'hn': (-60, -110), 'hf': (60, -60), 'fn': (74, 0), 'ff': (40, 0)}
def fall_and_hang(p, t, edge, depth, side=-1, x=None, hand=.24):
    """p (whose own ground lies depth below the floor) drops through the floor at time t and catches the edge. side = where the edge is."""
    L = [(t, t + .12, depth, depth - 22), (t + .12, t + .24, depth - 22, depth - 150), (t + .24, t + .36, depth - 150, depth - 430), (t + .36, t + .44, depth - 430, depth - 604), (t + .44, t + .62, depth - 604, depth - 566), (t + .62, t + .9, depth - 566, depth - 575)]
    [p.lift(*q) for q in L]; g = p.ground - depth; p.pose(t, 'reel', 5, .6, h=214).face(t, 'pain').pose(t + .14, 'hang', 6, .7).move(t + .02, t + .40, edge - side * 34, 'out').fist(t + .1, 'open').fist(t + hand + .1, 'fist').jolt(t + .44, 160 * side, 0, 2.2 * side, 5)
    p.feetfn.append((t + .1, t + 30, lambda q, u: np.array([edge - side * (34 + 20 * math.exp(-(u - t) * .5) * math.sin((u - t) * 5.2 + (q == 'n') * 1.1) + (16 if q == 'n' else -10)), _lift_at(p, u) + (8 if q == 'n' else 34) + 15 * math.sin(u * 7 + (q == 'n') * 2)]))); return p
def _lift_at(p, t): return next((lerp(a_, b_, seg(t, t0_, t1_)) for t0_, t1_, a_, b_ in reversed(p.lifts) if t >= t0_), 0.0)
def edge_hold(p, q, t0, t1, edge, g, side=-1, d=0): p.hold(q, t0, t1, spot(edge + side * (16 + d), g - 6)); return p
def pull_up(a, b, t, edge, g, depth, side=-1, dur=1.7):
    """b (kneeling on the floor) drags a up over the edge. Both hands hold one moving point, so the grip never opens."""
    P = [(0, (edge + side * 2, g - 46)), (.35, (edge + side * 26, g - 84)), (.75, (edge + side * 92, g - 132)), (1.15, (edge + side * 170, g - 150)), (1.6, (edge + side * 205, g - 138))]
    def M(u):
        u = (u - t) * 1.7 / dur
        for (q0, p0), (q1, p1) in zip(P, P[1:]):
            if u < q1: return np.array(p0, float) + (np.array(p1, float) - np.array(p0, float)) * ease_io(clamp((u - q0) / (q1 - q0)))
        return np.array(P[-1][1], float)
    k = dur / 1.7; a.M = M; a.lift(t, t + .55 * k, depth - 575, depth - 400).lift(t + .55 * k, t + 1.05 * k, depth - 400, depth - 210).lift(t + 1.10 * k, t + 1.5 * k, depth - 210, depth)
    a.pose(t, 'climb', 3.4, .75, ta=.26, hd=.05, h=214).pose(t + .5 * k, 'climb', 3.4, .75, ta=.40, bd=.26, hd=.06, h=206).move(t + .3 * k, t + .9 * k, edge - side * 10, 'io').move(t + .95 * k, t + 1.5 * k, edge + side * 62, 'io').pose(t + 1.2 * k, 'plant', 5, .8, ta=.36).face(t + .2, 'strain')
    b.pose(t + .1, 'heave', 3.0, .8, h=106, hx=-16, ta=.86, bd=.24, hd=.30, fn=(-124, 0), ff=(52, 0)).pose(t + .85 * k, 'heave', 2.8, .8, h=132, hx=-40, ta=.56).move(t + .1, t + 1.5 * k, b._root(t) + side * 232, 'out').face(t + .1, 'strain').strain(t, t + 1.5 * k, .8); return M

# ================================================================== 3. tied to a chair
def ropes(c, p, J, f_, yaw, s, t=0.0, rows=4, col='b89a68'):
    """rope round the chest and arms; use as the after-hook of a seated person with rest3 = 'behind'."""
    (hx, hy), _, _ = f_(0, 0, (p.ground - J['mid'][1]) / p.s) if 'mid' in J else f_(0, 0, 230); k = hexc(col); top = (p.ground - J['neck'][1]) / p.s - 56
    for i in range(rows):
        h = top - i * 21; L, R = f_(8, -62, h)[0], f_(8, 62, h - 3)[0]; L, R = (np.array(L), np.array(R)) if L[0] < R[0] else (np.array(R), np.array(L)); w = R - L; sag = 7 * s
        for ww, cc in ((11, INK), (6.6, k)): c.move_to(*L); c.curve_to(*(L + w * .3 + [0, sag]), *(L + w * .7 + [0, sag]), *R); c.set_source_rgba(*cc[:3], 1); c.set_line_width(ww * s); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
        for j in range(1, 11): u = j / 11; q = L + w * u + np.array([0, sag * 3 * u * (1 - u)]); c.move_to(q[0] - 2.4 * s, q[1] + 2.6 * s); c.line_to(q[0] + 2.4 * s, q[1] - 2.6 * s); c.set_source_rgba(*shade(k, .5)[:3], .8); c.set_line_width(1.5 * s); c.stroke()
TIED = {'grip3': {'n': (-46, 20, 210), 'f': (-46, -20, 210)}}
def chair_front(c, x, g, s=1.0, back=True, col='4a301e', part='all'):
    """a plain courtroom chair that faces us."""
    k = hexc(col)
    if part in ('all', 'back'):
        for q in (-1, 1): c.rectangle(x + q * 47 * s - 7 * s, g - 268 * s, 14 * s, 262 * s); ink_fill(c, shade(k, .85), 3.4 * s)
        rrect(c, x - 56 * s, g - 284 * s, 112 * s, 46 * s, 9 * s); ink_fill(c, k, 3.6 * s); [(c.rectangle(x + q * 24 * s - 5 * s, g - 240 * s, 10 * s, 112 * s), ink_fill(c, shade(k, .9), 2.6 * s)) for q in (-1, 0, 1)]
    if part in ('all', 'seat'):
        poly(c, [(x - 52 * s, g - 132 * s), (x + 52 * s, g - 132 * s), (x + 62 * s, g - 108 * s), (x - 62 * s, g - 108 * s)]); ink_fill(c, shade(k, 1.15), 3.6 * s); c.rectangle(x - 62 * s, g - 108 * s, 124 * s, 13 * s); ink_fill(c, shade(k, .8), 3 * s)
        for q in (-1, 1): c.rectangle(x + q * 54 * s - 6 * s, g - 96 * s, 12 * s, 100 * s); ink_fill(c, k, 3.2 * s)
_ph = {}
def portrait(c, who, x, y, s=1.0, rot=0.0, cross=False):
    """a small framed photograph of somebody, grey as in 1945."""
    if who not in _ph:
        S = cairo.ImageSurface(cairo.FORMAT_ARGB32, 220, 280); q = cairo.Context(S); q.rectangle(6, 6, 208, 268); ink_fill(q, hexc('e6dcc4'), 7); q.rectangle(22, 22, 176, 210); q.clip(); q.set_source_rgb(.45, .43, .40); q.paint(); q.push_group(); sp = CAST3[who]; q.move_to(16, 260); q.curve_to(24, 186, 70, 178, 110, 178); q.curve_to(150, 178, 196, 186, 204, 260); q.close_path(); ink_fill(q, hexc(sp['coat']), 5); J_ = dict(head=np.array((110., 122.)), head_ang=0.0, hem=np.zeros(2)); lg, engine3.HEAD_LOG = engine3.HEAD_LOG, None; engine3.toon_head(q, J_, -1, .86, sp, dict(view='side', lid=.14, mk=1, blink_ph=.7, saccade=False, hatshadow=.2), .7)
        if sp['hat'] == 'none' and not sp.get('bun'): engine12._hair(q, J_, -1, .86, sp)
        engine3.HEAD_LOG = lg; g = q.pop_group(); q.set_source(g); q.paint(); q.set_operator(cairo.OPERATOR_HSL_SATURATION); q.set_source_rgb(.5, .5, .5); q.paint(); q.set_operator(cairo.OPERATOR_OVER); q.set_source_rgba(.7, .55, .35, .18); q.paint(); q.reset_clip(); _ph[who] = S
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s * .42, s * .42); c.set_source_surface(_ph[who], -110, -140); c.get_source().set_filter(cairo.FILTER_GOOD); c.paint()
    if cross: [(c.move_to(-78, -104 * q), c.line_to(78, 84 * q), c.set_source_rgba(.62, .10, .08, .85), c.set_line_width(13), c.set_line_cap(cairo.LINE_CAP_ROUND), c.stroke()) for q in (1, -1)]
    c.restore()

# ================================================================== 4. the figure without a face
def silhouette(c, x, ground, d, s, t, pose=None, hands=('relax', 'relax'), k=.94, **ex):
    """somebody unknown: a shape against the light. Nothing of the face is ever drawn lighter than the night."""
    far(c, lambda q: toon_figure13(q, 'sov', x, ground, d, s, pose or dict(POSES['stand']), t, hands, **{**dict(mindless=True, hatshadow=1.0, blink_ph=12.0, lid=1.0, look=(0, 0)), **ex}), k, (.035, .035, .06))

# ================================================================== 5. the bombed courtroom
_rc = {}
def _torn(r, x0, x1, y, amp, n): return [(lerp(x0, x1, i / n), y + r.uniform(-amp, amp) - (0 if i % 3 else amp * .7)) for i in range(n + 1)]
def ruin_back(c, t, G, x0=-700, x1=2900, lt=0.0, win=(1960, 2340), fall=None, ft=-9.0):
    """night sky through a broken roof, a torn wall with panelling, and one tall window with the moon behind it."""
    key = (G, x0, x1, win)
    if key not in _rc:
        w, h = x1 - x0, G + 420; S = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(w), int(h)); q = cairo.Context(S); q.translate(-x0, 420); r = random.Random(11); top = _torn(r, x0, 1120, -210, 60, 16) + [(1180, -60), (1230, 70), (1300, 60), (1350, 190), (1440, 170), (1490, 60), (1560, 40), (1620, -90)] + _torn(r, 1680, x1, -190, 70, 14)
        def wall(): q.new_path(); q.move_to(x0, G); [q.line_to(*p) for p in top]; q.line_to(x1, G); q.close_path()
        wall(); ink_fill(q, hexc('5b5a52'), 9); q.save(); wall(); q.clip()
        for i in range(260): a, b = r.uniform(x0, x1), r.uniform(-300, G - 330); rrect(q, a, b, r.uniform(30, 180), r.uniform(8, 60), 5); fill(q, shade(hexc('5b5a52'), r.uniform(.86, 1.10)))
        for (a, b) in ((240, -60), (900, 40), (1750, 90), (2540, -30)):       # plaster gone: bricks
            q.save(); q.new_path(); q.arc(a, b, 120, 0, math.tau); q.arc(a + 110, b + 50, 84, 0, math.tau); q.clip()
            for j in range(14): [(q.rectangle(a - 180 + i * 58 + (j % 2) * 29, b - 150 + j * 25, 55, 22), fill(q, shade(hexc('6a4236'), r.uniform(.8, 1.1)))) for i in range(8)]
            q.restore()
        q.rectangle(x0, G - 330, w, 330); fill(q, hexc('3d2a1c')); q.rectangle(x0, G - 342, w, 20); ink_fill(q, hexc('553a26'), 4)
        for i in range(int(w // 124)): q.rectangle(x0 + 14 + i * 124, G - 306, 96, 250); ink_fill(q, hexc('33231a'), 3); q.rectangle(x0 + 28 + i * 124, G - 290, 68, 218); ink_fill(q, hexc('3a281b'), 2)
        q.restore(); a, b = win; q.save(); q.new_path(); q.move_to(a, G - 210); q.line_to(a, 120); q.curve_to(a, -70, b, -70, b, 120); q.line_to(b, G - 210); q.close_path(); q.set_operator(cairo.OPERATOR_CLEAR); q.fill_preserve(); q.set_operator(cairo.OPERATOR_OVER); q.set_source_rgba(*INK); q.set_line_width(14); q.stroke_preserve(); q.set_source_rgba(*hexc('6c6a62')); q.set_line_width(8); q.stroke(); q.restore()
        for u in (.25, .5, .75): q.move_to(lerp(a, b, u), 40); q.line_to(lerp(a, b, u), G - 210)
        for v in (160, 300, 440): q.move_to(a, v); q.line_to(b, v)
        q.set_source_rgba(.06, .06, .09, 1); q.set_line_width(8); q.stroke(); S.flush(); _rc[key] = S
    g = cairo.LinearGradient(0, -420, 0, G); g.add_color_stop_rgba(0, *hexc('10132a')); g.add_color_stop_rgba(.7, *hexc('3a4570')); g.add_color_stop_rgba(1, *hexc('56618c')); c.rectangle(x0, -900, x1 - x0, G + 900); c.set_source(g); c.fill(); mx, my = (win[0] + win[1]) / 2 + 20, 170
    for r_, a in ((240, .10), (160, .16), (104, 1)): ell(c, mx, my, r_, r_); fill(c, (.88, .92, 1, a))
    if lt > .03: c.rectangle(x0, -900, x1 - x0, G + 900); fill(c, (.75, .82, 1, .6 * min(1, lt)))
    if fall: skyline(c, G, 1000, win[0] - 20); fall.wall_hole(c, ft, _rc[key], x0, -420); fall.surf = (_rc[key], x0, -420)
    else: c.set_source_surface(_rc[key], x0, -420); c.paint()
    for (a, b, L, an) in ((1180, -120, 420, .5), (1520, -160, 380, 2.3), (1330, -260, 330, 1.35)): c.save(); c.translate(a, b); c.rotate(an); c.rectangle(0, -13, L, 26); ink_fill(c, hexc('3a2a1e'), 5); c.restore()
def ruin_void(c, t, G, x0, x1, depth=1500):
    """what is under the floor: joists, a storey of darkness, rubble far below."""
    g = cairo.LinearGradient(0, G, 0, G + 900); g.add_color_stop_rgba(0, *hexc('1d1c26')); g.add_color_stop_rgba(1, *hexc('07070c')); c.rectangle(x0, G - 40, x1 - x0, depth); c.set_source(g); c.fill()
    for i in range(-2, 24): c.rectangle(x0 + i * 92, G + 250, 54, 20); fill(c, (.10, .10, .14, 1))
    r = random.Random(5); [(poly(c, [(a, G + 760), (a + 60, G + 640 + r.uniform(0, 70)), (a + 130, G + 690), (a + 190, G + 770)]), ink_fill(c, hexc('1b1a22'), 4)) for a in range(int(x0) - 100, int(x1), 120)]
def solid_floor(c, xa, xb, G, top=46, th=30, col='6a4a30', ragged=0):
    k = hexc(col); n = max(1, int((xb - xa) // 84)); w = (xb - xa) / n
    for i in range(n): c.rectangle(xa + i * w, G - top, w, top); ink_fill(c, shade(k, 1.0 + .10 * ((i * 53) % 5 - 2) / 2), 3)
    c.rectangle(xa, G, xb - xa, th); ink_fill(c, shade(k, .55), 4); c.rectangle(xa, G + th, xb - xa, 44); ink_fill(c, hexc('2a2026'), 4)
    if ragged:
        e = xb if ragged > 0 else xa; r = random.Random(3)
        for j in range(4): y = G - top + 6 + j * 17; L = r.uniform(12, 30) * ragged; poly(c, [(e - ragged * 4, y), (e + L, y + 5), (e - ragged * 4, y + 12)]); ink_fill(c, shade(k, .95), 2.6)
def court_outside(c, t, u, lt=0.0):
    """the Old Bailey at night: dome, statue with sword and scales, a corner torn off, scaffolding, the church tower across the road."""
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgba(0, *hexc('11142b')); g.add_color_stop_rgba(1, *hexc('4f5a86')); c.set_source(g); c.paint(); ell(c, 1420, 300, 84, 84); fill(c, hexc('e2e7f5')); ell(c, 1420, 300, 140, 140); fill(c, (.85, .9, 1, .14))
    if lt > .03: c.rectangle(0, 0, W, H); fill(c, (.75, .82, 1, .6 * min(1, lt)))
    z = .90 + .012 * u; c.save(); c.translate(960, 800); c.scale(z, z); c.translate(-960, -800); r = random.Random(4); w_ = hexc('2b2d40'); dk = hexc('1d1f2e')
    for i in range(25): h_ = r.uniform(90, 230); c.rectangle(-240 + i * 96, 860 - h_, 100, 400); fill(c, hexc('20233a'))
    c.rectangle(1560, 330, 170, 640); ink_fill(c, dk, 6); [(poly(c, [(1560 + q * 42.5, 330), (1574 + q * 42.5, 262), (1588 + q * 42.5, 330)]), ink_fill(c, dk, 4)) for q in range(4)]; c.rectangle(1612, 400, 66, 130); ink_fill(c, hexc('0f1018'), 4); ell(c, 1645, 620, 38, 38); ink_fill(c, hexc('d9c68c'), 4); c.move_to(1645, 620); c.line_to(1645 - 8, 592); c.move_to(1645, 620); c.line_to(1645 + 22, 628); c.set_source_rgba(*INK); c.set_line_width(4); c.stroke()
    for j_, (y_, wl, ex_) in enumerate(((572, '5a4f5e', 1196), (706, '4c5a5a', 1236), (840, '5e5346', 1262))):      # the torn corner: rooms that stand open
        rg = random.Random(j_ + 31); R_ = [(ex_ + rg.uniform(-26, 16) - 46 * (1 - q / 5) * (j_ == 0), y_ + 134 * q / 5) for q in range(6)]; poly(c, [(960, y_ + 134), (960, y_)] + R_); ink_fill(c, hexc(wl), 6); c.save(); poly(c, [(960, y_ + 134), (960, y_)] + R_); c.clip(); [(c.rectangle(960 + q * 26, y_, 9, 134), fill(c, shade(hexc(wl), .88))) for q in range(13)]; c.restore()
        a = 1092 + 24 * j_; c.rectangle(a, y_ + 44, 44, 90); ink_fill(c, hexc('1c1b26'), 4)
    for j_, (y_, L_) in enumerate(((700, 1236), (834, 1270))): poly(c, [(960, y_), (L_ - 30, y_), (L_ + 8, y_ + 12 + 10 * j_), (L_ - 16, y_ + 16), (L_ + 20, y_ + 30 + 8 * j_), (L_ - 46, y_ + 22), (960, y_ + 20)]); ink_fill(c, hexc('4a3a30'), 4)
    for (x_, y_, L_, an) in ((1205, 742, 130, .95), (1236, 880, 120, .7), (1130, 566, 150, -.28)): c.save(); c.translate(x_, y_); c.rotate(an); _timber(c, L_, 13, '3a2c26', int(x_)); c.restore()
    P_ = [(260, 980), (260, 560), (1006, 560), (1022, 584), (1008, 604), (1044, 622), (1030, 660), (1062, 676), (1050, 726), (1078, 744), (1058, 800), (1092, 822), (1080, 870), (1112, 890), (1118, 980)]; poly(c, P_); ink_fill(c, w_, 7); c.rectangle(240, 540, 750, 30); ink_fill(c, hexc('383b52'), 5)
    for q in range(30): x_ = [(1012, 612), (1034, 670), (1052, 736), (1066, 812), (1088, 880)][q % 5]; c.rectangle(x_[0] - r.uniform(10, 46), x_[1] + r.uniform(-26, 26), 20, 9); fill(c, hexc('5c4640'))
    for i in range(6): a = 310 + i * 112; c.move_to(a, 760); c.line_to(a, 640); c.curve_to(a, 600, a + 62, 600, a + 62, 640); c.line_to(a + 62, 760); c.close_path(); ink_fill(c, hexc('12131d'), 4); c.rectangle(a, 810, 62, 100); ink_fill(c, hexc('12131d'), 4)
    c.rectangle(540, 430, 250, 120); ink_fill(c, w_, 6); [(c.rectangle(556 + i * 46, 446, 22, 92), ink_fill(c, hexc('151722'), 3)) for i in range(5)]; c.move_to(528, 430); c.curve_to(540, 270, 790, 270, 802, 430); c.close_path(); ink_fill(c, hexc('3a4a58'), 6); c.rectangle(640, 262, 50, 46); ink_fill(c, w_, 5)
    c.save(); c.translate(665, 262); gold = hexc('b8963e'); poly(c, [(-13, 0), (-8, -66), (8, -66), (13, 0)]); ink_fill(c, gold, 4); ell(c, 0, -78, 9, 11); ink_fill(c, gold, 3); [(c.move_to(0, -58), c.line_to(q * 54, -66), c.set_source_rgba(*INK), c.set_line_width(11), c.stroke(), c.move_to(0, -58), c.line_to(q * 54, -66), c.set_source_rgba(*gold), c.set_line_width(6), c.stroke()) for q in (-1, 1)]; c.move_to(54, -66); c.line_to(54, -124); c.set_source_rgba(*INK); c.set_line_width(7); c.stroke(); c.move_to(54, -68); c.line_to(54, -122); c.set_source_rgba(*hexc('dfe4ee')); c.set_line_width(3.4); c.stroke(); c.move_to(-54, -66); c.line_to(-68, -38); c.move_to(-54, -66); c.line_to(-40, -38); c.set_source_rgba(*INK); c.set_line_width(2.4); c.stroke(); [(c.move_to(-54 + q * 14 - 9, -38), c.line_to(-54 + q * 14 + 9, -38), c.set_source_rgba(*gold), c.set_line_width(5), c.stroke()) for q in (-1, 1)]; c.restore()
    for a in (1330, 1420): c.rectangle(a, 470, 9, 520); ink_fill(c, hexc('15161f'), 2)
    for b in (520, 640, 760, 880): c.rectangle(1312, b, 136, 11); ink_fill(c, hexc('4a3626'), 3)
    [(c.move_to(1334, 640 + 120 * j), c.line_to(1424, 530 + 120 * j), c.set_source_rgba(.08, .08, .12, 1), c.set_line_width(6), c.stroke()) for j in range(3)]; ell(c, 1108, 655, 30, 38); fill(c, (1, .82, .5, .25 + .05 * math.sin(t * 9))); ell(c, 1108, 655, 9, 12); fill(c, hexc('ffd890'))
    rb = random.Random(9)                                                              # what came down lies where it fell
    for q in range(74): u_ = rb.random(); x_ = lerp(1030, 1420, u_); h_ = 122 * math.sin(math.pi * clamp(u_ * 1.05)) ** .8 * (1 - q / 90); sz = rb.uniform(14, 34); c.save(); c.translate(x_, 974 - h_ * .9); c.rotate(rb.uniform(-.8, .8)); poly(c, [(-sz, -sz * .5), (sz * .7, -sz * .6), (sz, sz * .3), (-sz * .6, sz * .6)]); ink_fill(c, shade(hexc(rb.choice(('33364c', '4a3a3a', '3d4058'))), rb.uniform(.85, 1.25)), 3.4); c.restore()
    c.save(); c.translate(1290, 890); c.rotate(-.5); _timber(c, 210, 17, '3a2c26', 3); c.restore()
    c.rectangle(-250, 960, W + 500, 300); fill(c, hexc('171822')); c.restore()

# ================================================================== 6. inside a car
def car_inside(c, t, people, speed=1.0, turn=0.0):
    """through the windscreen. people = [(who, seat, yaw, ex)], seat: 'driver' (right hand, as in England), 'left', 'back'."""
    b = 3.2 * math.sin(t * 13) * math.sin(t * 2.3) + 2 * math.sin(t * 21); g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgba(0, *hexc('15161f')); g.add_color_stop_rgba(1, *hexc('1d1b22')); c.set_source(g); c.paint(); c.save(); c.translate(W / 2 + 7 * turn * math.sin(t * 1.3), H / 2 + b); c.rotate(.008 * math.sin(t * 2.1) + .02 * turn); c.translate(-W / 2, -H / 2)
    rrect(c, 620, 250, 680, 230, 50); c.save(); c.clip_preserve(); c.set_source_rgba(*hexc('28304e')); c.paint()                                    # the street runs away behind the rear window
    for sd in (-1, 1):
        for i in range(9): u = ((i / 9 + t * .42 * speed) % 1); z = 1 / (u * 4 + .22); x = 960 + sd * 150 * z + 90 * turn * (1 - u); h_ = 120 * z; c.rectangle(x if sd > 0 else x - 120 * z, 400 - h_, 120 * z, h_ + 60 * z); fill(c, shade(hexc('1b2036'), 1 + .5 * u)); ell(c, x - sd * 14 * z, 400 - 74 * z, 7 * z, 7 * z); fill(c, (1, .85, .55, .9 * (1 - u)))
    c.restore(); c.new_path(); rrect(c, 620, 250, 680, 230, 50); c.set_source_rgba(*INK); c.set_line_width(12); c.stroke(); SEAT = {'back': (965, 500, 1.35, 1.0), 'left': (560, 505, 1.9, 0), 'driver': (1370, 505, 1.9, 0)}
    for who, seat, yaw, ex in sorted(people, key=lambda q: q[1] != 'back'):
        X_, hy, k, dm = SEAT[seat]; sp = CAST3[who]['height'] if 'height' in CAST3[who] else 1; lag = 9 * math.sin(t * 13 - .6) * math.sin(t * 2.3 - .2); q_ = lambda cc: toon_figure13(cc, who, X_ + 14 * turn, hy + 505 * k + lag * .6, 1 if yaw >= 0 else -1, k / sp, dict(POSES['stand'], torso=.02), t, ('relax', 'relax'), **{**dict(yaw=yaw, hatshadow=.45, lid=.2, skiparm=('n', 'f') if seat == 'driver' else ()), **ex})
        if seat != 'back': rrect(c, X_ - 200, 520, 400, 700, 80); ink_fill(c, hexc('3a2a22'), 7)
        far(c, q_, .32) if dm else engine5.actor(c, q_, rim=dict(dir=(0, -1), col=(.7, .8, 1), k=.35, w=5))
    engine5.flush_rims(c); rrect(c, 790, 800, 350, 300, 40); ink_fill(c, hexc('2a1f1a'), 6); sx, sy = 1370, 905; a = .25 * math.sin(t * 1.9) + .5 * turn; who = next((p[0] for p in people if p[1] == 'driver'), None)
    c.rectangle(-60, 868, W + 120, 400); ink_fill(c, hexc('2c1f18'), 8); c.rectangle(-60, 868, W + 120, 22); fill(c, hexc('4a3528'))
    for w, cc in ((30, INK), (19, hexc('1e1a1c'))): c.save(); c.translate(sx, sy); c.scale(1, .50); c.new_path(); c.arc(0, 0, 205, 0, math.tau); c.restore(); c.set_source_rgba(*cc[:3], 1); c.set_line_width(w); c.stroke()
    if who:
        for sd in (-1, 1): an = (-.5 if sd > 0 else math.pi + .5) + a; h_ = np.array([sx + 205 * math.cos(an), sy + 102 * math.sin(an)]); el = np.array([sx + sd * 470, sy + 340]); _chain(c, [(el, 110), ((h_ + el) / 2, 88), (h_ + (el - h_) * .16, 70)], hexc(CAST3[who]['coat']), 1.9); hand11(c, tuple(h_), tuple(h_ + (el - h_) * .5), sd, 2.5, 'fist', hexc(CAST3[who]['skin']))
    c.restore()
    for p in (((-10, -10), (250, -10), (70, H)), ((W + 10, -10), (W - 250, -10), (W - 70, H))): c.move_to(*p[0]); c.line_to(*p[1]); c.line_to(*p[2]); c.line_to(p[0][0], H); c.close_path(); ink_fill(c, hexc('121218'), 8)
    c.rectangle(0, 0, W, 172); fill(c, hexc('121218')); u = (t * .9 * speed) % 1; return [(lerp(200, 1700, u), lerp(300, 900, u), 620, (1, .84, .56), .9 * math.sin(math.pi * u)), (960, 420, 900, (.60, .70, 1), .45)]

# ================================================================== 7. macro shots
def ins_coin(c, u, t, flip=(1.3, 1.9), year='1925', mark='E 3'):
    """a worn sovereign between finger and thumb; then the edge, with a number scratched into it."""
    g = cairo.RadialGradient(900, 420, 80, 960, 560, 1200); g.add_color_stop_rgb(0, .22, .17, .13); g.add_color_stop_rgb(1, .05, .05, .07); c.set_source(g); c.paint(); k = ease_io(seg(u, *flip)); z = 1 + .03 * u; c.save(); c.translate(960, 530); c.scale(z, z); R_ = 300; sq = max(.0, math.cos(k * math.pi / 2)); th = 74 * math.sin(k * math.pi / 2); au, dk, hi = hexc('c99a35'), hexc('7e5a1a'), hexc('f3d680')
    c.rotate(-.10); 
    if th > 1:                                             # the milled edge turns towards us
        c.new_path(); c.save(); c.scale(1, max(sq, .001)); c.arc(0, -th / 2 / max(sq, .001), R_, math.pi, 0); c.restore(); c.save(); c.translate(0, th / 2); c.scale(1, max(sq, .001)); c.arc(0, 0, R_, 0, math.pi); c.restore(); c.close_path(); ink_fill(c, dk, 7); c.save(); c.rectangle(-R_, -th / 2 - R_ * sq, 2 * R_, th + 2 * R_ * sq); c.clip()
        for i in range(64): a = math.pi * (i + .5) / 64; x = -R_ * math.cos(a); c.rectangle(x - 1.4, R_ * sq * math.sin(a) - th / 2, 3.4 * math.sin(a) + 1, th); fill(c, shade(au, .75 + .5 * math.sin(a * 1.2 + .4)))
        if k > .6: rrect(c, -84, -th * .42 + R_ * sq, 150, th * .84, 8); fill(c, shade(au, .92)); script(c, mark, -8, R_ * sq + th * .30, 64, (.17, .11, .03, seg(k, .7, 1)))
        c.restore()
    if sq > .03:
        c.save(); c.translate(0, -th / 2); c.scale(1, sq); ell(c, 0, 0, R_, R_); ink_fill(c, au, 7); c.new_path(); c.arc(0, 0, R_ - 20, 0, math.tau); c.set_source_rgba(*dk[:3], .8); c.set_line_width(5); c.stroke()
        for i in range(90): a = i * math.tau / 90; ell(c, (R_ - 11) * math.cos(a), (R_ - 11) * math.sin(a), 3.4, 3.4); fill(c, shade(au, .8))
        c.move_to(-30, 196); c.curve_to(-70, 168, -66, 120, -38, 96); c.curve_to(-86, 86, -96, 60, -92, 40); c.curve_to(-116, 34, -112, 20, -96, -2); c.curve_to(-100, -70, -60, -128, 16, -130); c.curve_to(96, -130, 126, -70, 116, -6); c.curve_to(110, 50, 84, 74, 88, 118); c.curve_to(96, 160, 126, 176, 120, 196); c.close_path(); c.set_source_rgba(*shade(au, 1.18)[:3], 1); c.fill_preserve(); c.set_source_rgba(*dk[:3], .8); c.set_line_width(5); c.stroke()       # a worn profile
        for a_, b_, e_, f_ in ((-78, -4, -52, -8), (-84, 44, -54, 42), (20, -6, 30, 30), (-30, 74, 12, 62)): c.move_to(a_, b_); c.line_to(e_, f_); c.set_source_rgba(*dk[:3], .6); c.set_line_width(5); c.stroke()
        text(c, year, 0, 262, 58, shade(au, .5), face='Crimson Text', bold=True); r = random.Random(6)
        for i in range(34): a, L = r.uniform(0, 6.28), r.uniform(16, 90); x, y = r.uniform(-210, 210), r.uniform(-210, 210); c.move_to(x, y); c.line_to(x + L * math.cos(a), y + L * math.sin(a)); c.set_source_rgba(*(hi if i % 2 else dk)[:3], .35); c.set_line_width(r.uniform(1, 3)); c.stroke()
        gl = (u * .5) % 1.4; c.save(); ell(c, 0, 0, R_, R_); c.clip(); c.rotate(.5); c.rectangle(-520 + 900 * gl, -400, 90, 800); fill(c, (1, .97, .8, .20)); c.restore(); c.restore()
    c.restore(); sk = hexc('e9c3a2')
    for sd in (-1, 1): p = np.array([960 + sd * (R_ + 44) * z, 560 + 34 * sd]); v = np.array([-sd, -.25 if sd > 0 else -.12]); v = v / np.hypot(*v); _chain(c, [(p - v * 620, 190), (p - v * 260, 150), (p, 118)], sk, 2.2); rrect_ = p + v * 18; ell(c, rrect_[0], rrect_[1] - 8, 30, 38); c.set_source_rgba(.97, .87, .80, .9); c.fill_preserve(); c.set_source_rgba(*INK[:3], .5); c.set_line_width(3); c.stroke()
    _lamp(c, 860, 330, 1000, 1.0, (.36, .34, .42))
def ins_watch(c, u, t, lines=('To a friend,', 'With thanks.', 'For everything.'), when=(.3, 1.6, 2.5), stop=None, date='1930'):
    """the back of a pocket watch, open: words on the lid, wheels on the other side. At stop the wheels come to rest."""
    _wood(c, '3e2716', '2c1b0f'); z = 1.0 + .025 * u; c.save(); c.translate(960, 545); c.scale(z, z); au, dk = hexc('c39a42'), hexc('6e4e1a'); run = t if stop is None else min(u, stop) + (0 if u < stop else .25 * (1 - math.exp(-(u - stop) * 4)))
    for x, y, R_ in ((-330, -6, 312), (330, 10, 300)): ell(c, x + 16, y + 24, R_, R_); fill(c, (0, 0, 0, .4))
    rrect(c, -34, -46, 64, 92, 12); ink_fill(c, dk, 5); ell(c, -330, -6, 312, 312); ink_fill(c, au, 8); ell(c, -330, -6, 282, 282); ink_fill(c, shade(au, 1.16), 4); c.save(); ell(c, -330, -6, 282, 282); c.clip()
    for i in range(26): c.move_to(-640, -300 + i * 24); c.line_to(-20, -330 + i * 24); c.set_source_rgba(1, .95, .75, .10); c.set_line_width(5); c.stroke()
    c.restore(); y = -96
    for L, w in zip(lines, when): q = ease_io(seg(u, w, w + .45)); sz = 72 if len(L) < 15 else 66; script(c, L, -328.5, y + 2, sz, (1, .95, .75, .5 * q)); script(c, L, -330, y, sz, (.24, .15, .04, .95 * q)); y += 88
    script(c, date, -330, y + 24, 38, (.24, .15, .04, .7))
    ell(c, 330, 10, 300, 300); ink_fill(c, au, 8); ell(c, 330, 10, 268, 268); ink_fill(c, hexc('8e8a80'), 4)
    def wheel(x, y, R_, n, a, col): 
        c.save(); c.translate(x, y); c.rotate(a); c.new_path(); [c.line_to((R_ + (7 if i % 2 else 0)) * math.cos(math.pi * i / n), (R_ + (7 if i % 2 else 0)) * math.sin(math.pi * i / n)) for i in range(2 * n)]; n or c.arc(0, 0, R_, 0, math.tau); c.close_path(); c.new_sub_path(); c.arc_negative(0, 0, R_ * .74, math.tau, 0); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.set_source_rgba(*hexc(col)); c.fill_preserve(); c.set_source_rgba(*INK); c.set_line_width(3); c.stroke(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
        for j in range(4): c.save(); c.rotate(j * math.pi / 2); c.rectangle(-5, 0, 10, R_ * .78); ink_fill(c, hexc(col), 2.4); c.restore()
        ell(c, 0, 0, R_ * .17, R_ * .17); ink_fill(c, hexc('a23a44'), 3); c.restore()
    st = math.floor(run * 5) / 5 + min(1, (run * 5 % 1) * 4) / 5; wheel(250, -70, 96, 30, st * .5, 'c9a24a'); wheel(404, -100, 62, 22, -st * .9, 'b8903c'); wheel(300, 106, 74, 24, -st * .7, 'c9a24a'); wheel(440, 66, 84, 0, 1.5 * math.sin(run * 15.7) * (1 if stop is None or u < stop else math.exp(-(u - stop) * 3)), 'd9bb6a'); c.restore(); _lamp(c, 760, 340, 1060, 1.0, (.34, .32, .40))
def ins_envelope(c, u, t, name='A. N. Other', skin='e3b493', sleeve='3a3f4a', skin2='e8c0a0', sleeve2='4a5a44', give=(1.2, 1.8)):
    """an old envelope goes from one hand to another."""
    c.set_source_rgb(.10, .11, .16); c.paint(); [(ell(c, 300 + i * 420, 260 + 60 * (i % 2), 150, 150), fill(c, (1, .8, .5, .05 + .02 * (i % 3)))) for i in range(5)]; k = ease_io(seg(u, *give)); x, y = lerp(880, 1010, k), 560 + 4 * math.sin(t * 2); c.save(); c.translate(x, y); c.rotate(-.06 + .05 * k); 
    hand_back = lambda sg, sk, sl, off: (_chain(c, [((sg * 980, 250 + off), 260), ((sg * 510, 62 + off), 184)], hexc(sl), 2.4), _band(c, np.array([sg * 418., 36. + off]), np.array([-sg, -.1]), 200, 56, 'dcd6c6'), hand11(c, (sg * 404, 30 + off), (sg * 620, 60 + off), -sg, 6.2, 'pinch', hexc(sk)))
    if k < .98: hand_back(-1, skin, sleeve, 20)
    c.rectangle(-330 + 10, -190 + 14, 660, 400); fill(c, (0, 0, 0, .35)); c.rectangle(-330, -190, 660, 400); ink_fill(c, hexc('d9c596'), 6); r = random.Random(3); [(ell(c, r.uniform(-300, 300), r.uniform(-170, 190), r.uniform(8, 60), r.uniform(6, 34)), fill(c, (.62, .48, .25, .10))) for _ in range(22)]; c.move_to(-60, -190); c.line_to(-40, 210); c.set_source_rgba(.45, .34, .18, .35); c.set_line_width(3); c.stroke(); script(c, name, -20, 34, 104, (.17, .15, .28, .9)); c.move_to(-210, 66); c.curve_to(-60, 58, 80, 74, 220, 60); c.set_source_rgba(.17, .15, .28, .6); c.set_line_width(3); c.stroke()
    q = ease_io(seg(u, give[0] - .5, give[0])); 
    if q > 0: c.save(); c.translate((1 - q) * 620, (1 - q) * 120); hand_back(1, skin2, sleeve2, 40); c.restore()
    c.restore(); _lamp(c, 900, 380, 1050, 1.0, (.46, .46, .56))
def ins_glove(c, u, t, shake=(.5, 1.0), close=None):
    """the hand of the Sovereign. It has never trembled before."""
    g = cairo.LinearGradient(0, 0, W, 0); g.add_color_stop_rgb(0, .05, .05, .09); g.add_color_stop_rgb(.75, .30, .36, .55); g.add_color_stop_rgb(1, .46, .52, .74); c.set_source(g); c.paint(); [(c.rectangle(1180 + 210 * i, 0, 22, H), fill(c, (.08, .09, .14, .8))) for i in range(4)]; k = seg(u, *shake) * (1 if close is None else 1 - .75 * seg(u, close, close + .3)); dx, dy = k * (7 * math.sin(t * 47) + 4 * math.sin(t * 71)), k * (5 * math.sin(t * 53 + 1)); z = 1 + .03 * u; c.save(); c.translate(960, 540); c.scale(z, z); c.translate(-960, -540)
    c.move_to(330, -20); c.curve_to(420, 300, 430, 760, 380, 1120); c.line_to(-20, 1120); c.line_to(-20, -20); c.close_path(); ink_fill(c, hexc('12131b'), 8)
    def arm(q): h_ = np.array([990 + dx, 560 + dy]); _chain(q, [((700, -260), 330), ((880 + dx * .2, 220 + dy * .2), 270), ((955 + dx * .6, 430 + dy * .6), 200)], hexc('1b1c26'), 2.6); _band(q, np.array([975 + dx * .9, 512 + dy]), np.array([.22, 1.0]), 196, 60, '34353f'); hand11(q, tuple(h_), (940 + dx * .5, 330), 1, 7.2, 'fist' if close is not None and u > close else 'relax', hexc('2a2a33'))
    engine5.actor(c, arm, rim=dict(dir=(1, -.3), col=(.72, .82, 1), k=.9, w=9)); c.restore(); apply_light(c, lightmap([(1500, 420, 1100, (.7, .8, 1), .9)], (.55, .57, .72))); engine5.flush_rims(c)

# ================================================================== 8. part of a building comes down
_sp = {}
def _puff(i):
    """a soft lump of dust, drawn once."""
    if i not in _sp:
        r = np.random.default_rng(40 + i); a = np.zeros((256, 256), np.float32)
        for _ in range(26): an, d = r.uniform(0, 6.28), r.uniform(0, 62); cv2.circle(a, (int(128 + d * math.cos(an)), int(128 + d * .8 * math.sin(an))), int(r.uniform(14, 38)), float(r.uniform(.5, 1)), -1)
        a = cv2.GaussianBlur(a, (0, 0), 9); a = np.clip(a * .95, 0, 1); S = cairo.ImageSurface(cairo.FORMAT_A8, 256, 256); b = np.ndarray((256, S.get_stride()), np.uint8, S.get_data()); b[:, :256] = (a * 255).astype(np.uint8); S.mark_dirty(); _sp[i] = S
    return _sp[i]
def cloud(c, x, y, size, a, i=0, col=(.52, .49, .47), rot=0.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(size / 128, size / 128 * .8); c.set_source_rgba(*col, a); c.mask_surface(_puff(i % 5), -128, -128); c.restore()
def _timber(c, L, w, col='4a3424', seed=1):
    """a heavy beam lying along x, centred, with one splintered end."""
    r = random.Random(seed); k = hexc(col); c.new_path(); c.move_to(-L / 2, -w / 2); c.line_to(L / 2, -w / 2); [c.line_to(L / 2 + (34 if j % 2 else -14) * r.uniform(.5, 1), -w / 2 + w * (j + .5) / 5) for j in range(5)]; c.line_to(L / 2, w / 2); c.line_to(-L / 2, w / 2); c.close_path(); ink_fill(c, k, 6)
    c.rectangle(-L / 2 + 3, -w / 2 + 3, L - 8, w * .26); fill(c, shade(k, 1.35))
    for j in range(7): x = r.uniform(-L / 2, L / 2 - 90); y = r.uniform(-w * .1, w * .4); c.move_to(x, y); c.line_to(x + r.uniform(40, 120), y + 2); c.set_source_rgba(*shade(k, .55)[:3], .8); c.set_line_width(2.4); c.stroke()
_lo = {}
def storey_below(c, G, x0=-700, x1=2900, deep=900):
    """the floor under the floor: a brick passage with cell doors, pipes and a stone floor, all in the dark."""
    key = (G, x0, x1, deep)
    if key not in _lo:
        w, h = int(x1 - x0), int(deep + 260); S = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); q = cairo.Context(S); q.translate(-x0, -(G - 40)); r = random.Random(8); k = hexc('3b3f58'); g = cairo.LinearGradient(0, G, 0, G + deep); g.add_color_stop_rgba(0, *hexc('2a2d42')); g.add_color_stop_rgba(.5, *hexc('363a54')); g.add_color_stop_rgba(1, *hexc('2a2d42')); q.set_source(g); q.paint()
        for j in range(int(deep / 34)):
            for i in range(int(w / 84) + 1):
                if r.random() < .22: rrect(q, x0 + i * 84 + (j % 2) * 42, G + 60 + j * 34, 78, 29, 3); fill(q, shade(k, r.uniform(.82, 1.16)))
        for i in range(8):                                                            # arches with barred doors
            a = x0 + 160 + i * 440; b = G + deep - 20; q.new_path(); q.move_to(a, b); q.line_to(a, b - 360); q.curve_to(a, b - 500, a + 220, b - 500, a + 220, b - 360); q.line_to(a + 220, b); q.close_path(); q.set_source_rgba(*hexc('0e0f18')); q.fill_preserve(); q.set_source_rgba(*INK); q.set_line_width(20); q.stroke_preserve(); q.set_source_rgba(*hexc('4b5070')); q.set_line_width(12); q.stroke()
            for u in range(1, 6): q.rectangle(a + u * 36.6 - 4, b - 440, 8, 440); ink_fill(q, hexc('565c7a'), 2)
            for v in (330, 170): q.rectangle(a, b - v, 220, 12); ink_fill(q, hexc('565c7a'), 2)
        for y, th in ((G + 150, 20), (G + 186, 11)): q.rectangle(x0, y, w, th); ink_fill(q, hexc('454a66'), 4); [(q.rectangle(x0 + i * 260, y - 5, 16, th + 10), ink_fill(q, hexc('50567a'), 3)) for i in range(int(w / 260) + 1)]
        q.rectangle(x0, G + deep - 20, w, 300); ink_fill(q, hexc('232538'), 8); [(q.move_to(x0 + i * 150, G + deep - 20), q.line_to(x0 + i * 150 - 50, G + deep + 300)) for i in range(int(w / 150) + 2)]; q.set_source_rgba(*INK[:3], .6); q.set_line_width(3); q.stroke(); S.flush(); _lo[key] = S
    c.set_source_surface(_lo[key], x0, G - 40); c.paint(); g = cairo.LinearGradient(0, G, 0, G + 210); g.add_color_stop_rgba(0, .02, .02, .05, .85); g.add_color_stop_rgba(1, .02, .02, .05, 0); c.rectangle(x0, G, x1 - x0, 210); c.set_source(g); c.fill()
def _rot(x, y, a): return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
class Collapse:
    """A roof beam comes through, the wall behind crumbles from the top, and the floor between x0 and x1 goes slab by slab.
    slabs = [(first board, last board, time, side)]: a slab first tips about its side (-1 left, 1 right), then breaks in two and falls to the storey below.
    wall = (xa, xb, ya, yb, t0, t1): where the wall opens and when; late = (x, time): what lies left of x only goes at that time."""
    def __init__(self, x0, x1, G, n, slabs, wall, hit, beam=1800, late=(0, 0), deep=900, seed=5, col='6a4a30'):
        self.x0, self.x1, self.G, self.n, self.w, self.slabs, self.deep, self.col, self.hit, self.bx = x0, x1, G, n, (x1 - x0) / n, slabs, deep, col, hit, beam; r = random.Random(seed); xa, xb, ya, yb, t0, t1 = wall; nx, ny = 9, 11; self.P = []; self.t0 = t0
        V = {(i, j): (lerp(xa, xb, i / nx) + (r.uniform(-30, 30) if i < nx else r.uniform(-34, 0)), lerp(ya, yb, j / ny) + r.uniform(-26, 26)) for i in range(nx + 1) for j in range(ny + 1)}
        for j in range(ny):
            half = .50 - .24 * (j / (ny - 1)) ** 1.5
            for i in range(nx):
                u = (i + .5) / nx
                if abs(u - .54) > half + r.uniform(-.05, .05): continue
                q = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]; m = []
                for k_ in range(4): a, b = q[k_], q[(k_ + 1) % 4]; rr = random.Random(hash((round(min(a[0], b[0]), 2), round(min(a[1], b[1]), 2)))); o = rr.uniform(-10, 10); h_ = abs(a[0] - b[0]) > abs(a[1] - b[1]); m += [a, ((a[0] + b[0]) / 2 + (0 if h_ else o), (a[1] + b[1]) / 2 + (o if h_ else 0))]
                cx, cy = sum(a for a, _ in q) / 4, sum(b for _, b in q) / 4; T = lerp(t0, t1, clamp((j / ny) * .75 + abs(u - .6) * .7)) + r.uniform(-.08, .08); T = late[1] + r.uniform(0, .55) + .5 * j / ny if cx < late[0] else T
                self.P.append(dict(q=m, c=(cx, cy), T=T, vx=r.uniform(-70, 70), va=r.uniform(-1.7, 1.7), y1=G + deep - 40 - r.uniform(0, 190) * max(.1, 1 - abs(u - .5) * 1.9), g=r.uniform(820, 1060)))
        self.P.sort(key=lambda p: p['T']); self.seed = seed
        self.D = [(p['T'] + .05, *p['c'], 150, .34) for p in self.P[::2]] + [(p['T'] + .62, p['c'][0], G + 10, 200, .42) for p in self.P[::3]] + [(hit + .02, beam + k_ * 60, G - 40, 190, .6) for k_ in (-1, 0, 1)]
        for a, b, T, _ in slabs: self.D += [(T + .05 + .03 * (k_ % 3), x0 + (a + (b + 1 - a) * k_ / 4) * self.w, G, 150, .5) for k_ in range(5)] + [(T + .95, x0 + (a + b + 1) / 2 * self.w + k_ * 110, G + deep - 60, 300, .6) for k_ in (-1, 0, 1)] + [(T + 1.3, x0 + (a + b + 1) / 2 * self.w, G + 120, 300, .34)]
        self.D = [(t, x + r.uniform(-30, 30), y, s, a, r.randrange(5), r.uniform(-.5, .5), r.uniform(-1, 1)) for t, x, y, s, a in self.D]
    # -- the floor
    def slab_of(self, x):
        i = int((x - self.x0) // self.w); return next((s for s in self.slabs if s[0] <= i <= s[1]), None) if x >= self.x0 and i < self.n else None
    def state(self, s, t):
        """(x, y, angle, phase, time since it broke loose) of a slab; phase 0 = lies, 1 = tips, 2 = falls."""
        a, b, T, sd = s; L = (b + 1 - a) * self.w; cx = self.x0 + a * self.w + L / 2; u = t - T; h, A = .34, .36
        if u < 0: k = clamp(1 + u / .5); return cx, self.G + 3 * math.sin(u * 70) * k, .008 * math.sin(u * 61) * k - sd * .012 * k, 0, 0
        ang = -sd * A * (min(u, h) / h) ** 2; px = cx + sd * L / 2; ox, oy = _rot(-sd * L / 2, 0, ang); x, y = px + ox, self.G + oy
        if u < h: return x, y, ang, 1, 0
        v = u - h; vy = A / h * L * .8; v1 = (-vy + math.sqrt(vy * vy + 4 * 1000 * (self.deep - 70 - oy))) / 2000; v = min(v, v1); return x - sd * 50 * v, y + vy * v + 1000 * v * v, ang - sd * .55 * v, 2, v
    def carry(self, c, x, t):
        """moves the drawing along with the slab under x: for a chair that stands on it. False = it lies still."""
        s = self.slab_of(x)
        if not s or t < s[2] - .5: return False
        X, Y, a, ph, v = self.state(s, t); cx = self.x0 + (s[0] + s[1] + 1) / 2 * self.w; c.translate(X, Y); c.rotate(a + .5 * v * (1 if x > cx else -1)); c.translate(-cx, -self.G - (30 * v)); return True
    def _piece(self, c, i0, i1, jl, jr, cut):
        k = hexc(self.col); r = random.Random(i0 * 9 + 2); w = self.w; L = (i1 - i0) * w; e = lambda s_, q: s_ * q * r.uniform(.3, 1); c.rectangle(-L / 2 + 10 * jl, 30, L - 10 * (jl + jr), 44)
        ink_fill(c, hexc('2a2026'), 4)
        if cut: [(c.rectangle(-L / 2 + 20 + j * 62, 40, 26, 46), ink_fill(c, hexc('3c2b22'), 4)) for j in range(int((L - 20) // 62))]
        for i in range(i0, i1):
            x = -L / 2 + (i - i0) * w; a = e(-26, jl) if i == i0 else 0; b = e(26, jr) if i == i1 - 1 else 0; c.move_to(x + a, -46); c.line_to(x + w + b, -46); c.line_to(x + w - b * .5, -30); c.line_to(x + w + b * .9, -14); c.line_to(x + w, 0); c.line_to(x, 0); c.line_to(x + a * .8, -16); c.line_to(x - a * .4, -32); c.close_path(); ink_fill(c, shade(k, 1.0 + .10 * ((i * 37) % 5 - 2) / 2), 4)
            for q in (.25, .6): c.move_to(x + w * q, -41); c.line_to(x + w * q + 5, -6); c.set_source_rgba(*shade(k, .62)[:3], .6); c.set_line_width(2); c.stroke()
        c.rectangle(-L / 2, 0, L, 30); ink_fill(c, shade(k, .58), 4)
    def floor(self, c, t):
        for s in sorted(self.slabs, key=lambda s: s[2]):
            X, Y, a, ph, v = self.state(s, t); i0, i1 = s[0], s[1] + 1; m = (i0 + i1 + 1) // 2
            if ph < 2 or m >= i1: c.save(); c.translate(X, Y); c.rotate(a); self._piece(c, i0, i1, ph > 0 and s[3] > 0, ph > 0 and s[3] < 0, ph > 0); c.restore()
            else:
                for p, q, sg in ((i0, m, -1), (m, i1, 1)): c.save(); c.translate(X, Y); c.rotate(a + .5 * v * sg); c.translate(((p + q) / 2 - (i0 + i1) / 2) * self.w + 26 * v * sg, 30 * v * sg); self._piece(c, p, q, 1, 1, 1); c.restore()
            u = t - s[2]
            if -1.3 < u < 0:                                                         # cracks run over the boards before they go
                r = random.Random(i0 + 3); g = seg(u, -1.3, -.1); xs = self.x0 + (i0 if s[3] > 0 else i1) * self.w
                for j in range(4):
                    x, y = xs, self.G - 42 + j * 9; c.move_to(x, y)
                    for _ in range(int(1 + 7 * g)): x += -s[3] * -1 * r.uniform(-26, -4) if s[3] < 0 else r.uniform(4, 26); y += r.uniform(-9, 10); c.line_to(x, max(self.G - 44, min(self.G + 24, y)))
                c.set_source_rgba(*INK[:3], .9); c.set_line_width(3.4); c.stroke()
    # -- the wall
    def _path(self, c, p): c.new_path(); [c.line_to(*q) for q in p['q']]; c.close_path()
    def wall_hole(self, c, t, surf, x0, y0):
        """draws the wall without what has come loose: call in place of painting the whole wall."""
        if t < self.t0 - 1.0: c.set_source_surface(surf, x0, y0); c.paint(); return
        gone = [p for p in self.P if t >= p['T']]; c.push_group(); c.set_source_surface(surf, x0, y0); c.paint()
        if gone:
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.push_group(); [(self._path(c, p), c.set_source_rgba(1, 1, 1, 1), c.fill_preserve(), c.set_line_width(2), c.stroke()) for p in gone]; M = c.pop_group()
            c.save(); c.set_operator(cairo.OPERATOR_ATOP); [(self._path(c, p), c.set_source_rgba(*INK), c.set_line_width(44), c.stroke()) for p in gone]; [(self._path(c, p), c.set_source_rgba(*hexc('7a5044')), c.set_line_width(34), c.stroke()) for p in gone]
            [(self._path(c, p), c.set_source_rgba(*hexc('a88f7c')), c.set_line_width(34), c.set_dash([5, 21]), c.stroke()) for p in gone]; c.set_dash([]); c.restore(); c.save(); c.set_operator(cairo.OPERATOR_DEST_OUT); c.set_source(M); c.paint(); c.restore()
        g = seg(t, self.t0 - 1.0, self.t0 + .3); c.save(); c.set_operator(cairo.OPERATOR_ATOP)                 # cracks in what still stands
        for p in self.P:
            if t < p['T'] and p['T'] - t < .3 + .9 * g: self._path(c, p); c.set_source_rgba(*INK[:3], .85); c.set_line_width(4.5); c.stroke()
        c.restore(); c.pop_group_to_source(); c.paint()
    def rubble(self, c, t, surf, x0, y0):
        """the pieces of wall on their way down, and the heap they make."""
        for p in self.P:
            u = t - p['T']
            if u < 0: continue
            cx, cy = p['c']; v = u; y = cy + 40 * v + p['g'] * v * v; yr = p['y1']
            if y > yr: v = (-40 + math.sqrt(1600 + 4 * p['g'] * (yr - cy))) / (2 * p['g']); y = yr
            a = p['va'] * v * min(1, v * 3); c.save(); c.translate(cx + p['vx'] * v, y); c.rotate(a); z = 1 + .16 * v; c.scale(z, z); c.translate(-cx, -cy); c.save(); c.translate(5, 9); self._path(c, p); ink_fill(c, hexc('55382f'), 5); c.restore(); self._path(c, p); c.save(); c.clip_preserve(); c.set_source_surface(surf, x0, y0); c.paint(); c.restore(); c.set_source_rgba(*INK); c.set_line_width(6); c.stroke(); c.restore()
    def beam(self, c, t):
        u = t - self.hit
        if u < -.75: return
        if u < 0: x, y, a = self.bx - 120 + 90 * (1 + u), self.G - 300 - 1250 * (1 - (1 + u) ** 2) - 0, 1.18 - .25 * u
        else: k = min(1, u / .75) ** 1.7; x, y, a = lerp(self.bx - 30, self.bx - 40, k), lerp(self.G - 300, self.G + 330, k), lerp(1.18, 1.32, k)
        c.save(); c.translate(x, y); c.rotate(a + math.pi * 0); _timber(c, 620, 46, seed=4); c.restore()
    # -- dust, splinters, crumbs
    def dusty(self, c, t, front=False):
        for i, (T, x, y, s, a, k, ro, dx) in enumerate(self.D):
            u = t - T
            if (i % 3 == 0) != front or not 0 <= u < 2.8: continue
            e = 1 - math.exp(-u * 2.6); al = a * min(1, u / .10) * (1 - u / 2.8) ** 1.3 * (.55 if front else 1); cloud(c, x + dx * 130 * e, y - 46 * e - 20 * u, s * (.35 + .95 * e), al, k, rot=ro + .2 * u)
    def chips(self, c, t, wall=False):
        r0 = random.Random(77); k = shade(hexc(self.col), 1.15)
        for s in () if wall else self.slabs:
            u = t - s[2]
            for j in range(26):
                r = random.Random(s[0] * 90 + j); x = self.x0 + lerp(s[0], s[1] + 1, r.random()) * self.w; vx, vy, sz = r.uniform(-280, 280), r.uniform(-560, -80), r.uniform(6, 24)
                if 0 <= u < 1.6: c.save(); c.translate(x + vx * u, self.G - 20 + vy * u + 950 * u * u); c.rotate(r.uniform(0, 6) + u * r.uniform(-9, 9)); poly(c, [(-sz, -3), (sz, -1), (sz * .7, 3), (-sz * .8, 2.4)]); ink_fill(c, k, 1.8); c.restore()
        if not wall: return
        for p in self.P:
            r = random.Random(int(p['c'][0] * 7 + p['c'][1]))
            for j in range(4):
                u = t - p['T'] - r.uniform(-.25, .5); x = p['c'][0] + r.uniform(-50, 50); vx = r.uniform(-90, 90); sz = r.uniform(4, 11)
                if 0 <= u < 1.3: c.save(); c.translate(x + vx * u, p['c'][1] + 950 * u * u); c.rotate(u * r.uniform(-8, 8)); c.rectangle(-sz, -sz * .6, 2 * sz, sz * 1.2); ink_fill(c, hexc('7a5044') if j % 2 else hexc('77756a'), 2.2); c.restore()
        last = max(s[2] for s in self.slabs)
        for j in range(26):                                                          # crumbs that go on trickling from the broken edges
            T = last + .6 + j * .33 + r0.uniform(0, .2); u = t - T; p = self.P[r0.randrange(len(self.P))]; x, y = p['c']
            if 0 <= u < 1.4: c.rectangle(x, max(y, -200) + 900 * u * u, 8, 7); ink_fill(c, hexc('77756a'), 2)
def skyline(c, G, x0, x1):
    """roofs of a bombed city a long way off, for what a hole in a wall opens onto."""
    r = random.Random(21); x = x0; c.save(); c.rectangle(x0, -900, x1 - x0, 900 + G); c.clip()
    for lay, (cc, hh) in enumerate((('3a4468', 400), ('262c48', 300))):
        x = x0 - 40
        while x < x1:
            w = r.uniform(50, 130); h = hh + r.uniform(-80, 80); b = G - h; p = r.random(); c.new_path(); c.move_to(x, G)
            if p < .35: [c.line_to(*q) for q in ((x, b + 50), (x + w / 2, b), (x + w, b + 50))]
            elif p < .6: [c.line_to(*q) for q in ((x, b), (x + w * .3, b + 12), (x + w * .45, b + 60), (x + w * .7, b + 70), (x + w, b + 110))]
            else: [c.line_to(*q) for q in ((x, b), (x + w * .2, b), (x + w * .2, b - 34), (x + w * .36, b - 34), (x + w * .36, b), (x + w, b))]
            c.line_to(x + w, G); c.close_path(); fill(c, hexc(cc)); x += w - 2
    c.restore()
_sh = {}
def shaft(c, pts, k, col=(.62, .72, 1), soft=46):
    """moonlight falling through a hole: a soft-edged patch of light that fades on its way down."""
    key = tuple(pts)
    if key not in _sh:
        X = [p[0] for p in pts]; Y = [p[1] for p in pts]; x0, y0 = min(X) - 200, min(Y); w, h = int((max(X) + 200 - x0) / 4), int((max(Y) - y0) / 4); a = np.zeros((h + 60, w), np.float32); cv2.fillPoly(a, [np.array([((x - x0) / 4, (y - y0) / 4 + (30 if y > y0 else 0)) for x, y in pts], np.int32)], 1.0); a = cv2.GaussianBlur(a, (0, 0), soft / 4) if soft else a; a = a[:h] * np.linspace(1, .25, h)[:, None]; S = cairo.ImageSurface(cairo.FORMAT_A8, w, h); b = np.ndarray((h, S.get_stride()), np.uint8, S.get_data()); b[:, :w] = np.clip(a * 255, 0, 255).astype(np.uint8); S.mark_dirty(); _sh[key] = (S, x0, y0)
    S, x0, y0 = _sh[key]; c.save(); c.translate(x0, y0); c.scale(4, 4); c.set_source_rgba(*col, k); c.mask_surface(S, 0, 0); c.restore()
FACES['fear'] = dict(lid=0, brow=1.1, furrow=.9, sad=1.0, wide=.9, teeth=.55, shout=0, shut=0)
FACES['plead'] = dict(lid=.06, brow=.5, furrow=1.0, sad=1.0, wide=.5, teeth=0, shout=.22, shut=0)
def soiled(c, draw, spots, k, col=(.66, .63, .58)):
    """draws people with draw(c) and leaves dust and soot on them: spots = [(x, y, size)], k = how much. Nothing falls outside the figures."""
    if k <= .01: return draw(c)
    c.push_group(); r = draw(c); c.set_operator(cairo.OPERATOR_ATOP)
    for i, (x, y, s_) in enumerate(spots):
        q = random.Random(i * 31 + 5)
        for j in range(7):
            a, b, z = q.uniform(-1, 1) * s_, q.uniform(-.9, 1.2) * s_, q.uniform(.22, .5) * s_; dark = j % 3 == 2; cloud(c, x + a, y + b, z, (.55 if dark else .80) * k, j % 5, (.20, .18, .18) if dark else col, q.uniform(-1, 1))
    c.set_operator(cairo.OPERATOR_OVER); c.pop_group_to_source(); c.paint(); return r
_DC = {}
def dusted(who, k, col='8f8980'):
    """k = 0 clean .. 1 grey all over: cloth, hat and hair lose their colour under plaster dust."""
    sp = CAST3[who]; o = _DC.setdefault(who, {q: sp[q] for q in ('coat', 'trousers', 'hatcol', 'hair', 'scarf', 'vest', 'skin', 'band', 'shoes') if sp.get(q)}); mx = lambda a, f: ''.join(f'{int(lerp(int(a[i:i + 2], 16), int(col[i:i + 2], 16), f)):02x}' for i in (0, 2, 4))
    for q, v in o.items(): sp[q] = mx(v, k * (.16 if q == 'skin' else .55 if q in ('hatcol', 'trousers', 'shoes', 'band') else .42))
