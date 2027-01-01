"""engine12: action. Bodies are simulated, not posed: every pose is only a goal that springs pull the body towards, so weight arrives late,
overshoots and settles. Feet stay planted until the balance is lost and then step; hands hold real points on the other body; coat,
scarf and hat lag behind. Fast frames get true motion blur. Script it with Puppet + World, film it with ActionCam."""
import math, random, cairo, cv2
import numpy as np
from engine11 import *
import engine3, engine5

HZ = 120
THIGH, SHIN, SPINE, NECK_UP, UARM, FARM = 126.0, 126.0, 172.0, 18.0, 100.0, 94.0
# units: 1 = a pixel at scale 1. x is forward (the way the body faces), y is up. Feet are relative to the root, hands to the shoulder.
#   h hip height, hx hip ahead of the root, ta lean, bd spine bend, hd head angle (absolute), tw shoulder twist (+ near shoulder forward)
_B = dict(h=246, hx=0, ta=.03, bd=.06, hd=.02, tw=0, hn=(-4, -184), hf=(12, -182), fn=(-22, 0), ff=(24, 0), free=False)
def _p(**k): return {**_B, **k}
ACT = {
    'stand':    _p(),
    'wary':     _p(h=232, hx=-6, ta=.10, bd=.18, hd=.06, hn=(48, -120), hf=(70, -96), fn=(-52, 0), ff=(48, 0)),
    'brace':    _p(h=214, hx=-8, ta=.16, bd=.26, hd=.08, hn=(92, -52), hf=(112, -30), fn=(-78, 0), ff=(64, 0)),
    'recoil':   _p(h=224, hx=-34, ta=-.16, bd=.22, hd=.02, hn=(74, 6), hf=(92, 22), fn=(-70, 0), ff=(42, 0)),
    'reach':    _p(h=206, hx=44, ta=.44, bd=.10, hd=.20, tw=.3, hn=(150, 0), hf=(156, 8), fn=(-116, 0), ff=(88, 0)),
    'drive':    _p(h=196, hx=30, ta=.58, bd=-.12, hd=.26, hn=(120, 0), hf=(126, 6), fn=(-140, 0), ff=(40, 0)),
    'driven':   _p(h=212, hx=-40, ta=-.30, bd=.42, hd=.12, hn=(86, -40), hf=(96, -20), fn=(-64, 0), ff=(58, 0)),
    'pinned':   _p(h=224, hx=-26, ta=-.16, bd=-.10, hd=-.06, hn=(80, -40), hf=(90, -20), fn=(8, 0), ff=(66, 0)),
    'wind':     _p(h=216, hx=-40, ta=-.10, bd=.14, hd=.10, tw=-1.0, hn=(-92, 34), hf=(98, -20), fn=(-88, 0), ff=(58, 0)),
    'swing':    _p(h=200, hx=52, ta=.42, bd=.16, hd=.24, tw=1.1, hn=(184, 4), hf=(-20, -90), fn=(-122, 0), ff=(92, 0)),
    'spent':    _p(h=190, hx=72, ta=.86, bd=.34, hd=.62, tw=1.3, hn=(74, -150), hf=(-60, -110), fn=(-104, 0), ff=(104, 0)),
    'duck':     _p(h=138, hx=-6, ta=.72, bd=.62, hd=.42, hn=(30, -112), hf=(64, -96), fn=(-86, 0), ff=(72, 0)),
    'coil':     _p(h=164, hx=-26, ta=.62, bd=.36, hd=.40, hn=(24, -90), hf=(56, -70), fn=(-104, 0), ff=(60, 0)),
    'charge':   _p(h=176, hx=64, ta=1.0, bd=-.10, hd=.62, tw=.6, hn=(104, -70), hf=(110, -40), fn=(-138, 0), ff=(70, 0)),
    'shove':    _p(h=208, hx=48, ta=.40, bd=.06, hd=.18, tw=.2, hn=(176, 10), hf=(180, 18), fn=(-124, 0), ff=(80, 0)),
    'reel':     _p(h=226, hx=-66, ta=-.46, bd=.30, hd=-.22, hn=(66, 96), hf=(120, 50), fn=(-70, 0), ff=(50, 0)),
    'hurt':     _p(h=192, hx=-10, ta=.66, bd=.60, hd=.56, hn=(28, -98), hf=(44, -86), fn=(-60, 0), ff=(56, 0)),
    'airback':  _p(h=150, hx=-96, ta=-.98, bd=.44, hd=-.55, hn=(30, 120), hf=(120, 84), fn=(70, 58), ff=(110, 128), free=True),
    'land':     _p(h=30, hx=-120, ta=-1.36, bd=.30, hd=-1.05, hn=(-40, 100), hf=(40, 130), fn=(74, 74), ff=(104, 120), free=True),
    'lie':      _p(h=26, hx=-120, ta=-1.50, bd=.08, hd=-1.40, hn=(60, -70), hf=(-60, 60), fn=(96, 0), ff=(46, 0), free=True),
    'propped':  _p(h=30, hx=-120, ta=-.74, bd=.30, hd=-.18, hn=(-72, -128), hf=(-40, -140), fn=(66, 0), ff=(20, 0), free=True),
    'plant':    _p(h=104, hx=-40, ta=.60, bd=.40, hd=.30, hn=(96, -150), hf=(70, -110), fn=(-116, 0), ff=(52, 0)),
    'dive':     _p(h=150, hx=40, ta=1.36, bd=-.16, hd=.86, hn=(170, 34), hf=(178, 44), fn=(-190, 92), ff=(-176, 40), free=True),
    'prone':    _p(h=34, hx=20, ta=1.44, bd=-.24, hd=.96, hn=(120, -30), hf=(150, 0), fn=(-214, 0), ff=(-196, 0), free=True),
    'kneelpin': _p(h=112, hx=0, ta=.74, bd=.36, hd=.62, hn=(70, -150), hf=(110, -150), fn=(-122, 0), ff=(56, 0)),
    'vault':    _p(h=236, hx=0, ta=.62, bd=.36, hd=.24, hn=(76, -168), hf=(-84, 24), fn=(-92, 92), ff=(96, 96), free=True),
    'climb':    _p(h=212, hx=-10, ta=.10, bd=.10, hd=-.22, hn=(60, 120), hf=(60, 60), fn=(40, 60), ff=(40, 0), free=True),
    'chamber':  _p(h=236, hx=-26, ta=-.14, bd=.34, hd=.14, hn=(40, -60), hf=(66, -44), fn=(96, 118), ff=(6, 0), free=True),
    'kick':     _p(h=232, hx=-6, ta=-.38, bd=.22, hd=.16, hn=(-20, -90), hf=(60, -60), fn=(238, 170), ff=(-6, 0), free=True),
    'held':     _p(h=226, hx=-14, ta=-.14, bd=-.06, hd=.06, hn=(20, -40), hf=(50, -30), fn=(-20, 0), ff=(44, 0)),
    'grabback': _p(h=212, hx=22, ta=.18, bd=.10, hd=.10, hn=(96, -20), hf=(110, 0), fn=(-86, 0), ff=(58, 0)),
    'drivecar': _p(h=120, hx=0, ta=.05, bd=.05, hd=.02, hn=(120, -30), hf=(126, -26), fn=(70, 0), ff=(90, 0), free=True),
    'aim':      _p(h=232, hx=-4, ta=.04, bd=.06, hd=.02, tw=.55, hn=(186, 6), hf=(40, -120), fn=(-60, 0), ff=(56, 0)),
}
ACT.update({
    'load':     _p(h=208, hx=-36, ta=.02, bd=.16, hd=.10, tw=-1.0, hn=(4, -66), hf=(74, -22), fn=(-84, 0), ff=(62, 0)),        # weight on the back leg, shoulder turned away
    'launch':   _p(h=200, hx=30, ta=.20, bd=.20, hd=.16, tw=-.4, hn=(-10, -40), hf=(64, -30), fn=(-96, 0), ff=(86, 0)),          # the hip goes first, the shoulder is still behind
    'land1':    _p(h=196, hx=48, ta=.36, bd=.06, hd=.20, tw=1.25, hn=(170, 0), hf=(6, -54), fn=(-104, 0), ff=(92, 0)),
    'dip':      _p(h=162, hx=6, ta=.46, bd=.40, hd=.30, tw=-.9, hn=(6, -112), hf=(66, -30), fn=(-84, 0), ff=(74, 0)),
    'rise':     _p(h=226, hx=36, ta=.04, bd=-.18, hd=-.02, tw=1.1, hn=(120, 60), hf=(20, -60), fn=(-88, 0), ff=(80, 0)),
    'low1':     _p(h=172, hx=46, ta=.58, bd=.16, hd=.34, tw=1.2, hn=(170, -70), hf=(30, -30), fn=(-112, 0), ff=(92, 0)),
    'cover':    _p(h=204, hx=-14, ta=.20, bd=.34, hd=.24, hn=(66, -14), hf=(92, 2), fn=(-76, 0), ff=(58, 0)),
    'ready':    _p(h=214, hx=-4, ta=.18, bd=.22, hd=.10, hn=(62, -62), hf=(88, -44), fn=(-74, 0), ff=(60, 0)),
    'inside':   _p(h=236, hx=-4, ta=.06, bd=.10, hd=.06, hn=(26, -112), hf=(60, -100), fn=(-48, 0), ff=(44, 0)),                # reaching into the coat
    'crouch':   _p(h=124, hx=-14, ta=.40, bd=.44, hd=.12, hn=(40, -104), hf=(66, -84), fn=(-94, 0), ff=(58, 0)),
    'throw':    _p(h=206, hx=44, ta=.44, bd=.10, hd=.18, tw=1.1, hn=(150, 40), hf=(-20, -90), fn=(-112, 0), ff=(90, 0)),
    'skid':     _p(h=196, hx=-54, ta=-.26, bd=.26, hd=.10, hn=(40, -60), hf=(96, 10), fn=(-40, 0), ff=(104, 0)),
    'hands_up': _p(h=240, hx=-6, ta=-.02, bd=.04, hd=.02, hn=(54, 62), hf=(74, 70), fn=(-30, 0), ff=(30, 0)),
})
FACES = {   # lid 0..1, brow, furrow, sad, wide | teeth 0..1, shout 0..1, shut 0..1 (eyes squeezed)
    'calm':   dict(lid=.22, brow=0, furrow=.2, sad=0, wide=0, teeth=0, shout=0, shut=0),
    'alert':  dict(lid=.04, brow=.5, furrow=.4, sad=0, wide=.5, teeth=0, shout=.10, shut=0),
    'shock':  dict(lid=0, brow=1.6, furrow=0, sad=.4, wide=1.1, teeth=0, shout=.55, shut=0),
    'strain': dict(lid=.34, brow=-.9, furrow=1.7, sad=0, wide=0, teeth=1, shout=0, shut=0),
    'rage':   dict(lid=.14, brow=-1.0, furrow=1.9, sad=0, wide=.4, teeth=0, shout=1, shut=0),
    'pain':   dict(lid=1, brow=-.5, furrow=1.4, sad=.8, wide=0, teeth=1, shout=0, shut=1),
    'cry':    dict(lid=1, brow=-.3, furrow=1.2, sad=.9, wide=0, teeth=0, shout=.9, shut=1),
    'daze':   dict(lid=.56, brow=.2, furrow=0, sad=1.0, wide=0, teeth=0, shout=.28, shut=0),
    'hard':   dict(lid=.36, brow=-.6, furrow=1.2, sad=0, wide=0, teeth=0, shout=0, shut=0),
    'breath': dict(lid=.30, brow=-.2, furrow=.7, sad=.3, wide=0, teeth=0, shout=.32, shut=0),
}

