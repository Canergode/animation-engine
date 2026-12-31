"""engine14: closer. Mouth shapes that follow the actual sounds, feelings that can be mixed and faded (lying, fear, tears, doubt), people who touch
each other, walking towards the lens, extras who fill a room, and insert shots of the things a story turns on."""
import math, random, cairo, cv2, json
import numpy as np, soundfile as sf
import engine13, engine3, engine12, engine9, engine5, engine6
from engine13 import *
from engine13 import _finger, _joint2
from engine12 import _chain
from engine9 import hand_close

# ================================================================== 1. the mouth follows the sounds
#            open width round teeth(top) bottom tongue press tuck
SHAPES = dict(rest=(0, 0, 0, 0, 0, 0, 0, 0), M=(0, -.05, .1, 0, 0, 0, 1, 0), F=(.16, .1, 0, 1, 0, 0, 0, 1), TH=(.24, .1, 0, 1, 0, 1, 0, 0), L=(.34, .1, 0, .7, 0, .8, 0, 0), T=(.18, .15, 0, 1, .7, 0, 0, 0),
              S=(.15, .35, 0, 1, 1, 0, 0, 0), SH=(.24, -.35, .75, 1, 1, 0, 0, 0), K=(.28, .1, 0, .6, 0, 0, 0, 0), R=(.26, -.3, .6, .5, 0, 0, 0, 0), W=(.18, -.6, 1, 0, 0, 0, 0, 0), EE=(.34, .55, 0, .9, .2, 0, 0, 0), I=(.38, .3, 0, .8, 0, 0, 0, 0),
              E=(.55, .3, 0, .7, 0, .2, 0, 0), A=(.85, .2, 0, .7, 0, .2, 0, 0), AH=(.92, -.05, .1, .5, 0, .2, 0, 0), UH=(.45, .0, .1, .5, 0, 0, 0, 0), O=(.62, -.35, .8, .2, 0, 0, 0, 0), OO=(.30, -.55, 1, 0, 0, 0, 0, 0))
SHAPES = {k: np.array(v, float) for k, v in SHAPES.items()}
#      sound -> [(shape, share)], length weight, kind for the alignment (v vowel, h hiss, q quiet, n hum)
_P = {}
for ks, sh, w, kd in (('mbp', 'M', .75, 'q'), ('fv', 'F', .8, 'h'), ('θð', 'TH', .7, 'n'), ('l', 'L', .7, 'n'), ('tdnɾ', 'T', .65, 'q'), ('sz', 'S', .95, 'h'), ('ʃʒʧʤ', 'SH', 1, 'h'), ('kɡghŋx', 'K', .65, 'q'), ('ɹr', 'R', .7, 'n'), ('w', 'W', .7, 'n'), ('j', 'EE', .55, 'n'),
                      ('iɪ', 'I', .9, 'v'), ('eɛ', 'E', 1.05, 'v'), ('aæ', 'A', 1.15, 'v'), ('ɑʌ', 'AH', 1.15, 'v'), ('ɐəɜɚ', 'UH', .8, 'v'), ('ɔɒo', 'O', 1.1, 'v'), ('uʊ', 'OO', .9, 'v')):
    for k in ks: _P[k] = (sh, w, kd)
def mouth_track(wav, phon, fps=100):
    """lines the phonemes up with the recording (each sound has to fit what is heard: hiss, hum, silence or voice) and returns mouth shapes at fps."""
    a, sr = sf.read(wav); a = a if a.ndim == 1 else a.mean(1); hop = sr // fps; n = len(a) // hop + 1; e = np.zeros(n); hs = np.zeros(n); win = np.hanning(hop * 2); fr = np.fft.rfftfreq(hop * 2, 1 / sr)
    for i in range(n): x = np.pad(a[i * hop:i * hop + 2 * hop], (0, max(0, 2 * hop - len(a[i * hop:i * hop + 2 * hop])))) * win; S = np.abs(np.fft.rfft(x)) ** 2; e[i] = math.sqrt(S.sum() + 1e-12); hs[i] = S[fr > 3200].sum() / (S.sum() + 1e-9)
    e = np.clip(e / (np.percentile(e, 92) + 1e-9), 0, 1.2); U = [('rest', .3, 'p')]
    for ch in phon:
        if ch in _P: U.append(_P[ch])
        elif ch == 'ː' and U: U[-1] = (U[-1][0], U[-1][1] * 1.5, U[-1][2])
        elif ch in ',.?!;:—': U.append(('rest', .6, 'p'))
    if U[-1][2] != 'p': U.append(('rest', .3, 'p'))
    cost = np.zeros((len(U), n))
    for j, (_, w, kd) in enumerate(U): cost[j] = {'v': (1 - np.minimum(e, 1)) * 1.5 + hs * 1.4, 'h': (1 - hs) * 1.1 + .25 * e, 'q': .9 * np.abs(e - .18), 'n': .9 * np.abs(e - .5) + .5 * hs, 'p': e * 2.6}[kd]
    unit = n / sum(w for _, w, k in U if k != 'p'); C = np.cumsum(np.pad(cost, ((0, 0), (1, 0))), 1); B = np.full((len(U) + 1, n + 1), 1e9); B[0, 0] = 0; K = np.zeros((len(U) + 1, n + 1), int)
    for j, (_, w, kd) in enumerate(U):
        ideal = unit * w * .9; lo, hi = (0, n) if kd == 'p' else (2, int(ideal * 3.2) + 4); d = np.arange(lo, min(hi, n) + 1); pen = (np.zeros(len(d)) if kd == 'p' else .55 * np.log((d + .5) / (ideal + .5)) ** 2 * 3)
        for i in range(n + 1):
            q = d[d <= i]; v = B[j, i - q] + C[j, i] - C[j, i - q] + pen[:len(q)]
            if len(q): m = int(v.argmin()); B[j + 1, i] = v[m]; K[j + 1, i] = q[m]
    i = n; cuts = []
    for j in range(len(U), 0, -1): d = K[j, i]; cuts.append((i - d, i, U[j - 1][0])); i -= d
    out = np.zeros((n, 8))
    for a_, b_, sh in cuts: out[a_:b_] = SHAPES[sh]; out[a_:b_, 0] *= np.clip(.55 + .6 * e[a_:b_], .5, 1.1) if sh not in ('M', 'rest') and b_ > a_ else 1
    ker = np.hanning(9); ker /= ker.sum(); return np.stack([np.convolve(np.pad(out[:, k], 4, 'edge'), ker, 'valid') for k in range(8)], 1)
