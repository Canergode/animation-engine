"""stage9: the reusable stage system for every episode (timing, camera, looks, speech, gestures, acting).
Use: import stage9; stage9.load("/path/to/episode")  # folder with script.py and vo/
A script line is (speaker, text, gap) or (speaker, text, gap, dict(emo=..., react={who: emo}, cut=True/False, push=True))."""
import sys, os, json, math, random, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine11 import *
from interiors3 import police_station, jake_office, OFFICE_LIGHTS, STATION_LIGHTS
import engine3
SCENES, TAIL, VOICE, META, ACT, EPDIR = {}, {}, {}, {}, {}, ''
def load(epdir):
    global VOICE, META, EPDIR
    import importlib.util
    sp = importlib.util.spec_from_file_location('ep_script', epdir + '/script.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    EPDIR, VOICE = epdir, m.VOICE; TAIL.update(m.TAIL)
    for sid, ls in m.SCENES.items():
        SCENES[sid] = [tuple(l[:3]) for l in ls]
        for i, l in enumerate(ls):
            if len(l) > 3: ACT[(sid, i)] = l[3]
    with open(epdir + '/vo/meta.json') as f: META = json.load(f)
G = 990
POSES['sit_read'] = dict(torso=0.02, neck=0.22, ua_n=0.7, la_n=1.2, ua_f=0.55, la_f=1.3, th_n=1.5, sh_n=-1.45, th_f=1.45, sh_f=-1.4)
POSES['sit'] = dict(torso=0.0, neck=0.05, ua_n=0.3, la_n=0.9, ua_f=0.25, la_f=0.9, th_n=1.5, sh_n=-1.45, th_f=1.45, sh_f=-1.4)

# ---------------------------------------------------------------- timing
class Timing:
    def __init__(self, sid, extra=None, tail_extra=0.0):
        extra = extra or {}
        self.sid = sid; self.lines = SCENES[sid]; self.s, self.e = [], []
        t = 0.0
        for i, (sp, txt, gap) in enumerate(self.lines):
            t += gap + extra.get(i, 0.0); self.s.append(t); t += META[f'vo/{sid}_{i}.wav']; self.e.append(t)
        self.D = t + TAIL[sid] + tail_extra
        self.vis = {}
        for i in range(len(self.lines)):
            tr, d = viseme_track(f'{EPDIR}/vo/{sid}_{i}.wav'); tr = smooth_vis(tr)
            self.vis[i] = (tr, nods(tr), [b for b in beats(tr)])
        self.act = [dict(ACT.get((sid, i), {})) for i in range(len(self.lines))]
    def speaking(self, who, t):
        for i, (sp, _, _) in enumerate(self.lines):
            if sp == who and self.s[i] <= t < self.e[i]:
                tr, nd, _ = self.vis[i]; k = int((t - self.s[i]) * FPS)
                if 0 <= k < len(tr): return tuple(float(v) for v in tr[k]), float(nd[k])
        return None, 0.0
    def beat_frames(self, who):
        out = []
        for i, (sp, _, _) in enumerate(self.lines):
            if sp == who: out += [int(self.s[i] * FPS) + b for b in self.vis[i][2]]
        return out
    def speaker(self, t, hold=True):
        last = None
        for i, (sp, _, _) in enumerate(self.lines):
            if self.s[i] - 0.2 <= t: last = sp
        return last
    def cur(self, t):
        for i, (sp, txt, _) in enumerate(self.lines):
            if self.s[i] - 0.05 <= t <= self.e[i] + 0.3:
                return sp, txt, clamp(min((t - self.s[i] + 0.05) / 0.15, (self.e[i] + 0.3 - t) / 0.2))
        return None, None, 0

# ---------------------------------------------------------------- actors
class Actor:
    def __init__(self, name, who, x, d=1, s=1.0, pose='stand', ground=G, rim=None, shadow=True, gloves=None, gesture=True, seed=0.0, **ex):
        self.name, self.who, self.x0, self.d0, self.s, self.pose0, self.ground = name, who, x, d, s, pose, ground
        self.rim, self.shadow, self.gloves, self.gesture, self.seed, self.ex0 = rim, shadow, gloves, gesture, seed, ex
        self.poses = None; self.walks = []; self.exk = []; self.dk = []; self.hidden = []
    # keyframed pose names: [(t, name, dur)]
    def keys(self, *k): self.poses = [(0, self.pose0, 0.5)] + list(k); return self
    def walk(self, t0, x0, x1, speed=230): self.walks.append((t0, x0, x1, speed)); return self
    def at(self, t0, t1, **ex): self.exk.append((t0, t1, ex)); return self
    def face(self, t0, d): self.dk.append((t0, d)); return self
    def hide(self, t0, t1): self.hidden.append((t0, t1)); return self
    def x(self, t):
        x, mv = self.x0, 0.0
        for (t0, a, b, sp) in self.walks:
            if t >= t0:
                x, mv = travel2(t, t0, a, b, sp)
        return x, mv
    def d(self, t):
        d = self.d0
        for t0, dd in self.dk:
            if t >= t0: d = dd
        return d
    def pose(self, t):
        if not self.poses: return dict(P(self.pose0))
        return pose_track(self.poses, t)
    def extras(self, t):
        e = dict(self.ex0)
        for t0, t1, ex in self.exk:
            if t0 <= t < t1: e.update(ex)
        return e

def head_of(a, t):
    x, _ = a.x(t); J = engine3.fk3(x, a.ground, a.d(t), a.pose(t), a.s * CAST3[a.who].get('height', 1.0)); return J['head']

# ---------------------------------------------------------------- stage
WARM = dict(dir=(1, -0.6), col=(1.0, 0.85, 0.6), k=0.5, w=6)
COLD = dict(dir=(0.25, -1), col=(0.75, 0.85, 1.0), k=0.75, w=7)
def L2S(lights, z, cx, cy): return [((x - cx) * z + W / 2, (y - cy) * z + H / 2, r * z, col, k) for (x, y, r, col, k) in lights]

def gesture2(pose, t, beat_frames, seed, fps=FPS, amp=0.8, near_busy=False):
    """speech beats spread over both hands: each beat picks near / far / both / none, with its own size and shape."""
    gn = gf = 0.0; shape_n = shape_f = 1.0
    for b in beat_frames:
        u = t - b / fps
        if not (-0.16 < u < 1.1): continue
        r = random.Random(int(b * 7919 + seed * 1000))
        pick = r.random(); a_ = r.uniform(0.45, 1.0); sh = r.uniform(0.7, 1.25); hold = r.uniform(0.1, 0.35)
        if pick < 0.25: continue                      # no gesture on this beat
        side = 'n' if pick < 0.55 else ('f' if pick < 0.8 else 'b')
        if near_busy: side = 'f' if side in ('n', 'b') else side
        k = ease_io(clamp((u + 0.16) / 0.16)) if u < 0 else math.exp(-max(0, u - hold) * 3.2)
        k *= a_
        if side in ('n', 'b') and k > gn: gn, shape_n = k, sh
        if side in ('f', 'b') and k > gf: gf, shape_f = (k * (0.8 if side == 'b' else 1.0)), sh
    if gn <= 0.001 and gf <= 0.001: return pose, (0.0, 0.0)
    p = dict(pose)
    p['ua_n'] = p.get('ua_n', 0) + 0.2 * gn * amp * shape_n; p['la_n'] = p.get('la_n', 0) + 0.7 * gn * amp / shape_n
    p['ua_f'] = p.get('ua_f', 0) + 0.2 * gf * amp * shape_f; p['la_f'] = p.get('la_f', 0) + 0.7 * gf * amp / shape_f
    return p, (gn, gf)

def occl(a, draw):
    """Hide the parts of a character that are behind furniture (a.occlude = world rects x, y, w, h).
    Clipping here also removes them from the rim-light and shadow layers, which are built from this drawing."""
    rects = getattr(a, 'occlude', None)
    if not rects: return draw
    def f(cc):
        cc.save(); cc.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); cc.rectangle(-5000, -5000, 12000, 12000)
        for (x, y, w, h) in rects: cc.rectangle(x, y, w, h)
        cc.clip(); cc.set_fill_rule(cairo.FILL_RULE_WINDING); J = draw(cc); cc.restore(); return J
    return f