class Spring:
    """second-order follower: f = how fast (Hz), z = damping (<1 overshoots)."""
    __slots__ = ('y', 'v', 'n')
    def __init__(self, y): self.y = np.array(y, float); self.v = np.zeros_like(self.y)
    def step(self, goal, f, z, dt=1 / HZ):
        w = math.tau * f; a = w * w * (goal - self.y) - 2 * z * w * self.v
        self.v = self.v + a * dt; self.y = self.y + self.v * dt; return self.y

def ik2(a, b, l1, l2, side):
    """joint between a and b; side = which side of the line a->b it sits on (constant, so it never flips)."""
    dx, dy = b[0] - a[0], b[1] - a[1]; D = math.hypot(dx, dy) or 1e-6; mx = (l1 + l2) * .998
    if D > mx: b = (a[0] + dx / D * mx, a[1] + dy / D * mx); dx, dy, D = b[0] - a[0], b[1] - a[1], mx
    if D < abs(l1 - l2) + 14: D = abs(l1 - l2) + 14
    k = clamp((l1 * l1 + D * D - l2 * l2) / (2 * l1 * D), -1, 1); an = math.atan2(dy, dx) + side * math.acos(k)
    return (a[0] + l1 * math.cos(an), a[1] + l1 * math.sin(an)), b

