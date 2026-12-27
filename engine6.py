"""Engine v6 — motion quality on top of v5:
 * planted walking: feet lock to the ground (no sliding); phase comes from position, stride from leg length
 * pose transitions with anticipation + overshoot + settle (pose_track)
 * new poses: kneel (one knee), bend, arms crossed, hands behind back exists, lean, think
 * speech: asymmetric viseme smoothing (fast open, slow close) + head nods on stressed syllables
 * secondary motion: coat hem and scarf lag behind with a damped spring (spring_sway)
"""
from engine5 import *
import engine5

POSES.update({
    'kneel':   dict(torso=0.12, neck=0.05, ua_n=0.25, la_n=0.6, ua_f=0.2, la_f=0.9, th_n=0.02, sh_n=-1.62, th_f=1.42, sh_f=-1.48, ft_n=0.9, ft_f=0.0),
    'kneel_look': dict(torso=0.35, neck=-0.05, ua_n=0.55, la_n=0.35, ua_f=0.45, la_f=0.3, th_n=0.02, sh_n=-1.62, th_f=1.42, sh_f=-1.48, ft_n=0.9, ft_f=0.0),
    'bend':    dict(torso=0.62, neck=-0.45, ua_n=-0.45, la_n=0.25, ua_f=-0.55, la_f=0.3, th_n=-0.12, sh_n=-0.05, th_f=-0.2, sh_f=-0.05),
    'crossed': dict(torso=0.0, neck=0.02, ua_n=-0.45, la_n=2.9, ua_f=-0.35, la_f=1.3, th_n=0.05, sh_n=-0.02, th_f=-0.05, sh_f=-0.02),
    'think':   dict(torso=0.04, neck=0.12, ua_n=0.35, la_n=2.45, ua_f=0.45, la_f=1.9, th_n=0.05, sh_n=-0.02, th_f=-0.05, sh_f=-0.02),
    'lean':    dict(torso=-0.1, neck=0.06, ua_n=-0.2, la_n=0.6, ua_f=-0.3, la_f=0.5, th_n=0.18, sh_n=-0.05, th_f=-0.12, sh_f=-0.02),
    'present': dict(torso=0.05, neck=0.0, ua_n=0.9, la_n=0.5, ua_f=-0.08, la_f=0.15, th_n=0.05, sh_n=-0.02, th_f=-0.05, sh_f=-0.02),
})

POSES.update({
    'reach_back': dict(torso=0.02, neck=0.32, ua_n=-0.2, la_n=-0.02, ua_f=0.12, la_f=0.35, th_n=0.06, sh_n=-0.02, th_f=-0.06, sh_f=-0.02),
    'pocket':  dict(torso=0.03, neck=0.08, ua_n=0.18, la_n=-0.15, ua_f=-0.06, la_f=0.15, th_n=0.05, sh_n=-0.02, th_f=-0.05, sh_f=-0.02),
    'inspect': dict(torso=0.04, neck=0.22, ua_n=0.45, la_n=1.55, ua_f=-0.06, la_f=0.15, th_n=0.05, sh_n=-0.02, th_f=-0.05, sh_f=-0.02),
})

def P(p): return POSES[p] if isinstance(p, str) else p

# ------------------------------------------------------------------ pose transitions
def anticipate(u, ant=0.07, over=0.08):
    """0..1 with a small pull-back at the start and an overshoot that settles at the end."""
    u = clamp(u)
    k = ease_io(u)
    if u < 0.25: k -= ant * math.sin(math.pi * u / 0.25)
    if u > 0.55: k += over * math.sin(math.pi * (u - 0.55) / 0.45) * (1 - (u - 0.55) / 0.45 * 0.3)
    return k

def pose_track(keys, t, dur=0.5):
    """keys: [(time, pose)] or [(time, pose, transition_dur)]. Holds each pose, then moves to the next with anticipation."""
    cur = P(keys[0][1])
    for i in range(1, len(keys)):
        tk = keys[i][0]; d_ = keys[i][2] if len(keys[i]) > 2 else dur
        if t < tk: break
        nxt = P(keys[i][1])
        cur = blend(cur, nxt, anticipate((t - tk) / d_)) if t < tk + d_ else nxt
    return cur

def idle(pose, t, seed=0.0, k=1.0):
    """weight shift + slight arm drift so a held pose never looks frozen."""
    p = dict(pose)
    w = math.sin(t * 0.7 + seed)
    p['torso'] = p.get('torso', 0) + 0.012 * w * k
    p['neck'] = p.get('neck', 0) + 0.02 * math.sin(t * 0.9 + seed * 2) * k
    for s_ in ('n', 'f'):
        p['ua_' + s_] = p.get('ua_' + s_, 0) + 0.02 * math.sin(t * 1.1 + seed + (0 if s_ == 'n' else 1.7)) * k
    return p