class Stage:
    def __init__(self, sid, extra=None, tail_extra=0.0):
        self.T = Timing(sid, extra, tail_extra); self.sid = sid
        self.actors = []; self.bg = None; self.lights = lambda t: []; self.ambient = (0.4, 0.4, 0.48)
        self.gradecol, self.gradek, self.vig = (1.0, 0.93, 0.82), 0.45, 0.45
        self.under = None; self.over = None; self.post = None; self.inserts = []; self.wide = (1.0, 960, 540)
        self.cam_override = []; self.shadowcfg = dict(ground=G, k=0.3, sx=0.35, sy=0.12); self.close_z = 1.85; self.two_every = 3
        self.cards = []; self._plan = None; self._faces = {}; self._arms = {}; self.acting = True
    def serious(self, i):
        return self.T.act[i].get('push', self.T.act[i].get('emo', auto_emotion(self.T.lines[i][1])) in ('focused', 'sad', 'angry', 'stunned'))
    def busy(self, a, b):
        return any(t0 < b and a < t1 for t0, t1, _ in self.inserts + self.cam_override) or any(w[0] < b and a < w[0] + abs(w[2] - w[1]) / w[3] + 0.5 for x in self.actors for w in x.walks)
    def add(self, a): self.actors.append(a); return a
    def A(self, name): return next(a for a in self.actors if a.name == name)
    # ---- acting: every line gives the speaker a feeling and the listeners a reaction
    def face_keys(self, who):
        if who in self._faces: return self._faces[who]
        K, N = [], []; T = self.T; r = random.Random(who + self.sid)
        for i, (sp, txt, _) in enumerate(T.lines):
            act = T.act[i]; dur = T.e[i] - T.s[i]
            if sp == who:
                K.append((T.s[i] - 0.25, act.get('emo', auto_emotion(txt)), 0.4))
                if not (i + 1 < len(T.lines) and T.lines[i + 1][0] == who): K.append((T.e[i] + 0.9, None, 0.8))
            elif sp != 'N':
                re = act.get('react', {}).get(who, auto_reaction(txt))
                if re: K += [(T.s[i] + max(0.35, dur * 0.72), re, 0.28), (T.e[i] + 1.3, None, 0.9)]
                if re not in ('stunned', 'surprised', 'sad', 'angry'):       # nods land in the speaker's pauses, not at random
                    for a, b in pauses(T.vis[i][0]) + [(dur, dur)]:
                        if r.random() < 0.55 * TEMPER.get(who, ('', 1, 0.5))[2] and (not N or T.s[i] + a - N[-1] > 2.2): N.append(T.s[i] + a + 0.08)
        self._faces[who] = (sorted(K, key=lambda k: k[0]), N); return self._faces[who]
    def room(self, a, t):
        ax, d = a.x(t)[0], a.d(t); g = [(b.x(t)[0] - ax) * d for b in self.actors if b is not a and b.who in CAST3 and b.ground == a.ground and not any(h0 <= t < h1 for h0, h1 in b.hidden)]
        return min([v for v in g if v > 0], default=999.0)
    def arm_plan(self, who):
        if who not in self._arms:
            T = self.T
            self._arms[who] = arm_plan(who, [(T.s[i], T.e[i], l[1], [T.s[i] + b / FPS for b in T.vis[i][2]], T.act[i].get('arm')) for i, l in enumerate(T.lines) if l[0] == who], self.sid)
        return self._arms[who]
    def reaction_cut(self, i):
        """(t0, t1) inside a long line where the camera looks at the listener, placed on a pause; None if the line is short."""
        T = self.T; dur = T.e[i] - T.s[i]; act = T.act[i]
        if act.get('cut') is False or (dur < 5.5 and not act.get('cut')): return None
        ps = [a for a, b in pauses(T.vis[i][0], need=0.15) if dur * 0.35 < a < dur * 0.8 and dur - a > 2.6]
        a = T.s[i] + (min(ps, key=lambda p: abs(p - dur * 0.6)) if ps else dur * 0.55)
        return a, a + 1.9
    # camera plan: list of (t_cut, kind, arg)
    def plan(self):
        if self._plan is None: self._plan = self._make_plan()
        return self._plan
    def _make_plan(self):
        out = [(0.0, 'wide', None)]; prev = None; n = 0
        for i, (sp, _, _) in enumerate(self.T.lines):
            t0 = max(0.0, self.T.s[i] - 0.3)
            if sp == 'N' or not any(a.who == sp for a in self.actors): kind = ('wide', None)
            else:
                n += 1
                kind = ('two', sp) if (n % self.two_every == 0) else ('close', sp)
            if kind != prev: out.append((t0, kind[0], kind[1])); prev = kind
            if sp == 'N' and self.T.e[i] - self.T.s[i] > 6.5:
                m = self.T.s[i] + 0.5 * (self.T.e[i] - self.T.s[i])
                if not self.busy(m, self.T.e[i]) and any(a.who in CAST3 and not any(h0 <= m < h1 for h0, h1 in a.hidden) for a in self.actors): out.append((m, 'drift', None)); prev = ('drift', None)
            if kind[0] == 'close':
                a = next(a for a in self.actors if a.who == sp); rc = self.reaction_cut(i)
                if rc and not self.busy(*rc):
                    b = self.listener(a, rc[0])
                    if b: out += [(rc[0], 'react', b.who), (rc[1], 'tight' if self.serious(i) else 'close', sp)]
        return out
    def cam(self, t):
        for (t0, t1, f) in self.cam_override:
            if t0 <= t < t1: return f(t - t0, t)
        P_ = self.plan(); cut = P_[0]
        for p in P_:
            if t >= p[0]: cut = p
        t0, kind, who = cut; u = t - t0
        if kind == 'wide':
            z, cx, cy = self.wide; return z * (1 + 0.012 * u), cx, cy
        if kind == 'drift':
            xs = [head_of(a, t0) for a in self.actors if a.who in CAST3 and 0 < a.x(t0)[0] < W and not any(h0 <= t0 < h1 for h0, h1 in a.hidden)]
            mx = sum(x for x, _ in xs) / len(xs); my = min(y for _, y in xs); return 1.42 + 0.012 * u, mx - 70 + 16 * u, my + 200
        a = next(a for a in self.actors if a.who == who)
        hx, hy = head_of(a, t); d = a.d(t)
        if kind in ('tight', 'react') and any(b is not a and b.who in CAST3 and abs(head_of(b, t)[0] - hx - d * 90) < 420 and head_of(b, t)[1] < hy - 90 for b in self.actors):
            kind = 'close'                       # someone taller stands right beside them: a tight frame would cut that head off
        if kind in ('react', 'tight'):          # head and shoulders
            z = 2.55 * (1 + 0.012 * u); return z, hx + d * 90, hy + 48
        if kind == 'close':
            i = next((k for k in range(len(self.T.lines)) if self.T.s[k] - 0.35 <= t < self.T.e[k] + 0.6 and self.T.lines[k][0] == who), None)
            push = 0.0
            if i is not None:          # serious lines: a slow move in, eased over the whole line
                amt = self.serious(i) * 0.2
                push = amt * ease_io(clamp((t - self.T.s[i]) / max(2.5, self.T.e[i] - self.T.s[i])))
            z = self.close_z * (1 + 0.01 * u + push); return z, hx + d * 150 * (1 - 1.6 * push), hy + 50 - 60 * push
        other = self.listener(a, t)
        ox = head_of(other, t)[0] if other else hx + d * 400
        return 1.3 * (1 + 0.01 * u), (hx + ox) / 2, hy + 150
    def listener(self, a, t):
        best = None
        for b in self.actors:
            if b is a or b.who not in CAST3: continue
            bx = b.x(t)[0]; ax = a.x(t)[0]
            if (bx - ax) * a.d(t) > 0 and (best is None or abs(bx - ax) < abs(best.x(t)[0] - ax)): best = b
        return best
    def draw(self, c, t):
        for (t0, t1, f) in self.inserts:
            if t0 <= t < t1: f(c, t - t0, t); self.finish(c, t, insert=True); return
        z, cx, cy = self.cam(t)
        z = max(z, 1.0); hw, hh = W / 2 / z, H / 2 / z
        cx = min(max(cx, hw), W - hw); cy = min(max(cy, hh), H - hh)
        c.save(); camera(c, z, cx, cy)
        self.bg(c, t)
        if self.under: self.under(c, t)
        sp = self.T.speaker(t)
        spk = next((a for a in self.actors if a.who == sp), None)
        for a in sorted(self.actors, key=lambda a: a.extras(t).get('layer', 0)):
            if any(t0 <= t < t1 for t0, t1 in a.hidden): continue
            self.draw_actor(c, a, t, spk)
        if self.over: self.over(c, t)
        c.restore()
        apply_light(c, lightmap(L2S(self.lights(t), z, cx, cy), ambient=self.ambient))
        flush_rims(c)
        if self.post: self.post(c, t, z, cx, cy)
        self.finish(c, t)
    def draw_actor(self, c, a, t, spk):
        ex = a.extras(t); x, mv = a.x(t); d = a.d(t)
        if a.who == 'bob':
            # the dog gets the same rim light and contact shadow as the people, so he reads in dark rooms
            rim = a.rim or dict(dir=(1, -0.5), col=(1.0, 0.85, 0.6), k=0.55, w=5)
            actor(c, lambda cc: dog(cc, x, a.ground, d, a.s, t=t, walk=(x / 30) if mv > 0.05 else None, sit=ex.get('sit', 0.0), tail=ex.get('tail', 0.6),
                sniff=ex.get('sniff', 0.0), look_up=ex.get('look_up', 0.0)), rim=dict(rim, k=max(rim.get('k', 0.5), 0.6)), shadow=dict(ground=a.ground, k=0.3)); return
        pose = a.pose(t)
        vis, nod = self.T.speaking(a.who, t)
        pose = idle(pose, t, a.seed, k=0.5)
        pose = dict(pose); pose['neck'] = pose.get('neck', 0) + nod
        g = (0.0, 0.0)
        if ex.get('prop') == 'notebook' and not ex.get('ik_n'):     # carry the notebook against the chest, not hanging at the leg
            pose['ua_n'] = pose.get('ua_n', 0) * 0.3 + 0.12; pose['la_n'] = pose.get('la_n', 0) * 0.3 + 1.35
        arm_hands = [None, None]
        if a.gesture and ex.get('fold', 0) < 0.05:
            k0 = pose.get('la_n', 0), pose.get('la_f', 0)
            if min(k0) > 0.5 and vis is not None and not ex.get('ik_n') and mv < 0.05:        # kneeling, holding: just small movements of the pose itself
                pose, g = gesture2(pose, t, self.T.beat_frames(a.who), a.seed, amp=0.45, near_busy=bool(ex.get('prop')))
            pose, arm_hands = apply_arms(pose, ex, a.who, self.arm_plan(a.who), t, a.seed, near_busy=bool(ex.get('prop') or ex.get('ik_n')), room=self.room(a, t))
            if mv > 0.05: arm_hands = ['relax' if h == 'pocket' else h for h in arm_hands]; ex['wr_n'] = ex.get('wr_n', 0) * (1 - mv); ex['wr_f'] = ex.get('wr_f', 0) * (1 - mv)
        if a.pose0 == 'stand' and mv < 0.02 and pose.get('th_n', 0) < 0.3 and pose.get('th_f', 0) < 0.3: pose = weight_shift(pose, t, a.seed + 0.1)
        if 'look' not in ex:
            if spk is not None and spk is not a and spk.who in CAST3:
                ex['look'] = look_at(x, spk.x(t)[0], d, 0.0)
            else:
                ex['look'] = (0.3 * d, 0.05)
        ex.pop('layer', None); ex.pop('gamp', None)
        if self.acting and 'expr' not in ex:
            keys, nd = self.face_keys(a.who); f = face_at(a.who, keys, t)
            pose['torso'] = pose.get('torso', 0) + f['lean']; pose['neck'] = pose.get('neck', 0) + f['head'] + nod_at(nd, t)
            for q in ('lid', 'brow', 'brow_l', 'brow_r', 'furrow', 'sad', 'wide', 'curve'): ex.setdefault(q, f[q])
            ex['tilt'] = ex.get('tilt', 0.0) + f['tilt']
            if f['gasp'] > 0.6 and vis is None: ex.setdefault('mouth', 'o')
        if vis is not None: ex['vis'] = vis
        hands = ex.pop('hands', None) or tuple(h or ('open' if q > 0.3 else 'relax') for h, q in zip(arm_hands, g))
        shd = dict(self.shadowcfg, ground=a.ground) if a.shadow else None
        if a.gloves: engine3.PROP_HOOK['gloves'] = a.gloves
        if mv > 0.02:
            actor(c, occl(a, lambda cc: walker11(cc, a.who, x, a.ground, d, a.s, t, move=mv, stride=0.7, rest=pose, blink_ph=a.seed, hands=hands, **ex)), rim=a.rim, shadow=shd)
        else:
            actor(c, occl(a, lambda cc: toon_figure(cc, a.who, x, a.ground, d, a.s, pose, t=t, blink_ph=a.seed, hands=hands, **ex)), rim=a.rim, shadow=shd)
        engine3.PROP_HOOK['gloves'] = None
    def finish(self, c, t, insert=False):
        if not insert:
            grade(c, self.gradecol, self.gradek); vignette(c, self.vig)
        grain(c, t, 0.03); letterbox(c)
        for (t0, t1, f) in self.cards:
            if t0 <= t < t1: f(c, t - t0, t1 - t0)
        sp, txt, a = self.T.cur(t)
        if txt: sub2(c, sp == 'N', txt, a)