class Puppet:
    def __init__(self, who, x, d=1, s=1.0, ground=946, pose='stand', face='calm', seed=0, hat=True):
        spec = CAST3[who]; self.who, self.s, self.b, self.ground, self.seed = who, s * spec.get('height', 1.0), spec.get('build', 1.0), ground, seed
        self.poses = [(-9.0, ACT[pose], 2.2, .8)]; self.roots = [(-9.0, x)]; self.turns = [(-9.0, d)]; self.faces = [(-9.0, face)]
        self.holds, self.runs, self.jumps, self.strains, self.kicks = [], [], [], [], []; self.hat_at = None if hat else (-9, 0, 0, 0); self.log = []
        self.rise = self.tread = None; self.lifts, self.feetfn = [], []; self.paths, self.glances, self.props, self.shots = [], [], [], []; self.fists = [(-9.0, ('relax', 'relax'))]; self.looks = [(-9.0, (d * .5, 0))]
    # ---- script
    def pose(self, t, p, f=2.6, z=.62, **over):
        q = dict(ACT[p]) if isinstance(p, str) else dict(p); q.update(over); self.poses.append((t, q, f, z)); return self
    def move(self, t0, t1, x, ease='io'): self.roots.append((t0, self._root(t0))); self.roots.append((t1, x, ease)); return self
    def turn(self, t, d): self.turns.append((t, d)); return self
    def face(self, t, f): self.faces.append((t, f)); return self
    def look(self, t, l): self.looks.append((t, l)); return self
    def fist(self, t, n, f=None): self.fists.append((t, (n, f or n))); return self
    def hold(self, side, t0, t1, target): self.holds.append((side, t0, t1, target)); return self      # target(world) -> (x, y)
    def run(self, t0, t1, phase=0.0): self.runs.append((t0, t1, phase)); return self
    def jump(self, t0, t1, height): self.jumps.append((t0, t1, height)); return self
    def strain(self, t0, t1, k=1.0): self.strains.append((t0, t1, k)); return self
    def jolt(self, t, vx=0, vy=0, lean=0, head=0): self.kicks.append([t, vx, vy, lean, head, False]); return self      # a blow: velocity, not a pose
    def path(self, side, t0, t1, fn, target=None, hit=None): self.paths.append([side, t0, t1, fn, target, hit, None]); return self      # fn(time) -> x, y, arm length, hand size
    def stairs(self, x0, dx, dy, n):
        """n steps that start at x0, each dx wide (sign = direction) and dy high. The body climbs smoothly, every foot lands on a tread."""
        k = lambda x: clamp((x - x0) / dx, 0, n); self.rise = lambda x: k(x) * dy; self.tread = lambda x: math.ceil(k(x) - .12) * dy if (x - x0) / dx < n else n * dy; return self
    def climb(self, t0, t1, wall, h0, h1, rung=78):
        """hand over hand up a ladder on a wall at x = wall, from height h0 to h1."""
        self.lifts.append((t0, t1, h0, h1)); L = lambda t: lerp(h0, h1, seg(t, t0, t1)); f = lambda u: math.floor(u) + ease_io(clamp((u % 1 - .45) / .55)); g = self.ground; r2 = 2 * rung; S_ = self.s
        self.pose(t0 - .1, 'climb', 4, .8); self.hold('n', t0, t1 + .15, lambda W_: (wall, g - (r2 * f(L(W_['t']) / r2) + 6.35 * rung) * S_ - 0)); self.hold('f', t0, t1 + .15, lambda W_: (wall, g - (r2 * f(L(W_['t']) / r2 + .5) - rung + 6.35 * rung) * S_))
        self.feetfn.append((t0, t1 + .1, lambda q, t: np.array([wall - self._last(self.turns, t)[1] * 26 * S_, (r2 * f(L(t) / r2 + (.5 if q == 'n' else 0)) - (rung if q == 'n' else 0) + .35 * rung) * S_]))); return self
    def lift(self, t0, t1, a, b): self.lifts.append((t0, t1, a, b)); return self
    def kick(self, t, target=None):
        """a front kick: knee up first, then the heel drives through."""
        self.pose(t - .26, 'chamber', 5.4, .75).pose(t - .07, 'kick', 8.5, .7).pose(t + .16, 'chamber', 5, .8).pose(t + .34, 'ready', 3.2, .8); return self
    def glance(self, t0, t1): self.glances.append((t0, t1)); return self                       # looks back over the shoulder without breaking stride
    def carry(self, t0, t1, prop): self.props.append((t0, t1, prop)); return self
    def fire(self, *ts): self.shots += ts; return self
    def punch(self, t, kind='straight', side='n', target=None, load=.36):
        """a blow that lands at t. The order is what makes it look real: weight back, hip, shoulder, and only then the fist."""
        A, C_, B = PUNCH[kind]; q = -1 if side == 'f' else 1; sw = lambda n, **k: {**ACT[n], 'tw': ACT[n]['tw'] * q, **k}
        self.pose(t - load, sw(A), 4.6, .8); self.pose(t - .155, sw(B[0]), 5.4, .75); self.pose(t - .085, sw(B[1]), 8.0, .62); self.pose(t + .30, 'ready', 3.0, .8); self.fist(t - load, 'fist')
        K = [(-load, None)] + C_
        def fn(u):
            u -= t
            for (a, p), (b, r) in zip(K, K[1:]):
                if u < b:
                    v = clamp((u - a) / (b - a)); v = v * v * v if r[-1] == 'hit' else (1 - (1 - v) ** 3 if r[-1] == 'out' else v * v * (3 - 2 * v)); p = p or fn.start; return tuple(lerp(p[i], r[i], v) for i in range(4))
            return tuple(K[-1][1][:4])
        fn.start = (60, -60, 1, 1); return self.path(side, t - load, t + C_[-1][0], fn, target, t)
    def take(self, t, kind='head', power=1.0, d=None):
        """the other side of a blow: the head is thrown first, the body follows, a foot has to save the balance."""
        p = power; x0 = self._root(t); dd = d or self._last(self.turns, t)[1]
        if kind == 'head': self.jolt(t, -260 * p, 20, -4.2 * p, -17 * p).pose(t + .02, 'reel', 3.4, .5, ta=-.30 * p, hd=-.42 * p, hn=(50, -40), hf=(84, -20)).move(t + .01, t + .34, x0 - dd * 74 * p, 'out')
        elif kind == 'chin': self.jolt(t, -200 * p, 260 * p, -5.4 * p, -20 * p).pose(t + .02, 'reel', 3.6, .5, ta=-.42 * p, hd=-.70 * p, h=238).move(t + .01, t + .36, x0 - dd * 90 * p, 'out')
        else: self.jolt(t, -240 * p, -120, 7.0 * p, 7 * p).pose(t + .02, 'hurt', 4.2, .55).move(t + .01, t + .32, x0 - dd * 84 * p, 'out')
        return self.face(t, 'pain').fist(t, 'open')
    def hat_off(self, t, vx, vy, spin=7): self.hat_at = (t, vx, vy, spin); return self
    # ---- lookup
    def _root(self, t):
        r = self.roots; i = max(k for k in range(len(r)) if r[k][0] <= t) if t >= r[0][0] else 0
        if i + 1 < len(r) and len(r[i + 1]) == 3:
            u = seg(t, r[i][0], r[i + 1][0]); e = r[i + 1][2]; u = {'io': ease_io, 'out': ease_out, 'in': lambda v: v * v, 'lin': lambda v: v}[e](u); return lerp(r[i][1], r[i + 1][1], u)
        return r[i][1]
    @staticmethod
    def _last(L, t):
        o = L[0]
        for e in L:
            if e[0] <= t: o = e
        return o
    # ---- simulation
    def start(self):
        for q in ('poses', 'turns', 'faces', 'fists', 'looks'): getattr(self, q).sort(key=lambda e: e[0])
        p = self.poses[0][1]; x = self._root(0); d = self._last(self.turns, 0)[1]; s = self.s
        self.k = {'h': Spring([p['h']]), 'hx': Spring([p['hx']]), 'a': Spring([p['ta']]), 'b': Spring([p['bd'], p['tw']]), 'hd': Spring([p['hd']]), 'n': Spring(p['hn']), 'f': Spring(p['hf']), 'd': Spring([d]), 'x': Spring([x])}
        self.foot = {q: dict(p=np.array([x + d * p['f' + q][0] * s, p['f' + q][1] * s]), a=None, u=1, n=.2, to=0) for q in 'nf'}; self.dist = 0.0; self.px = x; self.hold_k = {'n': 0.0, 'f': 0.0}
        self.w = {}; hem = np.array([x, self.ground - 120 * s]); self.hem = Spring(hem); self.tail = [np.array([x + d * 14 * s, self.ground - 420 * s + 18 * i * s]) for i in range(5)]; self.tail0 = [q.copy() for q in self.tail]; self.hatp = None; self.gap = self.push = self.sag = 0.0; self.grab = {'n': 0.0, 'f': 0.0}
    def step(self, t, W_):
        dt = 1 / HZ; self.gap += (self.push - self.gap) * (1 - math.exp(-dt * 16)); s = self.s; _, p, f, z = self._last(self.poses, t); d = self._last(self.turns, t)[1]; rt = self._root(t); K = self.k
        x = float(K['x'].step(np.array([rt]), 5.5, .9)[0]); vx = (x - self.px) / dt; self.px = x; self.vs = getattr(self, 'vs', 0) + (abs(vx) / s - getattr(self, 'vs', 0)) * .06; self.dist += abs(vx) * dt / s / run_cycle(self.vs)
        run = next((r for r in self.runs if r[0] <= t < r[1]), None)
        dd = float(K['d'].step(np.array([d]), 4.2, 1.0)[0]); face_d = 1 if dd >= 0 else -1; flip = face_d * max(abs(dd), .35)
        ph = None
        if run:
            ph = (self.dist + run[2]) % 1.0; g = _run_goal(ph, self.vs); p = {**p, **g}; f, z = 9.0, .95; ax = (self.vs - getattr(self, 'vp', self.vs)) / dt; self.vp = self.vs; self.acc = getattr(self, 'acc', 0) + (ax - getattr(self, 'acc', 0)) * .02; p['ta'] += clamp(self.acc / 5200, -.25, .30)
        for q in self.kicks:
            if not q[5] and t >= q[0]: K['hx'].v += q[1]; K['h'].v += q[2]; K['a'].v += q[3]; K['hd'].v += q[4]; q[5] = True
        st = max([k * min(1, (t - a) * 6, (b - t) * 6) for a, b, k in self.strains if a <= t < b], default=0.0)
        tr = [math.sin(t * w + self.seed * 3 + i) * .6 + math.sin(t * w * 1.73 + i * 2) * .4 for i, w in enumerate((37, 43, 31, 47, 29))]; sway = math.sin(t * 7.3 + self.seed) * .6 + math.sin(t * 4.1 + self.seed * 2) * .4
        h = float(K['h'].step(np.array([p['h'] + st * (2.5 * tr[0] + 9 * sway)]), f * .92, z)[0]); hx = float(K['hx'].step(np.array([p['hx'] + st * 14 * sway]), f * .9, z)[0])
        ta = float(K['a'].step(np.array([p['ta'] + st * (.018 * tr[1] + .07 * sway)]), f, z * .92)[0]); bd, tw = K['b'].step(np.array([p['bd'], p['tw']]), f * 1.1, z)
        hd = float(K['hd'].step(np.array([p['hd'] + st * (.03 * tr[2] - .05 * sway)]), f * .78, z * .74)[0])                   # the head arrives last
        hn = K['n'].step(np.array(p['hn'], float) + st * 5 * np.array([tr[3], tr[4]]), f * 1.25, z); hf = K['f'].step(np.array(p['hf'], float) + st * 5 * np.array([tr[4], tr[0]]), f * 1.15, z)
        jy = max([4 * hh * u * (1 - u) for a, b, hh in self.jumps for u in [seg(t, a, b)] if a < t < b], default=0.0)
        jy += next((lerp(a_, b_, seg(t, t0_, t1_)) for t0_, t1_, a_, b_ in reversed(self.lifts) if t >= t0_), 0.0); h = max(h, 22.0)
        if h < 23: K['h'].v *= -.22 if K['h'].v[0] < 0 else 1
        rs = self.rise(x) if self.rise else 0.0; g = self.ground - rs; hip = np.array([x + flip * hx * s + self.gap, g - (h + jy) * s])
        # ---- feet: planted until the body has left them behind, then a quick step
        other = {'n': 'f', 'f': 'n'}
        for q in 'nf':
            F = self.foot[q]; want = np.array([x + flip * p['f' + q][0] * s, (p['f' + q][1] + jy) * s]); want[1] += (self.tread(want[0]) - rs) if self.tread else 0; ff_ = next((o for o in self.feetfn if o[0] <= t < o[1]), None); want = ff_[2](q, t) if ff_ else want
            if run or p['free'] or jy > 2 or ff_:
                F['a'] = None; rate = 1 - math.exp(-dt * (lerp(14, 900, clamp((t - run[0]) / .16) ** 2) if run else 6.5 * f)); F['p'] = F['p'] + (want - F['p']) * rate; continue
            if F['a'] is None:
                if F['p'][1] > .5: F['p'][1] = max(0, F['p'][1] - 900 * s * dt)
                err = abs(want[0] - F['p'][0]) / s
                if err > (30 if abs(vx) > 60 * s else 20) and (self.foot[other[q]]['a'] is None or err > 150) and not (abs(want[0] - self.foot[other[q]]['p'][0]) / s < 1 and err < 40) and err >= abs(x + flip * p['f' + other[q]][0] * s - self.foot[other[q]]['p'][0]) / s - 6:
                    F.update(a=F['p'].copy(), u=0.0, n=clamp(.30 - abs(vx) / s / 3600 - err / 1600, .12, .30), h=clamp(10 + err * .16, 10, 34) * s)
            else:
                F['u'] += dt / F['n']; u = min(F['u'], 1); lead = vx * F['n'] * (1 - u) * .9; e = u * u * (3 - 2 * u); F['p'] = np.array([lerp(F['a'][0], want[0] + lead, e), F['h'] * math.sin(math.pi * u)])
                if u >= 1: F['a'] = None; F['p'][1] = 0
        # ---- a hip can't be further from its feet than the legs are long
        need = 0.0
        if not p['free'] and not run and jy < 2:
            for q in 'nf':
                dx = self.foot[q]['p'][0] - hip[0]; L = 250 * s
                if self.foot[q]['a'] is None: need = max(need, g - 12 * s - math.sqrt(max(L * L - dx * dx, 0)) - (22 * s if abs(dx) > 90 * s else 0) - hip[1])
        self.sag += (clamp(need, 0, 38 * s) - self.sag) * (1 - math.exp(-dt * 22)); hip[1] += self.sag                # beyond that the heel lifts and the foot has to step
        up = lambda a: np.array([flip * math.sin(a), -math.cos(a)])
        mid = hip + up(ta - bd / 2) * SPINE * .5 * s; sh = mid + up(ta + bd / 2) * (SPINE * .5 + NECK_UP) * s
        if sh[1] > g - 26 * s: sh[1] = g - 26 * s
        if mid[1] > g - 24 * s: mid[1] = g - 24 * s
        pa = ta + bd / 2; perp = np.array([flip * math.cos(pa), math.sin(pa)]); b = self.b
        sn = sh + perp * (-32 + (46 if tw > 0 else 10) * tw) * s * b + np.array([0, 6 * s]); sf_ = sh + perp * (27 - (42 if tw > 0 else 10) * tw) * s * b + np.array([0, 4 * s])
        neck = sh - up(pa) * NECK_UP * s * .4; ha = hd; head = neck + up(lerp(pa, ha, .72)) * 74 * s
        if head[1] > g - 50 * s: head[1] = g - 50 * s
        J = dict(hip=hip, mid=mid, sh=sh, neck=neck, head=head, head_ang=ha, sn=sn, sf=sf_, d=face_d, pa=pa, flip=flip, tw=tw)
        self.w = J
        for q, S0, H in (('n', sn, hn), ('f', sf_, hf)):
            fs = hs = 1.0; run_k = 1.0 if run and t - run[0] > .2 else 0.0
            if run_k: H = np.array(p['h' + q], float)
            P_ = next((o for o in self.paths if o[0] == q and o[1] <= t < o[2]), None)
            if P_:
                key = 'n' if q == 'n' else 'f'
                if P_[6] is None: P_[6] = True; P_[3].start = (H[0], H[1], 1, 1)
                x_, y_, fs, hs = P_[3](t); H = np.array([x_, y_]); K[key].v = (H - K[key].y) / dt * .25; K[key].y = H.copy()
            goal = S0 + np.array([flip * H[0], -H[1]]) * s
            if P_ and P_[4] and P_[5]:
                w_ = clamp(1 - (P_[5] - t) / .07) if t < P_[5] else clamp(1 - (t - P_[5] - .04) / .08)
                if w_ > 0: goal = goal + (np.array(P_[4](W_), float) - goal) * w_ * w_
            for sh_ in self.shots:
                if q == 'n' and t >= sh_: e_ = math.exp(-(t - sh_) * 11) * min(1, (t - sh_) * 60); goal = goal + np.array([-flip * 24, -15]) * s * e_
            tgt = next((o for o in self.holds if o[0] == q and o[1] <= t < o[2]), None)
            r_ = 1 - math.exp(-dt * (46 if tgt else 26)); self.grab[q] += ((1.0 if tgt else 0.0) - self.grab[q]) * r_; self.hold_k[q] += (self.grab[q] - self.hold_k[q]) * r_
            if tgt: self._lasttg = getattr(self, '_lasttg', {}); self._lasttg[q] = np.array(tgt[3](W_), float)
            if self.hold_k[q] > .01 and q in getattr(self, '_lasttg', {}): goal = goal + (self._lasttg[q] - goal) * self.hold_k[q]
            if goal[1] > g - 10 * s: goal[1] = g - 10 * s
            e, hh = ik2(S0, goal, UARM * s * fs, FARM * s * fs, face_d); J['e' + q], J['h' + q], J['z' + q] = np.array([e[0], min(e[1], g - 14 * s)]), np.array(hh), hs
        for q in 'nf':
            back = clamp((-(self.foot[q]['p'][0] - hip[0]) * face_d / s - 70) / 70) if self.foot[q]['p'][1] < 8 * s and not p['free'] else 0.0
            ank = np.array([self.foot[q]['p'][0], g - 12 * s - self.foot[q]['p'][1] - 24 * s * back]); kn, ank = ik2(hip, ank, THIGH * s, SHIN * s, -face_d); kn = np.array(kn); ank = np.array(ank)
            if kn[1] > g - 16 * s: kn[1] = g - 16 * s
            J['k' + q], J['a' + q] = kn, ank; lift = g - 12 * s - ank[1]; sa = math.atan2(flip * (kn[0] - ank[0]), ank[1] - kn[1])       # shin lean forward
            J['t' + q] = clamp(sa * 1.0 * clamp((lift - 24 * s * back) / (60 * s)) + back * .6, -1.7, 1.5)
        # ---- things that lag: hem, scarf, hat
        leg = (J['kn'] + J['kf']) / 2; self.hem.step(leg, 2.3, .34); J['hem'] = np.clip(self.hem.y - leg, -60 * s, 60 * s)
        an = neck + np.array([face_d * 12 * s, 8 * s]); T = self.tail; P0 = self.tail0; seg_ = 19 * s; new = []
        for i, q in enumerate(T):
            if i == 0: new.append(an); continue
            v = (q - P0[i]) * .975; new.append(q + v + np.array([0, 1500 * s * dt * dt]))
        for _ in range(5):
            new[0] = an
            for i in range(1, 5):
                dv = new[i] - new[i - 1]; L = np.hypot(*dv) or 1; c_ = dv * (1 - seg_ / L)
                if i == 1: new[i] = new[i] - c_
                else: new[i - 1] = new[i - 1] + c_ * .5; new[i] = new[i] - c_ * .5
        for i in range(1, 5): new[i][1] = min(new[i][1], g - 6 * s)
        self.tail0, self.tail = T, new; J['tail'] = [q.copy() for q in new]
        if self.hat_at and t >= self.hat_at[0]:
            if self.hatp is None: self.hatp = [head[0], head[1] - 40 * s, self.hat_at[1], self.hat_at[2], J['head_ang'] * face_d * .9, self.hat_at[3], face_d]
            H = self.hatp; H[3] += 2100 * dt; H[0] += H[2] * dt; H[1] += H[3] * dt; H[4] += H[5] * dt
            if H[1] > g - 8 * s and H[3] > 0:
                H[1] = g - 8 * s; H[3] *= -.28; H[2] *= .5; H[5] *= .3
                if abs(H[3]) < 60: H[3] = 0; H[2] *= .9; H[5] = 0; n = round(H[4] / math.pi); H[4] += (n * math.pi - H[4]) * .2
            J['hat'] = tuple(H)
        fa, fb = None, None
        for t0, nm in self.faces:
            if t0 <= t: fa, fb, ft = (fb or nm), nm, t0
        u = ease_io(clamp((t - ft) / .10)); J['face'] = {k: lerp(FACES[fa][k], FACES[fb][k], u) for k in FACES['calm']}; J['hands'] = self._last(self.fists, t)[1]; J['look'] = self._last(self.looks, t)[1]; J['run'] = ph; J['rx'] = x + self.gap; J['back'] = any(a_ <= t < b_ for a_, b_ in self.glances); J['prop'] = next((o[2] for o in self.props if o[0] <= t < o[1]), None); J['kick'] = sum(math.exp(-(t - q) * 10) for q in self.shots if t >= q)
        self.log.append(J)
    def at(self, t):
        """joints at any time, between two simulation steps."""
        q = clamp(t * HZ, 0, len(self.log) - 1.001); i = int(q); u = q - i; A, B = self.log[i], self.log[i + 1]
        if A['d'] != B['d']: return A
        return {k: (v + (B[k] - v) * u if isinstance(v, (np.ndarray, float)) and k not in ('run',) else ([a + (b - a) * u for a, b in zip(v, B[k])] if k == 'tail' else v)) for k, v in A.items()}
    def speed(self, t, dt=1 / 30):
        A, B = self.at(max(0, t - dt)), self.at(t); return max(np.hypot(*(A[k] - B[k])) for k in ('head', 'hn', 'hf', 'an', 'af', 'hip'))