SPEECH = {}                                                # who -> [(start, track at 100 per second)]
def say(who, start, wav, phon): SPEECH.setdefault(who, []).append((start, mouth_track(wav, phon)))
def mouth_at(who, t):
    for a, tr in SPEECH.get(who, ()):
        q = (t - a + .03) * 100                            # lips lead the sound a little
        if 0 <= q < len(tr) - 1: i = int(q); return tr[i] + (tr[i + 1] - tr[i]) * (q - i)
def mouth14(c, mx, my, d, s, spec, ex):
    m = ex.get('m14'); k_ = ex.get('mk')
    if m is None and (k_ is None or (ex.get('vis') is not None and ex['vis'][0] > .08) or ex.get('talk', 0) > .08): return False       # scenes without a sound track keep the older mouth
    m = SHAPES['rest'] if m is None else m; op, wd, rd, tt, bt, tg, pr_, tk = m; crv = ex.get('curve', 0.0); asy = ex.get('asym', 0.0); st = ex.get('stretch', 0.0); q = ex.get('chin', 0.0) * math.sin(ex.get('t14', 0) * 31) * .8 * s
    ow = 12.5 * s * (1 + .30 * wd - .40 * rd + .22 * st); oh = 17 * s * op * (1 - .12 * wd); L_, R_ = (mx - ow, my - 5.5 * s * crv - 3.2 * s * asy * (d < 0) * 1.4 + q), (mx + ow, my - 5.5 * s * crv - 3.2 * s * asy * (d > 0) * 1.4 - q); lipc = hexc(spec['lips']) if spec.get('lips') else shade(hexc(spec['skin']), .72)
    if op < .07:                                           # closed: one line with a real bow, a second one when the lips are pressed
        c.move_to(*L_); c.curve_to(mx - ow * .45, my + 1.6 * s * crv + 1.4 * s, mx - ow * .18, my + 1.8 * s * crv - .8 * s, mx, my + 1.8 * s * crv + .8 * s); c.curve_to(mx + ow * .18, my + 1.8 * s * crv - .8 * s, mx + ow * .45, my + 1.6 * s * crv + 1.4 * s, *R_); c.set_line_cap(cairo.LINE_CAP_ROUND)
        if spec.get('lips'): c.set_source_rgba(*lipc[:3], 1); c.set_line_width(6.2 * s); c.stroke_preserve()
        c.set_source_rgba(*INK); c.set_line_width((2.9 + .9 * pr_) * s); c.stroke(); return True
    up = my - (2.2 + 3.4 * op) * s; lo = my + oh * .80
    def path(g=0.0):
        c.new_path(); c.move_to(L_[0] - g, L_[1]); c.curve_to(mx - ow * .62, up - g, mx - ow * .25, up - 1.2 * s - g, mx, up + .8 * s - g); c.curve_to(mx + ow * .25, up - 1.2 * s - g, mx + ow * .62, up - g, R_[0] + g, R_[1]); k = lerp(.62, .92, rd); c.curve_to(mx + ow * k, lo + g + 2 * s, mx - ow * k, lo + g + 2 * s, L_[0] - g, L_[1]); c.close_path()
    if spec.get('lips') or rd > .4: path(2.6 * s); fill(c, lipc)
    path(); ink_fill(c, hexc('34101c'), 2.7 * s); c.save(); path(); c.clip()
    if tg > .05: ell(c, mx, lo - (5 + 5 * tg) * s * min(1, op * 2), ow * .52, 5.5 * s); fill(c, hexc('b5525f'))
    elif op > .3: ell(c, mx, lo + 1.5 * s, ow * .58, oh * .36); fill(c, hexc('a4475a'))
    if tt > .05: h = (3.0 + 3.0 * op) * s * tt; rrect(c, mx - ow * .86, up - 3 * s, ow * 1.72, h + 3 * s + 1.6 * s * op, 2.4 * s); fill(c, (.96, .94, .89, 1)); c.move_to(mx, up); c.line_to(mx, up + h); c.set_source_rgba(.5, .45, .42, .35); c.set_line_width(.8 * s); c.stroke()
    if bt > .05: rrect(c, mx - ow * .7, lo - 4.4 * s * bt, ow * 1.4, 7 * s, 2 * s); fill(c, (.90, .87, .81, 1))
    if tk > .05: ell(c, mx, lo + 1.4 * s, ow * .8, 4.6 * s * tk); fill(c, shade(hexc(spec['skin']), .90))
    c.restore(); return True
engine3.MOUTH_HOOK['fn'] = mouth14

# ================================================================== 2. feelings, as amounts that can be mixed and faded
MOOD = dict(lie=dict(lid=.04, brow=.45, asym=1.0, curve=.55, sweat=.45, furrow=.12), fear=dict(wide=1.0, brow=.75, sad=.85, iris_k=-.20, pupil=-.25, curve=-.55, stretch=.7, sweat=1.0, shake=1.0), cry=dict(sad=1.15, lid=.30, furrow=.45, curve=-.95, tears=1.0, chin=1.0, red=1.0, shake=.5),
            doubt=dict(lid=.36, furrow=.35, brow_r=.9, curve=-.25, asym=.35), rage=dict(furrow=1.3, brow=-.65, lid=.12, curve=-.6, stretch=.5), shock=dict(wide=1.1, brow=1.1, iris_k=-.16, curve=-.15), cold=dict(lid=.33, furrow=.5, brow=-.25, curve=-.3), relief=dict(brow=.35, sad=.4, lid=.22, curve=.35), weak=dict(lid=.52, sad=.75, curve=-.35, brow=.2), kind=dict(lid=.2, brow=.25, sad=.25, curve=.25))
