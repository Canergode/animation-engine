"""Engine v3 — 'toon noir': thick boiling ink lines, flat colour + one cel tone,
long adult proportions, dot-pupil eyes, hat-brim shadow, inked backgrounds."""
import math, random, cairo
import numpy as np
from engine import *

INK = (0.06, 0.05, 0.07, 1)
PROP_HOOK = {}
OW = 4.2                      # outline width at scale 1
SHADOW = (0.16, 0.10, 0.28, 0.32)  # cel shadow (multiplied-ish purple)

CAST3 = {
    'jake':  dict(skin='e9c3a2', hair='2a1e18', coat='8a7d66', trousers='2f2e36', shoes='1c1a1a', scarf='7a1f24',
                  hat='fedora', hatcol='26232b', band='6a1a1e', brow='241a14', height=1.0, build=1.0, jaw='square', stubble=True, iris='5a7088', tired=True),
    'david': dict(coatlen=0.55, flare=0.85, skin='dcb28e', hair='7a5236', coat='5d4a38', trousers='3a3a42', shoes='241c18', scarf=None, vest='8a6a3a',
                  hat='cap', hatcol='55524a', brow='5a3d28', height=0.9, build=1.08, jaw='round', glasses=True, iris='6a4a2a'),
    'bobby': dict(coatlen=1.05, skin='e2bc9c', hair='3b2a20', coat='1f2638', trousers='1f2638', shoes='111111', scarf=None,
                  hat='helmet', hatcol='161b28', brow='3b2a20', buttons='c9b26a', height=1.02, build=1.05, jaw='square', iris='4a4a4a'),
}
DIMS3 = dict(thigh=126, shin=126, torso=170, neck=4, uarm=100, farm=94)

# ------------------------------------------------------------------ line boil
_BOIL = {'k': 0}
def boil_seed(t, fps=6):
    _BOIL['k'] = int(t * fps)
def jit(p, amt=0.35, key=0):
    r = random.Random(_BOIL['k'] * 7919 + key * 104729)
    return (p[0] + r.uniform(-amt, amt), p[1] + r.uniform(-amt, amt))

def ink_fill(c, col, w):
    c.set_source_rgba(*col); c.fill_preserve()
    c.set_source_rgba(*INK); c.set_line_width(w); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()

def noodle(c, pts, w, col, s, shade_side=None):
    """smooth limb through joints, single thick outline, round ends."""
    pts = list(pts)
    def path():
        c.move_to(*pts[0])
        if len(pts) == 3:
            m1 = ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
            m2 = ((pts[1][0] + pts[2][0]) / 2, (pts[1][1] + pts[2][1]) / 2)
            c.line_to(*m1); c.curve_to(pts[1][0], pts[1][1], pts[1][0], pts[1][1], *m2); c.line_to(*pts[2])
        else:
            for p in pts[1:]: c.line_to(*p)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    path(); c.set_source_rgba(*INK); c.set_line_width(w + 2 * OW * s); c.stroke()
    path(); c.set_source_rgba(*col); c.set_line_width(w); c.stroke()
    if shade_side:
        path(); c.set_source_rgba(*SHADOW); c.set_line_width(w * 0.42); c.stroke()

def fk3(x, ground, d, pose, s):
    D = {k: v * s for k, v in DIMS3.items()}
    def go(p, ang, L, up=False):
        return (p[0] + d * math.sin(ang) * L, p[1] + (-math.cos(ang) if up else math.cos(ang)) * L)
    J = {'hip': (x, 0.0)}
    for side in ('n', 'f'):
        th = pose['th_' + side]; sh = pose['sh_' + side]
        knee = go(J['hip'], th, D['thigh']); ank = go(knee, th + sh, D['shin'])
        J['knee_' + side] = knee; J['ank_' + side] = ank
    dy = ground - (max(J['ank_n'][1], J['ank_f'][1]) + 12 * s)
    for k in list(J): J[k] = (J[k][0], J[k][1] + dy)
    ta = pose['torso']
    J['neck'] = go(J['hip'], ta, D['torso'], up=True)
    J['shoulder'] = go(J['neck'], ta, 20 * s)
    for side in ('n', 'f'):
        ua = ta + pose['ua_' + side]; la = ua + pose['la_' + side]
        elb = go(J['shoulder'], ua, D['uarm']); J['elb_' + side] = elb; J['hand_' + side] = go(elb, la, D['farm'])
    J['head_ang'] = ta + pose.get('neck', 0)
    J['head'] = go(J['neck'], J['head_ang'], D['neck'] + 68 * s, up=True)
    return J

# ------------------------------------------------------------------ hands
def toon_hand(c, wrist, elbow, d, s, kind, col):
    ang = math.atan2(wrist[1] - elbow[1], wrist[0] - elbow[0])
    c.save(); c.translate(*wrist); c.rotate(ang); c.scale(s, s * d)
    w = OW
    if kind == 'fist':
        ell(c, 12, 0, 17, 15); ink_fill(c, col, w)
        for k in range(3):
            c.move_to(20, -8 + k * 7); c.line_to(27, -8 + k * 7); c.set_source_rgba(*INK); c.set_line_width(2.2); c.stroke()
    else:
        fingers = [(-0.45, 30), (-0.12, 34), (0.2, 31)] if kind == 'relax' else [(0.0, 44), (0.55, 18), (0.9, 16)]
        if kind == 'open': fingers = [(-0.55, 32), (-0.18, 36), (0.2, 34)]
        for a, L in fingers:
            c.move_to(10, 0); c.line_to(10 + L * math.cos(a), L * math.sin(a))
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*INK); c.set_line_width(11 + 2 * w); c.stroke()
        for a, L in fingers:
            c.move_to(10, 0); c.line_to(10 + L * math.cos(a), L * math.sin(a)); c.set_source_rgba(*col); c.set_line_width(11); c.stroke()
        ell(c, 8, 0, 15, 14); ink_fill(c, col, w)
        c.move_to(6, -10); c.line_to(14, -24); c.set_source_rgba(*INK); c.set_line_width(11 + 2 * w); c.stroke()
        c.move_to(6, -10); c.line_to(14, -24); c.set_source_rgba(*col); c.set_line_width(11); c.stroke()
        ell(c, 8, 0, 13, 12); fill(c, col)
    c.restore()

# ------------------------------------------------------------------ head
EXPR = {
    'neutral': {}, 'grim': dict(lid=0.3, furrow=0.4, mouth='grim'),
    'suspicious': dict(lid=0.42, brow_l=-0.5, brow_r=0.6, mouth='side'),
    'angry': dict(lid=0.28, furrow=1.0, brow=-0.5, mouth='frown'),
    'surprised': dict(lid=0.0, brow=1.2, wide=1.0, mouth='o'),
    'worried': dict(lid=0.15, sad=1.0, brow=0.3, mouth='frown'),
    'smirk': dict(lid=0.32, brow_r=0.5, mouth='smirk'),
    'thinking': dict(look=(0.5, -0.7), lid=0.2, brow_l=0.5, furrow=0.3, mouth='side'),
    'sad': dict(lid=0.4, sad=0.9, mouth='frown', look=(0.2, 0.6)),
}
EYE_HOOK = {}
MOUTH_HOOK = {}    # 'fn'(c, mx, my, d, s, spec, ex) -> True when it has drawn the mouth
HEAD_LOG = None    # a list collects (hat colour, x, y, radius, view, alpha) of every head in picture coordinates, for the automatic checks
FOLD_HOOK = {}
ARM_HOOK = {}      # 'limb'(c, sh, elb, hand, w, col, s, d, near) draws a sleeve; ex wr_n / wr_f turn the hand at the wrist
def _bent(elb, hand, a, d):
    x, y = elb[0] - hand[0], elb[1] - hand[1]; a *= -d; return (hand[0] + x * math.cos(a) - y * math.sin(a), hand[1] + x * math.sin(a) + y * math.cos(a))