# the free foot of a sprinter, from toe-off to touch-down: heel up to the seat, knee through high, shin thrown forward (x ahead of the hip, y above the ground)
_SWING = [(-150, 14), (-206, 92), (-168, 172), (-48, 176), (64, 142), (138, 96), (128, 34), (64, 0)]
def _catmull(P, u):
    q = clamp(u) * (len(P) - 1); i = min(int(q), len(P) - 2); v = q - i; g = lambda k: P[max(0, min(len(P) - 1, k))]; p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2)
    return tuple(.5 * (2 * p1[k] + (p2[k] - p0[k]) * v + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * v * v + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * v ** 3) for k in (0, 1))
def _run_goal(ph, speed=1100):
    """one stride (two steps). Touch-down under the body, a long push behind it, then both feet are off the ground."""
    cyc = run_cycle(speed); duty = 214 / cyc; k = clamp((speed - 300) / 700, .45, 1)
    def foot(q):
        q %= 1.0
        if q < duty: u = q / duty; return (64 - 214 * u, 14 * clamp((u - .72) / .28) ** 2)
        x, y = _catmull(_SWING, (q - duty) / (1 - duty)); return (x, y * lerp(.55, 1, k))
    a = math.cos((ph - .06) * math.tau)                                                        # +1: the near leg is in front, so the near arm is behind
    def arm(v): U = lerp(-.98, .78, .5 + .5 * v) * lerp(.7, 1, k) - .04; E = lerp(1.32, 1.98, .5 + .5 * v); return (100 * math.sin(U) + 94 * math.sin(U + E), -100 * math.cos(U) - 94 * math.cos(U + E))
    b_ = math.cos((ph - duty * .5) * 2 * math.tau)                                             # lowest in the middle of each push, highest in the air
    return dict(h=232 - 15 * k * b_, hx=10, ta=.25 + .06 * k + .03 * b_, bd=.12, hd=.10, tw=-.62 * a * k, fn=foot(ph), ff=foot(ph + .5), hn=arm(-a), hf=arm(a), free=True)
def run_cycle(speed): return clamp(330 + .40 * speed, 440, 800)
_SH = 'load', 'launch'
#         loading pose   fist: (seconds from impact, (ahead of the shoulder, up, arm length, hand size, how it gets there))       body before / at impact
PUNCH = {
    'straight': ('load', [(-.13, (4, -66, 1, 1, 'io')), (0, (188, 14, 1, 1.05, 'hit')), (.07, (192, 6, 1, 1.05, 'out')), (.34, (62, -62, 1, 1, 'io'))], ('launch', 'land1')),
    'hook':     ('load', [(-.17, (-40, -84, 1, 1, 'io')), (-.08, (-24, -18, .66, 1.22, 'io')), (0, (160, 26, .88, 1.14, 'hit')), (.10, (96, -4, .66, 1.12, 'out')), (.40, (62, -62, 1, 1, 'io'))], ('launch', 'land1')),
    'upper':    ('dip', [(-.13, (-8, -120, 1, 1, 'io')), (-.05, (92, -84, .95, 1.05, 'io')), (0, (128, 34, .95, 1.08, 'hit')), (.09, (104, 104, .95, 1.05, 'out')), (.42, (62, -62, 1, 1, 'io'))], ('launch', 'rise')),
    'body':     ('load', [(-.13, (-14, -96, 1, 1, 'io')), (0, (178, -66, 1, 1.05, 'hit')), (.08, (180, -72, 1, 1.05, 'out')), (.36, (62, -62, 1, 1, 'io'))], ('launch', 'low1')),
}

class World:
    """steps all the bodies together, so a hand can hold a coat that is itself moving."""
    def __init__(self, *ps, dur=10): self.p = {q.who: q for q in ps}; self.dur = dur; self.sim()
    def sim(self):
        for q in self.p.values(): q.start()
        for i in range(int(self.dur * HZ) + 2):
            for q in self.p.values(): q.step(i / HZ, {**{k: v.w for k, v in self.p.items()}, 't': i / HZ})
            L = list(self.p.values())
            for q in L: q.push *= .97
            for a in range(len(L)):                        # two heads never share the same space: the bodies give way
                for b in range(a + 1, len(L)):
                    A, B = L[a], L[b]; dx, dy = B.w['head'] - A.w['head']; R = 138 * (A.s + B.s) / 2
                    if dx * dx + dy * dy < R * R:
                        k = (math.sqrt(R * R - dy * dy) - abs(dx)) * .06 * (1 if dx >= 0 else -1); A.push = clamp(A.push - k, -110, 110); B.push = clamp(B.push + k, -110, 110)
def lapel(who, u=.72, fwd=30):          # a grip on somebody's coat front
    return lambda W_: W_[who]['hip'] + (W_[who]['sh'] - W_[who]['hip']) * u + np.array([W_[who]['flip'] * fwd * math.cos(W_[who]['pa']), 0]) if W_.get(who) else (0, 0)
def joint(who, k, dx=0, dy=0): return lambda W_: W_[who][k] + np.array([dx, dy]) if W_.get(who) else (0, 0)
def spot(x, y): return lambda W_: (x, y)

# ================================================================== drawing
def _tapered(c, a, k, b, w0, w1, w2, col, s):
    """a trouser leg: thick at the hip, narrower at the ankle, one ink line around it."""
    pts = [(a, w0), ((a + k) / 2, (w0 + w1) / 2), (k, w1), ((k + b) / 2, (w1 + w2) / 2), (b, w2)]
    for g_, cc in ((OW * s, INK), (0, col)):
        c.new_path()
        for (p, w), (q, v) in zip(pts, pts[1:]):
            n = max(3, int(np.hypot(*(q - p)) / 5))
            for i in range(n + 1): u = i / n; c.new_sub_path(); c.arc(lerp(p[0], q[0], u), lerp(p[1], q[1], u), lerp(w, v, u) / 2 + g_, 0, math.tau)
        c.set_source_rgba(*cc[:3], 1); c.fill()
def _spline(c, P):
    """closed smooth outline through the points."""
    n = len(P); c.move_to(*P[0])
    for i in range(n):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]; k = .16
        c.curve_to(p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k, p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k, *p2)
    c.close_path()
def _unit(v): L = np.hypot(*v) or 1; return v / L
def _panel(c, J, q, s, b, clen, col, light, d):
    """one side of the open coat: hangs from the hip, is carried by the thigh, and drags behind it."""
    hip, k, a = J['hip'], J['k' + q], J['a' + q]; L = THIGH * s * clen; th = _unit(k - hip); sh = _unit(a - k)
    leg = hip + th * L if L <= THIGH * s else k + sh * (L - THIGH * s); down = hip + np.array([0, L]); flat = clamp((J['sh'][1] - J['hip'][1] + 90 * s) / (70 * s))
    hem = leg + (down - leg) * .30 * (1 - flat) + J['hem'] * (.75 if q == 'n' else .95); gy = J['ground'] - 6 * s; hem[1] = min(hem[1], gy)
    ax = _unit(hem - hip); nx = np.array([-ax[1], ax[0]]) * (1 if ax[1] >= 0 else 1); W0, W1 = 42 * s * b, 50 * s * b
    P = [hip + nx * W0 - ax * 26 * s, hip + (hem - hip) * .5 + nx * (W0 + 4 * s) + J['hem'] * .12, hem + nx * W1, hem + ax * 5 * s, hem - nx * W1, hip + (hem - hip) * .5 - nx * (W0 + 4 * s) + J['hem'] * .12, hip - nx * W0 - ax * 26 * s]
    for p in P: p[1] = min(p[1], gy + 4 * s)
    c.new_path(); _spline(c, P); ink_fill(c, col, OW * s)
    c.save(); c.new_path(); _spline(c, P); c.clip(); m = hip + (hem - hip) * .5; c.move_to(*(hip - nx * 6 * s * d)); c.line_to(*(hem - nx * 14 * s * d)); c.set_source_rgba(*INK[:3], .55); c.set_line_width(OW * s * .55); c.stroke(); c.restore()
