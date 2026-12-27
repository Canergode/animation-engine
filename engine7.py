# engine7: natural eyes, folded arms, speech gestures, gripped props for Episode 1
from engine6 import *
import engine3, engine5, engine6
import random as _rnd

def _L(a, b): return math.hypot(b[0] - a[0], b[1] - a[1])
def _lp(a, b, k): return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)

# ------------------------------------------------------------------ folded arms
def fold_arms(c, J, sh_n, sh_f, d, s, k, coat, skin, lw, hands):
    """both arms drawn over the body so neither ever pops in or out: the far sleeve runs down the front edge of the
    coat when relaxed and crosses over the near forearm when folded."""
    k = ease_io(clamp(k))
    neck, hip = J['neck'], J['hip']
    chest = lerp(neck[1], hip[1], 0.5)
    # folded targets
    e_n = (sh_n[0] + d * 6 * s, chest + 40 * s)
    h_n = (neck[0] + d * 34 * s, chest + 22 * s)
    e_f = (neck[0] + d * 44 * s, chest + 34 * s)
    h_f = (sh_n[0] + d * 22 * s, chest + 4 * s)
    def arc(a, b, kk, lift):            # move along a slight arc instead of a straight line
        p = _lp(a, b, kk); return (p[0], p[1] - lift * math.sin(math.pi * kk) * s)
    En = arc(J['elb_n'], e_n, k, 10); Hn = arc(J['hand_n'], h_n, k, 30)
    # relaxed far arm hangs just past the front edge of the coat (as a 3/4 view shows it)
    front = lambda p: (p[0] + d * 26 * s, p[1])
    Ef = arc(front(J['elb_f']), e_f, k, 8); Hf = arc(front(J['hand_f']), h_f, k, 36)
    Sf = (sh_f[0] + d * 8 * s * (1 - k), sh_f[1])
    # near arm
    noodle(c, [sh_n, En, Hn], lw, coat, s)
    if k < 0.75: engine3.toon_hand(c, Hn, En, d, s, hands[0] if k < 0.4 else 'fist', skin)
    # far arm, a shade darker, on top
    fc = shade(coat, 0.84)
    noodle(c, [Sf, Ef, Hf], lw * 0.92, fc, s)
    engine3.toon_hand(c, Hf, Ef, d, s * 0.92, hands[1] if k < 0.4 else 'fist', shade(skin, 0.9))
engine3.FOLD_HOOK['fn'] = fold_arms
POSES['fold'] = dict(torso=-0.02, neck=0.03, ua_n=0.05, la_n=1.7, ua_f=-0.04, la_f=0.12, th_n=0.06, sh_n=-0.02, th_f=-0.06, sh_f=-0.02)

# ------------------------------------------------------------------ natural blinks + saccades
_BL = {}
def _blink_times(seed, T=600.0):
    key = round(seed, 3)
    if key not in _BL:
        r = _rnd.Random(int(seed * 1000) + 17); ts = []; t = r.uniform(0.3, 2.5)
        while t < T:
            ts.append(t)
            if r.random() < 0.16: ts.append(t + 0.32)        # double blink
            t += r.uniform(2.2, 5.6)
        _BL[key] = ts
    return _BL[key]
def _lid(t, t0, dur=0.15):
    u = (t - t0) / dur
    if u < 0 or u > 1: return 0.0
    return math.sin(math.pi * u) ** 0.7
def blink(t, seed, forced=()):
    v = 0.0
    for t0 in list(_blink_times(seed)) + list(forced):
        if t0 - 0.2 < t < t0 + 0.2: v = max(v, _lid(t, t0))
    return v
_SC = {}
def saccade(t, seed):
    key = round(seed, 3)
    if key not in _SC:
        r = _rnd.Random(int(seed * 1000) + 91); pts = [(0.0, 0.0, 0.0)]; tt = 0.0
        while tt < 600:
            tt += r.uniform(0.7, 2.2); pts.append((tt, r.uniform(-0.16, 0.16), r.uniform(-0.12, 0.1)))
        _SC[key] = pts
    pts = _SC[key]
    i = max(0, min(len(pts) - 1, int(t / 1.45)))
    while i > 0 and pts[i][0] > t: i -= 1
    while i + 1 < len(pts) and pts[i + 1][0] <= t: i += 1
    t0, x, y = pts[i]
    if i == 0: return x, y
    _, px, py = pts[i - 1]; u = clamp((t - t0) / 0.06)      # eyes snap in ~60 ms
    return lerp(px, x, u), lerp(py, y, u)