# ------------------------------------------------------------------ planted walking
def _ank(side, ph, d, s, stride):
    J = fk3(0, 1000, d, walk3(ph, stride), s)
    return J['ank_' + side][0]

def walk_len(s=1.0, stride=1.0, who='jake'):
    s2 = s * CAST3[who].get('height', 1.0)
    a = _ank('n', math.pi / 2, 1, s2, stride); b = _ank('n', 3 * math.pi / 2, 1, s2, stride)
    return 2 * (a - b)

def planted(who, xnom, d, s=1.0, stride=1.0):
    """walk pose + render x for a figure whose hip should be at about xnom: the stance foot stays fixed on the ground."""
    s2 = s * CAST3[who].get('height', 1.0)
    L = walk_len(s, stride, who)
    ph = xnom * d * 2 * math.pi / L
    pm = ph % (2 * math.pi)
    if math.pi / 2 <= pm < 3 * math.pi / 2: side, start = 'n', ph - (pm - math.pi / 2)
    else: side, start = 'f', ph - ((pm - 3 * math.pi / 2) % (2 * math.pi))
    x_start = start * L / (2 * math.pi) * d
    anchor = x_start + _ank(side, start, d, s2, stride)
    return walk3(ph, stride), anchor - _ank(side, ph, d, s2, stride)

def walker(c, who, xnom, ground, d, s, t, move=1.0, rest=None, stride=1.0, **ex):
    """draw a walking figure with planted feet. move 0..1 blends from the rest pose into the walk (start/stop)."""
    rest = P(rest or 'stand')
    if move <= 0.001:
        return toon_figure(c, who, xnom, ground, d, s, idle(rest, t, x_seed(who)), t=t, **ex)
    wp, xr = planted(who, xnom, d, s, stride * (0.35 + 0.65 * move))
    pose = blend(rest, wp, ease_io(move))
    x = lerp(xnom, xr, ease_io(move))
    return toon_figure(c, who, x, ground, d, s, pose, t=t, **ex)

def x_seed(who): return (sum(map(ord, who)) % 17) * 0.37

def travel(t, t0, t1, x0, x1):
    """eased travel with a start-up and slow-down: returns (x, move weight 0..1)."""
    if t <= t0: return x0, 0.0
    if t >= t1: return x1, 0.0
    u = (t - t0) / (t1 - t0)
    ramp = 0.18
    e = ease_io(u)
    mv = clamp(min(u / ramp, (1 - u) / ramp))
    return lerp(x0, x1, e), mv

# ------------------------------------------------------------------ secondary motion
def spring_sway(xfunc, t, k=38.0, damp=7.0, gain=0.012, span=2.5, dt=1 / 60):
    """coat hem / scarf lag: a damped spring driven by the figure's acceleration. deterministic (re-simulated each frame)."""
    n = int(span / dt); y = v = 0.0
    tt = t - span
    xp = xfunc(tt - dt); xc = xfunc(tt)
    for _ in range(n):
        tt += dt
        xn = xfunc(tt)
        acc = (xn - 2 * xc + xp) / (dt * dt)
        v += (-k * y - damp * v - acc * gain) * dt
        y += v * dt
        xp, xc = xc, xn
    return clamp(y, -1.5, 1.5)

# ------------------------------------------------------------------ speech
def smooth_vis(track, att=0.65, rel=0.28):
    """fast attack, slower release on the mouth opening: fewer chattering frames, more fluid speech."""
    out = track.copy(); o = 0.0
    for i in range(len(track)):
        target = track[i, 0]
        o += (target - o) * (att if target > o else rel)
        out[i, 0] = o
    return out

def nods(track, fps=FPS):
    """per-frame head nod (radians) from stressed syllables: peaks of the opening envelope."""
    op = track[:, 0]; n = len(op); out = np.zeros(n)
    for i in range(2, n - 2):
        if op[i] > 0.62 and op[i] >= op[i - 1] and op[i] >= op[i + 1] and op[i] - min(op[i - 2:i]) > 0.25:
            for j in range(i, min(n, i + 14)):
                out[j] += 0.06 * math.sin(math.pi * (j - i) / 14)
    return out