def _face_over(c, J, d, s, spec, F, side=1):
    """clenched teeth, a shout and squeezed eyes, drawn over the quiet mouth and lids of the base head."""
    hx, hy = J['head']; skin = hexc(spec['skin']); iw = OW * s; fo = d * 9 * s * side; mx, my = fo * 1.1, 44 * s
    c.save(); c.translate(hx, hy); c.rotate(d * J['head_ang'])
    if F['teeth'] > .3 or F['shout'] > .06:
        c.rectangle(mx - 17 * s, my - 6 * s, 34 * s, 13 * s); fill(c, skin)
        if spec.get('stubble'): c.rectangle(mx - 17 * s, my - 6 * s, 34 * s, 13 * s); fill(c, (.2, .15, .2, .13))
    if F['teeth'] > .3 and F['teeth'] > F['shout']:
        k = F['teeth']; w, h = 17 * s, 8.5 * s * k; c.new_path(); c.move_to(mx - w, my + 5 * s); c.curve_to(mx - w * .8, my - h * 1.05, mx + w * .8, my - h * 1.05, mx + w, my + 5 * s); c.curve_to(mx + w * .6, my + h * .95, mx - w * .6, my + h * .95, mx - w, my + 5 * s); c.close_path()
        ink_fill(c, (.95, .93, .87, 1), iw * .8); c.set_source_rgba(*INK[:3], .8); c.set_line_width(iw * .38); c.move_to(mx - w * .86, my + 2 * s); c.line_to(mx + w * .86, my + 2 * s)
        for i in range(-2, 3): c.move_to(mx + i * 6 * s, my - h * .6); c.line_to(mx + i * 6 * s, my + h * .6)
        c.stroke()
        for q in (-1, 1): c.move_to(mx + q * 21 * s, my - 13 * s); c.curve_to(mx + q * 27 * s, my - 4 * s, mx + q * 26 * s, my + 5 * s, mx + q * 22 * s, my + 10 * s)
        c.set_source_rgba(*INK[:3], .8); c.set_line_width(iw * .5); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    elif F['shout'] > .06:
        k = F['shout']; w, h = (9 + 7 * k) * s, (4 + 21 * k) * s; t0 = my - (3 + 5 * k) * s
        def m(): c.new_path(); c.move_to(mx - w, t0 + 3 * s); c.curve_to(mx - w * .7, t0 - 4 * s, mx + w * .7, t0 - 4 * s, mx + w, t0 + 3 * s); c.curve_to(mx + w * 1.02, t0 + h, mx + w * .5, t0 + h * 1.12, mx, t0 + h * 1.12); c.curve_to(mx - w * .5, t0 + h * 1.12, mx - w * 1.02, t0 + h, mx - w, t0 + 3 * s); c.close_path()
        m(); ink_fill(c, hexc('34101a'), iw * .8); c.save(); m(); c.clip(); c.rectangle(mx - w, t0 - 4 * s, 2 * w, (3 + 5 * k) * s); fill(c, (.95, .93, .87, 1)); ell(c, mx, t0 + h * 1.1, w * .66, h * .36); fill(c, hexc('a04454'))
        if k > .6: c.rectangle(mx - w, t0 + h * .98, 2 * w, 5 * s); fill(c, (.9, .87, .8, 1))
        c.restore()
    if F['shut'] > .5:
        for q in (-1, 1):
            x0, y0 = q * 22 * s + fo, 4 * s; c.rectangle(x0 - 15 * s, y0 - 9 * s, 30 * s, 17 * s); fill(c, skin)
            c.move_to(x0 - q * 11 * s, y0 + 1 * s); c.line_to(x0 + q * 12 * s, y0 - 7 * s); c.move_to(x0 - q * 11 * s, y0 + 1 * s); c.line_to(x0 + q * 12 * s, y0 + 6 * s); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*INK); c.set_line_width(iw * .9); c.stroke()
    c.restore()
def _hair(c, J, d, s, spec):
    """what was under the hat: thick, pushed out of place, a lock over the forehead."""
    rx, ry = 60 * s, 74 * s; c.save(); c.translate(*J['head']); c.rotate(d * J['head_ang']); c.scale(d, 1); lag = clamp(J['hem'][0] * d / (60 * s), -1, 1) * 9 * s
    c.move_to(-rx * 1.0, ry * .10); c.curve_to(-rx * 1.24, -ry * .50, -rx * 1.0, -ry * 1.18, -rx * .30, -ry * 1.20); c.line_to(-rx * .16 + lag, -ry * 1.32); c.line_to(rx * .06, -ry * 1.21); c.curve_to(rx * .70, -ry * 1.24, rx * 1.10, -ry * .86, rx * 1.02, -ry * .36)
    c.line_to(rx * .86 + lag * .5, -ry * .26); c.line_to(rx * .70, -ry * .52); c.line_to(rx * .52 + lag * .6, -ry * .30); c.line_to(rx * .34, -ry * .56); c.curve_to(rx * .0, -ry * .60, -rx * .40, -ry * .62, -rx * .66, -ry * .40); c.line_to(-rx * .74, -ry * .02); c.close_path(); ink_fill(c, hexc(spec['hair']), OW * s)
    c.set_source_rgba(1, 1, 1, .13); c.set_line_width(4 * s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for x0, y0, x1, y1 in ((-.55, -.78, -.10, -1.02), (-.2, -.72, .30, -.98), (.2, -.74, .62, -.88)): c.move_to(rx * x0, ry * y0); c.curve_to(rx * x0, ry * (y0 - .16), rx * x1 * .8, ry * y1, rx * x1, ry * y1)
    c.stroke(); c.restore()
def _hat(c, who, H, s):
    """the hat on its own, tumbling."""
    spec = CAST3[who]; rx, ry = 60 * s, 74 * s; hat = hexc(spec['hatcol']); c.save(); c.translate(H[0], H[1]); c.rotate(H[4])
    c.move_to(-rx * .9, 0); c.curve_to(-rx * .95, -ry * .88, rx * .95, -ry * .88, rx * .9, 0); c.close_path(); ink_fill(c, hat, OW * s)
    c.rectangle(-rx * .9, -ry * .2, rx * 1.8, ry * .2); fill(c, hexc(spec.get('band', '333333')))
    c.move_to(-rx * 1.6, ry * .1); c.curve_to(-rx * .6, -ry * .1, rx * .6, -ry * .1, rx * 1.6, ry * .1); c.curve_to(rx * 1.3, ry * .2, -rx * 1.3, ry * .2, -rx * 1.6, ry * .1); c.close_path(); ink_fill(c, shade(hat, 1.15), OW * s); c.restore()
def revolver(c, x, y, ang, d, s, k=1.0, drum=0.0):
    """a wartime service revolver, drawn from the grip outwards."""
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s * k, s * k * d); st = hexc('3a3d46')
    c.rectangle(16, -23, 62, 10); ink_fill(c, st, 3); c.rectangle(70, -28, 5, 6); fill(c, INK); c.move_to(30, -12); c.line_to(62, -12); c.set_source_rgba(*INK); c.set_line_width(3); c.stroke()
    c.move_to(-12, -22); c.line_to(18, -25); c.line_to(22, -6); c.line_to(8, 4); c.line_to(-10, 4); c.close_path(); ink_fill(c, st, 3); rrect(c, 2, -24, 22, 19, 5); ink_fill(c, hexc('565a66'), 3)
    for q in (0, 1, 2): c.move_to(5, -20 + q * 6 + drum % 1 * 6); c.line_to(21, -20 + q * 6 + drum % 1 * 6)
    c.set_line_width(1.6); c.stroke(); c.move_to(-12, -22); c.line_to(-20, -30); c.set_line_width(5); c.stroke()
    c.move_to(-12, -4); c.curve_to(-16, 12, -22, 22, -20, 32); c.line_to(-2, 30); c.line_to(6, 2); c.close_path(); ink_fill(c, hexc('5a3a26'), 3); c.new_sub_path(); c.arc(13, 3, 8, 0, math.pi); c.set_line_width(3); c.stroke(); c.restore()
def muzzle(J, s):
    a = math.atan2(*(J['hn'] - J['en'])[::-1]) - J['d'] * .34 * J['kick']; u = np.array([math.cos(a), math.sin(a)]); n = np.array([u[1], -u[0]]) * J['d']; return J['hn'] + u * 104 * s + n * 18 * s, a
def flash(c, x, y, a, u, s=1.0):
    """u = seconds since the shot. Two frames of fire and a ring of light."""
    if not 0 <= u < .10: return
    r = random.Random(int(u * 30) + 3); k = 1 - u / .10; c.save(); c.translate(x, y); c.rotate(a)
    for R_, col in ((120, 'ff9a3a'), (84, 'ffd070'), (46, 'fff6d8')):
        c.move_to(-6, 0)
        for i in range(9): an = lerp(-1.25, 1.25, i / 8); q = R_ * s * k * (1.0 if i % 2 else .42) * (1.5 - abs(an) * .55) * r.uniform(.8, 1.15); c.line_to(math.cos(an) * q, math.sin(an) * q * .8)
        c.close_path(); fill(c, hexc(col))
    c.restore()
def flash_front(c, x, y, u, s=1.0):
    """the muzzle flash looking into the barrel."""
    if not 0 <= u < .12: return
    r = random.Random(int(u * 30) + 7); k = 1 - u / .12; c.save(); c.translate(x, y)
    for R_, n, col in ((330, 11, 'ff8a2a'), (225, 9, 'ffc255'), (130, 7, 'fff4cc')):
        rot = r.uniform(0, 1)
        for i in range(2 * n): a = rot + i * math.pi / n; q = R_ * s * (.55 + .45 * k) * (r.uniform(.8, 1.2) if i % 2 else .42); (c.move_to if i == 0 else c.line_to)(math.cos(a) * q, math.sin(a) * q)
        c.close_path(); fill(c, hexc(col))
    c.restore()
def smoke(c, x, y, u, s=1.0, d=1, seed=1):
    """what hangs in front of the barrel afterwards: flat puffs that rise, spread and thin out."""
    if not 0 <= u < 1.1: return
    r = random.Random(seed); e = 1 - (1 - u / 1.1) ** 2
    for i in range(6): a = r.uniform(.2, 1); ell(c, x + d * (18 + 74 * a * e) * s, y - (10 + 95 * r.uniform(.3, 1) * e) * s, (8 + 24 * e * a) * s, (6 + 17 * e * a) * s); fill(c, (.78, .80, .88, .26 * (1 - u / 1.1)))
def held(c, J, d, s):
    a = math.atan2(*(J['hn'] - J['en'])[::-1]); u = np.array([math.cos(a), math.sin(a)]) * 14 * s
    if J['prop'] == 'gun': revolver(c, *(J['hn'] + u), a - d * .34 * J['kick'], d, s * 1.05)
    elif callable(J['prop']): J['prop'](c, *(J['hn'] + u), a, d, s)
def dust(c, x, y, u, k=1.0, d=1, seed=1, col=(.62, .62, .70)):
    """a flat cel puff kicked up by a foot or a fall."""
    if not 0 <= u < .55: return
    r = random.Random(seed); e = 1 - (1 - u / .55) ** 2
    for i in range(6): a = r.uniform(-.5, 1.0); q = r.uniform(.4, 1) * 90 * k * e; ell(c, x - d * q * math.cos(a), y - q * .42 * abs(math.sin(a)) - 8 * e * k, (9 + 15 * e) * k * r.uniform(.6, 1.1), (6 + 9 * e) * k * r.uniform(.6, 1.1)); fill(c, (*col, .34 * (1 - u / .55)))