def _sub_draw(c, narr, line, a, size=40, maxw=1560):
    if a <= 0 or not line: return
    c.select_font_face("Crimson Text", cairo.FONT_SLANT_ITALIC if narr else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size)
    words = line.split()
    while True:
        c.set_font_size(size); rows = []; cur = ''
        for w_ in words:
            tst = (cur + ' ' + w_).strip()
            if c.text_extents(tst).x_advance > maxw and cur: rows.append(cur); cur = w_
            else: cur = tst
        rows.append(cur)
        if len(rows) <= 2 or size <= 26: break
        size -= 2
    y0 = H - BAR + (78 if len(rows) == 1 else 54)
    for i, r_ in enumerate(rows):
        e = c.text_extents(r_); x = W / 2 - e.x_advance / 2; y = y0 + i * 48
        c.move_to(x, y); c.text_path(r_); c.set_source_rgba(0, 0, 0, 0.8 * a); c.set_line_width(5); c.stroke()
        c.move_to(x, y); c.set_source_rgba(0.95, 0.92, 0.85, a) if not narr else c.set_source_rgba(0.92, 0.86, 0.7, a); c.show_text(r_)

_SUBS = {}
def sub2(c, narr, line, a):
    """subtitle strip, drawn once per line and then only faded."""
    if a <= 0 or not line: return
    if (narr, line) not in _SUBS:
        if len(_SUBS) > 40: _SUBS.clear()
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, BAR); sc = cairo.Context(s); sc.translate(0, BAR - H); _sub_draw(sc, narr, line, 1.0); _SUBS[(narr, line)] = s
    c.set_source_surface(_SUBS[(narr, line)], 0, H - BAR); c.paint_with_alpha(a)