_INV = {}
def planted_x(who, x, d, s=1.0, stride=1.0):
    """like planted(), but the hip moves at an even speed: x is where the hip should be; the walk phase adapts so feet stay locked."""
    key = (who, d, round(s, 3), round(stride, 3))
    if key not in _INV:
        L = walk_len(s, stride, who)
        xn = np.linspace(0, L, 513)
        xr = np.array([planted(who, v * d, d, s, stride)[1] * d for v in xn])
        xr -= xr[0]
        _INV[key] = (L, xn, xr)
    L, xn, xr = _INV[key]
    off0 = planted(who, 0.0, d, s, stride)[1] * d
    u = x * d - off0
    k = math.floor(u / L); rem = u - k * L
    nom = k * L + float(np.interp(rem, xr, xn))
    return planted(who, nom * d, d, s, stride)

def walker2(c, who, x, ground, d, s, t, move=1.0, rest=None, stride=1.0, **ex):
    """walk with planted feet and an even hip speed. x is the hip position (from travel())."""
    rest = P(rest or 'stand')
    if move <= 0.001:
        return toon_figure(c, who, x, ground, d, s, idle(rest, t, x_seed(who)), t=t, **ex)
    st = stride
    wp, xr = planted_x(who, x, d, s, st)
    return toon_figure(c, who, lerp(x, xr, ease_io(move)), ground, d, s, blend(rest, wp, ease_io(move)), t=t, **ex)

# ------------------------------------------------------------------ props held with a real grip
def grip_fist(c, hand, axis, s, skin, d):
    """a fist wrapped around a handle running along `axis` (radians, screen space)."""
    c.save(); c.translate(*hand); c.rotate(axis); c.scale(s, s)
    w = OW
    # palm/finger block: a rounded box across the handle
    rrect(c, -15, -17, 30, 34, 12); ink_fill(c, skin, w)
    side = 1 if d > 0 else -1
    for k in (-8, 0, 8):   # finger creases wrapping the grip
        c.move_to(k, -side * 2); c.line_to(k, side * 16); c.set_source_rgba(*INK); c.set_line_width(2.4); c.stroke()
    # thumb over the top of the handle
    c.move_to(-12, -side * 12); c.curve_to(-4, -side * 22, 10, -side * 20, 14, -side * 12)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*INK); c.set_line_width(12 + 2 * w); c.stroke()
    c.move_to(-12, -side * 12); c.curve_to(-4, -side * 22, 10, -side * 20, 14, -side * 12)
    c.set_source_rgba(*skin); c.set_line_width(12); c.stroke()
    c.restore()

def magnifier6(c, hand, elbow, d, s, t):
    fa = math.atan2(hand[1] - elbow[1], hand[0] - elbow[0])
    axis = fa + 0.35 * d          # handle continues the forearm, tipped a little toward the ground
    ux, uy = math.cos(axis), math.sin(axis)
    def P_(L): return (hand[0] + ux * L * s, hand[1] + uy * L * s)
    w = OW
    a, b = P_(-20), P_(46)
    for col, lw in ((INK, 13 + 2 * w), (hexc('4a2e1a'), 13)):
        c.move_to(*a); c.line_to(*b); c.set_source_rgba(*col); c.set_line_width(lw * s); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    fx, fy = P_(50)
    c.move_to(*P_(42)); c.line_to(fx, fy); c.set_source_rgba(*hexc('c9b26a')); c.set_line_width(9 * s); c.stroke()
    cx, cy = P_(50 + 34)
    ell(c, cx, cy, 34 * s, 34 * s); ink_fill(c, hexc('c9b26a'), w * s)
    ell(c, cx, cy, 26 * s, 26 * s); fill(c, (0.75, 0.85, 0.95, 0.55))
    c.move_to(cx - 12 * s, cy - 14 * s); c.line_to(cx - 2 * s, cy - 20 * s); c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(3 * s); c.stroke()
    grip_fist(c, hand, axis, s, engine3.PROP_HOOK.get('skin', (0.9, 0.75, 0.6, 1)), d)
    PROP_POS['magnifier'] = (cx, cy)

_prop5 = engine3.PROP_HOOK['fn']
def prop6(c, kind, hand, elbow, d, s, t):
    if kind == 'magnifier': return magnifier6(c, hand, elbow, d, s, t)
    return _prop5(c, kind, hand, elbow, d, s, t)
engine3.PROP_HOOK['fn'] = prop6
engine3.PROP_HOOK['grip'] = ('magnifier',)