def mood(ex, **amounts):
    """mood(ex, fear=.7, cry=.3) adds the feelings to a face."""
    for n, k in amounts.items():
        for q, v in MOOD[n].items(): ex[q] = ex.get(q, 1.0 if q in ('iris_k', 'pupil') else 0.0) + v * k
    return ex
_think13 = engine13.think
def think14(who, t, d, ex):
    ex = _think13(who, t, d, ex); m = mouth_at(who, t)
    if m is not None: ex['m14'] = m; ex['vis'] = None
    ex['mk'] = 1; ex['t14'] = t
    if ex.get('lying'):                                    # too many blinks, eyes that dart off and come back too soon, a hard swallow
        k = ex['lying']; u = (t * .83) % 1; ex['blink_at'] = (); ex['lid'] = max(ex.get('lid', .1), math.sin(math.pi * clamp(u / .16)) if u < .16 else 0); w = math.sin(t * 2.1) + math.sin(t * 3.7 + 1); lk = ex.get('look', (0, 0)); lk = lk if isinstance(lk, tuple) else (lk, 0); q = clamp((w - .5) * 1.4) * k; ex['look'] = (lk[0] * (1 - q) - d * .9 * q, lk[1] + .5 * q)
    return ex
engine13.think = think14
_detail13 = engine13.face_detail
def face_detail14(c, J, d, s, spec, ex, t, view='side'):
    _detail13(c, J, d, s, spec, ex, t, view)
    if view == 'back': return
    fo = d * 9 * s if view == 'side' else 0.0; c.save(); c.translate(*J['head']); c.rotate(d * J['head_ang']); c.set_line_cap(cairo.LINE_CAP_ROUND)
    T = clamp(ex.get('tears', 0.0))
    if T > .02:
        for q in (-1, 1):
            x0 = q * 22 * s + fo; c.move_to(x0 - 9 * s, 10.5 * s); c.curve_to(x0 - 4 * s, 14 * s, x0 + 4 * s, 14 * s, x0 + 9 * s, 10 * s); c.set_source_rgba(.88, .95, 1, .85 * T); c.set_line_width(2.6 * s); c.stroke()             # the wet lower lid
            if T > .35:                                    # a track down the cheek, and a drop that follows it
                kt = clamp((T - .35) / .5); xe = x0 + q * 5 * s; c.move_to(xe - q * 2 * s, 13 * s); c.curve_to(xe + q * 3 * s, 24 * s, xe + q * 2 * s, 34 * s, xe - q * 2 * s, (13 + 40 * kt) * s); c.set_source_rgba(.86, .94, 1, .5); c.set_line_width(3 * s); c.stroke(); u = (t * .42 + .37 * (q > 0)) % 1; y = 14 + 44 * u * u; ell(c, xe + q * (3 * math.sin(math.pi * u) - 2 * u) * s, y * s, 2.7 * s, 3.9 * s); fill(c, (.90, .96, 1, .9 * (1 - u ** 4)))
    S = clamp(ex.get('sweat', 0.0))
    if S > .05:
        for i, (x, y) in enumerate(((-39, -6), (40, 4), (-31, 26), (33, -13))[:1 + int(S * 3.2)]):
            u = (t * (.16 + .03 * i) + i * .37) % 1; ell(c, x * s + fo * .4, (y + 16 * u ** 2) * s, 2.1 * s, 3.1 * s); fill(c, (.9, .96, 1, .8 * S * min(1, u * 5) * (1 - u ** 5))); ell(c, x * s + fo * .4 - .6 * s, (y + 16 * u ** 2 - 1) * s, .7 * s, .9 * s); fill(c, (1, 1, 1, .8 * S))
    c.restore()
engine13.face_detail = face_detail14; face_detail = face_detail14; think = think14
_pj13 = engine13.pose_joints
def pose_joints14(who, x, ground, d, s, pose, t, hands, ex):
    k = ex.get('shake', 0.0); return _pj13(who, x + k * (1.3 * math.sin(t * 38) + .8 * math.sin(t * 57)) * s, ground, d, s, pose, t, hands, ex)
engine13.pose_joints = pose_joints14

# ================================================================== 3. touch
def handcuffs(c, a, b, s, t=0.0):
    """two steel rings round the wrists a and b with a short chain between them."""
    a, b = np.array(a, float), np.array(b, float); v = b - a; L = np.hypot(*v) or 1; u = v / L
    for i in range(3): q = a + v * (.32 + .18 * i); ell(c, *q, 4.6 * s, 3.4 * s); c.set_source_rgba(*INK); c.set_line_width(4 * s); c.stroke_preserve(); c.set_source_rgba(*hexc('b9c0cc')); c.set_line_width(2 * s); c.stroke()
    for q in (a, b):
        c.save(); c.translate(*q); c.rotate(math.atan2(u[1], u[0]) + .2); c.scale(1, 1.25); [(c.new_path(), c.arc(0, 0, 11.5 * s, 0, math.tau), c.set_source_rgba(*cc[:3], 1), c.set_line_width(w * s), c.stroke()) for w, cc in ((8.5, INK), (4.6, hexc('a9b1bf')))]; c.new_path(); c.arc(0, 0, 11.5 * s, 3.4, 4.7); c.set_source_rgba(1, 1, 1, .8); c.set_line_width(1.7 * s); c.stroke(); c.restore()
def grip_cloth(c, x, y, sg, s, col, k=1.0):
    """folds that run into a fist which has hold of a coat."""
    dk = shade(hexc(col), .55); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i, (a, L) in enumerate(((.5, 46), (.95, 58), (1.4, 52), (1.95, 40), (-.2, 30))): ca, sa = math.cos(a) * sg, math.sin(a); c.move_to(x + ca * 14 * s, y + sa * 14 * s); c.curve_to(x + ca * 26 * s + 3 * s, y + sa * 24 * s, x + ca * (L - 10) * s, y + sa * (L - 8) * s + 3 * s, x + ca * L * k * s, y + sa * L * k * s); c.set_source_rgba(*dk[:3], .75 * k); c.set_line_width((2.8 - .3 * i) * s); c.stroke()