def toon_head(c, J, d, s, spec, ex, t):
    ex = {**EXPR.get(ex.get('expr', 'neutral'), {}), **{k: v for k, v in ex.items() if k != 'expr'}}
    hx, hy = J['head']
    if HEAD_LOG is not None: HEAD_LOG.append((spec.get('who', spec['coat'] + spec['hair'] + spec['skin']), *c.user_to_device(hx, hy), c.user_to_device_distance(0, 74 * s)[1], ex.get('view', 'side'), id(c.get_target())))
    skin = hexc(spec['skin']); ink_w = OW * s
    rx, ry = 60 * s, 74 * s
    tilt = J['head_ang'] * 0.6 + ex.get('tilt', 0)
    c.save(); c.translate(hx, hy); c.rotate(d * tilt)
    # neck
    c.rectangle(-14 * s, 40 * s, 28 * s, 36 * s); ink_fill(c, shade(skin, 0.85), ink_w)
    view = ex.get('view', 'side')
    fo = d * 9 * s if view == 'side' else 0.0   # 3/4 view: features shifted toward facing side
    if view != 'side':
        for es in (-1, 1):
            ell(c, es * rx * 1.0, 8 * s, 12 * s, 17 * s); ink_fill(c, skin, ink_w)
            c.move_to(es * rx * 1.04, 0); c.curve_to(es * rx * 1.12, 6 * s, es * rx * 1.1, 14 * s, es * rx * 1.0, 18 * s)
            c.set_source_rgba(*INK[:3], 0.6); c.set_line_width(ink_w * 0.5); c.stroke()
    # head shape
    def head_path():
        if spec.get('jaw') == 'square':
            c.move_to(-rx, -ry * 0.25)
            c.curve_to(-rx, -ry * 1.05, rx, -ry * 1.05, rx, -ry * 0.25)
            c.curve_to(rx * 1.02, ry * 0.45, rx * 0.7, ry * 0.95, 0, ry)
            c.curve_to(-rx * 0.7, ry * 0.95, -rx * 1.02, ry * 0.45, -rx, -ry * 0.25)
        else:
            ell(c, 0, 0, rx * 1.02, ry * 0.97)
    if spec.get('bun'):
        bx_ = -d * rx * 0.92 if view == 'side' else 0
        ell(c, bx_, ry * 0.05 if view == 'side' else ry * 0.35, rx * 0.42, ry * 0.36); ink_fill(c, hexc(spec['hair']), ink_w)
    head_path(); ink_fill(c, skin, ink_w)
    # cel shade on far side + under hat
    c.save(); head_path(); c.clip()
    light = ex.get('light', -d)   # -1 = light from left
    c.move_to(light * -rx * 0.15, -ry * 1.2); c.curve_to(light * -rx * 0.45, 0, light * -rx * 0.15, ry * 0.6, light * -rx * 0.05, ry * 1.2)
    c.line_to(-light * rx * 1.4, ry * 1.2); c.line_to(-light * rx * 1.4, -ry * 1.2); c.close_path(); fill(c, SHADOW)
    hs = ex.get('hatshadow', 1.0 if spec['hat'] in ('fedora',) else 0.0)
    if hs > 0:
        c.move_to(-rx * 1.2, -ry * 1.2); c.line_to(rx * 1.2, -ry * 1.2); c.line_to(rx * 1.2, -ry * (0.12 - 0.22 * hs))
        c.curve_to(rx * 0.4, -ry * (0.02 - 0.22 * hs), -rx * 0.4, -ry * (0.02 - 0.22 * hs), -rx * 1.2, -ry * (0.12 - 0.22 * hs)); c.close_path()
        fill(c, (0.08, 0.05, 0.16, 0.42 * hs))
    c.restore()
    if view == 'side' and not spec.get('no_ears'):
        # ear on the back half of the head (3/4 profile), drawn over the skull, under hair and hat
        # simple flat ear sitting on the back edge of the skull: clean outline + one C-curl, no shading
        ex_, ey_ = -d * rx * 0.9, 9 * s
        c.save(); c.translate(ex_, ey_)
        c.move_to(d * 6 * s, -17 * s)
        c.curve_to(-d * 12 * s, -22 * s, -d * 17 * s, 2 * s, -d * 9 * s, 13 * s)
        c.curve_to(-d * 4 * s, 20 * s, d * 4 * s, 19 * s, d * 7 * s, 13 * s)
        c.close_path(); ink_fill(c, skin, ink_w * 0.8)
        c.move_to(d * 1 * s, -9 * s); c.curve_to(-d * 8 * s, -11 * s, -d * 10 * s, 4 * s, -d * 3 * s, 8 * s)
        c.curve_to(-d * 0 * s, 9 * s, d * 1 * s, 6 * s, -d * 1 * s, 3 * s)
        c.set_source_rgba(*INK); c.set_line_width(ink_w * 0.55); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
        c.restore()
    if view != 'back':
        if spec.get('stubble'):
            c.save(); head_path(); c.clip()
            ell(c, fo, ry * 0.62, rx * 0.8, ry * 0.42); fill(c, (0.2, 0.15, 0.2, 0.13)); c.restore()
        # ---- eyes: almond shape, small iris, heavy upper lid
        lk, lky = ex.get('look', (d * 0.4, 0.0)) if isinstance(ex.get('look'), tuple) else (ex.get('look', d * 0.4), 0.0)
        ew, eh = 12.5 * s, 8.0 * s * (1 + 0.3 * ex.get('wide', 0))
        blink_ph = ex.get('blink_ph', 0.0)
        if EYE_HOOK.get('blink'):
            lid_k = EYE_HOOK['blink'](t, blink_ph, ex.get('blink_at', ()))
            sx_, sy_ = EYE_HOOK['saccade'](t, blink_ph) if ex.get('saccade', True) else (0.0, 0.0)
            lk, lky = lk + sx_, lky + sy_
        else:
            cyc = (t + blink_ph) % 4.1
            lid_k = 1 - abs(math.cos(math.pi * cyc / 0.16)) if cyc < 0.16 else 0.0
        lid = max(ex.get('lid', 0.12), lid_k)
        iris = hexc(spec.get('iris', '4a5a6a'))
        eyes = [(-22 * s + fo, 4 * s, 1.0 if view == 'front' else (0.86 if d > 0 else 1.0)), (22 * s + fo, 4 * s, 1.0 if view == 'front' else (1.0 if d > 0 else 0.86))]
        def almond(x, y, w, h):
            c.move_to(x - w, y + h * 0.1)
            c.curve_to(x - w * 0.45, y - h * 1.3, x + w * 0.55, y - h * 1.3, x + w, y - h * 0.05)
            c.curve_to(x + w * 0.45, y + h * 1.05, x - w * 0.5, y + h * 1.05, x - w, y + h * 0.1); c.close_path()
        for side, (x0, y0, k) in zip((-1, 1), eyes):
            w, h = ew * k, eh
            almond(x0, y0, w, h); fill(c, (0.97, 0.95, 0.9, 1))
            c.save(); almond(x0, y0, w, h); c.clip()
            px = x0 + lk * w * 0.42; py = y0 + lky * h * 0.4
            ik_ = ex.get('iris_k', 1.0); ell(c, px, py, 6.2 * s * ik_, 6.2 * s * ik_); fill(c, iris)
            ell(c, px, py, 3.0 * s * ik_ * ex.get('pupil', 1.0), 3.0 * s * ik_ * ex.get('pupil', 1.0)); fill(c, INK)
            if ex.get('red'): ell(c, x0 - side * w * .9, y0 + h * .2, w * .5, h * .8); fill(c, (.85, .25, .25, .35 * ex['red']))
            ell(c, px + 1.8 * s, py - 1.8 * s, 1.3 * s, 1.3 * s); fill(c, (1, 1, 1, 0.9))
            if lid > 0.02:
                ly = y0 - h * 1.1 + 2.1 * h * lid
                c.rectangle(x0 - w - 2, y0 - h * 2, 2 * w + 4, ly - (y0 - h * 2)); fill(c, shade(skin, 0.92))
            c.restore()
            # upper lid line (heavy) + lower line (light)
            ly = y0 - h * 1.1 + 2.1 * h * lid
            if lid > 0.15:
                c.move_to(x0 - w, max(ly, y0 - h * 0.2)); c.curve_to(x0 - w * 0.3, ly - h * 0.15, x0 + w * 0.3, ly - h * 0.15, x0 + w, max(ly, y0 - h * 0.25))
            else:
                c.move_to(x0 - w, y0 + h * 0.1); c.curve_to(x0 - w * 0.45, y0 - h * 1.3, x0 + w * 0.55, y0 - h * 1.3, x0 + w, y0 - h * 0.05)
            c.set_source_rgba(*INK); c.set_line_width(ink_w * 0.95); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
            c.move_to(x0 - w * 0.7, y0 + h * 0.75); c.curve_to(x0 - w * 0.2, y0 + h * 1.05, x0 + w * 0.3, y0 + h * 1.0, x0 + w * 0.75, y0 + h * 0.6)
            c.set_source_rgba(*INK[:3], 0.55); c.set_line_width(ink_w * 0.45); c.stroke()
            if spec.get('lashes') and lid < 0.6:
                ox = x0 + side * w * 0.95; oy = max(ly, y0 - h * 0.2) if lid > 0.15 else y0 - h * 0.1
                for k in range(2):
                    c.move_to(ox - side * k * 4 * s, oy - k * 2 * s); c.line_to(ox + side * (5 - k) * s, oy - (6 + k * 2) * s)
                    c.set_source_rgba(*INK); c.set_line_width(ink_w * 0.5); c.stroke()
            if spec.get('tired'):
                c.move_to(x0 - w * 0.5, y0 + h * 1.55); c.curve_to(x0 - w * 0.1, y0 + h * 1.8, x0 + w * 0.3, y0 + h * 1.75, x0 + w * 0.6, y0 + h * 1.4)
                c.set_source_rgba(0.3, 0.15, 0.25, 0.35); c.set_line_width(ink_w * 0.4); c.stroke()
        # ---- brows (thick, tapered by two strokes)
        bcol = hexc(spec['brow'])
        br = ex.get('brow', 0.0); fur = ex.get('furrow', 0.0); sad = ex.get('sad', 0.0)
        for side, (x0, y0, k) in zip((-1, 1), eyes):
            w = ew * k
            own = ex.get('brow_l' if side < 0 else 'brow_r', 0.0)
            base = y0 - eh - 9 * s - (br + own) * 5 * s
            inner = (x0 - side * w * 0.95, base + fur * 7 * s - sad * 8 * s)
            mid = (x0 + side * w * 0.1, base - 3 * s - sad * 2 * s)
            outer = (x0 + side * w * 1.2, base + 3 * s + sad * 4 * s)
            c.move_to(*inner); c.curve_to(mid[0], mid[1], mid[0], mid[1], *outer)
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*bcol); c.set_line_width(7.0 * s); c.stroke()
            c.move_to(*inner); c.line_to(mid[0], mid[1] + 1 * s); c.set_line_width(9 * s); c.stroke()
        # ---- glasses
        if spec.get('glasses'):
            c.set_source_rgba(0.12, 0.1, 0.1, 1); c.set_line_width(3.0 * s)
            for x0, y0, k in eyes:
                rrect(c, x0 - ew * k - 6 * s, y0 - eh - 6 * s, 2 * (ew * k + 6 * s), 2 * eh + 12 * s, 7 * s); c.stroke()
            c.move_to(eyes[0][0] + ew * eyes[0][2] + 6 * s, eyes[0][1] - 2 * s); c.curve_to(eyes[0][0] + ew + 10 * s, eyes[0][1] - 7 * s, eyes[1][0] - ew - 10 * s, eyes[1][1] - 7 * s, eyes[1][0] - ew * eyes[1][2] - 6 * s, eyes[1][1] - 2 * s); c.stroke()
            for x0, y0, k in eyes:
                c.move_to(x0 - ew * k * 0.4, y0 - eh * 0.7); c.line_to(x0 - ew * k * 0.05, y0 - eh * 0.2); c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(2 * s); c.stroke()
        # ---- nose
        nx = fo + d * (6 * s if view == 'side' else 1 * s)
        c.move_to(nx - d * 1 * s, 6 * s); c.curve_to(nx + d * 11 * s, 18 * s, nx + d * 9 * s, 27 * s, nx - d * 4 * s, 25 * s)
        c.set_source_rgba(*INK); c.set_line_width(ink_w * 0.75); c.stroke()
        # ---- mouth
        talk = ex.get('talk', 0.0); mood = ex.get('mouth', 'flat'); crv = ex.get('curve', 0.0)
        vis = ex.get('vis')            # (open, wide, round) from viseme_track
        if vis is None: vis = (talk, 0.0, 0.0)
        mx, my = fo * 1.1, 44 * s
        if MOUTH_HOOK.get('fn') and MOUTH_HOOK['fn'](c, mx, my, d, s, spec, ex): pass
        elif vis[0] > 0.08:
            op, wd, rd = vis
            ow = 12 * s * (1 + 0.38 * wd - 0.42 * rd); oh = (3 + 12 * op * (1 - 0.35 * wd) + 4 * rd * op) * s
            top = (3 - 2 * rd) * s
            def mpath():
                cy_ = my - 4.0 * s * crv
                c.move_to(mx - ow, cy_); c.curve_to(mx - ow * 0.6, my - top, mx + ow * 0.6, my - top, mx + ow, cy_)
                k = 0.7 + 0.28 * rd
                c.curve_to(mx + ow * k, my + oh, mx - ow * k, my + oh, mx - ow, cy_); c.close_path()
            mpath(); ink_fill(c, hexc('3a1420'), ink_w * 0.7)
            c.save(); mpath(); c.clip()
            c.rectangle(mx - ow, my - 3 * s, 2 * ow, (3.5 + 2.5 * wd) * s); fill(c, (0.95, 0.93, 0.88, 1))
            if wd > 0.4: c.rectangle(mx - ow, my + oh - 3 * s, 2 * ow, 4 * s); fill(c, (0.9, 0.88, 0.83, 0.8))
            ell(c, mx, my + oh * 0.95, ow * 0.5, oh * 0.38); fill(c, hexc('a8485a')); c.restore()
            if spec.get('lips'):
                mpath(); c.set_source_rgba(*hexc(spec['lips'])); c.set_line_width(2.4 * s); c.stroke()
        elif mood == 'o':
            ell(c, mx, my + 4 * s, 6 * s, 8 * s); ink_fill(c, hexc('3a1420'), ink_w * 0.7)
        else:
            c.set_source_rgba(*INK); c.set_line_width(ink_w * 0.8); c.set_line_cap(cairo.LINE_CAP_ROUND)
            if mood == 'smirk':
                c.move_to(mx - 12 * s, my + 1 * s); c.curve_to(mx - 2 * s, my + 3 * s, mx + 6 * s, my + 1 * s, mx + d * 13 * s, my - 6 * s)
            elif mood == 'side':
                c.move_to(mx + d * -2 * s, my + 1 * s); c.line_to(mx + d * 14 * s, my - 1 * s)
            else:
                cv = {'flat': 0, 'grim': -2, 'frown': -6, 'smile': 6}.get(mood, 0) * s + 6 * crv * s
                c.move_to(mx - 12 * s, my - cv); c.curve_to(mx - 4 * s, my + cv * 0.6, mx + 4 * s, my + cv * 0.6, mx + 12 * s, my - cv)
            if spec.get('lips'):
                c.stroke_preserve(); c.set_source_rgba(*hexc(spec['lips'])); c.set_line_width(ink_w * 0.45); c.stroke()
            else: c.stroke()
            if mood == 'grim':
                for sd in (-1, 1):
                    c.move_to(mx + sd * 13 * s, my + 1 * s); c.line_to(mx + sd * 16 * s, my + 5 * s); c.set_line_width(ink_w * 0.5); c.stroke()
        if spec.get('mustache'):
            c.move_to(mx - 16 * s, my - 6 * s); c.curve_to(mx - 6 * s, my - 14 * s, mx + 6 * s, my - 14 * s, mx + 16 * s, my - 6 * s); ink_fill(c, hexc(spec['hair']), ink_w * 0.7)
    # hair & hat
    hair = hexc(spec['hair']); hat = hexc(spec['hatcol'])
    if view == 'back':
        c.save(); head_path(); c.clip()
        c.move_to(-rx * 1.2, -ry * 1.2); c.line_to(rx * 1.2, -ry * 1.2); c.line_to(rx * 1.2, ry * 0.1)
        c.curve_to(rx * 0.5, ry * 0.32, -rx * 0.5, ry * 0.32, -rx * 1.2, ry * 0.1); c.close_path(); fill(c, hair)
        c.restore(); head_path(); c.set_source_rgba(*INK); c.set_line_width(ink_w); c.stroke()
    hj = ex.get('hat_jolt', 0.0)     # fight hit: hat jolts back and lifts (angle, lift) or a strength 0..1
    hj_ang, hj_lift = hj if isinstance(hj, tuple) else (-d * float(hj) * 0.34, float(hj) * 14.0 * s)
    if spec['hat'] == 'fedora':
        c.save(); c.translate(0, -9 * s - hj_lift); c.rotate(hj_ang)
        c.move_to(-rx * 0.98, -ry * 0.35); c.curve_to(-rx * 1.04, ry * 0.05, -rx * 0.92, ry * 0.1, -rx * 0.86, ry * 0.12); c.line_to(-rx * 0.8, -ry * 0.3); c.close_path()
        ink_fill(c, hair, ink_w * 0.8)
        # crown
        c.move_to(-rx * 0.9, -ry * 0.42); c.curve_to(-rx * 0.95, -ry * 1.3, rx * 0.95, -ry * 1.3, rx * 0.9, -ry * 0.42); c.close_path()
        ink_fill(c, hat, ink_w)
        c.move_to(-rx * 0.3, -ry * 1.05); c.curve_to(-rx * 0.1, -ry * 0.95, rx * 0.1, -ry * 0.95, rx * 0.3, -ry * 1.05)
        c.set_source_rgba(*INK); c.set_line_width(ink_w * 0.7); c.stroke()
        c.save(); c.move_to(-rx * 0.9, -ry * 0.42); c.curve_to(-rx * 0.95, -ry * 1.3, rx * 0.95, -ry * 1.3, rx * 0.9, -ry * 0.42); c.close_path(); c.clip()
        c.rectangle(-rx, -ry * 0.62, 2 * rx, ry * 0.2); fill(c, hexc(spec['band']))
        c.rectangle(-light * rx * 0.1 if light < 0 else -rx, -ry * 1.4, rx, ry); fill(c, SHADOW); c.restore()
        # brim
        c.move_to(-rx * 1.6, -ry * 0.3); c.curve_to(-rx * 0.6, -ry * 0.52, rx * 0.6, -ry * 0.52, rx * 1.6, -ry * 0.3)
        c.curve_to(rx * 1.3, -ry * 0.18, -rx * 1.3, -ry * 0.18, -rx * 1.6, -ry * 0.3); c.close_path(); ink_fill(c, shade(hat, 1.15), ink_w)
        c.restore()
    elif spec['hat'] == 'cap':
        c.move_to(-rx * 1.0, -ry * 0.2); c.curve_to(-rx * 1.05, -ry * 1.15, rx * 1.05, -ry * 1.15, rx * 1.0, -ry * 0.2)
        c.curve_to(rx * 0.3, -ry * 0.5, -rx * 0.3, -ry * 0.5, -rx * 1.0, -ry * 0.2); c.close_path(); ink_fill(c, hair, ink_w)
        c.save(); c.translate(0, -hj_lift); c.rotate(hj_ang)
        c.move_to(-rx * 1.05, -ry * 0.55); c.curve_to(-rx * 0.9, -ry * 1.25, rx * 1.1, -ry * 1.25, rx * 1.15, -ry * 0.6); c.close_path(); ink_fill(c, hat, ink_w)
        if view == 'side':
            c.move_to(d * rx * 0.1, -ry * 0.62); c.curve_to(d * rx * 0.9, -ry * 0.72, d * rx * 1.5, -ry * 0.62, d * rx * 1.55, -ry * 0.52)
            c.line_to(d * rx * 0.1, -ry * 0.5); c.close_path(); ink_fill(c, shade(hat, 0.8), ink_w)
        elif view == 'front':
            c.move_to(-rx * 0.95, -ry * 0.55); c.curve_to(-rx * 0.6, -ry * 0.32, rx * 0.6, -ry * 0.32, rx * 0.95, -ry * 0.55)
            c.curve_to(rx * 0.6, -ry * 0.62, -rx * 0.6, -ry * 0.62, -rx * 0.95, -ry * 0.55); c.close_path(); ink_fill(c, shade(hat, 0.8), ink_w)
        c.restore()
    elif spec['hat'] == 'helmet':
        c.move_to(-rx * 1.0, -ry * 0.45); c.curve_to(-rx * 0.9, -ry * 1.9, rx * 0.9, -ry * 1.9, rx * 1.0, -ry * 0.45); c.close_path(); ink_fill(c, hat, ink_w)
        c.move_to(-rx * 1.2, -ry * 0.45); c.line_to(rx * 1.2, -ry * 0.45); c.set_source_rgba(*INK); c.set_line_width(9 * s); c.stroke()
        ell(c, 0, -ry * 1.1, 8 * s, 10 * s); ink_fill(c, hexc('c9b26a'), ink_w * 0.6)
    elif spec['hat'] == 'bowler':
        c.move_to(-rx * 0.98, -ry * 0.3); c.curve_to(-rx * 1.04, ry * 0.05, -rx * 0.92, ry * 0.1, -rx * 0.86, ry * 0.12); c.line_to(-rx * 0.8, -ry * 0.25); c.close_path()
        ink_fill(c, hair, ink_w * 0.8)
        c.move_to(-rx * 0.9, -ry * 0.45); c.curve_to(-rx * 1.0, -ry * 1.45, rx * 1.0, -ry * 1.45, rx * 0.9, -ry * 0.45); c.close_path(); ink_fill(c, hat, ink_w)
        c.save(); c.move_to(-rx * 0.9, -ry * 0.45); c.curve_to(-rx * 1.0, -ry * 1.45, rx * 1.0, -ry * 1.45, rx * 0.9, -ry * 0.45); c.close_path(); c.clip()
        c.rectangle(-rx, -ry * 0.62, 2 * rx, ry * 0.14); fill(c, shade(hat, 0.6))
        ell(c, -rx * 0.35, -ry * 1.05, rx * 0.25, ry * 0.12); fill(c, (1, 1, 1, 0.12)); c.restore()
        c.move_to(-rx * 1.35, -ry * 0.38); c.curve_to(-rx * 0.6, -ry * 0.58, rx * 0.6, -ry * 0.58, rx * 1.35, -ry * 0.38)
        c.curve_to(rx * 1.45, -ry * 0.48, rx * 1.45, -ry * 0.3, rx * 1.2, -ry * 0.28); c.curve_to(rx * 0.5, -ry * 0.42, -rx * 0.5, -ry * 0.42, -rx * 1.2, -ry * 0.28)
        c.curve_to(-rx * 1.45, -ry * 0.3, -rx * 1.45, -ry * 0.48, -rx * 1.35, -ry * 0.38); c.close_path(); ink_fill(c, shade(hat, 1.1), ink_w)
    elif spec['hat'] == 'wpc':
        # 1940s woman police constable: soft hair framing face, crowned hat with peak + chequered band
        for sd in (-1, 1):
            c.move_to(sd * rx * 1.02, -ry * 0.35); c.curve_to(sd * rx * 1.12, ry * 0.05, sd * rx * 0.98, ry * 0.3, sd * rx * 0.8, ry * 0.32)
            c.line_to(sd * rx * 0.72, -ry * 0.3); c.close_path(); ink_fill(c, hair, ink_w * 0.8)
        c.move_to(-rx * 1.0, -ry * 0.45); c.curve_to(-rx * 1.15, -ry * 1.45, rx * 1.15, -ry * 1.45, rx * 1.0, -ry * 0.45); c.close_path(); ink_fill(c, hat, ink_w)
        c.save(); c.move_to(-rx * 1.0, -ry * 0.45); c.curve_to(-rx * 1.15, -ry * 1.45, rx * 1.15, -ry * 1.45, rx * 1.0, -ry * 0.45); c.close_path(); c.clip()
        for k in range(14):
            for r2 in range(2):
                if (k + r2) % 2 == 0: c.rectangle(-rx + k * rx / 7, -ry * 0.7 + r2 * ry * 0.09, rx / 7, ry * 0.09); fill(c, (0.92, 0.92, 0.95, 1))
        c.rectangle(-rx * 1.2, -ry * 1.5, rx * 2.4, ry * 0.4); fill(c, (1, 1, 1, 0.07))
        c.restore()
        ell(c, 0, -ry * 0.92, 7 * s, 8 * s); ink_fill(c, hexc('c9c9d0'), ink_w * 0.5)
        if view == 'side':
            c.move_to(d * rx * 0.2, -ry * 0.48); c.curve_to(d * rx * 0.9, -ry * 0.52, d * rx * 1.35, -ry * 0.42, d * rx * 1.4, -ry * 0.3)
            c.line_to(d * rx * 0.2, -ry * 0.36); c.close_path(); ink_fill(c, (0.05, 0.05, 0.07, 1), ink_w)
        else:
            c.move_to(-rx * 0.9, -ry * 0.45); c.curve_to(-rx * 0.5, -ry * 0.28, rx * 0.5, -ry * 0.28, rx * 0.9, -ry * 0.45)
            c.curve_to(rx * 0.5, -ry * 0.52, -rx * 0.5, -ry * 0.52, -rx * 0.9, -ry * 0.45); c.close_path(); ink_fill(c, (0.05, 0.05, 0.07, 1), ink_w)
    elif spec['hat'] == 'none':
        style = spec.get('hairstyle', 'short')
        if style == 'slick':
            # slicked-back dark hair, sharp widow's peak, shine streak
            c.move_to(-rx * 1.03, -ry * 0.05); c.curve_to(-rx * 1.12, -ry * 1.2, rx * 1.12, -ry * 1.2, rx * 1.03, -ry * 0.05)
            c.curve_to(rx * 0.95, -ry * 0.42, rx * 0.45, -ry * 0.62, d * rx * 0.08, -ry * 0.48)
            c.curve_to(-rx * 0.45, -ry * 0.62, -rx * 0.95, -ry * 0.42, -rx * 1.03, -ry * 0.05); c.close_path(); ink_fill(c, hair, ink_w)
            for k in range(3):
                c.move_to(d * rx * (0.1 - 0.25 * k), -ry * (0.55 + 0.05 * k)); c.curve_to(-d * rx * 0.2, -ry * (0.95 - 0.05 * k), -d * rx * 0.6, -ry * 0.9, -d * rx * 0.95, -ry * (0.45 + 0.1 * k))
                c.set_source_rgba(*INK); c.set_line_width(ink_w * 0.45); c.stroke()
            c.move_to(-rx * 0.45, -ry * 0.72); c.curve_to(-rx * 0.2, -ry * 0.8, rx * 0.2, -ry * 0.8, rx * 0.4, -ry * 0.72)
            c.set_source_rgba(1, 1, 1, 0.22); c.set_line_width(5 * s); c.stroke()
        elif style == 'bald':
            for sd in (-1, 1):
                c.move_to(sd * rx * 1.0, -ry * 0.25); c.curve_to(sd * rx * 1.08, ry * 0.0, sd * rx * 0.95, ry * 0.2, sd * rx * 0.82, ry * 0.25)
                c.line_to(sd * rx * 0.78, -ry * 0.2); c.close_path(); ink_fill(c, hair, ink_w * 0.7)
            ell(c, -rx * 0.3, -ry * 0.75, rx * 0.22, ry * 0.1); fill(c, (1, 1, 1, 0.25))
        else:
            c.move_to(-rx * 1.02, -ry * 0.05); c.curve_to(-rx * 1.1, -ry * 1.25, rx * 1.1, -ry * 1.25, rx * 1.02, -ry * 0.05)
            c.curve_to(rx * 0.9, -ry * 0.55, rx * 0.2, -ry * 0.7, -d * rx * 0.2, -ry * 0.55)
            c.curve_to(-rx * 0.4, -ry * 0.7, -rx * 0.9, -ry * 0.55, -rx * 1.02, -ry * 0.05); c.close_path(); ink_fill(c, hair, ink_w)
            c.move_to(-d * rx * 0.1, -ry * 0.95); c.curve_to(d * rx * 0.2, -ry * 0.8, d * rx * 0.5, -ry * 0.75, d * rx * 0.8, -ry * 0.55)
            c.set_source_rgba(*INK); c.set_line_width(ink_w * 0.6); c.stroke()
    c.restore()