def card(lines, sub=None):
    def f(c, u, dur):
        k = min(seg(u, 0, 0.6), seg(dur - u, 0, 0.6))
        c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 1); c.fill()
        for i, (s_, size, col) in enumerate(lines):
            text(c, s_, W / 2, H / 2 - 20 + i * 90 - (len(lines) - 1) * 45, size, (*col[:3], k), face='Crimson Text', bold=True, spacing=6 if size > 60 else 2)
    return f

# ---------------------------------------------------------------- shared set pieces
def office_bg(night=True, items=False):
    def f(c, t):
        paint_bg(c, 'office' if items else 'office_bare', (lambda cc: jake_office(cc, items=True)) if items else (lambda cc: jake_office(cc, items=False)))
        if night: window_rain(c, 1300, 210, 280, 350, t, light=(0.7, 0.8, 1.0))
        else:
            g = cairo.LinearGradient(0, 200, 0, 565); g.add_color_stop_rgba(0, 0.85, 0.82, 0.72, 0.75); g.add_color_stop_rgba(1, 0.65, 0.68, 0.72, 0.6)
            c.rectangle(1300, 200, 280, 365); c.set_source(g); c.fill()
            for (bx, by, bw, bh) in ((1310, 470, 60, 95), (1380, 450, 40, 115), (1440, 440, 60, 125), (1510, 475, 60, 90)):
                c.rectangle(bx, by, bw, bh); fill(c, (0.45, 0.47, 0.52, 0.8))
            for k in (0, 1):
                c.move_to(1300, 200 + 365 * k); c.line_to(1580, 565 - 365 * k); c.set_source_rgba(0.75, 0.72, 0.62, 1); c.set_line_width(8); c.stroke()
    return f