def pulled_lapel(c, neck, fist, s, col, k=1.0, low=96):
    """the front of a coat drawn tight between the neck and the fist that holds it. Draw it before the hand: the fingers close over its end."""
    n, q = np.array(neck, float), np.array(fist, float); sg = 1 if q[0] >= n[0] else -1; d_ = shade(hexc(col), .90); a, b = n + [-sg * 6 * s, 2 * s], n + [sg * 2 * s, low * s]; v = q - (a + b) / 2; u = v / (np.hypot(*v) or 1); p = np.array([-u[1], u[0]]); w = 13 * s; q = lerp(1, 1, k) * q
    e1, e2 = (q - p * w, q + p * w) if ((q - p * w)[1] < (q + p * w)[1]) else (q + p * w, q - p * w); c.new_path(); c.move_to(*a); c.curve_to(*(a + (e1 - a) * .45 + [0, 7 * s]), *(a + (e1 - a) * .8 + [0, 4 * s]), *e1); c.line_to(*(q + u * 10 * s)); c.line_to(*e2); c.curve_to(*(b + (e2 - b) * .7 - [0, 6 * s]), *(b + (e2 - b) * .3 - [0, 10 * s]), *b); c.close_path(); ink_fill(c, d_, OW * s * .85)
    for i, z in enumerate((.25, .5, .74)): r = a + (b - a) * z; m = q + p * w * (z - .5) * 1.2 * (1 if e2[1] > e1[1] else -1); c.move_to(*(r + (m - r) * .30)); c.curve_to(*(r + (m - r) * .5 + [0, 4 * s]), *(r + (m - r) * .7 + [0, 3 * s]), *(m - u * 6 * s)); c.set_source_rgba(*shade(hexc(col), .5)[:3], .8); c.set_line_width((2.6 - .3 * i) * s); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
def grab_collar(neck, sg, s=1.0):
    """where the two wrists go to hold somebody by both lapels. neck = the neck in the picture, sg = which way the holder faces."""
    n = np.array(neck, float); return n + np.array([-sg * 66, 72]) * s, n + np.array([-sg * 70, 30]) * s
def hand_on(c, x, y, ang, s, skin, sleeve=None, d=1, kind='relax'):
    """a hand that comes from behind somebody and rests on them; ang = where the fingers point."""
    u = np.array([math.cos(ang), math.sin(ang)]); w = np.array([x, y]) - u * 20 * s
    if sleeve: _chain(c, [(w - u * 34 * s, 28 * s), (w - u * 3 * s, 25 * s)], hexc(sleeve), s)
    hand11(c, tuple(w), tuple(w - u * 40 * s), d, s * 1.18, kind, hexc(skin))

# ================================================================== 4. a walk seen from any angle
def walk_pose(dist, s=1.0, stride=1.0, who='jake'):
    """the pose of someone who has walked dist (picture units at scale s)."""
    return dict(engine6.planted_x(who, dist, 1, s, stride)[0])

# ================================================================== 5. extras
_SK = ('e9c3a2', 'e2b494', 'dcb28e', 'efcaae', 'd2a27e', 'c9986f', 'e8c8ac'); _HR = ('2a1e18', '4a3020', '6a4a30', '8a8478', '1a1614', '7a5236', '5a3422'); _CT = ('5a5048', '3e4450', '6a5a48', '4a5046', '574540', '39404a', '70624e', '4e3f4a')
def make_extras(n=14, seed=7):
    """invents n passers-by and puts them into the cast as x0, x1 ..."""
    r = random.Random(seed)
    for i in range(n):
        f = i % 3 == 1; h = r.choice(('fedora', 'cap', 'bowler', 'none', 'cap', 'fedora')) if not f else 'none'; sk, hr = r.choice(_SK), r.choice(_HR); CAST3[f'x{i}'] = dict(skin=sk, hair=hr, coat=_CT[(i * 3 + r.randrange(2)) % len(_CT)], trousers=r.choice(('2f2e36', '35363c', '3a3630', '2a2c30')) if not f else r.choice(('4a3a3a', '3a3a44')), shoes='1c1a1a', scarf=r.choice((None, None, '5a6a4a', '6a3a3a', '7a6a4a')), hat=h, hatcol=r.choice(('2a2a30', '3e3830', '4a4238', '26262c')), band='1c1a1c', brow=hr,
            height=(.86 if f else .95) + r.uniform(-.03, .08), build=(.86 if f else 1.0) + r.uniform(-.05, .16), jaw='round' if f or r.random() < .5 else 'square', iris=r.choice(('4a4030', '4a5a6a', '5a6a5a')), coatlen=r.uniform(.95, 1.3), hairstyle='short', mustache=not f and r.random() < .3, bun=f, lashes=f, lips='a8504e' if f else None, legw=.76 if f else 1.0, glasses=r.random() < .2)
        if f: CAST3[f'x{i}']['flare'] = .8
    return [f'x{i}' for i in range(n)]