def draw_front(c, p, t, cx, ground, s=None, back=False, sway=1.0, lat=0.0, J=None, depth=900.0):
    """the same simulated body seen from the front (or from behind): what the side view calls 'forward' becomes depth, so a fist or a knee
    coming at the lens grows. cx, ground = where the figure stands in the picture. lat = how far hands close in on the middle line (1 = on it)."""
    J = J or p.at(t); spec = CAST3[p.who]; s0 = p.s; s = s or s0; b = p.b; k = s / s0; d = J['d']; D = depth; boil_seed(t); sg = -1 if back else 1
    coat = hexc(spec['coat']); trou = hexc(spec['trousers']); shoe = hexc(spec['shoes']); skin = hexc(spec['skin']); eye = 330.0; tw = J['tw'] * sg
    run = J['run'] is not None; roll = (math.sin(J['run'] * math.tau) * 10 if run else 0) * sway
    def P(q, side):                                        # side view point + sideways offset -> picture point and size
        z = (q[0] - J['rx']) * d / s0 * sg; h = (p.ground - q[1]) / s0; S = D / (D - clamp(z, -420, D * .66)); return np.array([cx + (side + roll * h / 300) * S * s, ground - (eye + (h - eye) * S) * s]), S, z
    mid = P(J['mid'], 0); hip = P(J['hip'], 0); sh = P(J['sh'], 0); w1 = 52 * b; near = -1 if not back else 1                       # the 'near' limbs are the figure's right side
    def limb(side, far):
        q = 'f' if far else 'n'; o = -near if far else near; in_ = lat if J['prop'] or lat else 0; hq, eq = J['h' + q], J['e' + q]
        sx = o * (w1 - 4) * (1 - .10 * abs(tw)); S0 = P(J['s' + q] + np.array([d * (14 if not far else -8) * s0, 0]), sx)
        if run and not J['prop']:                          # seen head-on, a sprinter's fist drives from the hip to the middle of the chest, never to the face
            f = clamp(((hq[0] - J['rx']) * d / s0 + 60) / 190); hq = hq + np.array([0, (74 * f ** 1.5 + 6 - 200 * f * (1 - f)) * s0]); eq = eq + np.array([0, 10 * f * s0]); E = P(eq, o * lerp(w1 + 34, w1 + 16, f)); Hd = P(hq, o * lerp(w1 + 8, w1 - 32, f ** 2.2)); return S0, E, Hd
        if J['prop'] == 'gun' and not far and not back: hq = hq + np.array([0, 62 * s0]); eq = eq + np.array([0, 46 * s0])
        E = P(eq, lerp(o * (w1 + 22), o * w1 * .8, in_)); Hd = P(hq, lerp(o * (w1 + 8), 0, in_)); return S0, E, Hd
    def arm(q):
        S0, E, Hd = limb(None, q == 'f'); w = 31 * s * b; o = near if q == 'n' else -near; col_ = coat if not back else shade(coat, .92); kd = J['hands'][0 if q == 'n' else 1]; gun = J['prop'] == 'gun' and q == 'n' and not back
        _chain(c, [(S0[0], w * 1.14 * S0[1]), (E[0], w * 1.02 * E[1]), (Hd[0], w * .84 * Hd[1])], col_, s); v = Hd[0] - E[0]; L_ = np.hypot(*v) or 1; u = v / L_; r = w * .50 * Hd[1]
        if L_ > 16 * s and not gun: e0 = Hd[0] - u * 5 * s; n = np.array([-u[1], u[0]]) * r; c.move_to(*(e0 - n)); c.line_to(*(e0 + n)); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*INK); c.set_line_width(13 * s + 2 * OW * s); c.stroke(); c.move_to(*(e0 - n)); c.line_to(*(e0 + n)); c.set_source_rgba(*shade(col_, .86)[:3], 1); c.set_line_width(13 * s); c.stroke()
        big = s * 1.16 * Hd[1] * J['z' + q]
        if gun: _gun_front(c, *Hd[0], big * 1.30, skin, J['kick'])
        elif run or (kd == 'fist' and not back and Hd[2] < 70): _fist_run(c, *(Hd[0] + u * 9 * s), s * 1.10 * Hd[1], skin, o, math.atan2(u[0], -u[1]) * .55, back)
        elif (kd == 'fist' or J['prop']) and not back: _fist_front(c, *Hd[0], big, skin)
        else: hand11(c, tuple(Hd[0]), tuple(E[0]), d, s * 1.1 * Hd[1], kd, skin)
    def leg(q):
        o = near if q == 'n' else -near; H_ = P(J['hip'], o * 20); Kn = P(J['k' + q], o * 25); An = P(J['a' + q], o * 21); tc = trou if q == 'n' or run else shade(trou, .85)
        up = clamp((p.ground - 12 * s0 - J['a' + q][1]) / s0 / 90); behind = (J['a' + q][0] - J['rx']) * d * sg < -20 * s0
        shoe_ = lambda: _shoe_front(c, *An[0], An[1] * s, shoe, up, behind if not back else not behind, back, o)
        if behind and not back: shoe_()                    # the trailing foot is beyond its own shin
        _chain(c, [(H_[0], 50 * s * b), (Kn[0], 40 * s * b * Kn[1]), (An[0], 27 * s * b * An[1])], tc, s)
        if Kn[2] > 40: x, y = Kn[0]; r = 13 * s * Kn[1]; c.move_to(x - r, y + r * .5); c.curve_to(x - r * .4, y + r * 1.1, x + r * .4, y + r * 1.1, x + r, y + r * .5); c.set_source_rgba(*INK[:3], .7); c.set_line_width(2.4 * s); c.stroke()
        if not (behind and not back): shoe_()
    zf = {q: (J['h' + q][0] - J['rx']) * d * sg / s0 for q in 'nf'}; first = [q for q in 'nf' if zf[q] < 20]
    if back: first = [q for q in 'nf' if zf[q] < -20]
    for q in first: arm(q)
    zk = {q: (J['k' + q][0] - J['rx']) * d * sg for q in 'nf'}; legs = sorted('nf', key=lambda q: zk[q])
    clen = min(spec.get('coatlen', 1.25), 1.3); L = THIGH * clen * s; hx_, hy_ = hip[0]; lag = J['hem'][0] * d / s0 * sg
    def skirt(sd, col):                                    # each half of the coat rides on its own knee
        q = 'n' if sd == near else 'f'; Kn = P(J['k' + q], sd * 26)[0]; Q = clamp(zk[q] / s0 / 110, -1, 1); y1 = hy_ + L - max(Q, 0) * 46 * s - max(-lag, 0) * .3 * s; ox = sd * (60 + 8 * abs(Q) + abs(lag) * .25) * s * b
        c.new_path(); c.move_to(hx_ + sd * 48 * s * b, hy_ - 24 * s); c.curve_to(hx_ + sd * 54 * s * b, hy_ + 30 * s, hx_ + ox, y1 - 50 * s, hx_ + ox, y1); c.curve_to(hx_ + ox * .7, y1 + 9 * s, hx_ + sd * 20 * s, y1 + 6 * s, hx_ + sd * (5 + 12 * max(Q, 0)) * s, y1 - 4 * s); c.line_to(hx_ - sd * 6 * s, hy_ - 24 * s); c.close_path(); ink_fill(c, col, OW * s)
    if not back:
        for sd in (-1, 1): c.new_path(); c.rectangle(hx_ - 40 * s * b, hy_, 80 * s * b, L * .72)
        fill(c, shade(coat, .5))
    leg(legs[0])
    if back: leg(legs[1])
    else: leg(legs[1])
    for sd in (-1, 1): skirt(sd, coat if sd < 0 else shade(coat, .90))
    (hx, hy), (mx, my), (sx, sy) = hip[0], mid[0], sh[0]; W1 = w1 * s * (1 - .10 * abs(tw)) * sh[1]; sl = tw * (15 if run else 7) * s
    T = [(hx - 46 * s * b, hy - 16 * s), (mx - 49 * s * b, my), (sx - W1, sy + 16 * s + sl), (sx - W1 * .5, sy - 8 * s + sl * .5), (sx + W1 * .5, sy - 8 * s - sl * .5), (sx + W1, sy + 16 * s - sl), (mx + 49 * s * b, my), (hx + 46 * s * b, hy - 16 * s)]
    c.new_path(); _spline(c, [np.array(q) for q in T]); ink_fill(c, coat, OW * s); c.save(); c.new_path(); _spline(c, [np.array(q) for q in T]); c.clip(); c.rectangle(sx + 8 * s, sy - 60 * s, 200 * s, 460 * s); fill(c, SHADOW)
    if back: c.move_to(sx, sy + 40 * s); c.line_to(hx, hy); c.set_source_rgba(*INK[:3], .5); c.set_line_width(2.2 * s); c.stroke()
    else:
        c.move_to(sx, sy + 70 * s); c.line_to(hx, hy); c.set_source_rgba(*INK); c.set_line_width(3 * s); c.stroke()
    if p.who == 'jake':
        for w_, cc in ((14, INK), (7, shade(coat, .75))): c.move_to(hx - 90 * s, hy - 22 * s); c.line_to(hx + 90 * s, hy - 22 * s); c.set_source_rgba(*cc[:3], 1); c.set_line_width(w_ * s); c.stroke()
    c.restore()                                            # one coat: no seam where the skirt begins
    c.rectangle(hx - 43 * s * b, hy - 24 * s, 86 * s * b, 15 * s) if p.who != 'jake' else c.rectangle(hx - 42 * s * b, hy - 11 * s, 84 * s * b, 7 * s); fill(c, coat); c.rectangle(hx + 8 * s, hy - 24 * s, 34 * s * b, 15 * s) if p.who != 'jake' else c.rectangle(hx + 8 * s, hy - 11 * s, 34 * s * b, 7 * s); fill(c, SHADOW); c.move_to(hx, hy - 26 * s); c.line_to(hx, hy); c.set_source_rgba(*INK); c.set_line_width(3 * s); c.stroke()
    nk = sh[0] + np.array([0, 2 * s])
    if not back:
        for q in (-1, 1): poly(c, [(nk[0] + q * 3 * s, nk[1] + 4 * s), (nk[0] + q * 34 * s, nk[1] + 2 * s), (nk[0] + q * 8 * s, nk[1] + 78 * s)]); ink_fill(c, shade(coat, .86), OW * s * .8)
    if spec.get('scarf'):
        sc = hexc(spec['scarf'])
        if not back: q = clamp(lag / 40, -1, 1); noodle(c, [(nk[0] + 6 * s, nk[1] + 8 * s), (nk[0] + (12 + 14 * q) * s, nk[1] + 40 * s), (nk[0] + (12 + 30 * q) * s, nk[1] + 72 * s)], 16 * s, sc, s)
        ell(c, nk[0], nk[1] + 4 * s, 34 * s, 14 * s); ink_fill(c, sc, OW * s * .8)
    F = J['face']; bare = 'hat' in J or p.hat_at == (-9, 0, 0, 0); sp = {**spec, 'hat': 'none', 'hairstyle': 'short'} if bare else spec; hd = P(J['head'], 0); hs_ = s * lerp(1, hd[1], .8); hp = (hd[0][0] + tw * 6 * s, hd[0][1])
    ex = dict(view='back' if back else 'front', lid=F['lid'], brow=F['brow'], furrow=F['furrow'], sad=F['sad'], wide=F['wide'], look=(0, .1), blink_ph=p.seed, mouth='flat', curve=-.5, hatshadow=.6 if sp['hat'] == 'fedora' else 0, light=-1)
    toon_head(c, dict(head=hp, head_ang=roll * .004), 1, hs_, sp, ex, t); Q = dict(J, head=hp, head_ang=roll * .004)
    if not back: _face_over(c, Q, 1, hs_, spec, F, 0)
    if back and not bare: c.save(); c.translate(*hp); c.new_path(); c.move_to(-57 * hs_, -18 * hs_); c.curve_to(-60 * hs_, 26 * hs_, -46 * hs_, 44 * hs_, -30 * hs_, 48 * hs_); c.line_to(0, 42 * hs_); c.line_to(30 * hs_, 48 * hs_); c.curve_to(46 * hs_, 44 * hs_, 60 * hs_, 26 * hs_, 57 * hs_, -18 * hs_); c.close_path(); fill(c, hexc(spec['hair'])); c.restore()
    if bare: _hair_front(c, Q, hs_, spec, back)
    for q in 'nf':
        if q not in first: arm(q)
    return J