engine3.EYE_HOOK['blink'] = blink; engine3.EYE_HOOK['saccade'] = saccade

def look_at(src_x, dst_x, d, up=0.0):
    """iris offset so a character at src_x looks at dst_x (facing d)."""
    dx = (dst_x - src_x) * d
    return (clamp(0.25 + dx / 900, -0.6, 0.75) * d, up)

# ------------------------------------------------------------------ speech beat gestures
def beats(track, fps=FPS, thr=0.55):
    """frame indexes of speech onsets worth a hand beat (strong syllable after a quieter stretch)."""
    op = track[:, 0]; out = []; last = -99
    for i in range(3, len(op) - 1):
        if op[i] > thr and op[i] >= op[i + 1] and op[i] - min(op[i - 3:i]) > 0.3 and i - last > int(fps * 0.9):
            out.append(i); last = i
    return out
def gesture(pose, t, beat_frames, fps=FPS, amp=1.0, side='n'):
    """lift the forearm on each beat: quick rise (0.14 s), hold, slow settle (0.6 s)."""
    g = 0.0
    for b in beat_frames:
        u = t - b / fps
        if -0.14 < u < 0.9:
            g = max(g, ease_io(clamp((u + 0.14) / 0.14)) if u < 0 else math.exp(-max(0, u - 0.15) * 4.0))
    if g <= 0.001: return pose, 0.0
    p = dict(pose)
    p['ua_' + side] = p['ua_' + side] + 0.22 * g * amp
    p['la_' + side] = p['la_' + side] + 0.75 * g * amp
    return p, g

# ------------------------------------------------------------------ props held with a real grip (Episode 1)
PROP_STATE = {'pour': 0.0, 'pour_to': None, 'smoke': True}
POSES.update({
    'pour':   dict(torso=0.06, neck=0.18, ua_n=0.55, la_n=0.55, ua_f=-0.04, la_f=0.12, th_n=0.06, sh_n=-0.02, th_f=-0.06, sh_f=-0.02),
    'sip':    dict(torso=0.0, neck=-0.04, ua_n=0.45, la_n=2.55, ua_f=-0.04, la_f=0.12, th_n=0.06, sh_n=-0.02, th_f=-0.06, sh_f=-0.02),
    'hold':   dict(torso=0.0, neck=0.05, ua_n=0.2, la_n=1.35, ua_f=-0.04, la_f=0.12, th_n=0.06, sh_n=-0.02, th_f=-0.06, sh_f=-0.02),
    'phone':  dict(torso=0.02, neck=0.06, ua_n=1.45, la_n=2.7, ua_f=-0.04, la_f=0.12, th_n=0.06, sh_n=-0.02, th_f=-0.06, sh_f=-0.02),
    'read':   dict(torso=0.0, neck=0.2, ua_n=0.35, la_n=1.6, ua_f=0.4, la_f=1.5, th_n=0.06, sh_n=-0.02, th_f=-0.06, sh_f=-0.02),
})
CHINA = hexc('ece6da'); CHINA_D = hexc('c9c0ae'); BLUE = hexc('5d7aa6')

def _stroke2(c, pts, w, col, ow):
    for colr, lw in ((INK, w + 2 * ow), (col, w)):
        c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        c.set_source_rgba(*colr); c.set_line_width(lw); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()

