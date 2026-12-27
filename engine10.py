"""engine10: believable arms. Tapered sleeves with elbow and cuff, hands that turn at the wrist, and gestures built the way people
make them: the hand is prepared before the stressed word, lands on it, stays up while the thought lasts, then sinks back.
Upper arm leads, forearm follows, wrist trails (overlapping action)."""
import math, random, cairo
from engine9 import *
import engine3, engine6, engine7

# ================================================================== sleeve
def _arm_pts(sh, elb, hand, n=54):
    m1 = [(sh[i] + elb[i]) / 2 for i in (0, 1)]; m2 = [(elb[i] + hand[i]) / 2 for i in (0, 1)]; out = []
    for k in range(n + 1):
        u = k / n
        if u < 0.25: v = u / 0.25; p = [lerp(sh[i], m1[i], v) for i in (0, 1)]
        elif u > 0.75: v = (u - 0.75) / 0.25; p = [lerp(m2[i], hand[i], v) for i in (0, 1)]
        else: v = (u - 0.25) / 0.5; p = [(1 - v) ** 3 * m1[i] + 3 * v * (1 - v) * elb[i] + v ** 3 * m2[i] for i in (0, 1)]
        out.append((u, p[0], p[1]))
    return out
def _arm_w(u):      # shoulder -> elbow -> cuff, in units of the limb width
    return lerp(1.16, 0.98, u / 0.45) if u < 0.45 else (lerp(0.98, 1.0, (u - 0.45) / 0.1) if u < 0.55 else lerp(1.0, 0.8, (u - 0.55) / 0.45))
def limb10(c, sh, elb, hand, w, col, s, d, near):
    P_ = _arm_pts(sh, elb, hand); ol = OW * s
    ex_, ey = hand[0] - elb[0], hand[1] - elb[1]; L = math.hypot(ex_, ey) or 1; ux, uy = ex_ / L, ey / L
    def shape(g, u0=0.0):
        c.new_path()
        for u, x, y in P_:
            if u < u0 or u > 0.97: continue
            c.new_sub_path(); c.arc(x, y, w * _arm_w(u) / 2 + g, 0, math.tau)
    shape(ol); c.set_source_rgba(*INK); c.fill()
    if near:                                                   # the shoulder grows out of the coat: no outline across the chest side
        c.new_path(); ell(c, sh[0] + d * w * 0.34, sh[1] + w * 0.12, w * 0.5, w * 0.46); fill(c, col)
    shape(0); c.set_source_rgba(*col); c.fill()
    c.save(); shape(0); c.clip()
    c.new_path()                                               # shade along the side away from the light
    for u, x, y in P_: c.new_sub_path(); c.arc(x + d * w * 0.42, y + w * 0.2, w * _arm_w(u) * 0.4, 0, math.tau)
    c.set_source_rgba(*SHADOW); c.fill()
    a1 = math.atan2(elb[1] - sh[1], elb[0] - sh[0]); a2 = math.atan2(uy, ux); bend = abs((a2 - a1 + math.pi) % math.tau - math.pi)
    if bend > 0.35:                                            # cloth folds on the inside of the elbow
        mx, my = (sh[0] + hand[0]) / 2 - elb[0], (sh[1] + hand[1]) / 2 - elb[1]; m = math.hypot(mx, my) or 1; ix, iy = mx / m, my / m
        k = clamp((bend - 0.35) / 0.8)
        px, py = P_[len(P_) // 2][1:]
        for q in (-0.28, 0.0, 0.28):
            bx, by = px + ix * w * 0.52 + (-iy) * q * w, py + iy * w * 0.52 + ix * q * w
            c.move_to(bx, by); c.line_to(bx - ix * w * (0.34 if q == 0 else 0.24) * k, by - iy * w * (0.34 if q == 0 else 0.24) * k)
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*INK[:3], 0.75); c.set_line_width(ol * 0.55); c.stroke()
    c.restore()
    hx, hy = hand[0] - ux * w * 0.22, hand[1] - uy * w * 0.22  # cuff
    for off, lw_, cc in ((0.0, 0.42 * w + 2 * ol, INK), (0.0, 0.42 * w, shade(col, 0.88))):
        r = w * 0.45 + (ol if cc is INK else 0)
        c.move_to(hx - uy * r, hy + ux * r); c.line_to(hx + uy * r, hy - ux * r); c.set_line_cap(cairo.LINE_CAP_BUTT); c.set_source_rgba(*cc[:3], 1); c.set_line_width(lw_); c.stroke()