def _chain(c, pts, col, s):
    for g_, cc in ((OW * s, INK), (0, col)):
        c.new_path()
        for (p, w), (q, v) in zip(pts, pts[1:]):
            n = max(3, int(np.hypot(*(q - p)) / 4))
            for i in range(n + 1): u = i / n; c.new_sub_path(); c.arc(lerp(p[0], q[0], u), lerp(p[1], q[1], u), lerp(w, v, u) / 2 + g_, 0, math.tau)
        c.set_source_rgba(*cc[:3], 1); c.fill()
def _fist_front(c, x, y, s, col):
    """a fist coming straight at you: four knuckles, fingers folded under, thumb across."""
    c.save(); c.translate(x, y); c.scale(s, s); rrect(c, -20, -17, 40, 34, 13); ink_fill(c, col, OW)
    for i in range(4): rrect(c, -18.5 + i * 9.4, -15 + abs(i - 1.3) * 1.2, 9, 23, 4.5); ink_fill(c, col if i < 2 else shade(col, .94), 1.8)
    c.move_to(-17, 9); c.curve_to(-8, 4, 4, 5, 10, 9); c.curve_to(12, 15, 4, 18, -4, 17); c.curve_to(-12, 18, -19, 16, -17, 9); c.close_path(); ink_fill(c, shade(col, .97), 2.2); c.restore()
def _fist_run(c, x, y, s, col, o, a, back):
    """a running fist from the front: the thumb lies on top, the curled fingers are stacked under it."""
    c.save(); c.translate(x, y); c.rotate(clamp(a, -.6, .6)); c.scale(s * -o, s); hl = shade(col, .90)
    def outline(g): c.new_path(); c.move_to(-12 - g, -10); c.curve_to(-12 - g, -21 - g, 11 + g, -22 - g, 13 + g, -9); c.curve_to(16 + g, 2, 14 + g, 15, 9, 18 + g); c.curve_to(2, 21 + g, -9 - g, 20 + g, -12 - g, 12); c.curve_to(-14 - g, 4, -13 - g, -4, -12 - g, -10); c.close_path()
    outline(OW * .85); c.set_source_rgba(*INK); c.fill(); outline(0); c.set_source_rgba(*(shade(col, .86) if back else col)[:3], 1); c.fill()
    if not back:
        c.save(); outline(0); c.clip(); c.rectangle(-16, -24, 9, 50); fill(c, (*SHADOW[:3], .22))
        for yy, w in ((-4.5, 1.0), (3.5, .96), (11, .85)): c.move_to(-9 * w, yy); c.curve_to(-2, yy + 1.8, 7, yy + 1.4, 14 * w, yy - 1.2)
        c.set_source_rgba(*INK[:3], .82); c.set_line_width(1.8); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke(); c.restore()
        c.new_path(); c.move_to(-11, -9); c.curve_to(-9, -19, 3, -21, 10, -16); c.curve_to(14, -12, 9, -8, 3, -9); c.curve_to(-3, -9.5, -5, -6, -11, -5); c.close_path(); c.set_source_rgba(*col[:3], 1); c.fill_preserve(); c.set_source_rgba(*INK); c.set_line_width(2.0); c.stroke()
    c.restore()
def _shoe_front(c, x, y, r, col, up, behind, back, o):
    """toe cap from the front; the sole when the heel is thrown up; the heel from behind."""
    c.save(); c.translate(x, y); c.scale(r, r); lt = shade(col, 1.9)
    if back and up > .2 or behind and up > .35:            # looking at the sole
        k = lerp(.55, 1, up); c.new_path(); c.move_to(-12, -4); c.curve_to(-15, 14 * k, -17, 30 * k, -8, 42 * k); c.curve_to(-3, 47 * k, 5, 47 * k, 10, 42 * k); c.curve_to(17, 30 * k, 13, 14 * k, 12, -4); c.curve_to(6, -10, -6, -10, -12, -4); c.close_path(); ink_fill(c, lt, OW); c.move_to(-12, 10 * k); c.line_to(12, 10 * k); c.set_line_width(2.4); c.set_source_rgba(*INK); c.stroke()
    else:
        t_ = (1 - up) * 1.0; c.new_path(); c.move_to(-11, -12); c.curve_to(-14, -4, -20, 4, -19 + o * 2, 14); c.curve_to(-18, 20, 18, 20, 19 + o * 2, 14); c.curve_to(20, 4, 14, -4, 11, -12); c.close_path(); ink_fill(c, shade(col, 1.25), OW)
        c.move_to(-17 + o * 2, 13); c.curve_to(-8, 17, 8, 17, 17 + o * 2, 13); c.set_source_rgba(*lt[:3], 1); c.set_line_width(3.2); c.stroke(); c.move_to(-8, 2); c.curve_to(-4, -2, 4, -2, 8, 2); c.set_source_rgba(1, 1, 1, .20); c.set_line_width(2.4); c.stroke()
    c.restore()
def _gun_front(c, x, y, s, skin, kick=0.0):
    """a revolver pointed at the lens, turned a few degrees so that it reads as a gun: muzzle, barrel, drum with its cartridges, and the hand behind it."""
    st, hi, dk = hexc('4a4e5a'), hexc('7d8392'), hexc('2c2e37'); c.save(); c.translate(x, y - 16 * s * kick); c.rotate(-.10 * kick); c.scale(s, s); c.set_line_join(cairo.LINE_JOIN_ROUND)
    rrect(c, -8, -8, 26, 56, 9); ink_fill(c, hexc('5a3a26'), 3.4)                                                        # grip
    c.new_path(); c.move_to(-23, 2); c.curve_to(-29, 16, -27, 40, -15, 46); c.line_to(16, 45); c.curve_to(27, 40, 29, 14, 22, 2); c.close_path(); ink_fill(c, shade(skin, .93), 3.6)
    for yy in (12, 24, 35): rrect(c, -19, yy, 42 - (yy - 12) * .16, 12.5, 6); ink_fill(c, skin if yy < 30 else shade(skin, .95), 2.0)              # three fingers round the grip
    c.new_path(); c.move_to(-24, 8); c.curve_to(-31, -4, -30, -20, -23, -26); c.curve_to(-16, -28, -14, -20, -17, -12); c.curve_to(-19, -4, -16, 4, -14, 8); c.close_path(); ink_fill(c, skin, 2.8)                  # thumb
    c.rectangle(-5, -66, 9, 16); ink_fill(c, dk, 2.6)                                                                    # hammer
    rrect(c, -17, -52, 34, 52, 8); ink_fill(c, st, 3.4)                                                                  # frame
    c.new_sub_path(); c.arc(1, 2, 13, .1, math.pi - .1); c.set_source_rgba(*INK); c.set_line_width(7.4); c.stroke(); c.new_sub_path(); c.arc(1, 2, 13, .1, math.pi - .1); c.set_source_rgba(*st[:3], 1); c.set_line_width(3.2); c.stroke()
    rrect(c, 2, -1, 23, 10.5, 5); ink_fill(c, skin, 2.0)                                                                 # trigger finger
    ell(c, 0, -26, 29, 28); ink_fill(c, st, 3.6); ell(c, -5, -32, 20, 17); fill(c, (1, 1, 1, .08))                        # drum
    for i in range(6):
        a = i * math.tau / 6 + .52; ell(c, 19.5 * math.cos(a), -26 + 18.8 * math.sin(a), 6.2, 6.0); ink_fill(c, (.05, .05, .07, 1), 1.6); ell(c, 19.5 * math.cos(a), -26 + 18.8 * math.sin(a), 3.7, 3.6); fill(c, hexc('c08a4a'))
    c.new_path(); c.move_to(-9, -34); c.line_to(-7, -23); c.line_to(18, -3); c.line_to(23, -25); c.line_to(6, -41); c.close_path(); ink_fill(c, st, 3.2); c.move_to(4, -38); c.line_to(18, -26); c.set_source_rgba(*hi[:3], .9); c.set_line_width(3); c.stroke()
    c.rectangle(6.5, -39, 6, 14); ink_fill(c, dk, 2.4)                                                                   # front sight
    ell(c, 9, -15, 17.5, 17.5); ink_fill(c, hi, 3.6); ell(c, 9, -15, 12.6, 12.6); fill(c, st); ell(c, 9, -15, 9.6, 9.6); fill(c, (0, 0, 0, 1)); c.new_sub_path(); c.arc(9, -15, 14.8, 3.5, 4.9); c.set_source_rgba(1, 1, 1, .65); c.set_line_width(2.6); c.stroke()
    c.restore()
def _hair_front(c, J, s, spec, back):
    rx, ry = 60 * s, 74 * s; c.save(); c.translate(*J['head']); c.rotate(J['head_ang'])
    if back: c.move_to(-rx * 1.03, ry * .30); c.curve_to(-rx * 1.24, -ry * 1.30, rx * 1.24, -ry * 1.30, rx * 1.03, ry * .30); c.line_to(rx * .5, ry * .52); c.line_to(rx * .2, ry * .40); c.line_to(-rx * .1, ry * .55); c.line_to(-rx * .5, ry * .42)
    else: c.move_to(-rx * 1.04, -ry * .02); c.curve_to(-rx * 1.22, -ry * 1.28, rx * 1.22, -ry * 1.28, rx * 1.04, -ry * .02); c.line_to(rx * .84, -ry * .42); c.line_to(rx * .56, -ry * .60); c.line_to(rx * .30, -ry * .36); c.line_to(rx * .08, -ry * .62); c.line_to(-rx * .30, -ry * .40); c.line_to(-rx * .52, -ry * .60); c.line_to(-rx * .86, -ry * .34)
    c.close_path(); ink_fill(c, hexc(spec['hair']), OW * s); c.restore()