def teapot7(c, hand, elbow, d, s, t, fist=True):
    tilt = PROP_STATE.get('pour', 0.0) if fist else 0.0
    c.save(); c.translate(*hand); c.scale(s, s); c.rotate(d * (0.05 + 0.75 * tilt))
    ow = OW * 0.8
    # handle loop sits in the fist, body ahead of it
    c.new_sub_path(); c.arc(d * 14, -2, 16, 0, 2 * math.pi); c.set_source_rgba(*INK); c.set_line_width(7 + 2 * ow); c.stroke()
    c.new_sub_path(); c.arc(d * 14, -2, 16, 0, 2 * math.pi); c.set_source_rgba(*CHINA_D); c.set_line_width(7); c.stroke()
    bx = d * 58
    _stroke2(c, [(bx + d * 30, 4), (bx + d * 50, -6), (bx + d * 62, -22)], 10, CHINA, ow)     # spout
    ell(c, bx, 0, 36, 30); ink_fill(c, CHINA, ow)
    c.move_to(bx - 30, 6); c.curve_to(bx - 12, 14, bx + 12, 14, bx + 30, 6); c.set_source_rgba(*BLUE); c.set_line_width(4); c.stroke()
    ell(c, bx, -30, 16, 6); ink_fill(c, CHINA_D, ow); ell(c, bx, -38, 5, 5); ink_fill(c, CHINA_D, ow)
    tip = c.user_to_device(bx + d * 64, -24)
    c.restore()
    if fist: grip_fist(c, hand, math.atan2(hand[1] - elbow[1], hand[0] - elbow[0]) - d * 1.2, s, engine3.PROP_HOOK.get('skin'), d)
    if tilt > 0.55 and PROP_STATE.get('pour_to'):
        tx, ty = c.device_to_user(*tip); gx, gy = PROP_STATE['pour_to']
        a = clamp((tilt - 0.55) / 0.2)
        c.move_to(tx, ty); c.curve_to(tx + d * 10 * s, ty + 10 * s, gx, ty + 20 * s, gx, gy)
        c.set_source_rgba(0.55, 0.32, 0.14, 0.85 * a); c.set_line_width(5 * s * (0.6 + 0.4 * math.sin(t * 40) ** 2)); c.stroke()

def cup7(c, hand, elbow, d, s, t):
    c.save(); c.translate(*hand); c.scale(s, s)
    ow = OW * 0.75
    c.new_sub_path(); c.arc(d * 6, -4, 9, 0, 2 * math.pi); c.set_source_rgba(*INK); c.set_line_width(4 + 2 * ow); c.stroke()
    c.new_sub_path(); c.arc(d * 6, -4, 9, 0, 2 * math.pi); c.set_source_rgba(*CHINA); c.set_line_width(4); c.stroke()
    cx = d * 30
    c.move_to(cx - 18, -22); c.line_to(cx + 18, -22); c.curve_to(cx + 17, 2, cx + 10, 10, cx, 10); c.curve_to(cx - 10, 10, cx - 17, 2, cx - 18, -22); c.close_path()
    ink_fill(c, CHINA, ow)
    ell(c, cx, -22, 18, 5); ink_fill(c, hexc('6a3a1c'), ow * 0.7)
    c.move_to(cx - 14, -6); c.line_to(cx + 14, -6); c.set_source_rgba(*BLUE); c.set_line_width(3); c.stroke()
    if PROP_STATE.get('steam', True):
        for k in range(2):
            ph = (t * 0.45 + k * 0.5) % 1
            c.move_to(cx - 4 + k * 8, -30 - ph * 40); c.curve_to(cx + 6 + k * 8, -40 - ph * 40, cx - 8 + k * 8, -50 - ph * 40, cx + k * 8, -62 - ph * 40)
            c.set_source_rgba(1, 1, 1, 0.35 * math.sin(math.pi * ph)); c.set_line_width(3); c.stroke()
    c.restore()
    # pinch: small fist on the handle, thumb over it
    grip_fist(c, (hand[0] + d * 2 * s, hand[1] - 2 * s), -math.pi / 2, s * 0.82, engine3.PROP_HOOK.get('skin'), d)