engine3.ARM_HOOK['limb'] = limb10; engine3.ARM_HOOK['hand'] = 1.12
engine6._HANDS.update({
    'relax': ([(0.02, 20, 0.45), (0.08, 22, 0.5), (0.14, 21, 0.55), (0.20, 17, 0.6)], (-0.55, 16, 0.55)),
    'palm':  ([(-0.42, 21, -0.18), (-0.24, 24, -0.15), (-0.08, 23, -0.12), (0.08, 19, -0.08)], (-1.25, 18, -0.1)),
    'pinch': ([(-0.30, 24, 0.55), (0.25, 22, 0.35), (0.48, 20, 0.35), (0.70, 16, 0.35)], (-0.95, 19, 0.95)),
    'chop':  ([(-0.05, 23, 0.03), (0.0, 25, 0.03), (0.05, 24, 0.03), (0.1, 20, 0.04)], (-0.85, 15, 0.35)),
})

# ================================================================== gesture vocabulary: (upper arm, elbow bend, wrist, hand) near / far
HANG = (-0.03, 0.17, 0.10, 'relax'); HANG_F = (-0.02, 0.20, 0.10, 'relax')
POCKET = (-0.30, 0.42, 0.0, 'pocket')
SHAPES = {
    'small':   ((0.10, 0.95, 0.10, 'relax'), None),
    'offer':   ((0.26, 1.30, 0.30, 'palm'), None),
    'offer_f': (None, (0.42, 1.10, 0.30, 'palm')),
    'both':    ((0.20, 1.22, 0.25, 'palm'), (0.46, 1.05, 0.30, 'palm')),
    'precise': ((0.36, 1.72, 0.25, 'pinch'), None),
    'point':   ((0.72, 0.92, 0.0, 'point'), None),
    'chop':    ((0.34, 1.28, 0.05, 'chop'), None),
    'chest':   ((-0.06, 2.28, 0.25, 'relax'), None),
    'shrug':   ((0.06, 1.45, 0.55, 'palm'), (0.34, 1.30, 0.55, 'palm')),
    'small_f': (None, (0.22, 0.95, 0.05, 'relax')),
}
MANNER = {      # what each person reaches for, how often they gesture at all, how big, and how the arms rest
    'jake':    dict(use=('precise', 'offer', 'small', 'point', 'precise'), often=0.62, size=0.9, rest=(POCKET, HANG_F)),
    'david':   dict(use=('offer', 'both', 'small', 'offer_f', 'chest'), often=0.8, size=1.0, rest=(HANG, HANG_F)),
    'hale':    dict(use=('chop', 'point', 'offer', 'both'), often=0.85, size=1.05, rest=(HANG, HANG_F)),
    'rollins': dict(use=('small', 'offer', 'small_f'), often=0.55, size=0.85, rest=(HANG, HANG_F)),
    'max':     dict(use=('small',), often=0.12, size=0.7, rest=((0.0, 0.1, 0.05, 'relax'), (0.0, 0.1, 0.05, 'relax'))),
}
def manner(who): return MANNER.get(who, dict(use=('small', 'offer'), often=0.6, size=0.9, rest=(HANG, HANG_F)))
def pick_shape(who, text, r):
    q = text.lower()
    if any(w in q for w in ("don't know", 'nothing', 'who knows', 'no idea', 'how could')) and who != 'max': return 'shrug'
    if any(w in q for w in (' i ', "i'm", 'my ', "i've")) and who == 'david' and r.random() < 0.35: return 'chest'
    return r.choice(manner(who)['use'])

def arm_plan(who, lines, seed=0):
    """lines = [(start, end, text, [beat times], shape or None)] of this speaker -> [(t0, seconds, shape or None)], [accent times]."""
    r = random.Random(f'{who}{seed}'); m = manner(who); K, acc = [], []; last = None
    for (s, e, text, bt, want) in lines:
        if want == 'none': continue
        i = 0
        while i < len(bt):
            grp = [bt[i]]                                      # beats that belong to one thought: the hand stays up between them
            while i + 1 < len(bt) and bt[i + 1] - grp[-1] < 1.7 and len(grp) < 3: i += 1; grp.append(bt[i])
            i += 1
            if not want and r.random() > m['often']: continue
            sh = want or pick_shape(who, text, r)
            for _ in range(3):
                if sh != last or want: break
                sh = pick_shape(who, text, r)
            last = sh; prep = r.uniform(0.6, 0.82)
            K.append((grp[0] - prep, prep + 0.04, sh)); acc += grp[1:] if len(grp) > 1 else []
            K.append((min(max(grp[-1] + r.uniform(0.55, 0.9), 0), e + 0.5), r.uniform(0.75, 1.05), None))
    K.sort(key=lambda k: k[0]); out = []
    for i, k in enumerate(K):                                  # going straight from one gesture to the next instead of dropping in between
        if k[2] is None and i + 1 < len(K) and K[i + 1][0] < k[0] + 0.45: continue
        out.append(k)
    return out, acc
def _mj(u): u = clamp(u); return u * u * u * (10 + u * (-15 + 6 * u))      # minimum-jerk curve: how real hands speed up and slow down
def _target(who, sh, side):
    rest = manner(who)['rest'][side]
    if sh is None or SHAPES[sh][side] is None: return rest
    g = SHAPES[sh][side]; k = manner(who)['size']
    return (lerp(rest[0], g[0], k), lerp(rest[1], g[1], k), g[2], g[3])