OFFICE_NIGHT_AMB = (0.27, 0.27, 0.36); OFFICE_DAY_AMB = (0.62, 0.6, 0.58)
def office_lights_day(t): return [(1440, 380, 900, (1.0, 0.95, 0.85), 0.55)] + OFFICE_LIGHTS()

def wall_clock_insert(h, m, s0, ticking=True):
    def f(c, u, t):
        c.rectangle(0, 0, W, H); fill(c, hexc('2a3a32'))
        for k in range(40): c.rectangle(k * 52, 0, 24, H); fill(c, hexc('2f4038'))
        sec = s0 + int(u) if ticking else s0
        hh, mm, ss = h, m + sec // 60, sec % 60
        if mm >= 60: hh, mm = hh + 1, mm - 60
        c.save(); c.translate(W / 2, H / 2); sc = lerp(1.0, 1.05, seg(u, 0, 3)); c.scale(sc, sc)
        ell(c, 0, 0, 360, 360); ink_fill(c, hexc('4a2c18'), 8)
        watch_face(c, 0, 0, 330, hh, mm, ss, open_k=1.0)
        c.restore()
        grade(c, (1.0, 0.93, 0.82), 0.5); vignette(c, 0.5)
    return f

def book_shelf_book(c, t, k):
    """one book on the low shelf, pushed out by k (0..1) toward the room."""
    x, y = 1760, 700; w, h = 26, 72
    c.rectangle(x - k * 0 - 2, y, w, h); ink_fill(c, hexc('6a2020'), 2.5)
    c.rectangle(x - 18 * k, y - 2, w, h + 2); ink_fill(c, hexc('7a2a22'), 2.5)
    c.rectangle(x - 18 * k + 4, y + 10, w - 8, 4); fill(c, hexc('c9b26a'))