def extra(c, who, x, ground, d, s, t, act='wait', seed=0.0, yaw=None, dim=0.0, **ex):
    """one extra minding their own business. act: wait, talk, listen, read, write, walk (x from travel), sit, smoke."""
    ph = seed * 2.3; e = dict(blink_ph=seed, mindless=True, hatshadow=.4, look=(d * .3 + .3 * math.sin(t * .5 + ph), .1 * math.sin(t * .7 + ph)), lid=.18); hands = ('relax', 'relax'); pose = 'stand'; e.update(ex)
    if act == 'talk': k = .5 + .5 * math.sin(t * 1.3 + ph); q = clamp(math.sin(t * .9 + ph) * 1.6); e['ik_n'] = ('neck', lerp(20, 66, q), lerp(170, 92 - 14 * k, q)); e['ik_k'] = 1; hands = ('open' if q > .4 else 'relax', 'relax'); e['m14'] = SHAPES[('A', 'M', 'E', 'O', 'T', 'I', 'rest', 'UH')[int(t * 7 + ph) % 8]] * (.8 if math.sin(t * .9 + ph) > -.4 else 0)
    elif act == 'listen': e['tilt'] = .05 * math.sin(t * .8 + ph); e['look'] = (d * .7, 0)
    elif act == 'read': e.update(look=(d * .3, .9), lid=.32, grip3=paper_grips(dict(f=92, h=226, open=1, tilt=46, w=120)), paper=dict(f=92, h=226, open=1, tilt=46, w=120, H=140, seed=int(seed * 7)), nohands=True); yaw = 58 * d if yaw is None else yaw
    elif act == 'write': e['ik_n'] = ('neck', 74 + 4 * math.sin(t * 9 + ph), 128 + 2 * math.sin(t * 13)); e['ik_k'] = 1; e['look'] = (d * .5, .9); e['lid'] = .34; hands = ('pinch', 'relax')
    elif act == 'sit': pose = 'sit'
    P_ = dict(POSES[pose]); P_.setdefault('torso', 0)
    if act == 'walk': P_ = walk_pose(ex.get('dist', x * d), s * CAST3[who].get('height', 1), .8); e.pop('dist', None)
    elif act != 'sit': P_['torso'] = P_['torso'] + .014 * math.sin(t * .6 + ph)
    toon_figure13(c, who, x, ground, d, s, P_, t, hands, **({**e, 'yaw': yaw} if yaw is not None else e))
def far(c, draw, dim=.35, col=(.10, .10, .16), blur=0):
    """draws a group of people further away: darker, a little hazier, softer."""
    S = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); q = cairo.Context(S); q.set_matrix(c.get_matrix()); draw(q); q.identity_matrix(); q.set_operator(cairo.OPERATOR_ATOP); q.set_source_rgba(*col, dim); q.paint(); S.flush()
    if blur: a = np.ndarray((H, W, 4), np.uint8, S.get_data()); a[:] = cv2.blur(cv2.blur(a, (blur, blur)), (blur, blur)); S.mark_dirty()
    c.save(); c.identity_matrix(); c.set_source_surface(S, 0, 0); c.paint(); c.restore()
def corridor(c, t, dist, hz=430, half=620, high=560, fov=900.0, cam_h=330, wall='8d8a72', dado='3c5646', seed=5):
    """a corridor that runs away from the lens; dist = how far the camera has gone backwards. returns the lamps in the picture."""
    X = lambda x, y, z: (W / 2 + x * fov / z, hz - (y - cam_h) * fov / z); zn, zf = 300.0, 5200.0; c.rectangle(0, 0, W, H); fill(c, hexc('23251f'))
    def quad(P_, col, ink=0): c.new_path(); [c.line_to(*X(*q)) for q in P_]; c.close_path(); (ink_fill(c, col, ink) if ink else fill(c, col))
    for sd in (-1, 1):
        x = sd * half; quad([(x, 0, zn), (x, 0, zf), (x, high, zf), (x, high, zn)], hexc(wall)); quad([(x, 0, zn), (x, 0, zf), (x, 190, zf), (x, 190, zn)], hexc(dado)); quad([(x, 186, zn), (x, 186, zf), (x, 200, zf), (x, 200, zn)], shade(hexc(dado), .7)); quad([(x, 0, zn), (x, 0, zf), (x, 26, zf), (x, 26, zn)], shade(hexc(dado), .55))
    quad([(-half, 0, zn), (half, 0, zn), (half, 0, zf), (-half, 0, zf)], hexc('45443a')); quad([(-half, high, zn), (half, high, zn), (half, high, zf), (-half, high, zf)], hexc('5e5c4c'))
    for i in range(-5, 6): c.move_to(*X(i * 112, 0, zn)); c.line_to(*X(i * 112, 0, zf)); c.set_source_rgba(.13, .13, .11, .8); c.set_line_width(2); c.stroke()
    z = 200 - (-dist % 112)
    while z < zf:
        if z > zn: c.move_to(*X(-half, 0, z)); c.line_to(*X(half, 0, z)); c.set_source_rgba(.13, .13, .11, .8 * (1 - z / zf)); c.set_line_width(max(.6, 2 * 700 / z)); c.stroke()
        z += 112
    quad([(-half, 0, zf), (half, 0, zf), (half, high, zf), (-half, high, zf)], shade(hexc(wall), .62)); quad([(-170, 0, zf), (170, 0, zf), (170, 420, zf), (-170, 420, zf)], hexc('2e2016')); quad([(-120, 210, zf), (120, 210, zf), (120, 390, zf), (-120, 390, zf)], hexc('b8b394')); lamps = []
    k0 = math.floor(-dist / 760); items = []
    for k in range(k0 - 1, k0 + 9):
        z = 520 + k * 760 + dist
        if z > zf - 250: continue
        items.append((z, k))
    for z, k in sorted(items, reverse=True):
        r = random.Random(seed * 100 + k)
        for sd in (-1, 1):
            x = sd * half; o = 330 if sd > 0 else 0; a, b = max(zn, z + o), z + o + 250
            if b <= zn + 5 or b > zf: continue
            if (k + (sd > 0)) % 2 == 0:
                quad([(x, 0, a), (x, 0, b), (x, 430, b), (x, 430, a)], hexc('3a2718'), 3); a2, b2 = max(zn, z + o + 24), b - 24
                if b2 > a2: quad([(x, 24, a2), (x, 24, b2), (x, 190, b2), (x, 190, a2)], hexc('2f1f13'), 2); quad([(x, 225, a2), (x, 225, b2), (x, 400, b2), (x, 400, a2)], hexc('9fae a8'.replace(' ', '')) if r.random() < .6 else hexc('d9b56c'), 2)
            elif a > zn + 2: quad([(x, 250, a), (x, 250, b), (x, 400, b), (x, 400, a)], hexc('3a2e22'), 2); quad([(x, 262, a + 14), (x, 262, b - 14), (x, 388, b - 14), (x, 388, a + 14)], hexc('d6caa6')); [quad([(x, 370 - 22 * j, a + 40), (x, 370 - 22 * j, b - 40 - 30 * (j % 2)), (x, 366 - 22 * j, b - 40 - 30 * (j % 2)), (x, 366 - 22 * j, a + 40)], hexc('8a7f66')) for j in range(4)]
        zl = z + 380
        if zl > zn: x0, y0 = X(0, high, zl); x1, y1 = X(0, high - 90, zl); k_ = fov / zl; c.move_to(x0, y0); c.line_to(x1, y1); c.set_source_rgba(.08, .08, .08, 1); c.set_line_width(max(1, 5 * k_)); c.stroke(); c.move_to(x1 - 62 * k_, y1 + 34 * k_); c.curve_to(x1 - 50 * k_, y1 - 10 * k_, x1 + 50 * k_, y1 - 10 * k_, x1 + 62 * k_, y1 + 34 * k_); c.close_path(); ink_fill(c, hexc('2e4a3a'), max(1, 4 * k_)); ell(c, x1, y1 + 34 * k_, 60 * k_, 10 * k_); fill(c, hexc('fff0c0')); lamps.append((x1, y1 + 60 * k_, 700 * k_ + 160, (1, .86, .60), .85))
    return lamps