# ------------------------------------------------------------------ figure
def toon_figure(c, who, x, ground, d=1, s=1.0, pose=None, t=0.0, hands=('relax', 'relax'), **ex):
    spec = CAST3[who]; boil_seed(t)
    s = s * spec.get('height', 1.0); b = spec.get('build', 1.0)
    pose = pose or POSES['stand']
    J = fk3(x, ground, d, pose, s)
    coat = hexc(spec['coat']); trou = hexc(spec['trousers']); shoe = hexc(spec['shoes']); skin = hexc(spec['skin'])
    lw = 30 * s * b
    # breathing
    br = math.sin(t * 1.7 + x * 0.01) * 2.2 * s
    J['neck'] = (J['neck'][0], J['neck'][1] - br); J['head'] = (J['head'][0], J['head'][1] - br); J['shoulder'] = (J['shoulder'][0], J['shoulder'][1] - br)
    ta = pose['torso']; perp = (math.cos(ta), d * math.sin(ta))
    # 3/4 view: near arm hangs at the back edge of the coat, far arm at the chest side (mostly hidden)
    sh_n = (J['shoulder'][0] - d * 34 * s * b * perp[0], J['shoulder'][1] - 34 * s * b * perp[1] + 6 * s)
    sh_f = (J['shoulder'][0] + d * 26 * s * b * perp[0], J['shoulder'][1] + 26 * s * b * perp[1] + 4 * s)
    off_f = (sh_f[0] - J['shoulder'][0], sh_f[1] - J['shoulder'][1]); off_n = (sh_n[0] - J['shoulder'][0], sh_n[1] - J['shoulder'][1])
    for k, o in (('f', off_f), ('n', off_n)):
        J['elb_' + k] = (J['elb_' + k][0] + o[0], J['elb_' + k][1] + o[1]); J['hand_' + k] = (J['hand_' + k][0] + o[0], J['hand_' + k][1] + o[1])
    # far arm
    if 'fold' not in ex:
        if ARM_HOOK.get('limb'): ARM_HOOK['limb'](c, sh_f, J['elb_f'], J['hand_f'], lw * 0.95, shade(coat, 0.72), s, d, False)
        else: noodle(c, [sh_f, J['elb_f'], J['hand_f']], lw * 0.95, shade(coat, 0.72), s)
        toon_hand(c, J['hand_f'], _bent(J['elb_f'], J['hand_f'], ex.get('wr_f', 0.0) + pose.get('wr_f', 0.0), d), d, s * ARM_HOOK.get('hand', 1.0), hands[1], shade(skin, 0.75))
    # legs
    for side, f in (('f', 0.72), ('n', 1.0)):
        noodle(c, [J['hip'], J['knee_' + side], J['ank_' + side]], 32 * s * b * spec.get('legw', 1.0), shade(trou, f), s)
        ax, ay = J['ank_' + side]
        c.save(); c.translate(ax, ay); c.rotate(d * pose.get('ft_' + side, 0.0)); c.translate(d * 10 * s, 5 * s); c.scale(d, 1)
        c.move_to(-20 * s, -12 * s); c.curve_to(12 * s, -18 * s, 38 * s, -10 * s, 40 * s, 7 * s); c.line_to(-22 * s, 8 * s); c.close_path()
        c.restore(); ink_fill(c, shade(shoe, f), OW * s)
    # coat body (one shape: shoulders -> flared skirt)
    hip, neck = J['hip'], J['neck']
    wsh, whip = 50 * s * b, 44 * s * b
    kn, kf = J['knee_n'], J['knee_f']
    clen = spec.get('coatlen', 1.25)
    bx = lerp(hip[0], (kn[0] + kf[0]) / 2, clen) - d * ex.get('sway', 0.0) * 22 * s * clen; by = lerp(hip[1], max(kn[1], kf[1]), clen) + 10 * s
    flare = 60 * s * b * spec.get('flare', 1.0)
    k_sit = clamp((max(pose['th_n'], pose['th_f']) - 0.6) / 0.6)
    if k_sit > 0:
        kx = J['knee_n'] if pose['th_n'] >= pose['th_f'] else J['knee_f']
        bx = lerp(bx, lerp(hip[0], kx[0], 0.75), k_sit); by = lerp(by, hip[1] + 26 * s, k_sit); flare *= lerp(1.0, 0.75, k_sit)
    P = [jit((J['shoulder'][0] - perp[0] * wsh, J['shoulder'][1] - perp[1] * wsh), key=1), jit((J['shoulder'][0] + perp[0] * wsh, J['shoulder'][1] + perp[1] * wsh), key=2),
         jit((hip[0] + perp[0] * whip, hip[1] + perp[1] * whip), key=3), jit((bx + flare, by), key=4), jit((bx - flare, by), key=5), jit((hip[0] - perp[0] * whip, hip[1] - perp[1] * whip), key=6)]
    def body():
        c.move_to(*P[0])
        c.curve_to(P[0][0], P[0][1] - 14 * s, P[1][0], P[1][1] - 14 * s, *P[1])
        for p in P[2:]: c.line_to(*p)
        c.close_path()
    body(); ink_fill(c, coat, OW * s)
    c.save(); body(); c.clip()
    light = ex.get('light', -d)
    sx = hip[0] - light * 6 * s
    c.move_to(sx, P[0][1] - 30 * s); c.curve_to(sx - light * 18 * s, hip[1], sx - light * 4 * s, by - 40 * s, sx + light * 6 * s, by + 10 * s)
    c.line_to(sx - light * 200 * s, by + 10 * s); c.line_to(sx - light * 200 * s, P[0][1] - 30 * s); c.close_path(); fill(c, SHADOW)
    if spec.get('vest'):
        poly(c, [(neck[0] - 18 * s, neck[1] + 8 * s), (neck[0] + 22 * s, neck[1] + 8 * s), (hip[0] + d * 14 * s, hip[1] - 10 * s), (hip[0] - d * 2 * s, hip[1] - 4 * s)])
        ink_fill(c, hexc(spec['vest']), OW * s * 0.7)
    # belt + fold + split
    if who == 'jake':
        by_ = lerp(neck[1], hip[1], 0.86)
        c.move_to(P[5][0] - 4, by_); c.line_to(P[2][0] + 4, by_); c.set_source_rgba(*INK); c.set_line_width(14 * s); c.stroke()
        c.move_to(P[5][0] - 4, by_); c.line_to(P[2][0] + 4, by_); c.set_source_rgba(*shade(coat, 0.75)); c.set_line_width(7 * s); c.stroke()
        # hip pocket flap (Jake keeps his magnifier here)
        px_, py_ = hip[0] - d * 52 * s, hip[1] + 52 * s
        poly(c, [(px_ - d * 15 * s, py_ - 8 * s), (px_ + d * 17 * s, py_ - 10 * s), (px_ + d * 18 * s, py_ + 2 * s), (px_ - d * 14 * s, py_ + 5 * s)])
        ink_fill(c, shade(coat, 0.9), OW * s * 0.6)
    c.move_to(hip[0] + d * 6 * s, hip[1] + 6 * s); c.line_to(bx + d * 10 * s, by); c.set_source_rgba(*INK); c.set_line_width(OW * s * 0.7); c.stroke()
    c.restore()
    # collar / lapels
    for side in (-1, 1):
        poly(c, [jit((neck[0] + side * 4 * s, neck[1] + 4 * s), key=7), jit((neck[0] + side * 30 * s, neck[1] + 2 * s), key=8), jit((lerp(neck[0], hip[0], 0.45) + side * 6 * s, lerp(neck[1], hip[1], 0.45)), key=9)])
        ink_fill(c, shade(coat, 0.86), OW * s * 0.8)
    if spec.get('buttons'):
        for k in range(5):
            ell(c, lerp(neck[0], hip[0], k / 4) + d * 6 * s, lerp(neck[1] + 20 * s, hip[1] - 6 * s, k / 4), 4.5 * s, 4.5 * s); ink_fill(c, hexc(spec['buttons']), 2 * s)
    if spec.get('scarf'):
        sc = hexc(spec['scarf'])
        ell(c, neck[0] + d * 3 * s, neck[1] + 6 * s, 28 * s, 13 * s); ink_fill(c, sc, OW * s * 0.8)
        sw_ = ex.get('sway', 0.0)
        noodle(c, [(neck[0] + d * 12 * s, neck[1] + 10 * s), (neck[0] + d * (18 - 26 * sw_) * s, neck[1] + 44 * s), (neck[0] + d * (18 - 44 * sw_) * s, neck[1] + (80 - 8 * abs(sw_)) * s)], 16 * s, sc, s)
    toon_head(c, J, d, s, spec, ex, t)
    PROP_HOOK['skin'] = skin; PROP_HOOK['coat'] = coat
    if ex.get('ik_n') is not None:
        tg = ex['ik_n']; k_ik = ex.get('ik_k', 1.0)
        if tg[0] in ('head', 'neck', 'hip'):
            base_ = J[tg[0]]; tg = (base_[0] + d * tg[1] * s, base_[1] + tg[2] * s)
        L1 = math.hypot(J['elb_n'][0] - sh_n[0], J['elb_n'][1] - sh_n[1]); L2 = math.hypot(J['hand_n'][0] - J['elb_n'][0], J['hand_n'][1] - J['elb_n'][1])
        tx_ = lerp(J['hand_n'][0], tg[0], k_ik); ty_ = lerp(J['hand_n'][1], tg[1], k_ik)
        D = min(math.hypot(tx_ - sh_n[0], ty_ - sh_n[1]), (L1 + L2) * 0.999); D = max(D, abs(L1 - L2) + 1)
        a = math.atan2(ty_ - sh_n[1], tx_ - sh_n[0]); b = math.acos(clamp((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1, 1))
        cands = [(sh_n[0] + L1 * math.cos(a + sg * b), sh_n[1] + L1 * math.sin(a + sg * b)) for sg in (1, -1)]
        want = ex.get('ik_bend', 'down')
        E_ = max(cands, key=lambda p: p[1]) if want == 'down' else max(cands, key=lambda p: -d * p[0])
        J['elb_n'] = E_; J['hand_n'] = (sh_n[0] + (E_[0] - sh_n[0]) + L2 * math.cos(math.atan2(ty_ - E_[1], tx_ - E_[0])), E_[1] + L2 * math.sin(math.atan2(ty_ - E_[1], tx_ - E_[0])))
    if 'fold' in ex and FOLD_HOOK.get('fn'):
        FOLD_HOOK['fn'](c, J, sh_n, sh_f, d, s, ex['fold'], coat, skin, lw, hands)
    else:
        if ARM_HOOK.get('limb'): ARM_HOOK['limb'](c, sh_n, J['elb_n'], J['hand_n'], lw, coat, s, d, True)
        else: noodle(c, [sh_n, J['elb_n'], J['hand_n']], lw, coat, s)
        if ex.get('prop') not in PROP_HOOK.get('grip', ()):
            toon_hand(c, J['hand_n'], _bent(J['elb_n'], J['hand_n'], ex.get('wr_n', 0.0) + pose.get('wr_n', 0.0), d), d, s * ARM_HOOK.get('hand', 1.0), hands[0], skin)
    if ex.get('prop') and PROP_HOOK.get('fn'): PROP_HOOK['fn'](c, ex['prop'], J['hand_n'], J['elb_n'], d, s, t)
    return J

# ------------------------------------------------------------------ inked backgrounds
def ink_edges(surf, thr=0.09, strength=0.85, width=1):
    """darken luminance edges of a rendered background -> hand-inked look."""
    w, h = surf.get_width(), surf.get_height()
    a = np.ndarray((h, w, 4), np.uint8, surf.get_data(), strides=(surf.get_stride(), 4, 1))
    lum = (a[..., 2] * 0.3 + a[..., 1] * 0.59 + a[..., 0] * 0.11) / 255.0
    gx = np.zeros_like(lum); gy = np.zeros_like(lum)
    gx[:, 1:-1] = lum[:, 2:] - lum[:, :-2]; gy[1:-1, :] = lum[2:, :] - lum[:-2, :]
    e = np.sqrt(gx * gx + gy * gy)
    m = np.clip((e - thr) / thr, 0, 1)
    if width > 1:
        m2 = m.copy()
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)): m2 = np.maximum(m2, np.roll(np.roll(m, dx, 1), dy, 0))
        m = m2
    k = 1 - strength * m
    for ch in range(3): a[..., ch] = (a[..., ch] * k).astype(np.uint8)
    surf.mark_dirty()
    return surf