def coin_on_cloth(c, u):
    c.rectangle(0, 0, W, H); fill(c, hexc('1a1c22'))
    ell(c, W / 2, H / 2 + 60, 620, 260); ink_fill(c, hexc('e9e4d6'), 5)
    for k in range(5):
        c.move_to(W / 2 - 520 + k * 210, H / 2 - 120); c.curve_to(W / 2 - 480 + k * 210, H / 2 + 20, W / 2 - 540 + k * 210, H / 2 + 140, W / 2 - 500 + k * 210, H / 2 + 260)
        c.set_source_rgba(0.75, 0.72, 0.65, 0.6); c.set_line_width(3); c.stroke()
    import coin as TR
    spin = math.exp(-u * 0.9); sx = 0.25 + 0.75 * abs(math.cos(u * (7 * spin + 0.8))) * spin + (1 - spin) * 0.9
    TR.coin(c, W / 2, H / 2 + 40, 230, min(1, sx), 0.9)
    if 1.4 < u < 2.2:
        k = math.sin((u - 1.4) / 0.8 * math.pi); star(c, W / 2 - 90, H / 2 - 120, 70 * k, (1, 1, 0.9, 0.9 * k), n=4, inner=0.15)
    grade(c, (1.0, 0.95, 0.85), 0.4); vignette(c, 0.5)