# ================================================================== 6. inserts: the thing itself fills the picture
def _wood(c, col='4a2f1c', dark='36200f', seed=4):
    c.rectangle(0, 0, W, H); fill(c, hexc(col)); r = random.Random(seed)
    for k in range(7): c.rectangle(0, 170 * k - 30, W, 5); fill(c, hexc(dark))
    for k in range(60): y, x = r.uniform(0, H), r.uniform(-200, W); c.move_to(x, y); c.curve_to(x + 140, y + 7, x + 260, y - 7, x + r.uniform(320, 700), y + 3); c.set_source_rgba(*hexc(dark)[:3], .4); c.set_line_width(2.6); c.stroke()
def _lamp(c, x, y, r, k=.95, amb=(.34, .32, .40), col=(1, .84, .58)): apply_light(c, lightmap([(x, y, r, col, k)], amb))
def ins_photo(c, u, t, who, sleeve, skin, tap=(1.0, 1.35), slide=.55):
    """a photograph is pushed into the light and tapped with a finger."""
    _wood(c); k = ease_io(seg(u, 0, slide)); z = 1 + .035 * seg(u, 0, 3); c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2); x, y = lerp(1500, 930, k), lerp(-160, 560, k); rot = lerp(-.32, -.07, k); hit = sum(math.sin(math.pi * clamp((u - q) / .16)) for q in tap if q < u < q + .16)
    c.save(); c.translate(x, y); c.rotate(rot); c.rectangle(-236, -300, 500, 624); fill(c, (0, 0, 0, .38)); c.rectangle(-250, -316, 500, 632); ink_fill(c, hexc('ece3cb'), 6); c.rectangle(-216, -282, 432, 520); c.clip(); g = cairo.LinearGradient(0, -282, 0, 238); g.add_color_stop_rgb(0, .58, .55, .50); g.add_color_stop_rgb(1, .36, .34, .31); c.rectangle(-216, -282, 432, 520); c.set_source(g); c.fill()
    c.push_group(); sp = CAST3[who]; col = hexc(sp['coat']); c.move_to(-215, 330); c.curve_to(-200, 130, -70, 118, 0, 118); c.curve_to(70, 118, 200, 130, 215, 330); c.close_path(); ink_fill(c, col, 6); poly(c, [(-54, 112), (0, 210), (54, 112)]); ink_fill(c, hexc('e2dccb'), 5); engine3.toon_head(c, dict(head=(0, -20), head_ang=0.0), -1, 1.72, sp, dict(view='side', look=(-.15, .0), lid=.12, curve=.5, mk=1, blink_ph=.7, saccade=False, hatshadow=0, brow=.2), .7); engine12._hair(c, dict(head=np.array((0., -20.)), head_ang=0.0, hem=np.zeros(2)), -1, 1.72, sp) if sp['hat'] == 'none' and not sp.get('bun') else None; q = c.pop_group(); c.set_source(q); c.paint(); c.set_operator(cairo.OPERATOR_HSL_SATURATION); c.set_source_rgb(.5, .5, .5); c.paint(); c.set_operator(cairo.OPERATOR_OVER); c.set_source_rgba(.78, .62, .38, .16); c.paint(); c.restore()
    c.save(); c.translate(x, y); c.rotate(rot); c.move_to(-120, -282); c.line_to(-216, -150); c.set_source_rgba(1, 1, 1, .10); c.set_line_width(26); c.stroke(); c.restore()
    away = ease_io(seg(u, tap[-1] + .45, tap[-1] + .95)); hand_close(c, x + 150 + 250 * away, y - 150 - 30 * hit * 0 - 560 * away - 26 * (1 - hit) * (u > slide), 1.0, skin=skin, sleeve=sleeve, pose='point', angle=.34, cuff='e4dcc8'); c.restore(); _lamp(c, 900, 420, 980)