# ------------------------------------------------------------------ natural pacing
def travel2(t, t0, x0, x1, speed=250.0, ramp=0.45):
    """constant cruising speed with short speed-up / slow-down (trapezoid velocity). returns (x, move 0..1)."""
    D_ = abs(x1 - x0); sg = 1 if x1 >= x0 else -1
    ramp = min(ramp, D_ / speed)          # ramps cover speed*ramp/2 each
    cruise = (D_ - speed * ramp) / speed
    T_ = 2 * ramp + cruise
    u = t - t0
    if u <= 0: return x0, 0.0
    if u >= T_: return x1, 0.0
    if u < ramp: dist = 0.5 * speed / ramp * u * u; v = u / ramp
    elif u < ramp + cruise: dist = speed * ramp / 2 + speed * (u - ramp); v = 1.0
    else:
        r = T_ - u; dist = D_ - 0.5 * speed / ramp * r * r; v = r / ramp
    return x0 + sg * dist, v
def travel2_end(t0, x0, x1, speed=250.0, ramp=0.45):
    D_ = abs(x1 - x0); ramp = min(ramp, D_ / speed); return t0 + 2 * ramp + (D_ - speed * ramp) / speed

# ------------------------------------------------------------------ hands v6: four fingers + thumb
_HANDS = {
    #          finger (angle, length, curl) x4 (top to bottom), thumb (angle, length, bend)
    'relax': ([(-0.10, 19, 0.5), (-0.03, 21, 0.55), (0.04, 20, 0.6), (0.10, 16, 0.65)], (-0.75, 15, 0.5)),
    'open':  ([(-0.30, 20, 0.12), (-0.10, 23, 0.08), (0.10, 22, 0.08), (0.30, 18, 0.12)], (-1.05, 17, 0.2)),
    'point': ([(-0.04, 26, 0.0), (0.06, 11, 1.9), (0.10, 10, 2.0), (0.14, 9, 2.0)], (-0.55, 13, 0.9)),
}
def toon_hand6(c, wrist, elbow, d, s, kind, col):
    if engine3.PROP_HOOK.get('gloves'): col = engine3.PROP_HOOK['gloves']
    ang = math.atan2(wrist[1] - elbow[1], wrist[0] - elbow[0])
    c.save(); c.translate(*wrist); c.rotate(ang); c.scale(s, s * d)
    w = OW * 0.85; c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    dk = shade(col, 0.82)
    if kind == 'pocket':      # hand tucked into the coat pocket: the flap covers the wrist
        c.restore()
        coat = engine3.PROP_HOOK.get('coat', (0.55, 0.5, 0.4, 1)); px_, py_ = wrist[0] + d * 13 * s, wrist[1] + 6 * s
        poly(c, [(px_ - d * 15 * s, py_ - 8 * s), (px_ + d * 17 * s, py_ - 10 * s), (px_ + d * 18 * s, py_ + 2 * s), (px_ - d * 14 * s, py_ + 5 * s)])
        ink_fill(c, shade(coat, 0.9), OW * s * 0.6)
        return
    if kind == 'fist':
        rrect(c, -2, -14, 30, 28, 11); ink_fill(c, col, w)
        for k in range(3):
            y = -7 + k * 7
            c.move_to(28, y); c.line_to(21, y); c.set_source_rgba(*INK); c.set_line_width(2.0); c.stroke()
        c.move_to(5, -10); c.curve_to(11, -15, 19, -14, 22, -8)
        c.set_source_rgba(*INK); c.set_line_width(2.2); c.stroke()
        c.restore(); return
    fingers, thumb = _HANDS.get(kind, _HANDS['relax'])
    def finger(p0, a, L, cu, fw, fc):
        p1 = (p0[0] + math.cos(a) * L * 0.55, p0[1] + math.sin(a) * L * 0.55)
        a2 = a + cu; p2 = (p1[0] + math.cos(a2) * L * 0.5, p1[1] + math.sin(a2) * L * 0.5)
        for colr, lw in ((INK, fw + 2 * w), (fc, fw)):
            c.move_to(*p0); c.line_to(*p1); c.line_to(*p2); c.set_source_rgba(*colr); c.set_line_width(lw); c.stroke()
    # back fingers first so each finger keeps its own outline
    for i in (3, 2, 1, 0):
        a, L, cu = fingers[i]
        finger((18, -8.5 + i * 5.7), a, L, cu, 7.6 if i < 3 else 6.8, col if i == 0 else (col if i == 1 else dk))
    rrect(c, -3, -12, 26, 24, 10); ink_fill(c, col, w)          # palm
    ta, tl, tb = thumb
    finger((10, -9), ta, tl, tb, 8.0, col)
    c.restore()
engine3.toon_hand = toon_hand6
toon_hand = toon_hand6