def door_knock_ok(): pass


def lint_spacing(st, min_gap=120, step=0.25):
    """Report moments where two people on screen stand inside each other (same ground line, hips closer than min_gap)."""
    acts = [a for a in st.actors if a.who != 'bob']; hits = []; t = 0.0
    while t < st.T.D:
        if not any(t0 <= t < t1 for t0, t1, _ in st.inserts):
            for i in range(len(acts)):
                for j in range(i + 1, len(acts)):
                    a, b = acts[i], acts[j]
                    if a.ground != b.ground or any(t0 <= t < t1 for t0, t1 in a.hidden + b.hidden): continue
                    xa, xb = a.x(t)[0], b.x(t)[0]
                    if min(xa, xb) < 0 or max(xa, xb) > W: continue      # off screen
                    if abs(xa - xb) < min_gap:
                        if not hits or hits[-1][1:] != (a.who, b.who) or t - hits[-1][0] > step * 1.5: hits.append((round(t, 2), a.who, b.who))
                        else: hits[-1] = (hits[-1][0], a.who, b.who)
        t += step
    return [f'{h[1]}+{h[2]}@{h[0]}s' for h in hits]

def render_frame(st, t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    c.set_source_rgb(0, 0, 0); c.paint()
    random.seed(int(t * 30) * 7 + sum(map(ord, st.sid)))
    if hasattr(st, '_pre'):
        try: st._pre(c, t)
        except TypeError: st._pre(c, t, 0, 0, 0)
    # door drawn over the background but under people is handled via under_door / over_door
    if hasattr(st, 'under_door') or hasattr(st, 'over_door'):
        f0 = st.under
        def under(c, t, f0=f0):
            if f0: f0(c, t)
            if hasattr(st, 'under_door'): st.under_door(c, t)
            if hasattr(st, 'over_door'): st.over_door(c, t)
        st.under, st._doorwrapped = under, True
        if hasattr(st, 'under_door'): del st.under_door
        if hasattr(st, 'over_door'): del st.over_door
    st.draw(c, t)
    k = min(1.0 if getattr(st, 'nofade_in', False) else seg(t, 0, 0.35), 1.0 if getattr(st, 'nofade_out', False) else seg(st.T.D - t, 0, 0.35))
    if k < 1: c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 1 - k); c.fill()
    return surf


def save_video(st, out):
    """one scene -> mp4 (written under a temporary name, renamed when complete)."""
    tmp = out + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-g', '30', tmp], stdin=subprocess.PIPE)
    for i in range(round(st.T.D * FPS)): p.stdin.write(bytes(render_frame(st, i / FPS).get_data()))
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out)