def ins_clock(c, u, t, h=11, m=52, sec0=20):
    """a wall clock; the hand jumps once a second and quivers."""
    c.rectangle(0, 0, W, H); fill(c, hexc('77735c')); [(c.rectangle(x, 0, 3, H), fill(c, (.35, .33, .26, .25))) for x in range(0, W, 24)]; z = .93 + .03 * seg(u, 0, 3); c.save(); c.translate(W / 2, H / 2 + 6); c.scale(z, z); ell(c, 22, 30, 392, 392); fill(c, (0, 0, 0, .35)); ell(c, 0, 0, 384, 384); ink_fill(c, hexc('2c1d12'), 8); ell(c, 0, 0, 342, 342); ink_fill(c, hexc('ece4cd'), 5)
    for k in range(60): a = k * math.pi / 30; r0 = 306 if k % 5 else 292; c.move_to(r0 * math.sin(a), -r0 * math.cos(a)); c.line_to(322 * math.sin(a), -322 * math.cos(a)); c.set_source_rgba(*INK); c.set_line_width(3 if k % 5 else 8); c.stroke()
    for k, n in enumerate(('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')): a = k * math.pi / 6; text(c, n, 246 * math.sin(a), -246 * math.cos(a) + 18, 54, hexc('241c18'), face='Crimson Text', bold=True)
    n = math.floor(u); f = u - n; s_ = sec0 + n + min(1, f / .06) - 1 + .10 * math.exp(-f * 16) * math.sin(f * 90)
    for a, L, w in ((((h % 12) + m / 60) * math.pi / 6, 170, 17), ((m + s_ / 60) * math.pi / 30, 262, 11)): c.save(); c.rotate(a); poly(c, [(-w * .6, 40), (w * .6, 40), (w * .35, -L), (0, -L - 18), (-w * .35, -L)]); ink_fill(c, hexc('1d1a1e'), 3); c.restore()
    c.save(); c.rotate(s_ * math.pi / 30); c.move_to(0, 70); c.line_to(0, -280); c.set_source_rgba(*hexc('9c2a24')); c.set_line_width(5); c.stroke(); c.restore(); ell(c, 0, 0, 15, 15); ink_fill(c, hexc('b08d3e'), 4); c.new_path(); c.arc(0, 0, 330, 3.7, 4.5); c.set_source_rgba(1, 1, 1, .22); c.set_line_width(20); c.stroke(); c.restore(); _lamp(c, 760, 260, 1000, .9)
def ins_knob(c, u, t, sleeve, skin, turn=(.35, .75), push=.85, label='INTERVIEW 2'):
    """a hand closes on a brass knob, turns it, and the door gives way to the light behind it."""
    k = ease_io(seg(u, *turn)); o = ease_io(seg(u, push, push + .7)); c.rectangle(0, 0, W, H); g = cairo.LinearGradient(1200, 0, W, 0); g.add_color_stop_rgb(0, .10, .10, .13); g.add_color_stop_rgb(1, .93, .76, .48); c.set_source(g); c.paint(); w = lerp(1500, 1130, o); c.rectangle(0, 0, w, H); ink_fill(c, hexc('4a3020'), 8); c.rectangle(90, -20, w - 420, 330); ink_fill(c, hexc('3a2416'), 6); c.rectangle(90, 760, w - 420, 400); ink_fill(c, hexc('3a2416'), 6); c.rectangle(w - 60, 0, 60, H); fill(c, (0, 0, 0, .22)); text(c, label, (w - 330) / 2 + 60, 262, 74, hexc('c9b26a'), face='Crimson Text', bold=True, spacing=6)
    x, y = w - 190, 560; rrect(c, x - 62, y - 165, 124, 390, 22); ink_fill(c, hexc('9a7a34'), 6); ell(c, x, y + 140, 15, 15); fill(c, INK); poly(c, [(x - 9, y + 140), (x + 9, y + 140), (x + 14, y + 190), (x - 14, y + 190)]); fill(c, INK); ell(c, x, y, 78, 78); ink_fill(c, hexc('c9a24a'), 6); c.new_path(); c.arc(x, y, 60, 3.6, 4.6); c.set_source_rgba(1, 1, 1, .55); c.set_line_width(9); c.stroke()
    r = ease_io(seg(u, 0, .3)); a = lerp(-.10, .42, k); p = np.array([x + 26 + 120 * (1 - r), y + 40 + 260 * (1 - r)]); u_ = np.array([math.cos(-2.25 + a * .5), math.sin(-2.25 + a * .5)]); el = p - u_ * 900; _chain(c, [(el, 260), (p - u_ * 190, 200)], hexc(sleeve), 2.6); _band(c, p - u_ * 60, u_, 214, 62, 'e4dcc8')
    c.save(); c.translate(*p); c.rotate(a * .9 - .1); c.translate(-p[0], -p[1]); hand11(c, tuple(p - u_ * 105), tuple(p - u_ * 300), -1, 7.4, 'fist', hexc(skin)); c.restore(); _lamp(c, 1120, 430, 1000, 1.05, (.42, .42, .52))
def ins_note(c, u, t, lines, write=(0.0, 1.6), underline=(1.9, 2.3), skin='efcaae', sleeve='1c2236'):
    """a notebook: the last line is being written while we watch, then underlined."""
    _wood(c, '39342c', '2a261f'); z = 1.02 + .03 * seg(u, 0, 3); c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.rotate(-.05); c.rectangle(-560, -520, 1160, 1200); fill(c, (0, 0, 0, .4)); c.rectangle(-590, -545, 1160, 1200); ink_fill(c, hexc('e9e0c6'), 6)
    for i in range(12): c.move_to(-580, -330 + i * 118); c.line_to(560, -330 + i * 118); c.set_source_rgba(.40, .52, .66, .45); c.set_line_width(3); c.stroke()
    c.move_to(-440, -545); c.line_to(-440, 700); c.set_source_rgba(.75, .3, .3, .5); c.set_line_width(3); c.stroke(); c.select_font_face('Dancing Script', cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_NORMAL); pen = None
    for i, L in enumerate(lines):
        last = i == len(lines) - 1; c.select_font_face('Crimson Text', cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD if last else cairo.FONT_WEIGHT_NORMAL); c.set_font_size(104 if last else 82); w = c.text_extents(L).x_advance; y = -340 + i * 118 * (1 if i < 3 else 1); y = -222 + i * 118; k = seg(u, *write) if last else 1; c.save(); c.rectangle(-420, y - 130, w * k + 4, 190); c.clip(); c.move_to(-410, y); c.set_source_rgba(.17, .16, .22, .92); c.show_text(L); c.restore()
        if last:
            pen = (-410 + w * k + 4, y - 26 + 22 * math.sin(u * 34) * (0 < k < 1)); q = ease_io(seg(u, *underline))
            if q > 0: c.move_to(-420, y + 30); c.curve_to(-300, y + 22, -420 + w * .6, y + 36, -420 + (w + 30) * q, y + 26); c.set_source_rgba(.17, .16, .22, .9); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke(); pen = (-420 + (w + 30) * q, y + 26)
            elif u > write[1]: pen = (lerp(pen[0], -420, ease_io(seg(u, write[1], underline[0]))), lerp(pen[1], y + 26, seg(u, write[1], underline[0])) - 60 * math.sin(math.pi * seg(u, write[1], underline[0])))
    px, py = pen; c.save(); c.translate(px, py); c.rotate(.62); poly(c, [(0, 0), (-13, -46), (13, -46)]); ink_fill(c, hexc('dcb98c'), 4); poly(c, [(0, 0), (-4, -14), (4, -14)]); fill(c, INK); c.rectangle(-13, -470, 26, 424); ink_fill(c, hexc('8a2f28'), 4); c.rectangle(-4, -470, 8, 424); fill(c, (1, 1, 1, .18)); c.restore(); hand_close(c, px + 62, py - 78, .92, skin=skin, sleeve=sleeve, pose='pinch', angle=.72, cuff='c8c8d0'); c.restore(); _lamp(c, 820, 420, 1050)