def draw_body(c, p, t, J=None, part='all'):
    """part: 'body' = everything but the near arm, 'arm' = the near arm (so it can lie over the other person), 'all' = both."""
    J = J or p.at(t); J['ground'] = p.ground; spec = CAST3[p.who]; s, b, d = p.s, p.b, J['d']; coat = hexc(spec['coat']); trou = hexc(spec['trousers']); shoe = hexc(spec['shoes']); skin = hexc(spec['skin']); lw = 31 * s * b; tup = tuple
    boil_seed(t); hk = engine3.ARM_HOOK.get('hand', 1.0) * 1.06
    if part != 'arm':
        if 'hat' in J and p.hat_at[0] > -5: _hat(c, p.who, J['hat'], s)
        limb10(c, tup(J['sf']), tup(J['ef']), tup(J['hf']), lw * .95, shade(coat, .72), s, d, False); hand11(c, tup(J['hf']), tup(J.get('wf', J['ef'])), d, s * hk * J['zf'], J['hands'][1], shade(skin, .75))
        clen = min(spec.get('coatlen', 1.25), 1.3)
        for q, f in (('f', .72), ('n', 1.0)):
            _tapered(c, J['hip'] + np.array([(8 if q == 'f' else -8) * d * s, 0]), J['k' + q], J['a' + q], 46 * s * b, 34 * s * b, 27 * s * b, shade(trou, f), s)
            c.save(); c.translate(*J['a' + q]); c.rotate(d * J['t' + q]); c.translate(d * 8 * s, 5 * s); c.scale(d, 1); c.move_to(-20 * s, -12 * s); c.curve_to(8 * s, -20 * s, 36 * s, -10 * s, 42 * s, 1 * s); c.curve_to(44 * s, 7 * s, 40 * s, 8 * s, 36 * s, 8 * s); c.line_to(-22 * s, 8 * s); c.close_path(); c.restore(); ink_fill(c, shade(shoe, f), OW * s)
            _panel(c, J, q, s, b, clen, shade(coat, .66 if q == 'f' else 1.0), -d, d)
        # ---- torso: one curved shape along the spine, shoulders turning with the twist
        hip, mid, sh = J['hip'], J['mid'], J['sh']; u1 = _unit(mid - hip); u2 = _unit(sh - mid); n0 = np.array([-u1[1], u1[0]]); n2 = np.array([-u2[1], u2[0]]); n1 = _unit(n0 + n2); wsh = 50 * s * b * (1 - .10 * min(1, abs(J['tw'])))
        P = [hip - n0 * 43 * s * b + u1 * -20 * s, mid - n1 * 45 * s * b, sh - n2 * wsh - u2 * 14 * s, sh - n2 * wsh * .55 + u2 * 8 * s, sh + n2 * wsh * .55 + u2 * 8 * s, sh + n2 * wsh - u2 * 14 * s, mid + n1 * 45 * s * b, hip + n0 * 43 * s * b + u1 * -20 * s]
        c.new_path(); _spline(c, P); ink_fill(c, coat, OW * s); c.save(); c.new_path(); _spline(c, P); c.clip()
        q = [hip + n0 * 4 * s * d, mid + n1 * 10 * s * d, sh + n2 * 4 * s * d]; o = d * 150 * s; c.move_to(*(q[0] - u1 * 60 * s)); c.curve_to(*q[0], *q[1], *(q[2] + u2 * 40 * s)); c.line_to(*(q[2] + n2 * o + u2 * 40 * s)); c.line_to(*(q[0] + n0 * o - u1 * 60 * s)); c.close_path(); fill(c, SHADOW)
        if spec.get('vest'): poly(c, [tup(sh - n2 * 16 * s), tup(sh + n2 * 22 * s), tup(hip + n0 * 13 * s), tup(hip - n0 * 4 * s)]); ink_fill(c, hexc(spec['vest']), OW * s * .7)
        bk = abs(math.atan2(u1[0] * u2[1] - u1[1] * u2[0], u1 @ u2))                                              # cloth folds where the waist bends
        if bk > .22:
            side = 1 if (u1[0] * u2[1] - u1[1] * u2[0]) > 0 else -1
            for i in (-1, 0, 1): e = mid + n1 * side * 46 * s * b + u1 * i * 17 * s; c.move_to(*e); c.line_to(*(e - n1 * side * (30 - 8 * abs(i)) * s * clamp(bk / .5) + u1 * i * 6 * s))
            c.set_source_rgba(*INK[:3], .7); c.set_line_width(OW * s * .55); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
        if p.who == 'jake':
            y = hip + u1 * 22 * s
            for w_, cc in ((14, INK), (7, shade(coat, .75))): c.move_to(*(y - n0 * 60 * s)); c.line_to(*(y + n0 * 60 * s)); c.set_source_rgba(*cc[:3], 1); c.set_line_width(w_ * s); c.stroke()
        c.restore()
        for q in (-1, 1): poly(c, [tup(sh + n2 * q * 4 * s), tup(sh + n2 * q * 30 * s - u2 * 2 * s), tup(lerp(sh, mid, .85) + n2 * q * 6 * s)]); ink_fill(c, shade(coat, .86), OW * s * .8)
        if spec.get('scarf'):
            sc = hexc(spec['scarf']); T = J['tail']
            for w_, cc in ((16 * s + 2 * OW * s, INK), (16 * s, sc)): c.move_to(*T[0]); c.curve_to(*T[1], *T[2], *T[3]); c.line_to(*T[4]); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgba(*cc[:3], 1); c.set_line_width(w_); c.stroke()
            ell(c, J['neck'][0] + d * 3 * s, J['neck'][1] + 2 * s, 28 * s, 13 * s, d * J['pa'] * .8); ink_fill(c, sc, OW * s * .8)
        F = J['face']; sp = {**spec, 'hat': 'none', 'hairstyle': 'short'} if 'hat' in J or p.hat_at == (-9, 0, 0, 0) else spec
        ex = dict(lid=F['lid'], brow=F['brow'], furrow=F['furrow'], sad=F['sad'], wide=F['wide'], tilt=J['head_ang'] * .4, look=J['look'], blink_ph=p.seed, mouth='flat', curve=-.5, hatshadow=.6 if sp['hat'] == 'fedora' else 0)
        if 'ex' in J: ex = {**J['ex'], 'tilt': J['ex'].get('tilt', 0) + J['head_ang'] * .4}
        Q, hd_ = J, d
        if J['back']: hd_ = -d; Q = {**J, 'head_ang': -J['head_ang'] * .5}; ex['tilt'] = Q['head_ang'] * .4; ex['look'] = (hd_ * .7, 0)
        toon_head(c, dict(head=tup(Q['head']), head_ang=Q['head_ang']), hd_, s, sp, ex, t); _face_over(c, Q, hd_, s, spec, F)
        if sp is not spec: _hair(c, Q, hd_, s, spec)
    if part != 'body':
        engine3.PROP_HOOK['skin'] = skin; limb10(c, tup(J['sn']), tup(J['en']), tup(J['hn']), lw, coat, s, d, True)
        if J['prop']: held(c, J, d, s)
        if J.get('nohand'): return J
        hand11(c, tup(J['hn']), tup(J.get('wn', J['en'])), d, s * hk * J['zn'], 'fist' if J['prop'] else J['hands'][0], skin)
    return J

def bodies(c, ps, t, cam=None, blur=True, rim=None, shadow=None, shutter=.34, fps=30, over=None, warp=1.0):
    """draws several people with shared depth: far bodies, near bodies, then the arms that reach over them. What moves fast across
    the picture is blurred by its real motion; with a camera that runs along (cam), only what moves against the camera is."""
    def once(cc, q):
        for p in ps: draw_body(cc, p, q, part='body')
        for p in ps: draw_body(cc, p, q, part='arm')
        if over: over(cc, q)
    m = c.get_matrix(); mat = (lambda q: cam.matrix(q)) if cam else (lambda q: m); t0 = max(0, t - shutter * warp / fps)
    if cam and (any(t0 - 2 / HZ <= q <= t + 2 / HZ for q in cam.cuts) or abs(cam.at(t0)[1] - cam.at(t)[1]) > 90): mat = lambda q: m                     # a cut inside the exposure
    v = 0; now = {}
    for p in ps:
        A, B = p.at(t0), p.at(t); now[p] = B['d']
        if A['d'] != B['d']: continue
        M0, M1 = mat(t0), mat(t); v = max(v, *(math.dist(M0.transform_point(*A[k]), M1.transform_point(*B[k])) for k in ('head', 'hn', 'hf', 'an', 'af', 'hip')))
    if any(p.at(t0)['d'] != now[p] for p in ps): v = 0
    n = 1 if not blur or v < 9 else int(clamp(v / 4.5, 3, 14))
    if n == 1: draw = lambda cc: once(cc, t)
    else:
        acc = np.zeros((H, W, 4), np.float32)
        for i in range(n):
            q = lerp(t0, t, (i + .5) / n); S = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cc = cairo.Context(S); cc.set_matrix(mat(q)); once(cc, q); S.flush()
            cv2.accumulate(np.ndarray((H, W, 4), np.uint8, S.get_data()), acc)
        buf = np.ascontiguousarray(np.clip(acc / n + .5, 0, 255).astype(np.uint8)); S = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_ARGB32, W, H)
        def draw(cc): cc.save(); cc.identity_matrix(); cc.set_source_surface(S, 0, 0); cc.paint(); cc.restore()
    engine5.actor(c, draw, rim=rim if n < 4 else None, shadow=shadow)

class ActionCam:
    """a hand-held operator: follows late, leans into the move, and is hit by the blows. keys = (t, zoom, x, y, tilt, f); a key with f=None is a cut."""
    def __init__(self, keys, hits=(), hand=1.0, dur=20, track=None):
        self.L = []; S = last = None; ks = sorted(keys, key=lambda k: k[0]); self.cuts = [k[0] for k in ks if k[5] is None]
        for i in range(int(dur * HZ) + 2):
            t = i / HZ; k = ks[0]
            for q in ks:
                if q[0] <= t: k = q
            g = np.array([k[1], k[2] + (track(t) if track else 0), k[3], k[4]], float)
            if S is None or (k[5] is None and k is not last): S = Spring(g)
            else: S.step(g, k[5] or 1.2, .85)
            last = k
            z, x, y, r = S.y; sx = hand * (2.6 * math.sin(t * 2.1) + 1.7 * math.sin(t * 3.7 + 1)); sy = hand * (2.0 * math.sin(t * 2.6 + 2) + 1.4 * math.sin(t * 4.3)); sr = hand * .0022 * math.sin(t * 1.9 + .5); zz = 0
            for h, a in hits:
                if t >= h: e = math.exp(-(t - h) * 8.5) * a; sx += 17 * e * math.sin((t - h) * 74); sy += 13 * e * math.sin((t - h) * 61 + 1.2); sr += .012 * e * math.sin((t - h) * 52); zz += .035 * e
            self.L.append((z * (1 + zz), x + sx / z, y + sy / z, r + sr))
    def at(self, t): return self.L[int(clamp(round(t * HZ), 0, len(self.L) - 1))]
    def apply(self, c, t):
        z, x, y, r = self.at(t); c.translate(W / 2, H / 2); c.rotate(r); c.scale(z, z); c.translate(-x, -y); return z, x, y, r
    def matrix(self, t):
        z, x, y, r = self.at(t); M = cairo.Matrix(); M.translate(W / 2, H / 2); M.rotate(r); M.scale(z, z); M.translate(-x, -y); return M
    def lights(self, L, t, depth=1.0):
        """world lights -> the screen positions lightmap() wants."""
        z, x, y, r = self.at(t); return [((((a - x) * math.cos(r) - (b_ - y) * math.sin(r)) * z + W / 2), (((a - x) * math.sin(r) + (b_ - y) * math.cos(r)) * z + H / 2), q * z, col, k) for a, b_, q, col, k in L]

class Warp:
    """film time -> action time: segments (film seconds, speed). Speed 0 holds a frame, .3 is slow motion."""
    def __init__(self, segs): self.s = segs; self.film = sum(a for a, _ in segs)
    def __call__(self, u):
        t = 0
        for a, v in self.s:
            if u <= a: return t + u * v, v
            u -= a; t += a * v
        return t, self.s[-1][1]
    def film_time(self, t):
        u = 0
        for a, v in self.s:
            if v > 0 and t <= a * v: return u + t / v
            t -= a * v; u += a
        return u