_BG = {}
def cached_bg(key, draw, w=W, h=H):
    if key not in _BG:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(s); draw(c)
        _BG[key] = ink_edges(s, width=2)
    return _BG[key]


def walk3(ph, stride=1.0):
    """natural walk: straight stance leg, bent swing leg, heel strike / toe off,
    arms swing with forearm lag, head counter-bob, torso rocks slightly."""
    out = dict(torso=0.045 + 0.018 * math.cos(2 * ph + 0.6), neck=-0.02 - 0.03 * math.cos(2 * ph - 0.4))
    for side, p in (('n', ph), ('f', ph + math.pi)):
        sp = math.sin(p); cp = math.cos(p)
        out['th_' + side] = (0.40 * sp + 0.05 * math.sin(2 * p - 0.5)) * stride
        swing = max(0.0, cp) ** 1.1
        out['sh_' + side] = -(0.05 + 1.1 * stride * swing * max(0.0, math.sin(p + 1.0)) ** 0.9)
        out['ft_' + side] = -0.32 * max(0.0, sp) * (1 - swing) + 0.5 * max(0.0, -sp) * (1 - swing) ** 2
        out['ua_' + side] = -0.34 * math.sin(p - 0.25) * stride
        out['la_' + side] = 0.20 + 0.28 * max(0.0, -math.sin(p - 0.7)) * stride
    return out