def ins_cuffs(c, u, t, skin_s, sleeve_s, skin_o, sleeve_o, shut=(.55, 1.25)):
    """steel closes on two wrists, one after the other."""
    c.rectangle(0, 0, W, H); g = cairo.RadialGradient(960, 420, 60, 960, 540, 1150); g.add_color_stop_rgb(0, .30, .29, .31); g.add_color_stop_rgb(1, .10, .10, .14); c.set_source(g); c.paint(); sh = 5 * math.sin(t * 23) * (u < 1.6); W_ = {}
    for i, (sd, y) in enumerate(((-1, 505), (1, 585))):    # the arms of the suspect come in from both sides, hands crossed over
        jolt = 12 * math.exp(-max(0, u - shut[i]) * 9) * (u > shut[i]); p = np.array([960 + sd * 235, y + sh + jolt]); a = np.array([960 + sd * 980, y - 170]); v = (p - a) / np.hypot(*(p - a)); _chain(c, [(p - v * 260, 150), (p + v * 10, 136)], hexc(skin_s), 2.4); _chain(c, [(a, 310), (p - v * 330, 226)], hexc(sleeve_s), 2.4); _band(c, p - v * 205, v, 226, 60, 'd8d0bc'); W_[i] = (p - v * 78, v); c.save(); hand11(c, tuple(p + v * 6), tuple(p - v * 200), -sd, 6.6, 'fist', hexc(skin_s)); c.restore()
    pts = []
    for i in (0, 1):
        k = ease_in(seg(u, shut[i] - .22, shut[i])) if 'ease_in' in globals() else seg(u, shut[i] - .22, shut[i]) ** 2; q, v = W_[i]; drop = 0 if u > shut[i] - .30 else 1; q = q + np.array([0, 150 * (1 - ease_io(seg(u, shut[i] - .60, shut[i] - .25)))]); c.save(); c.translate(*q); c.rotate(math.atan2(v[1], v[0])); c.scale(.46, 1); R_ = 88
        for w, cc in ((46, INK), (30, hexc('8f98a8')), (12, hexc('d5dbe6'))): c.new_path(); c.arc(0, 0, R_, math.pi * .5, math.pi * 1.5); c.set_source_rgba(*cc[:3], 1); c.set_line_width(w); c.stroke(); c.save(); c.translate(0, -R_); c.rotate((1 - k) * 1.35); c.translate(0, R_); c.new_path(); c.arc(0, 0, R_, -math.pi * .5, math.pi * .5); c.set_line_width(w); c.stroke(); c.restore()
        c.restore(); pts.append(q + np.array([0, 98]))
        if 0 < u - shut[i] < .10: bloom(c, q[0], q[1] - 90, 130, (1, .97, .9), .7)
    m = (pts[0] + pts[1]) / 2 + np.array([0, 90]); q = [(1 - s_) ** 2 * pts[0] + 2 * s_ * (1 - s_) * m + s_ * s_ * pts[1] for s_ in np.linspace(0, 1, 9)]
    for i in range(8): a, b = q[i], q[i + 1]; p = (a + b) / 2; c.save(); c.translate(*p); c.rotate(math.atan2(*(b - a)[::-1])); c.scale(1, .5 if i % 2 else .85); [(c.new_path(), c.arc(0, 0, 26, 0, math.tau), c.set_source_rgba(*cc[:3], 1), c.set_line_width(w), c.stroke()) for w, cc in ((15, INK), (8, hexc('a9b1bf')))]; c.restore()
    i = 0 if u < shut[0] + .12 else 1; q, v = W_[i]; r = ease_io(seg(u, .0, .3)) if i == 0 else ease_io(seg(u, shut[0] + .12, shut[1] - .30)); off = ease_io(seg(u, shut[1] + .15, shut[1] + .6)); q0 = W_[0][0] if i else W_[0][0] + np.array([0, 420]); g_ = q0 + (q - q0) * r + np.array([-10, 170 + 520 * off]); b_ = np.array([g_[0] - 120, 1500]); v2 = (g_ - b_) / np.hypot(*(g_ - b_)); _chain(c, [(b_, 270), (g_ - v2 * 230, 200)], hexc(sleeve_o), 2.4); _band(c, g_ - v2 * 108, v2, 212, 60, 'c8c8d0'); hand11(c, tuple(g_ - v2 * 110), tuple(g_ - v2 * 300), 1, 7.0, 'pinch', hexc(skin_o)); _lamp(c, 960, 330, 1000, 1.2, (.40, .40, .50), (1, .9, .72))
def ease_in(u): return u * u
def _band(c, p, u, w, L, col):
    """a shirt cuff across a wrist."""
    c.save(); c.translate(*p); c.rotate(math.atan2(u[1], u[0])); rrect(c, -L, -w / 2, L, w, 16); ink_fill(c, hexc(col), 5); c.move_to(-L * .3, -w / 2 + 6); c.line_to(-L * .3, w / 2 - 6); c.set_source_rgba(*INK[:3], .3); c.set_line_width(3); c.stroke(); c.restore()