def receiver7(c, hand, elbow, d, s, t):
    # recv_k: 0 = lying flat as on the cradle, 1 = up at the ear (earpiece up, mouthpiece toward the mouth)
    rk = ease_io(clamp(PROP_STATE.get('recv_k', 1.0)))
    a0 = math.pi if d > 0 else 0.0
    a1 = -math.pi / 2 - d * 0.25 + (2 * math.pi if d > 0 else 0.0)
    axis = lerp(a0, a1, rk)
    ux, uy = math.cos(axis), math.sin(axis)
    P_ = lambda L, o=0: (hand[0] + (ux * L - uy * o * d) * s, hand[1] + (uy * L + ux * o * d) * s)
    ow = OW * 0.8; blk = (0.09, 0.09, 0.1, 1)
    _stroke2(c, [P_(-46), P_(40)], 13 * s, blk, ow * s)
    for L, o in ((48, 10), (-52, 12)):
        x, y = P_(L, o * (2 * rk - 1)); ell(c, x, y, 15 * s, 11 * s); ink_fill(c, blk, ow * s)
    # coiled cord down to the base
    base = PROP_STATE.get('phone_base')
    if base:
        x0, y0 = P_(-52, 12 * (2 * rk - 1)); c.move_to(x0, y0)
        n = 14
        for i in range(1, n + 1):
            u = i / n; x = lerp(x0, base[0], u) + math.sin(u * 30) * 6 * s; y = lerp(y0, base[1], u) + 40 * s * math.sin(math.pi * u)
            c.line_to(x, y)
        c.set_source_rgba(0.1, 0.08, 0.08, 1); c.set_line_width(2.5 * s); c.stroke()
    grip_fist(c, hand, axis, s, engine3.PROP_HOOK.get('skin'), d)

def pipe7(c, hand, elbow, d, s, t):
    c.save(); c.translate(*hand); c.scale(s, s)
    ow = OW * 0.7
    _stroke2(c, [(d * 6, -14), (d * 26, -22), (d * 44, -24)], 6, hexc('2a1a10'), ow)       # stem toward the face
    rrect(c, -12, -40, 24, 30, 7); ink_fill(c, hexc('6a3e22'), ow)
    ell(c, 0, -40, 12, 4); fill(c, hexc('2a1a10'))
    top = c.user_to_device(0, -44)
    c.restore()
    grip_fist(c, (hand[0], hand[1] - 2 * s), -math.pi / 2, s * 0.85, engine3.PROP_HOOK.get('skin'), d)
    if PROP_STATE.get('smoke', True):
        tx, ty = c.device_to_user(*top)
        engine5.smoke(c, t, tx, ty, rate=2.2, life=3.0, rise=70, spread=18, size=7, a=0.24, seed=3)

def newspaper7(c, hand, elbow, d, s, t):
    # spread in front of the chest, held at the near edge
    c.save(); c.translate(*hand); c.scale(s, s); c.translate(-d * 6, -10)
    x0 = 0 if d > 0 else -200
    c.move_to(x0, -90); c.line_to(x0 + 200, -98); c.line_to(x0 + 198, 92); c.line_to(x0 + 2, 98); c.close_path(); ink_fill(c, hexc('e6dfcc'), OW * 0.7)
    c.move_to(x0 + 100, -94); c.line_to(x0 + 100, 95); c.set_source_rgba(0.55, 0.5, 0.42, 1); c.set_line_width(2); c.stroke()
    side = x0 + 150 if d < 0 else x0 + 50
    text(c, 'THE DAILY', side, -72, 12, (0.15, 0.13, 0.12, 1), face='Crimson Text', bold=True)
    text(c, 'SOVEREIGN', side, -50, 15, (0.1, 0.08, 0.08, 1), face='Crimson Text', bold=True)
    text(c, 'KILLER', side, -32, 15, (0.1, 0.08, 0.08, 1), face='Crimson Text', bold=True)
    c.rectangle(side - 38, -20, 76, 46); fill(c, (0.45, 0.42, 0.38, 1))
    other = x0 + 50 if d < 0 else x0 + 150
    for k in range(9):
        c.move_to(other - 38, -76 + k * 14); c.line_to(other + 38, -76 + k * 14); c.set_source_rgba(0.5, 0.47, 0.42, 1); c.set_line_width(2); c.stroke()
    c.restore()
    grip_fist(c, hand, -math.pi / 2, s * 0.9, engine3.PROP_HOOK.get('skin'), d)

_prop6 = engine3.PROP_HOOK['fn']
_P7 = {'teapot': teapot7, 'cup': cup7, 'receiver': receiver7, 'pipe': pipe7, 'newspaper': newspaper7}
def prop7(c, kind, hand, elbow, d, s, t):
    if kind in _P7: return _P7[kind](c, hand, elbow, d, s, t)
    return _prop6(c, kind, hand, elbow, d, s, t)
engine3.PROP_HOOK['fn'] = prop7
engine3.PROP_HOOK['grip'] = tuple(engine3.PROP_HOOK.get('grip', ())) + tuple(_P7)