def arm_state(who, plan, t):
    """((ua, la, wrist, hand) near, (…) far, energy 0..1). The three joints run on slightly delayed clocks."""
    keys, acc = plan; out = []; lift = 0.0
    for side in (0, 1):
        rest = manner(who)['rest'][side]; v = list(rest[:3]); hand = rest[3]; lags = (0.0, 0.07, 0.15)
        for t0, dur, sh in keys:
            if t < t0: break
            g = _target(who, sh, side)
            for j in range(3): v[j] = lerp(v[j], g[j], _mj((t - lags[j] - t0) / dur))
            leave = 0.12 if hand == 'pocket' else (0.86 if g[3] == 'pocket' else 0.4)
            if t - t0 > leave * dur: hand = g[3]
            if side == 0: lift = lerp(lift, 0.0 if sh is None else 1.0, _mj((t - t0) / dur))
        up = clamp((v[1] - 0.5) / 0.6)
        for b in acc:                                          # a beat while the hand is up: quick dip of the forearm, the wrist whips after it
            u = t - b
            if -0.16 < u < 0.6:
                p = _mj((u + 0.16) / 0.16) if u < 0 else math.exp(-u * 6.5) * math.cos(u * 7)
                v[1] -= 0.20 * p * up; v[0] += 0.05 * p * up
            u -= 0.06
            if -0.16 < u < 0.6: v[2] += 0.32 * (_mj((u + 0.16) / 0.16) if u < 0 else math.exp(-u * 6) * math.cos(u * 8)) * up
        v[0] += 0.035 * up * math.sin(t * 2.3 + side); v[1] += 0.07 * up * math.sin(t * 3.1 + 1.1 + side * 0.6); v[2] += 0.08 * up * math.sin(t * 3.1 + 0.4 + side * 0.6)   # a raised hand is never frozen
        out.append((v[0], v[1], v[2], hand))
    return out[0], out[1], lift
def apply_arms(pose, ex, who, plan, t, seed=0.0, near_busy=False, room=999.0):
    """blend the arms into a pose. Poses that already do something with an arm keep it; only arms that would just hang are taken over."""
    n, f, lift = arm_state(who, plan, t); p = dict(pose); hands = [None, None]
    q = clamp((330.0 - room) / 130.0)                          # someone stands right in front: keep the hands close to one's own chest
    if q > 0: n, f = [(a - e_ * q * clamp((b - 0.5) / 0.6), b + e_ * q * clamp((b - 0.5) / 0.6), w_, h) for (a, b, w_, h), e_ in ((n, 0.55), (f, 0.9))]
    sway = lambda q: 0.018 * math.sin(t * 0.83 + seed * 3 + q) + 0.010 * math.sin(t * 1.9 + seed + q * 2)
    for side, st in (('n', n), ('f', f)):
        k = 1 - clamp((abs(p['ua_' + side] - (0.1 if side == 'n' else -0.08)) + abs(p['la_' + side] - 0.15) - 0.12) / 0.45)
        if side == 'n' and near_busy: k = 0.0
        if k <= 0: continue
        p['ua_' + side] = lerp(p['ua_' + side], st[0] + sway(0.0 if side == 'n' else 1.3), k); p['la_' + side] = lerp(p['la_' + side], st[1] + sway(0.7), k)
        ex['wr_' + side] = lerp(0.0, st[2] + 2 * sway(2.0), k); hands[0 if side == 'n' else 1] = st[3] if (k > 0.6 or st[3] != 'pocket') else 'relax'
    p['torso'] = p['torso'] + 0.022 * lift; return p, hands

# folded arms use the same sleeves
_fold7 = engine3.FOLD_HOOK['fn']; _FD = [1]
engine7.noodle = lambda c, pts, w, col, s, *a: limb10(c, *pts, w, col, s, _FD[0], False)
def fold10(c, J, sh_n, sh_f, d, *a): _FD[0] = d; return _fold7(c, J, sh_n, sh_f, d, *a)
engine3.FOLD_HOOK['fn'] = fold10

def weight_shift(pose, t, seed):
    """now and then a standing person settles onto the other leg."""
    r = random.Random(int(seed * 997) + 5); a = 0.0; T0 = r.uniform(1.0, 5.0); side = 1
    while T0 < t: a = lerp(a, side, _mj((t - T0) / 1.3)); side = -side * r.choice((1, 1, 0.3)); T0 += r.uniform(5.5, 10.5)
    p = dict(pose); q = 0.022 * a
    p['torso'] = p['torso'] + 0.8 * q; p['neck'] = p.get('neck', 0) - 0.6 * q
    p['th_n'] = p['th_n'] - q; p['th_f'] = p['th_f'] - q; p['sh_n'] = p['sh_n'] - max(0, q); p['sh_f'] = p['sh_f'] - max(0, -q); return p
