"""engine13: acting. The simulated body of engine12 now plays ordinary scenes too (arms, head and cloth follow with weight), can be seen from
any angle (draw_yaw), and thinks before it speaks: breath, glances away, swallowing, small doubts. Also props, seats, doors, weather, stairs, cars."""
import math, random, cairo, cv2
import numpy as np
from engine12 import *
import engine3, engine5, engine12

# ================================================================== the springy body for conversation scenes
class Fig:
    """just enough of a Puppet for the drawing functions."""
    def __init__(self, who, s, ground, seed=0.0): spec = CAST3[who]; self.who, self.s, self.b, self.ground, self.seed, self.hat_at = who, s, spec.get('build', 1.0), ground, seed, None
_ST = {}; CAPTURE = {'on': False, 'got': {}}; LIFE = {}
_old_figure = engine3.toon_figure
def _rest_ex(ex): return {k: v for k, v in ex.items() if k not in ('prop', 'ik_n', 'ik_k', 'ik_kf', 'ik_f', 'ik_fs', 'ik_bend', 'wr_n', 'wr_f', 'sway', 'yaw', 'fold')}
def pose_joints(who, x, ground, d, s, pose, t, hands, ex):
    """angles from the stage -> goals for the springs -> the joints that engine12 draws."""
    spec = CAST3[who]; b = spec.get('build', 1.0); s = s * spec.get('height', 1.0); A = engine3.fk3(x, ground, d, pose, s); key = (who, round(ex.get('blink_ph', 0.0), 3)); ta = pose['torso']
    br = math.sin(t * 1.7 + x * .01); goal = dict(a=np.array([ta, .22 * ta + .05 + .012 * br]), hd=np.array([ta + pose.get('neck', 0)]), hip=np.array(A['hip']), n=np.zeros(2), f=np.zeros(2))
    for q in 'nf': ua = ta + pose['ua_' + q]; la = ua + pose['la_' + q]; goal[q] = np.array([math.sin(ua) * UARM + math.sin(la) * FARM, -math.cos(ua) * UARM - math.cos(la) * FARM])
    S = _ST.get(key); dt = t - S['t'] if S else 9
    if not S or not -1e-6 <= dt <= .075 or S['d'] != d or abs(S['x'] - x) > 90 * s:
        S = _ST[key] = dict(t=t, d=d, x=x, sp={k: Spring(v) for k, v in goal.items()}, hem=Spring(np.array(A['knee_n']) * .5 + np.array(A['knee_f']) * .5), tail=None); dt = 0
    n = max(1, int(round(dt * 240))) if dt > 1e-6 else 0
    for _ in range(n):
        h = dt / n; P = S['sp']; P['a'].step(goal['a'], 1.9, .78, h); P['hd'].step(goal['hd'], 2.6, .66, h); P['hip'].step(goal['hip'], 6.0, 1.0, h); P['n'].step(goal['n'], 3.4, .68, h); P['f'].step(goal['f'], 3.1, .70, h)
    S.update(t=t, d=d, x=x); P = S['sp']; ta, bd = P['a'].y; hd = float(P['hd'].y[0]); hip = P['hip'].y.copy(); g = ground
    up = lambda a: np.array([d * math.sin(a), -math.cos(a)]); mid = hip + up(ta - bd / 2) * SPINE * .5 * s; sh = mid + up(ta + bd / 2) * (SPINE * .5 + NECK_UP) * s; sh[1] -= br * 2.2 * s; pa = ta + bd / 2; perp = np.array([d * math.cos(pa), math.sin(pa)])
    sn = sh - perp * 34 * s * b + np.array([0, 6 * s]); sf = sh + perp * 26 * s * b + np.array([0, 4 * s]); neck = sh - up(pa) * NECK_UP * s * .4; head = neck + up(lerp(pa, hd, .72)) * 74 * s
    J = dict(hip=hip, mid=mid, sh=sh, neck=neck, head=head, head_ang=hd, sn=sn, sf=sf, d=d, pa=pa, flip=d, tw=0.0, rx=float(x), ground=g, run=None, back=False, prop=None, kick=0.0, zn=1.0, zf=1.0, hands=hands, look=(0, 0), face=FACES['calm'], ex=_rest_ex(ex))
    for q, S0 in (('n', sn), ('f', sf)):
        H_ = P[q].y; tg = S0 + np.array([d * H_[0], -H_[1]]) * s
        ik = ex.get('ik_' + q)
        if ik is not None:
            if isinstance(ik[0], str): B = {'head': head, 'neck': neck, 'hip': hip}[ik[0]]; w = np.array([B[0] + d * ik[1] * s, B[1] + ik[2] * s])
            else: w = np.array(ik, float)
            tg = tg + (w - tg) * ex.get('ik_k' if q == 'n' else 'ik_kf', 1.0)
        fs = ex.get('ik_fs', 1.0) if q == 'n' else 1.0; e, h = ik2(S0, tg, UARM * s * fs, FARM * s * fs, d); J['e' + q], J['h' + q] = np.array(e), np.array(h); wr = -d * (ex.get('wr_' + q, 0.0) + pose.get('wr_' + q, 0.0)); v = J['e' + q] - J['h' + q]; J['w' + q] = J['h' + q] + np.array([v[0] * math.cos(wr) - v[1] * math.sin(wr), v[0] * math.sin(wr) + v[1] * math.cos(wr)])
        J['k' + q], J['a' + q], J['t' + q] = np.array(A['knee_' + q]), np.array(A['ank_' + q]), pose.get('ft_' + q, 0.0)
        J['k' + q] = J['k' + q] + (hip - np.array(A['hip'])) * .5
    leg = (J['kn'] + J['kf']) / 2
    for _ in range(n): S['hem'].step(leg, 2.0, .36, dt / n)
    J['hem'] = np.clip(S['hem'].y - leg, -46 * s, 46 * s); an = neck + np.array([d * 12 * s, 8 * s]); T = S['tail']
    if T is None: T = S['tail'] = [an + np.array([d * 2 * i * s, 19 * s * i]) for i in range(5)]; S['tail0'] = [q.copy() for q in T]
    for _ in range(max(0, n // 2)):
        h = dt / max(1, n // 2); new = [an] + [T[i] + (T[i] - S['tail0'][i]) * .965 + np.array([0, 1500 * s * h * h]) for i in range(1, 5)]
        for _k in range(5):
            for i in range(1, 5):
                dv = new[i] - new[i - 1]; L = np.hypot(*dv) or 1; c_ = dv * (1 - 19 * s / L)
                if i == 1: new[i] = new[i] - c_
                else: new[i - 1] = new[i - 1] + c_ * .5; new[i] = new[i] - c_ * .5
            new[0] = an
        S['tail0'], T = T, new
    S['tail'] = T; J['tail'] = [q.copy() for q in T]; return Fig(who, s, g, ex.get('blink_ph', 0.0)), J
def toon_figure13(c, who, x, ground, d=1, s=1.0, pose=None, t=0.0, hands=('relax', 'relax'), **ex):
    if 'fold' in ex and ex['fold'] > .02 or who not in CAST3 or CAST3[who].get('height', 1) < .7: return _old_figure(c, who, x, ground, d, s, pose, t=t, hands=hands, **{k: v for k, v in ex.items() if k != 'yaw'})
    ex = think(who, t, d, dict(ex)); p, J = pose_joints(who, x, ground, d, s, pose or POSES['stand'], t, hands, ex); prop = ex.get('prop'); J['nohand'] = prop in engine3.PROP_HOOK.get('grip', ())
    boil_seed(t); yaw = ex.get('yaw')
    for k_ in ('paper', 'grip3', 'xy_n', 'xy_f', 'xy_head_n', 'xy_head_f', 'after', 'nohands', 'skiparm', 'rest3', 'elbow3'):
        if k_ in ex: J[k_] = ex[k_]; J['ex'].pop(k_, None)
    if CAPTURE['on']: CAPTURE['got'][who] = (p, J, prop); return J
    if yaw is not None:
        f_ = draw_yaw(c, p, J, t, yaw, x, ground, s=p.s, prop=FRONT_PROPS.get(prop), eye=(ground - J['head'][1]) / p.s - 20)
        if J.get('after'): J['after'](c, p, J, f_, yaw, p.s, t)
        return J
    if prop in GRIPPED: f_, o_ = GRIPPED[prop]; J['prop'] = lambda cc, x_, y_, a_, d_, s_: f_(cc, x_ + d_ * (o_ - 14) * s_, y_, d_, s_, t); prop = None
    draw_body(c, p, t, J=J); face_detail(c, J, d, p.s, CAST3[who], J['ex'], t)
    if prop: held13(c, prop, J, d, p.s, t)
    return J
def held13(c, prop, J, d, s, t):
    if prop in PROPS13: PROPS13[prop](c, J, d, s, t)
    elif engine3.PROP_HOOK.get('fn'): engine3.PROP_HOOK['fn'](c, prop, tuple(J['hn']), tuple(J['en']), d, s, t)
def install(stage):
    """switch a stage9-style module over to the new body."""
    import engine11
    stage.toon_figure = toon_figure13; engine11.toon_figure = toon_figure13; engine3.PROP_HOOK['fn13'] = True

# ================================================================== thinking: what a face does around the words
def life(who, t, spans):
    """spans = this person's lines [(start, end, text)] and, under 'them', everybody else's. Stored for think()."""
    LIFE[who] = spans
def _rnd(*k): return random.Random(hash(tuple(k)) & 0xffffffff)
def think(who, t, d, ex):
    L = LIFE.get(who)
    if not L or ex.get('mindless'): ex.pop('mindless', None); return ex
    mine, them = L['me'], L['them']; lk = ex.get('look', (d * .4, 0)); lk = list(lk if isinstance(lk, tuple) else (lk, 0.0)); add = lambda k, v: ex.__setitem__(k, ex.get(k, 0.0) + v); away = 0.0; vis = ex.get('vis')
    for i, (a, b, txt) in enumerate(mine):
        r = _rnd(who, i); side = -1 if r.random() < .6 else 1
        if a - .62 < t < a + .10:                          # finding the words: eyes leave, come back with the first word; a breath in
            u = (t - a + .62) / .72; away = max(away, math.sin(math.pi * clamp(u))); lk[1] += (-.55 if r.random() < .5 else .5) * away; add('brow', .30 * away)
            if vis is None and t > a - .24: ex['vis'] = (.16 * math.sin(math.pi * clamp((t - a + .24) / .24)), 0, .2)
        if a <= t < b:
            q = a + r.uniform(1.2, 1.9)                     # longer thoughts are not said into someone's eyes
            while q < b - .7:
                w = r.uniform(.55, .95)
                if q <= t < q + w: k = math.sin(math.pi * (t - q) / w) ** .6; away = max(away, k); lk[1] += r.choice((-.35, .45, .5)) * k; add('lid', .10 * k)
                q += w + r.uniform(1.5, 2.7)
        if b <= t < b + .9 and len(txt) > 24:               # after a long line: lips close, the throat works once
            u = (t - b) / .9; add('curve', -.25 * math.sin(math.pi * u)); ex['swallow'] = math.sin(math.pi * clamp((u - .35) / .4)) if .35 < u < .75 else 0.0
        if txt.rstrip().endswith('?') and b - .35 < t < b + .8: k = math.sin(math.pi * clamp((t - b + .35) / 1.15)); add('brow_l' if side < 0 else 'brow_r', .8 * k); add('tilt', .035 * side * k)
        if away > 0: lk[0] = lk[0] * (1 - away) - d * side * .75 * away; add('tilt', .02 * side * away)
    for i, (a, b, txt) in enumerate(them):                 # listening: eyes move between the other's eyes and mouth; the brow answers
        if a <= t < b + .3:
            r = _rnd(who, 'l', i); k = int((t - a) / .9); lk[1] += (0.0, .16, -.05, .10)[(k + i) % 4]; lk[0] += (.0, .07, -.07)[(k + i) % 3]
            q = a + (b - a) * r.uniform(.45, .8); w = .7
            if q < t < q + w: v = math.sin(math.pi * (t - q) / w); add('furrow' if r.random() < .5 else 'brow', .35 * v)
    ex['look'] = (clamp(lk[0], -1, 1), clamp(lk[1], -1, 1)); return ex
def face_detail(c, J, d, s, spec, ex, t, view='side'):
    """the small lines that make a drawn face look lived in; stronger with the feeling."""
    if view == 'back': return
    fo = d * 9 * s if view == 'side' else 0.0; fur = clamp(ex.get('furrow', 0)); sad = clamp(ex.get('sad', 0)); cv = ex.get('curve', 0.0); wide = ex.get('wide', 0); skin = hexc(spec['skin']); dk = shade(skin, .62); my = 44 * s; mx = fo * 1.1
    c.save(); c.translate(*J['head']); c.rotate(d * J['head_ang'] + d * ex.get('tilt', 0) * .6 * 0); c.set_line_cap(cairo.LINE_CAP_ROUND); L = lambda k, w: (c.set_source_rgba(*dk[:3], k), c.set_line_width(w * s), c.stroke())
    for q in (-1, 1): x0 = q * 22 * s + fo; c.move_to(x0 - 10 * s, -5.5 * s); c.curve_to(x0 - 4 * s, -9.5 * s - 2 * wide * s, x0 + 5 * s, -9.5 * s - 2 * wide * s, x0 + 11 * s, -5 * s); L(.45, 1.7)          # lid crease
    c.move_to(mx - 6 * s, my + 11 * s); c.curve_to(mx - 2 * s, my + 13.5 * s, mx + 2 * s, my + 13.5 * s, mx + 6 * s, my + 11 * s); L(.42, 1.9)                                                # under the lower lip
    k = clamp(abs(cv) * .9 + fur * .35 - .15)
    if k > .05:
        for q in (-1, 1): c.move_to(mx + q * 17 * s, my - 17 * s); c.curve_to(mx + q * 23 * s, my - 9 * s, mx + q * 23 * s, my - 3 * s, mx + q * 20 * s, my + 4 * s); L(.55 * k, 2.0)              # cheek folds
    if fur > .45:
        for q in (-1, 1): c.move_to(fo + q * 3.6 * s, -11 * s); c.line_to(fo + q * 2.6 * s, -19 * s); L(.65 * (fur - .3), 2.0)
    if sad > .4 or wide > .6:
        for i, w in enumerate((15, 11)): y = -29 * s - i * 6 * s; c.move_to(fo - w * s, y); c.curve_to(fo - 5 * s, y - 3 * s, fo + 5 * s, y - 3 * s, fo + w * s, y); L(.34 * max(sad, wide), 1.7)
    if ex.get('tear'): x0 = 24 * s * d + fo; u = ex['tear'] % 1; ell(c, x0, (14 + 30 * u) * s, 2.6 * s, 4 * s); fill(c, (.85, .93, 1, .8 * (1 - u ** 3)))
    c.restore()
    if ex.get('swallow'): u = ex['swallow']; n = J['neck']; ell(c, n[0] + d * 9 * s, n[1] - (4 + 7 * u) * s, 3.2 * s, 4 * s); fill(c, (*dk[:3], .5 * u))

# ================================================================== the body from any angle
def draw_yaw(c, p, J, t, yaw, cx, ground, s=None, D=1500.0, eye=330.0, lat=0.0, prop=None, part='all'):
    """yaw in degrees: 0 looks into the lens, 90 to the right (the usual side view), 180 away, negative = to the left. Everything in between works."""
    s = s or p.s; s0 = p.s; b = p.b; spec = CAST3[p.who]; d = J['d']; th = math.radians(yaw); sn_, cs = math.sin(th), math.cos(th); sg = 1 if sn_ >= 0 else -1; ac = abs(cs); boil_seed(t)
    coat, trou, shoe, skin = (hexc(spec[k]) for k in ('coat', 'trousers', 'shoes', 'skin')); back = cs < -.25; run = J['run'] is not None; dp = 44 * b; w1 = 52 * b
    def pr(f, l, h): X = f * sn_ - l * cs; Z = f * cs + l * sn_; S = D / (D - clamp(Z, -500, D * .66)); return np.array([cx + X * S * s, ground - (eye + (h - eye) * S) * s]), S, Z
    F = lambda q: ((q[0] - J['rx']) * d / s0, (p.ground - q[1]) / s0)            # side joint -> (forward, height)
    P = lambda q, l=0.0: (lambda f, h: pr(f, l, h))(*F(q))
    hw = lambda w, dep: math.hypot(w * cs, dep * sn_)
    hip, mid, sh = P(J['hip']), P(J['mid']), P(J['sh']); fh = F(J['sh'])[0]
    side = {'n': sg, 'f': -sg}                                                      # the limb that the side view calls near is the one nearer to the lens
    def limb(q):
        S0, E, Hd = limb_(q); g3 = J.get('grip3', {}).get(q); xy = J.get('xy_' + q); L1, L2 = UARM * s * S0[1], FARM * s * S0[1]; out = 1 if S0[0][0] >= sh[0][0] else -1
        if g3 is None and J.get('rest3') and not (xy is not None and xy[2] > .99): g3 = _rest3(q)
        if g3 is not None and (J.get('rest3') or J.get('elbow3')):       # the elbow bends in space: it drops and goes back, it never sticks out
            hs, y0 = F(J['sh'])[0] + (-30 if side[q] * sn_ > 0 else 14) * abs(sn_) ** 1.5, (p.ground - J['sh'][1]) / s0 - 13; H3 = np.array(g3, float); l0 = side[q] * (w1 - 6); a_, b_ = (hs, y0), (H3[0], H3[2]); L1, L2 = UARM, FARM; flat = abs(H3[1] - l0) * .5
            c1, h1 = ik2(a_, b_, L1, max(L1 * .6, L2 - flat * .2), 1); c2, _ = ik2(a_, b_, L1, max(L1 * .6, L2 - flat * .2), -1); e2 = min((c1, c2), key=lambda z: z[1] + z[0] * .55); E_ = pr(e2[0], lerp(l0, H3[1], .30) + side[q] * 7, e2[1]); H_ = pr(h1[0], H3[1], h1[1]); r3 = (S0, E_, H_)
            if xy is None or xy[2] <= .01: return r3
            S0, E, Hd = r3; L1, L2 = UARM * s * S0[1], FARM * s * S0[1]
        elif g3 is not None:                               # a point in the body's own space: (forward, sideways, height)
            H_ = pr(*g3); return S0, (_joint2(S0[0], H_[0], L1, L2, out, J.get('elbow_down', 1.0)), (S0[1] + H_[1]) / 2, (S0[2] + H_[2]) / 2), H_
        if xy is not None and xy[2] > .01:                 # a point in the picture, or beside the head
            tx, ty, k = xy[:3]
            if J.get('xy_head_' + q): hq = P(J['head']); tx, ty = hq[0][0] + sg * tx * s, hq[0][1] + ty * s
            if len(xy) > 4: L1, L2 = L1 * lerp(1, xy[4], k), L2 * lerp(1, xy[4], k)
            q0 = Hd[0] + (np.array([tx, ty], float) - Hd[0]) * k; el = _joint2(S0[0], q0, L1, L2, xy[3] if len(xy) > 3 else out * .4, 1.0); v = q0 - el; q0 = el + v / (np.hypot(*v) or 1) * min(np.hypot(*v), L2 * 1.12); return S0, (E[0] + (el - E[0]) * min(1, k * 1.5), E[1], E[2]), (q0, Hd[1], max(Hd[2], 40 if not back else -40))
        return S0, E, Hd
    def _rest3(q):
        kind = J['rest3']; kind = kind if isinstance(kind, tuple) else (kind,); br = 1.6 * math.sin(t * 1.7 + (q == 'f'))
        if kind[0] == 'table': f_, h_ = kind[1], kind[2]; return (f_ + (0 if q == 'n' else -16), side[q] * 20, h_ + 13 + br * .4)
        (hf, hh), (kf, kh) = F(J['hip']), F(J['k' + q]); u = .66 if kind[0] == 'lap' else .90; return (lerp(hf, kf, u) + (4 if q == 'n' else -6), side[q] * (15 if kind[0] == 'lap' else 25), lerp(hh, kh, u) + 40 + br)
    def limb_(q):
        l = side[q]; S_ = J['s' + q]; ds = (J['e' + q] - S_) * d / s0, (J['h' + q] - S_) * d / s0; hs = F(J['sh'])[0] + (-30 if side[q] * sn_ > 0 else 14) * abs(sn_) ** 1.5; y0 = (p.ground - J['sh'][1]) / s0 - 15; e = (hs + ds[0][0], y0 - ds[0][1] * d); h = (hs + ds[1][0], y0 - ds[1][1] * d); fwd = clamp(h[0] / 150)
        return pr(hs + l * J['tw'] * 12, l * (w1 - 6), y0 + 2), pr(e[0], l * lerp(w1 + 14, w1 + 4, fwd), e[1]), pr(h[0], l * lerp(w1 + 4, (w1 - 34) * (1 - lat), fwd), h[1])
    def arm(q):
        if q in J.get('skiparm', ()): J['sh_' + q] = limb_(q)[0][0]; return
        S0, E, Hd = limb(q); w = 31 * s * b; col_ = coat if q == 'n' or ac > .7 else shade(coat, .82); kd = J['hands'][0 if q == 'n' else 1]; _chain(c, [(S0[0], w * 1.14 * S0[1]), (E[0], w * E[1]), (Hd[0], w * .84 * Hd[1])], col_, s); v = Hd[0] - E[0]; L_ = np.hypot(*v) or 1; u = v / L_; r = w * .46
        if L_ > 14 * s: e0 = Hd[0] - u * 5 * s; n = np.array([-u[1], u[0]]) * r; [(c.move_to(*(e0 - n)), c.line_to(*(e0 + n)), c.set_line_cap(cairo.LINE_CAP_ROUND), c.set_source_rgba(*cc[:3], 1), c.set_line_width(ww), c.stroke()) for ww, cc in ((12 * s + 2 * OW * s, INK), (12 * s, shade(col_, .86)))]
        J['got_' + q] = tuple(Hd[0]); J['dir_' + q] = u
        if J.get('nohands') is True or J.get('nohands') == q or (J.get('after') and kd == 'pinch' and q == 'n') or (J.get('phone') and q == 'n'): return
        held_ = q == 'n' and prop is not None and getattr(prop, 'under', False)
        if held_: prop(c, Hd[0], u, s * Hd[1], t); kd = 'fist'
        hd = 1 if side[q] * cs < .001 or abs(sn_) > .5 and sg > 0 else -1; k2 = shade(skin, .88) if back and Hd[2] < 0 else skin; el = Hd[0] - u * 40 * s; big = s * 1.18 * Hd[1] * J['z' + q]
        if kd == 'fist' and ac > .8 and not back and Hd[2] > 60: engine12._fist_front(c, *Hd[0], big, skin)
        else: hand11(c, tuple(Hd[0]), tuple(el), sg if ac < .85 else -side[q], big, 'relax' if kd == 'pocket' else kd, k2)
        if q == 'n' and prop and not held_: prop(c, Hd[0], u, s * Hd[1], t)
    def leg(q):
        l = side[q]; H_, Kn, An = P(J['hip'], l * 19), P(J['k' + q], l * 23), P(J['a' + q], l * 20)
        if 'foot3' in J: An = pr(*J['foot3'][q]); o_ = 1 if An[0][0] >= H_[0][0] else -1; Kn = (_joint2(H_[0], An[0], THIGH * s * .88, SHIN * s * .92, o_ * 1.6, -.25), 1.0, 0.0)
        f = 1.0 if q == 'n' or ac > .7 else .8; up_ = clamp((p.ground - 12 * s0 - J['a' + q][1]) / s0 / 90)
        _chain(c, [(H_[0], 48 * s * b), (Kn[0], 38 * s * b * Kn[1]), (An[0], 27 * s * b * An[1])], shade(trou, f), s); r = An[1] * s; x, y = An[0]
        if ac > .8: engine12._shoe_front(c, x, y, r, shoe, max(up_, .62) if 'foot3' in J else up_, False, back, l)
        else:
            k = lerp(1.0, .62, ac / .8); c.save(); c.translate(x, y); c.rotate(sg * J['t' + q] * abs(sn_)); c.translate(sg * 8 * r * abs(sn_), 5 * r + (3 * r if cs > 0 else -2 * r) * ac); c.scale(sg * k, 1); c.move_to(-20 * r, -12 * r); c.curve_to(8 * r, -20 * r, 36 * r, -10 * r, 42 * r, 1 * r); c.curve_to(44 * r, 7 * r, 40 * r, 8 * r, 36 * r, 8 * r); c.line_to(-22 * r, 8 * r); c.close_path(); c.restore(); ink_fill(c, shade(shoe, f * 1.1), OW * s)
    Z = {q: limb(q)[2][2] for q in 'nf'}; front = [q for q in 'nf' if (Z[q] > 26 if ac > .5 else q == 'n' or Z[q] > 60)]
    mid_ = [q for q in front if q == 'f' and .02 < ac < .74 and not back and (limb(q)[2][0][0] - sh[0][0]) * sg > 26 * s]; front = [q for q in front if q not in mid_]      # the far arm goes behind the chest but over the legs
    if back: mid_ = []; front = [q for q in 'nf' if Z[q] > 6 or (q == 'n' and abs(sn_) > .3)]
    if part in ('all', 'body'):
        for q in sorted('nf', key=lambda q: Z[q]):
            if q not in front and q not in mid_: arm(q)
        seated = (J['kn'][0] - J['hip'][0]) * d > 70 * s0 and abs(J['kn'][1] - J['hip'][1]) < 60 * s0
        zk = {q: P(J['k' + q], side[q] * 23)[2] for q in 'nf'}; order = sorted('nf', key=lambda q: zk[q])
        for q in order: leg(q)
        # skirt of the coat: two panels that meet at the front (or fall as one behind)
        L = THIGH * min(spec.get('coatlen', 1.25), 1.3) * s; (hx, hy), HS = hip[0], hip[1]; W0 = hw(46 * b, 42 * b) * s; split = dp * sn_ * s * .8 if not back else 0; lag = J['hem'][0] * d / s0 * sn_
        for sd in sorted((-1, 1), key=lambda k: k * sg * -1):
            q = next(k for k in 'nf' if (-side[k] * (cs if abs(cs) > .05 else .05)) * sd > 0); Kn = P(J['k' + q], side[q] * 22); dx = clamp((Kn[0][0] - hx) / s, -110, 130) * (.75 if abs(sn_) > .5 else .35); lift = max(0, Kn[2] / 120) * 34 * ac + (52 if seated else 0); y1 = hy + L - lift * s
            if seated: y1 = min(y1, Kn[0][1] + 34 * s)
            o0 = hx + sd * W0; o1 = hx + sd * (W0 + 13 * s) + dx * s + lag * s * .8; m0 = hx + split; m1 = hx + split * 1.1 + dx * s * .7 + lag * s * .7
            c.new_path(); c.move_to(o0, hy - 24 * s); c.curve_to(o0 + sd * 5 * s, hy + 30 * s, o1, y1 - 50 * s, o1, y1); c.curve_to(lerp(o1, m1, .3), y1 + 8 * s, lerp(o1, m1, .7), y1 + 7 * s, m1, y1 - 2 * s); c.line_to(m0 - sd * 3 * s, hy - 24 * s); c.close_path(); ink_fill(c, coat if (sd * -sg > 0) or ac > .85 else shade(coat, .9), OW * s)
        [arm(q) for q in mid_]
        (mx, my), (sx, sy) = mid[0], sh[0]; Wm = hw(48 * b, 44 * b) * s; Ws = hw(w1, 47 * b) * s; tl = J['tw'] * 9 * s * ac
        T = [np.array(q) for q in ((hx - W0, hy - 18 * s), (mx - Wm, my), (sx - Ws, sy + 15 * s + tl), (sx - Ws * .52, sy - 8 * s), (sx + Ws * .52, sy - 8 * s), (sx + Ws, sy + 15 * s - tl), (mx + Wm, my), (hx + W0, hy - 18 * s))]
        c.new_path(); _spline(c, T); ink_fill(c, coat, OW * s); c.save(); c.new_path(); _spline(c, T); c.clip(); q0 = sx + (8 + 30 * abs(sn_) * 0) * s; c.move_to(q0, sy - 60 * s); c.curve_to(q0 + 16 * s, my, q0 - 6 * s, my + 60 * s, q0 + 4 * s, hy + 20 * s); c.line_to(q0 + 260 * s, hy + 20 * s); c.line_to(q0 + 260 * s, sy - 60 * s); c.close_path(); fill(c, SHADOW)
        fl = lambda a, k: a + dp * sn_ * s * k                                      # the front edge of the coat runs down the chest
        if spec.get('vest') and not back: poly(c, [(fl(sx, .8) - 17 * s, sy), (fl(sx, .8) + 17 * s, sy), (fl(hx, .8) + 9 * s, hy), (fl(hx, .8) - 9 * s, hy)]); ink_fill(c, hexc(spec['vest']), OW * s * .7)
        if not back: c.move_to(fl(sx, .85), sy + 60 * s); c.curve_to(fl(mx, .95), my, fl(mx, .95), my, fl(hx, .8), hy); c.set_source_rgba(*INK); c.set_line_width(2.8 * s); c.stroke()
        else: c.move_to(sx - dp * sn_ * s * .5, sy + 34 * s); c.line_to(hx - dp * sn_ * s * .4, hy); c.set_source_rgba(*INK[:3], .5); c.set_line_width(2.2 * s); c.stroke()
        if p.who == 'jake':
            for w_, cc in ((14, INK), (7, shade(coat, .75))): c.move_to(hx - 110 * s, hy - 22 * s); c.line_to(hx + 110 * s, hy - 22 * s); c.set_source_rgba(*cc[:3], 1); c.set_line_width(w_ * s); c.stroke()
        c.restore(); c.rectangle(hx - W0 + 3 * s, hy - 24 * s if p.who != 'jake' else hy - 11 * s, 2 * W0 - 6 * s, 14 * s if p.who != 'jake' else 6 * s); fill(c, coat)
        if spec.get('buttons') and not back:
            for k in range(5): ell(c, fl(lerp(sx, hx, k / 4), .8) + 8 * s, lerp(sy + 26 * s, hy - 8 * s, k / 4), 4.5 * s, 4.5 * s); ink_fill(c, hexc(spec['buttons']), 2 * s)
        nx, ny = sx + (P(J['neck'])[0][0] - sx) * .5, sy + 2 * s
        if not back:
            for q in (-1, 1): ox = fl(0, .55); poly(c, [(nx + ox * .5 + q * 4 * s, ny + 4 * s), (nx + ox * .35 + q * 32 * s * max(.6, ac), ny + 1 * s), (nx + ox * 1.35 + q * 8 * s, ny + 76 * s)]); ink_fill(c, shade(coat, .86), OW * s * .8)
        else: c.new_path(); c.move_to(nx - Ws * .55, ny - 4 * s); c.curve_to(nx - Ws * .3, ny + 14 * s, nx + Ws * .3, ny + 14 * s, nx + Ws * .55, ny - 4 * s); c.curve_to(nx + Ws * .3, ny - 14 * s, nx - Ws * .3, ny - 14 * s, nx - Ws * .55, ny - 4 * s); ink_fill(c, shade(coat, .86), OW * s * .8)
        if spec.get('scarf'):
            sc = hexc(spec['scarf'])
            if not back: T_ = [((q[0] - J['tail'][0][0]) * d / s0, (q[1] - J['tail'][0][1]) / s0) for q in J['tail']]; ax, ay = nx + (8 + 8 * abs(sn_)) * sn_ * s, ny + 8 * s; pts = [(ax + (a * sn_ + 5 * i * cs) * s, ay + b_ * s) for i, (a, b_) in enumerate(T_)]; [(c.move_to(*pts[0]), c.curve_to(*pts[1], *pts[2], *pts[3]), c.line_to(*pts[4]), c.set_line_cap(cairo.LINE_CAP_ROUND), c.set_source_rgba(*cc[:3], 1), c.set_line_width(ww), c.stroke()) for ww, cc in (((16 + 2 * OW) * s, INK), (16 * s, sc))]
            ell(c, nx, ny + 3 * s, 32 * s, 14 * s); ink_fill(c, sc, OW * s * .8)
        head_yaw(c, p, J, t, yaw, P(J['head']), s)
    if part in ('all', 'arm'):
        for q in sorted(front, key=lambda q: Z[q]): arm(q)
    if J.get('paper') and not back: paper3(c, J, pr, side, s, skin, t, cs)
    return pr
def _joint2(a, b, l1, l2, out, down):
    """elbow or knee in the picture: of the two possible places the one that lies further out / further down."""
    c1, _ = ik2(tuple(a), tuple(b), l1, l2, 1); c2, _ = ik2(tuple(a), tuple(b), l1, l2, -1); f = lambda p: out * p[0] + down * p[1]; return np.array(c1 if f(c1) >= f(c2) else c2)
def head_yaw(c, p, J, t, yaw, hd, s):
    spec = CAST3[p.who]; a = abs(yaw) % 360; a = 360 - a if a > 180 else a; dd = 1 if math.sin(math.radians(yaw)) >= 0 else -1; F = J['face']; bare = 'hat' in J or p.hat_at == (-9, 0, 0, 0); sp = {**spec, 'hat': 'none', 'hairstyle': 'short'} if bare else spec
    ex = dict(J['ex']) if 'ex' in J else dict(lid=F['lid'], brow=F['brow'], furrow=F['furrow'], sad=F['sad'], wide=F['wide'], look=J['look'], blink_ph=p.seed, mouth='flat', curve=-.5, hatshadow=.6 if sp['hat'] == 'fedora' else 0); hs = s * lerp(1, hd[1], .8); view = 'front' if a < 24 else ('side' if a < 122 else 'back'); ang = J['head_ang'] * abs(math.sin(math.radians(yaw))) * (1 if view != 'front' else 0); hp = tuple(hd[0])
    lk = ex.get('look', (0, 0)); lk = lk if isinstance(lk, tuple) else (lk, 0.0); ex['look'] = (abs(lk[0]) * dd if lk[0] * J['d'] > 0 else -abs(lk[0]) * dd, lk[1]) if view == 'side' else (0.0, lk[1]); ex.pop('tilt', None)
    if view == 'back' and a < 165:                         # three-quarter from behind: a sliver of cheek and the tip of the nose
        rx, ry = 60 * hs, 74 * hs; c.save(); c.translate(*hp); c.rotate(dd * ang); c.move_to(dd * rx * .5, -ry * .3); c.curve_to(dd * rx * 1.12, -ry * .25, dd * rx * 1.02, ry * .02, dd * rx * 1.15, ry * .20); c.curve_to(dd * rx * 1.24, ry * .30, dd * rx * 1.08, ry * .33, dd * rx * 1.04, ry * .42); c.curve_to(dd * rx * 1.02, ry * .7, dd * rx * .7, ry * .95, dd * rx * .3, ry * .9); c.close_path(); ink_fill(c, hexc(spec['skin']), OW * hs); c.restore()
    toon_head(c, dict(head=hp, head_ang=ang), dd, hs, sp, dict(ex, view=view, tilt=ang * .4), t); Q = dict(J, head=np.array(hp), head_ang=ang)
    if view != 'back': _face_over(c, Q, dd, hs, spec, F, 1 if view == 'side' else 0); face_detail(c, Q, dd, hs, spec, ex, t, view)
    elif not bare: c.save(); c.translate(*hp); c.rotate(dd * ang); c.new_path(); c.move_to(-57 * hs, -18 * hs); c.curve_to(-60 * hs, 26 * hs, -46 * hs, 44 * hs, -30 * hs, 48 * hs); c.line_to(0, 42 * hs); c.line_to(30 * hs, 48 * hs); c.curve_to(46 * hs, 44 * hs, 60 * hs, 26 * hs, 57 * hs, -18 * hs); c.close_path(); fill(c, hexc(spec['hair'])); (_crown(c, hs, spec) if spec['hat'] == 'none' and spec.get('hairstyle') != 'bald' else None); c.restore()
    if bare: (_hair(c, Q, dd, hs, spec) if view == 'side' else _hair_front(c, Q, hs, spec, view == 'back'))
PROPS13 = {}
def _crown(c, s, spec):
    """the hair of a hatless head seen from behind: no hairline, only the way it falls from the crown."""
    h = hexc(spec['hair']); c.move_to(-57 * s, -12 * s); c.curve_to(-60 * s, -88 * s, 60 * s, -88 * s, 57 * s, -12 * s); c.line_to(57 * s, 4 * s); c.line_to(-57 * s, 4 * s); c.close_path(); fill(c, h); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i, x in enumerate((-40, -22, -3, 17, 36)): c.move_to((4 + x * .12) * s, -56 * s); c.curve_to(x * .8 * s, -40 * s, x * 1.12 * s, -8 * s, x * 1.05 * s, (22 + 5 * (i % 2)) * s); c.set_source_rgba(*shade(h, .66)[:3], .75); c.set_line_width(2.4 * s); c.stroke()
    if spec.get('bun'):                                    # pinned up: a knot low on the crown, with its twist
        ell(c, 2 * s, -14 * s, 25 * s, 22 * s); ink_fill(c, shade(h, 1.08), 3.4 * s)
        for r_, a_ in ((15, .4), (8, 2.2)): c.new_path(); c.arc(2 * s, -14 * s, r_ * s, a_, a_ + 4.1); c.set_source_rgba(*shade(h, .62)[:3], .85); c.set_line_width(2.6 * s); c.stroke()
# ================================================================== a sheet of paper, held the way people hold one
def _finger(c, a, b, w, s, col):
    for g_, cc in ((2.6, INK), (0, col)): c.move_to(*a); c.line_to(*b); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width((w + 2 * g_) * s); c.set_source_rgba(*cc[:3], 1); c.stroke()
def paper_grips(o):
    """where the two hands are for a sheet described by o: dict(f, h, open 0..1, tilt, w, H, one=None|'n'|'f')."""
    f, h, w = o['f'], o['h'], o.get('w', 88); y = h + 34; dx = o.get('l', 0); return {'n': (f + 6, dx + w / 2 + 5, y), 'f': (f + 6, dx - w / 2 - 5, y)}
def paper3(c, J, pr, side, s, skin, t, cs):
    """the sheet as a curved surface in space. From the reader's side you see writing and thumbs, from the other side the blank back and the fingers."""
    o = J['paper']; f0, h0, w, HH, op, l0 = o['f'], o['h'], o.get('w', 88), o.get('H', 116), o.get('open', 1.0), o.get('l', 0); tilt = o.get('tilt', 30); trem = 1.2 * math.sin(t * 2.3) + .7 * math.sin(t * 5.1); one = o.get('one'); sgn = side['n']; roll = o.get('roll', 0.0)
    def q(u, v):                                           # u -1..1 across, v 0..1 up
        bow = (1 - u * u) * 11 * op; top = (v - .5) * tilt; y = HH * (v if v < .5 else .5 + (v - .5) * lerp(-.86, 1, op)); return pr(f0 + bow + (top if v < .5 or op > .5 else -4) + trem * v, l0 + sgn * u * w / 2 + roll * y * .35, h0 + y + roll * u * 14 - 5 * abs(u) ** 3 * v)[0]
    hand = lambda q_: pr(*J['grip3'][q_]); seen_back = cs > .12; hands = [k for k in 'fn' if one in (None, k)]
    for k in hands:                                        # palms go behind the edge first
        H_ = hand(k); u_ = 1 if k == 'n' else -1; e = q(u_, .30); v = e - H_[0]; m = H_[0] + v * .35; c.save(); c.translate(*m); c.rotate(math.atan2(v[1], v[0])); c.scale(s * H_[1], s * H_[1]); c.move_to(-17, -11); c.curve_to(-6, -17, 11, -17, 15, -9); c.curve_to(17, 0, 16, 10, 11, 15); c.curve_to(0, 18, -12, 14, -17, 10); c.close_path(); ink_fill(c, skin if seen_back else shade(skin, .92), 3.2); c.restore()
    N = 9; edge = [q(-1 + 2 * i / N, 0) for i in range(N + 1)] + [q(1, j / 8) for j in range(1, 9)] + [q(1 - 2 * i / N, 1) for i in range(1, N + 1)] + [q(-1, 1 - j / 8) for j in range(1, 8)]
    poly(c, [tuple(e) for e in edge]); col = hexc('e6dabb') if seen_back else hexc('f0e7cf'); ink_fill(c, col, 2.8 * s); c.save(); poly(c, [tuple(e) for e in edge]); c.clip()
    a, b = q(-1, .5), q(1, .5); c.move_to(*a); c.line_to(*b); c.set_source_rgba(.45, .38, .26, .55); c.set_line_width(1.7 * s); c.stroke()                                    # the fold
    g0, g1 = q(-1, .3), q(1, .3); G_ = cairo.LinearGradient(*g0, *g1); [G_.add_color_stop_rgba(z_, .25, .18, .10, k_) for z_, k_ in ((0, .20), (.35, .02), (.62, .0), (1, .16))]; c.set_source(G_); c.paint()
    r = random.Random(o.get('seed', 4))
    for i in range(9):                                     # handwriting; from behind only its ghost shines through
        v = .90 - i * .088
        if op < .6 and v > .5: continue
        x1 = .80 - r.uniform(0, .22) - (.75 if i == 8 else 0); pts = [q((-.80 + (x1 + .80) * k / 14) * (-1 if seen_back else 1) * (sgn if not seen_back else sgn), v + .012 * math.sin(k * 2.4 + i)) for k in range(15)]; c.move_to(*pts[0]); [c.line_to(*p_) for p_ in pts[1:]]
    c.set_source_rgba(.16, .15, .28, .16 if seen_back else .78); c.set_line_width(1.5 * s); c.stroke(); c.restore()
    for k in hands:
        u_ = 1 if k == 'n' else -1; sc = hand(k)[1]
        if seen_back:
            for i, (v, L) in enumerate(((.405, .23), (.325, .29), (.245, .28), (.17, .21))): _finger(c, q(u_ * 1.05, v), q(u_ * (1 - L * 2 * 88 / w * .8), v + .012), 9.6 - .7 * (i == 3), s * sc, skin if i < 3 else shade(skin, .95))
        else: _finger(c, q(u_ * 1.06, .20), q(u_ * .70, .30), 12.5, s * sc, skin); tip = q(u_ * .72, .295); ell(c, *tip, 3.2 * s, 2.6 * s); fill(c, tuple(min(1, x_ * 1.07) for x_ in skin[:3]) + (1,))
def folded_letter(c, x, y, sg, s, t, skin, k=1.0):
    """a folded letter between thumb and finger."""
    c.save(); c.translate(x, y); c.rotate(sg * (-.14 + .03 * math.sin(t * 2.1))); c.scale(sg * s, s); _finger(c, (-2, 6), (22, 7), 10, 1, shade(skin, .9)); poly(c, [(4, -26), (82, -31), (85, 17), (7, 23)]); ink_fill(c, hexc('e9dfc4'), 2.8); c.move_to(5, -3); c.line_to(84, -8); c.set_source_rgba(.45, .38, .26, .5); c.set_line_width(1.6); c.stroke()
    [(c.move_to(20, -16 + 7 * i), c.line_to(64 - 9 * i, -19 + 7 * i)) for i in range(2)]; c.set_source_rgba(.16, .15, .28, .7); c.set_line_width(1.8); c.stroke(); _finger(c, (-6, -4), (20, -7), 11.5, 1, skin); c.restore()
def lip_cigarette(c, J, pr_head, sg, s, t, ang=0.0, lit=1.0):
    """in the corner of the mouth."""
    hx, hy = pr_head; x, y = hx + sg * 17 * s, hy + 47 * s; c.save(); c.translate(x, y); c.rotate(sg * (.16 + ang)); c.scale(sg * s, s); c.rectangle(-3, -2.8, 33, 5.6); ink_fill(c, hexc('f0eadc'), 1.8); c.rectangle(-3, -2.8, 9, 5.6); fill(c, hexc('c89a5a'))
    if lit > 0: ell(c, 31, 0, 3.6, 3.4); fill(c, (1, .42 + .3 * lit, .15, 1))
    c.restore(); return x + sg * 31 * s, y + 5 * s
def lighter(c, x, y, sg, s, t, flame=1.0):
    c.save(); c.translate(x, y); c.scale(s, s); rrect(c, -8, -14, 16, 26, 3); ink_fill(c, hexc('b9bfcc'), 2.6); c.rectangle(-8, -17, 16, 4); ink_fill(c, hexc('7d8392'), 2)
    c.save(); c.translate(-sg * 9, -15); c.rotate(-sg * 1.9); c.rectangle(-1, -12, 15, 12); ink_fill(c, hexc('a4aab8'), 2.2); c.restore()
    if flame > .02: k = flame * (1 + .10 * math.sin(t * 31)); w = 2.2 * math.sin(t * 17); [(c.move_to(0, -17), c.curve_to(-9 * z, -24, -5 * z + w, -34 * k * z - 8, w, -(17 + 30 * k * z)), c.curve_to(6 * z + w, -34 * k * z - 8, 9 * z, -24, 0, -17), c.close_path(), fill(c, col)) for z, col in ((1, hexc('ff9a3a')), (.62, hexc('fff0b8')))]
    c.restore()
    if flame > .02: bloom(c, x, y - 32 * s, 120 * s, (1, .72, .36), .55 * flame)
def receiver(c, ear, mouth, s):
    """a bakelite receiver from the ear to the corner of the mouth."""
    e, m = np.array(ear), np.array(mouth); v = m - e; n = np.array([v[1], -v[0]]) / (np.hypot(*v) or 1); n = n if n[0] * (e[0] - m[0]) > 0 else -n; k = (e + m) / 2 + n * 26 * s
    for w, cc in ((17, INK), (11, hexc('26262e'))): c.move_to(*(e + n * 7 * s)); c.curve_to(*k, *k, *(m + n * 7 * s)); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(w * s); c.set_source_rgba(*cc[:3], 1); c.stroke()
    a = math.atan2(v[1], v[0])
    for q in (e, m): c.save(); c.translate(*q); c.rotate(a); rrect(c, -13 * s, -9 * s, 26 * s, 18 * s, 7 * s); ink_fill(c, hexc('2c2c36'), 3 * s); c.restore()
    c.move_to(*(e + n * 11 * s)); c.curve_to(*(k + n * 3 * s), *(k + n * 3 * s), *(m + n * 11 * s)); c.set_source_rgba(1, 1, 1, .22); c.set_line_width(2 * s); c.stroke()
# ================================================================== things people use. draw(c, x, y, angle, scale, t)
def _bodyprop(f, off=16, turn=0.0):
    def side(c, J, d, s, t): v = J['hn'] - J['en']; u = v / (np.hypot(*v) or 1); q = J['hn'] + u * off * s; f(c, q[0], q[1], d, s, t, math.atan2(u[1], u[0] * d))
    return side
def glass(c, x, y, d, s, t, a=0, full=.45):
    c.save(); c.translate(x, y - 15 * s); c.scale(s * 1.22, s * 1.22); c.move_to(-13, -22); c.line_to(13, -22); c.line_to(10.5, 16); c.line_to(-10.5, 16); c.close_path(); c.set_source_rgba(.85, .92, 1, .30); c.fill_preserve(); c.set_source_rgba(*INK); c.set_line_width(2.6); c.stroke(); k = 14 - 34 * full; w = 11.6; c.move_to(-w, k + math.sin(t * 5) * .8); c.line_to(w, k - math.sin(t * 5) * .8); c.line_to(10, 13.5); c.line_to(-10, 13.5); c.close_path(); fill(c, hexc('b8742a')); c.rectangle(-8.5, -18, 3, 30); fill(c, (1, 1, 1, .5)); c.restore()
def wisp(c, x, y, t, s=1.0, d=1, k=1.0):
    """a thread of smoke that rises, bends and fades."""
    for off, w in ((0, 4.2), (1.7, 2.6)):
        P_ = [(x + d * (6 * math.sin(t * 1.3 + off + i * .55) * (i / 9) + 1.4 * i) * s * 1.8, y - i * 13 * s) for i in range(14)]
        for i in range(13): c.move_to(*P_[i]); c.line_to(*P_[i + 1]); c.set_line_cap(cairo.LINE_CAP_BUTT); c.set_line_width((w + i * .9) * s); c.set_source_rgba(.86, .88, .95, .30 * k * (1 - i / 13)); c.stroke()
def cigarette(c, x, y, d, s, t, a=0, glow=.5): c.save(); c.translate(x, y); c.rotate(-.25 * d); c.scale(d * s, s); c.rectangle(-4, -2.6, 30, 5.2); ink_fill(c, hexc('efe8d8'), 1.6); c.rectangle(-4, -2.6, 9, 5.2); fill(c, hexc('c89a5a')); ell(c, 27, 0, 3.4, 3.2); fill(c, (1, .45 + .3 * glow, .15, 1)); c.restore(); bloom(c, x + d * 27 * s, y - 6 * s, 26 * s, (1, .5, .2), .35 + .4 * glow); wisp(c, x + d * 27 * s, y - 9 * s, t, s, d)
def letter(c, x, y, d, s, t, a=0, lines=6): 
    c.save(); c.translate(x, y); c.rotate(d * (-.16 + .02 * math.sin(t * 1.9))); c.scale(d * s, s); c.move_to(-20, -46); c.curve_to(0, -50, 20, -43, 40, -46); c.line_to(42, 30); c.curve_to(20, 34, 0, 27, -18, 31); c.close_path(); ink_fill(c, hexc('e9dfc4'), 2.8)
    for i in range(lines): c.move_to(-12, -36 + i * 9.5); c.line_to(32 - (i * 7) % 13, -37 + i * 9.5)
    c.set_source_rgba(.15, .14, .25, .75); c.set_line_width(1.8); c.stroke(); c.restore()
def handset(c, x, y, d, s, t, a=0): c.save(); c.translate(x, y); c.rotate(d * .22); c.scale(d * s, s); c.move_to(-4, -34); c.curve_to(-16, -10, -14, 18, 2, 38); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*INK); c.set_line_width(15); c.stroke(); c.move_to(-4, -34); c.curve_to(-16, -10, -14, 18, 2, 38); c.set_source_rgba(.14, .14, .18, 1); c.set_line_width(9); c.stroke(); [(ell(c, xx, yy, 12, 9), ink_fill(c, hexc('24242c'), 3)) for xx, yy in ((2, -38), (8, 42))]; c.restore()
for _n, _f, _o in (('glass', glass, 15), ('cig', cigarette, 26), ('letter', letter, 26), ('handset', handset, 6)): PROPS13[_n] = _bodyprop(_f, _o)
def front_prop(f, off=14, under=False):
    g = lambda c, h, u, s, t: f(c, h[0] + u[0] * off * s, h[1] + u[1] * off * s, 1, s, t)
    g.under = under; return g
FRONT_PROPS = {'glass': front_prop(glass, 18, True)}
GRIPPED = {'glass': (glass, 14), 'handset': (handset, 8)}      # drawn first, so that the closed hand is round them

# ================================================================== weather and light
def rain13(c, t, gy=None, wind=-.16, k=1.0, seed=3, lit=()):
    """screen-space rain in three depths; drops near a lamp catch its light; rings and little crowns where it lands. gy = screen y where the floor begins."""
    for layer, (n, L, w, sp, al) in enumerate(((170, 34, 1.2, 1500, .28), (105, 62, 1.9, 2300, .36), (28, 120, 3.0, 3300, .28))):
        r = random.Random(seed + layer); buckets = {0: [], 1: []}
        for i in range(int(n * k)):
            x0, y0, v = r.uniform(-200, W + 400), r.uniform(0, H + 200), r.uniform(.85, 1.15); y = (y0 + t * sp * v) % (H + 260) - 160; x = (x0 + wind * (y + 160)) ; near = any((x - a) ** 2 + (y - b_) ** 2 < q * q for a, b_, q in lit); buckets[near].append((x, y))
        for near, P_ in buckets.items():
            for x, y in P_: c.move_to(x, y); c.line_to(x + wind * L, y + L)
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(w); c.set_source_rgba(*((1, .90, .68, al * 1.9) if near else (.74, .82, 1, al))); c.stroke()
    if gy is not None:
        r = random.Random(seed + 9)
        for i in range(int(70 * k)):
            ph = r.random(); u = (t * 2.6 + ph) % 1.0; cyc = int(t * 2.6 + ph); q = random.Random(seed * 1000 + i * 77 + cyc * 13); y = gy + (H - gy) * q.random() ** .7; dep = .35 + .9 * (y - gy) / max(1, H - gy); x = q.uniform(0, W)
            ell(c, x, y, 24 * u * dep, 6.5 * u * dep); c.set_source_rgba(.78, .86, 1, .42 * (1 - u)); c.set_line_width(1.7); c.stroke()
            if u < .3: [(c.move_to(x, y), c.line_to(x + dx * dep, y - 10 * dep * math.sin(math.pi * u / .3))) for dx in (-6, 0, 6)]; c.set_source_rgba(.85, .92, 1, .5); c.set_line_width(1.5); c.stroke()
def wet_floor(c, gy, t, k=.34, squash=.55, tint=(.62, .72, 1.0)):
    """mirrors what stands above gy (screen y) into the floor, broken up by moving water."""
    s = c.get_target(); s.flush(); a = np.ndarray((H, W, 4), np.uint8, s.get_data()); gy = int(clamp(gy, 60, H - 20)); h = H - gy; src = min(int(h / squash), gy); m = cv2.resize(a[gy - src:gy][::-1], (W, h), interpolation=cv2.INTER_LINEAR)
    yy = np.arange(h); off = (3 + yy * .035) * np.sin(yy * .32 + t * 5.5) + 2.2 * np.sin(yy * .11 - t * 3.1); mx = (np.arange(W)[None, :] + off[:, None]).astype(np.float32); my = np.repeat(yy[:, None].astype(np.float32), W, 1); m = cv2.remap(m, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); m = cv2.blur(m, (5, 13)).astype(np.float32)
    fade = (np.linspace(1, .25, h) * k)[:, None, None]; m[..., 0] *= tint[2]; m[..., 1] *= tint[1]; m[..., 2] *= tint[0]; d = a[gy:].astype(np.float32); d[..., :3] = d[..., :3] * (1 - fade * .55) + m[..., :3] * fade; a[gy:, :, :3] = np.clip(d[..., :3], 0, 255).astype(np.uint8); s.mark_dirty()
def flicker(t, seed=1, bad=.0): return 1 + .03 * math.sin(t * 11 + seed) + .02 * math.sin(t * 27 + seed * 3) - (bad * (1 if math.sin(t * 2.3 + seed) > .72 and math.sin(t * 47) > -.2 else 0))
def lightning(t, *strikes): return sum((math.exp(-(t - q) * 16) + .7 * math.exp(-(t - q - .13) * 11) * (t > q + .13)) for q in strikes if t >= q)
def shaft(c, pts, col=(1, .86, .6), k=.16, t=0.0, motes=26, seed=2):
    """a beam of light through a window: soft bars and dust turning in it. Draw it after the light map."""
    c.save(); c.set_operator(cairo.OPERATOR_ADD); (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts; n = 5
    for i in range(n):
        a, b = (i + .08) / n, (i + .86) / n; g = cairo.LinearGradient((x0 + x1) / 2, (y0 + y1) / 2, (x2 + x3) / 2, (y2 + y3) / 2); g.add_color_stop_rgba(0, *col, k); g.add_color_stop_rgba(1, *col, 0); c.move_to(lerp(x0, x1, a), lerp(y0, y1, a)); c.line_to(lerp(x0, x1, b), lerp(y0, y1, b)); c.line_to(lerp(x3, x2, b), lerp(y3, y2, b)); c.line_to(lerp(x3, x2, a), lerp(y3, y2, a)); c.close_path(); c.set_source(g); c.fill()
    r = random.Random(seed)
    for i in range(motes): u, v, w = r.random(), r.random(), r.uniform(.3, 1); u = (u + t * .012 * w) % 1; q = v + .05 * math.sin(t * .5 * w + i); xa, ya = lerp(x0, x1, q), lerp(y0, y1, q); xb, yb = lerp(x3, x2, q), lerp(y3, y2, q); ell(c, lerp(xa, xb, u), lerp(ya, yb, u) + 6 * math.sin(t * w + i), 1.3 + w, 1.3 + w); fill(c, (*col, .35 * w * (1 - u)))
    c.restore()

# ================================================================== 1940s saloon car
def car_side(c, x, ground, d=1, s=1.0, t=0.0, speed=0.0, bounce=0.0, pitch=0.0, col='23262e', people=(), lamps=True, dent=0.0):
    """people = [(who, seat 0 front / 1 back, face dict)]. x = middle of the car."""
    c.save(); c.translate(x, ground); c.scale(d * s, s); body = hexc(col); hi = shade(body, 1.7); wr = 58; roll = speed * t / wr
    for wx in (-205, 212): ell(c, wx, -wr + 2, wr + 14, wr + 8); fill(c, (.02, .02, .03, 1))
    c.save(); c.translate(0, -8 - bounce); c.rotate(pitch)
    c.new_path(); c.move_to(-318, -58); c.curve_to(-330, -120, -300, -172, -236, -186); c.curve_to(-216, -262, -160, -292, -92, -296); c.line_to(18, -296); c.curve_to(70, -292, 98, -250, 122, -190); c.curve_to(190, -188, 262, -184, 300, -160); c.curve_to(322, -140, 326, -100, 322, -58); c.close_path(); ink_fill(c, body, 6)
    c.save(); c.new_path(); c.move_to(-206, -190); c.curve_to(-190, -248, -146, -272, -92, -274); c.line_to(10, -274); c.curve_to(52, -270, 78, -240, 98, -192); c.close_path(); c.clip_preserve(); fill(c, hexc('2a3448'))
    for who, seat, F in people:
        sp = CAST3[who]; hx = 22 - seat * 128; c.save(); c.translate(hx, -196 + 4 * math.sin(t * 13 + seat)); c.move_to(-52, 60); c.curve_to(-50, 0, -30, -6, 0, -6); c.curve_to(30, -6, 50, 0, 52, 60); c.close_path(); ink_fill(c, hexc(sp['coat']), 4); c.restore(); J = dict(head=(hx + 4, -236 + 4 * math.sin(t * 13 + seat)), head_ang=.04); ex = dict(lid=F.get('lid', .2), brow=F.get('brow', 0), furrow=F.get('furrow', .4), sad=F.get('sad', 0), wide=F.get('wide', 0), look=(.6, 0), blink_ph=seat + .4, mouth='flat', curve=-.4, view='side'); ex.update({k: v for k, v in F.items() if k == 'vis'}); toon_head(c, J, 1, .62, sp, ex, t)
        if F.get('teeth') or F.get('shout'): engine12._face_over(c, J, 1, .62, sp, {**FACES['calm'], **F})
    c.set_source_rgba(1, 1, 1, .10); c.move_to(-150, -280); c.line_to(-110, -280); c.line_to(-160, -186); c.line_to(-204, -186); c.close_path(); c.fill(); c.move_to(20, -280); c.line_to(40, -280); c.line_to(10, -186); c.line_to(-14, -186); c.close_path(); c.fill(); c.restore()
    c.new_path(); c.move_to(-206, -190); c.curve_to(-190, -248, -146, -272, -92, -274); c.line_to(10, -274); c.curve_to(52, -270, 78, -240, 98, -192); c.close_path(); c.set_source_rgba(*INK); c.set_line_width(5); c.stroke(); c.rectangle(-52, -276, 13, 86); ink_fill(c, body, 3.5)
    c.move_to(-45, -186); c.line_to(-45, -66); c.move_to(104, -186); c.curve_to(98, -140, 100, -100, 110, -66); c.move_to(-190, -186); c.curve_to(-176, -140, -150, -90, -140, -66); c.set_source_rgba(*INK); c.set_line_width(3); c.stroke()
    for hx in (-66, 76): rrect(c, hx - 16, -164, 26, 7, 3); ink_fill(c, hexc('9aa0ac'), 2)
    c.move_to(118, -178); c.curve_to(190, -176, 256, -172, 292, -150); c.set_source_rgba(*hi[:3], .9); c.set_line_width(4); c.stroke(); c.move_to(-226, -180); c.curve_to(-280, -170, -300, -130, -306, -90); c.stroke()
    for wx, a, b_ in ((-205, 98, 118), (212, 104, 126)): c.new_path(); c.move_to(wx - b_, -52); c.curve_to(wx - b_ + 8, -150, wx + b_ - 20, -150, wx + b_, -52); c.line_to(wx + 72, -52); c.curve_to(wx + 58, -116, wx - 58, -116, wx - 72, -52); c.close_path(); ink_fill(c, shade(body, 1.25), 5)
    rrect(c, -136, -66, 252, 16, 6); ink_fill(c, hexc('3a3d46'), 4); rrect(c, 316, -86, 20, 28, 6); ink_fill(c, hexc('9aa0ac'), 3.5); rrect(c, -336, -86, 18, 28, 6); ink_fill(c, hexc('9aa0ac'), 3.5); ell(c, 312, -138, 17, 21); ink_fill(c, hexc('fff2c0') if lamps else hexc('8a8f9a'), 4); ell(c, -322, -116, 7, 10); ink_fill(c, hexc('d03028'), 3); c.restore()
    for wx in (-205, 212):
        c.save(); c.translate(wx, -wr); ell(c, 0, 0, wr, wr); ink_fill(c, hexc('17171b'), 5); ell(c, 0, 0, 35, 35); ink_fill(c, hexc('6c717e'), 3.5); c.rotate(roll)
        if abs(speed) < 500: [(c.save(), c.rotate(i * math.tau / 6), c.rectangle(-3, -33, 6, 22), fill(c, hexc('2a2c34')), c.restore()) for i in range(6)]
        else: ell(c, 0, 0, 25, 25); c.set_source_rgba(.16, .17, .2, .8); c.set_line_width(8); c.stroke()
        ell(c, 0, 0, 11, 11); ink_fill(c, hexc('b4bac8'), 3); c.restore()
    c.restore()
def car_beam(c, x, ground, d, s, k=.5):
    c.save(); c.translate(x, ground); c.scale(d * s, s); c.set_operator(cairo.OPERATOR_ADD); g = cairo.LinearGradient(320, 0, 1150, 0); g.add_color_stop_rgba(0, 1, .92, .66, .42 * k); g.add_color_stop_rgba(1, 1, .92, .66, 0); c.move_to(318, -146); c.line_to(1150, -330); c.line_to(1150, 40); c.line_to(318, -122); c.close_path(); c.set_source(g); c.fill(); c.restore()
def car_front(c, x, ground, s=1.0, t=0.0, roll=0.0, steer=0.0, col='23262e', people=(), lamps=1.0):
    """coming at the lens. people = [(who, -1 left / 1 right, face)]."""
    c.save(); c.translate(x, ground); c.scale(s, s); body = hexc(col); hi = shade(body, 1.7); ell(c, 0, 0, 235, 22); fill(c, (.01, .01, .03, .6))
    for q in (-1, 1): c.save(); c.translate(q * 158, -52); c.rotate(0); rrect(c, -25 + steer * 10, -52, 50, 104, 14); ink_fill(c, hexc('17171b'), 5); [(c.move_to(-20 + steer * 10, y), c.line_to(20 + steer * 10, y)) for y in range(-40, 50, 14)]; c.set_source_rgba(.3, .3, .34, 1); c.set_line_width(3); c.stroke(); c.restore()
    c.save(); c.translate(0, -6); c.rotate(roll)
    c.new_path(); c.move_to(-138, -180); c.curve_to(-126, -272, -100, -300, -60, -304); c.line_to(60, -304); c.curve_to(100, -300, 126, -272, 138, -180); c.close_path(); ink_fill(c, body, 6)
    c.save(); c.new_path(); c.move_to(-118, -188); c.curve_to(-108, -256, -90, -278, -58, -280); c.line_to(58, -280); c.curve_to(90, -278, 108, -256, 118, -188); c.close_path(); c.clip_preserve(); fill(c, hexc('26304a'))
    for who, sd, F in people:
        sp = CAST3[who]; hx = sd * 52; c.move_to(hx - 46, -170); c.curve_to(hx - 44, -204, hx - 20, -208, hx, -208); c.curve_to(hx + 20, -208, hx + 44, -204, hx + 46, -170); c.close_path(); ink_fill(c, hexc(sp['coat']), 4); J = dict(head=(hx, -232 + 3 * math.sin(t * 14 + sd)), head_ang=0.0); toon_head(c, J, 1, .50, sp, dict(lid=F.get('lid', .15), brow=F.get('brow', 0), furrow=F.get('furrow', .4), sad=F.get('sad', 0), wide=F.get('wide', 0), look=(0, 0), blink_ph=sd + 1.4, mouth='flat', curve=-.4, view='front', **({'vis': F['vis']} if 'vis' in F else {})), t)
        if F.get('teeth') or F.get('shout'): engine12._face_over(c, J, 1, .50, sp, {**FACES['calm'], **F}, 0)
    w = math.sin(t * 5.2) * .8                                 # wipers
    for q in (-60, 50): c.save(); c.translate(q, -186); c.rotate(w); c.move_to(0, 0); c.line_to(0, -78); c.set_source_rgba(*INK); c.set_line_width(4); c.stroke(); c.restore()
    c.move_to(-96, -278); c.line_to(-60, -278); c.line_to(-92, -186); c.line_to(-122, -186); c.close_path(); fill(c, (1, 1, 1, .10)); c.restore(); c.new_path(); c.move_to(-118, -188); c.curve_to(-108, -256, -90, -278, -58, -280); c.line_to(58, -280); c.curve_to(90, -278, 108, -256, 118, -188); c.close_path(); c.set_source_rgba(*INK); c.set_line_width(5); c.stroke()
    for q in (-1, 1): c.new_path(); c.move_to(q * 98, -60); c.curve_to(q * 92, -176, q * 150, -178, q * 190, -150); c.curve_to(q * 214, -128, q * 210, -84, q * 200, -62); c.curve_to(q * 176, -82, q * 132, -84, q * 98, -60); c.close_path(); ink_fill(c, shade(body, 1.25), 5)
    c.new_path(); c.move_to(-92, -186); c.curve_to(-88, -206, 88, -206, 92, -186); c.line_to(80, -56); c.line_to(-80, -56); c.close_path(); ink_fill(c, body, 5); c.new_path(); c.move_to(-46, -178); c.curve_to(-40, -196, 40, -196, 46, -178); c.line_to(38, -64); c.line_to(-38, -64); c.close_path(); ink_fill(c, hexc('8f95a2'), 5); [(c.rectangle(k * 11 - 3, -176, 6, 106), fill(c, hexc('23252c'))) for k in range(-3, 4)]
    rrect(c, -196, -62, 392, 18, 8); ink_fill(c, hexc('a4aab8'), 4); rrect(c, -34, -46, 68, 24, 3); ink_fill(c, hexc('e8e2cc'), 3); text(c, 'GXK 45', 0, -27, 19, (.1, .1, .12, 1), bold=True)
    for q in (-1, 1): ell(c, q * 112, -128, 25, 26); ink_fill(c, hexc('fff6d2') if lamps > .1 else hexc('9aa0ac'), 4.5)
    c.restore(); c.restore()
    for q in (-1, 1):
        if lamps > .1: bloom(c, x + q * 112 * s, ground - 134 * s, 210 * s * lamps, (1, .93, .7), .5 * lamps)
from engine12 import _chain, _spline, _face_over, _hair, _hair_front

# ================================================================== a ladder, seen from behind the climber
def ladder(c, x, y0, y1, s=1.0, gap=62, rung=70, off=0.0, col='2a2c36'):
    """rungs are at y = y1 - off - k * rung (picture units)."""
    r = rung * s; k = 0
    while y1 - off - k * r > y0 - r:
        y = y1 - off - k * r; k += 1
        if y > y1 + r: continue
        c.rectangle(x - gap * s, y - 6 * s, 2 * gap * s, 12 * s); ink_fill(c, hexc(col), 3 * s); c.move_to(x - gap * s, y - 3 * s); c.line_to(x + gap * s, y - 3 * s); c.set_source_rgba(.6, .68, .84, .5); c.set_line_width(2 * s); c.stroke()
    for q in (-1, 1): c.rectangle(x + q * gap * s - 7 * s, y0, 14 * s, y1 - y0); ink_fill(c, hexc(col), 3.4 * s); c.move_to(x + q * gap * s - 3 * s, y0); c.line_to(x + q * gap * s - 3 * s, y1); c.set_source_rgba(.6, .68, .84, .35); c.set_line_width(2 * s); c.stroke()
def climber(c, p, J0, t, L, x, ground, s=None, rung=70, yaw=180, reach=548):
    """L = how high the climber has got (body units). One hand and the opposite foot travel together; the weight hangs from the others, so the
    hips swing under the holding hand and the back stretches and closes with every pull."""
    r2 = 2 * rung; u = L / r2; F = lambda v: math.floor(v) + ease_io(clamp((v % 1 - .40) / .60)); moving = lambda v: math.sin(math.pi * clamp((v % 1 - .40) / .60)); s = s or p.s; ph = u * math.tau; sw = 15 * math.sin(ph + 1.9); pull = .5 + .5 * math.cos(2 * ph + .6)
    J = dict(J0); hn = r2 * F(u) - L + reach + rung * .5; hf = r2 * F(u + .5) - rung - L + reach + rung * .5; fn = r2 * F(u + .5) - rung - L + 44; ff = r2 * F(u) - L + 44; J['elbow_down'] = .35
    J['grip3'] = {'n': (44 - 18 * moving(u), 47 + 9 * moving(u), hn), 'f': (44 - 18 * moving(u + .5), -47 - 9 * moving(u + .5), hf)}; J['foot3'] = {'n': (30 - 26 * moving(u + .5), 27 + 8 * moving(u + .5), fn), 'f': (30 - 26 * moving(u), -27 - 8 * moving(u), ff)}; J['hands'] = ('fist', 'fist'); J['tw'] = .85 * math.sin(ph + 1.9)
    c.save(); c.translate(x + sw * s * .55, ground + 7 * pull * s); c.rotate(.045 * math.sin(ph + 1.9)); c.translate(-sw * s * .55, 0); draw_yaw(c, p, J, t, yaw, 0, 0, s=s, eye=330); c.restore()