def table_cup(c, x, y, s=1.0, t=0.0, stir=None):
    """cup on a saucer, resting on a table; stir=(t0, turns) animates a teaspoon going round."""
    ow = OW * 0.75
    ell(c, x, y + 4 * s, 40 * s, 9 * s); ink_fill(c, CHINA_D, ow * s)
    c.move_to(x - 22 * s, y - 34 * s); c.line_to(x + 22 * s, y - 34 * s); c.curve_to(x + 20 * s, y - 4 * s, x + 12 * s, y + 2 * s, x, y + 2 * s)
    c.curve_to(x - 12 * s, y + 2 * s, x - 20 * s, y - 4 * s, x - 22 * s, y - 34 * s); c.close_path(); ink_fill(c, CHINA, ow * s)
    ell(c, x, y - 34 * s, 22 * s, 6 * s); ink_fill(c, hexc('6a3a1c'), ow * s * 0.7)
    c.new_sub_path(); c.arc(x + 26 * s, y - 20 * s, 9 * s, -1.5, 1.5); c.set_source_rgba(*INK); c.set_line_width(4 * s); c.stroke()
    if stir:
        t0, turns = stir; u = (t - t0) / (0.55 * turns)
        if 0 <= u <= 1:
            a = u * turns * 2 * math.pi
            sx, sy = x + math.cos(a) * 11 * s, y - 34 * s + math.sin(a) * 3 * s
            _stroke2(c, [(sx, sy), (sx + 8 * s, sy - 46 * s)], 3.5 * s, (0.78, 0.78, 0.8, 1), ow * s * 0.6)
            return (sx + 8 * s, sy - 46 * s)       # where the fingers should be
    return None

def table_teapot(c, x, y, s=1.0, d=1):
    """teapot resting on a surface: (x, y) = where its base touches."""
    teapot7(c, (x - d * 58 * s, y - 30 * s), (x - d * 120 * s, y - 30 * s), d, s, 0.0, fist=False)

def phone_base(c, x, y, s=1.0, t=0.0, ring=None, cradle=True):
    """1940s desk telephone. ring=(t0, t1) shakes it. returns the cord anchor."""
    sh = 0.0
    if ring and ring[0] <= t <= ring[1]: sh = math.sin(t * 70) * 2.2 * s * (1 if (t - ring[0]) % 1.2 < 0.8 else 0)
    c.save(); c.translate(x + sh, y)
    blk = (0.09, 0.09, 0.1, 1); ow = OW * 0.8 * s
    c.move_to(-46 * s, 0); c.line_to(-34 * s, -40 * s); c.line_to(34 * s, -40 * s); c.line_to(46 * s, 0); c.close_path(); ink_fill(c, blk, ow)
    ell(c, 0, -26 * s, 15 * s, 9 * s); ink_fill(c, (0.85, 0.82, 0.74, 1), ow * 0.6)
    for k in range(10):
        a = k / 10 * 2 * math.pi; ell(c, math.cos(a) * 10 * s, -26 * s + math.sin(a) * 6 * s, 1.6 * s, 1.2 * s); fill(c, blk)
    for sx in (-1, 1):
        c.move_to(sx * 26 * s, -40 * s); c.line_to(sx * 30 * s, -56 * s); c.set_source_rgba(*INK); c.set_line_width(7 * s); c.stroke()
    if cradle:
        _stroke2(c, [(-38 * s, -62 * s), (38 * s, -62 * s)], 12 * s, blk, ow)
        for sx in (-1, 1): ell(c, sx * 44 * s, -64 * s, 14 * s, 10 * s); ink_fill(c, blk, ow)
    c.restore()
    return (x - 40 * s, y - 10 * s)

def side_table(c, x, top, w=330, floor=990):
    """small dark-wood table: top surface at y=top."""
    c.rectangle(x - w / 2, top, w, 18); ink_fill(c, hexc('5a3420'), OW * 0.8)
    for lx in (x - w / 2 + 22, x + w / 2 - 22):
        c.rectangle(lx - 9, top + 18, 18, floor - top - 18); ink_fill(c, hexc('3a2214'), OW * 0.7)
    c.rectangle(x - w / 2 + 10, top + 18, w - 20, 26); ink_fill(c, hexc('4a2a18'), OW * 0.6)