def toon_figure_front(c, who, x, ground, s=1.0, t=0.0, view='front', arms=(0.12, 0.15, 0.12, 0.15), hands=('relax', 'relax'), step=0.0, **ex):
    """front / back view. arms = (outward angle L, elbow bend L, outward R, elbow R) in radians."""
    spec = CAST3[who]; boil_seed(t)
    s = s * spec.get('height', 1.0); b = spec.get('build', 1.0)
    D = {k: v * s for k, v in DIMS3.items()}
    coat = hexc(spec['coat']); trou = hexc(spec['trousers']); shoe = hexc(spec['shoes']); skin = hexc(spec['skin'])
    br = math.sin(t * 1.7 + x * 0.01) * 2.2 * s
    leg = D['thigh'] + D['shin']
    hip_y = ground - 12 * s - leg
    neck = (x, hip_y - D['torso'] - br); sh_y = neck[1] + 20 * s
    wsh, whip = 50 * s * b, 44 * s * b
    back = view == 'back'
    # arms behind body first when back view? arms always at sides -> draw after legs, before coat for far look
    def arm(side, out, bend, kind):
        sh = (x + side * (wsh - 10 * s), sh_y + 6 * s)
        elb = (sh[0] + side * math.sin(out) * D['uarm'], sh[1] + math.cos(out) * D['uarm'])
        a2 = out - bend * 1.0
        wr = (elb[0] + side * math.sin(a2) * D['farm'], elb[1] + math.cos(a2) * D['farm'])
        noodle(c, [sh, elb, wr], 30 * s * b, coat if side > 0 else shade(coat, 0.9), s)
        toon_hand(c, wr, elb, side if not back else -side, s, kind, skin)
        return wr
    # legs
    for side, lift in ((-1, max(0, math.sin(step))), (1, max(0, -math.sin(step)))):
        hx = x + side * 18 * s
        ky = hip_y + D['thigh'] - lift * 30 * s; ay = ground - 12 * s - lift * 24 * s
        noodle(c, [(hx, hip_y), (hx + side * 4 * s, ky), (hx + side * 6 * s, ay)], 32 * s * b * spec.get('legw', 1.0), shade(trou, 0.92 if side < 0 else 1.0), s)
        ell(c, hx + side * 6 * s, ay + 8 * s, 20 * s, 11 * s); ink_fill(c, shoe, OW * s)
    # coat body
    clen = spec.get('coatlen', 1.25)
    hem_y = hip_y + D['thigh'] * clen + 10 * s; flare = 60 * s * b * spec.get('flare', 1.0)
    P = [jit((x - wsh, sh_y), key=1), jit((x + wsh, sh_y), key=2), jit((x + whip, hip_y), key=3), jit((x + flare, hem_y), key=4), jit((x - flare, hem_y), key=5), jit((x - whip, hip_y), key=6)]
    def body():
        c.move_to(*P[0]); c.curve_to(P[0][0], P[0][1] - 16 * s, P[1][0], P[1][1] - 16 * s, *P[1])
        for p in P[2:]: c.line_to(*p)
        c.close_path()
    body(); ink_fill(c, coat, OW * s)
    c.save(); body(); c.clip()
    light = ex.get('light', -1)
    c.rectangle(x if light < 0 else x - 300 * s, sh_y - 40 * s, 300 * s, hem_y - sh_y + 80 * s); fill(c, (SHADOW[0], SHADOW[1], SHADOW[2], SHADOW[3] * 0.8))
    c.move_to(x, (hip_y if back else neck[1] + 60 * s)); c.line_to(x, hem_y); c.set_source_rgba(*INK); c.set_line_width(OW * s * 0.7); c.stroke()
    if who == 'jake':
        by_ = lerp(neck[1], hip_y, 0.86)
        c.move_to(x - wsh - 5, by_); c.line_to(x + wsh + 5, by_); c.set_source_rgba(*INK); c.set_line_width(14 * s); c.stroke()
        c.move_to(x - wsh - 5, by_); c.line_to(x + wsh + 5, by_); c.set_source_rgba(*shade(coat, 0.75)); c.set_line_width(7 * s); c.stroke()
        if not back:
            rrect(c, x - 10 * s, by_ - 9 * s, 20 * s, 18 * s, 2 * s); c.set_source_rgba(0.55, 0.48, 0.3, 1); c.set_line_width(3 * s); c.stroke()
    if spec.get('vest') and not back:
        poly(c, [(x - 22 * s, neck[1] + 10 * s), (x + 22 * s, neck[1] + 10 * s), (x + 26 * s, hip_y - 6 * s), (x - 26 * s, hip_y - 6 * s)]); ink_fill(c, hexc(spec['vest']), OW * s * 0.7)
        for k in range(4): ell(c, x, lerp(neck[1] + 30 * s, hip_y - 16 * s, k / 3), 3.5 * s, 3.5 * s); fill(c, INK)
    if spec.get('buttons') and not back:
        for k in range(5): ell(c, x, lerp(neck[1] + 20 * s, hip_y - 6 * s, k / 4), 4.5 * s, 4.5 * s); ink_fill(c, hexc(spec['buttons']), 2 * s)
    c.restore()
    if not back:
        for side in (-1, 1):
            poly(c, [jit((x + side * 4 * s, neck[1] + 4 * s), key=7 + side), jit((x + side * 34 * s, neck[1] + 2 * s), key=9 + side), jit((x + side * 6 * s, lerp(neck[1], hip_y, 0.45)), key=11 + side)])
            ink_fill(c, shade(coat, 0.86), OW * s * 0.8)
    else:
        rrect(c, x - 36 * s, neck[1] - 4 * s, 72 * s, 24 * s, 8 * s); ink_fill(c, shade(coat, 0.86), OW * s * 0.8)
    if spec.get('scarf'):
        sc = hexc(spec['scarf'])
        ell(c, x, neck[1] + 6 * s, 30 * s, 13 * s); ink_fill(c, sc, OW * s * 0.8)
        if not back: noodle(c, [(x - 12 * s, neck[1] + 12 * s), (x - 16 * s, neck[1] + 90 * s)], 16 * s, sc, s)
    J = {'head': (neck[0], neck[1] - 68 * s), 'head_ang': 0.0, 'neck': neck}
    toon_head(c, J, 1, s, spec, dict(ex, view=view), t)
    aL, eL, aR, eR = arms
    J['hand_l'] = arm(-1, aL, eL, hands[1]); J['hand_r'] = arm(1, aR, eR, hands[0])
    if ex.get('prop') and PROP_HOOK.get('fn'):
        hr = J['hand_r']; PROP_HOOK['fn'](c, ex['prop'], hr, (hr[0] - 1, hr[1] - 60 * s), 1, s, t)
    return J
