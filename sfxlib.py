"""action sound effects. If the recorded pack is present (sfx/pack.mp3) its takes are used; otherwise every sound is built from layers the way
a foley artist would: a transient, a body, a room. Only short bursts, nothing that hisses on underneath."""
import os, subprocess, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; HERE = os.path.dirname(os.path.abspath(__file__)); PACK = os.path.join(HERE, 'sfx', 'pack.mp3')
ORDER = [f'{n}_{i}' for n, k in (('shot', 4), ('jaw', 4), ('gut', 2), ('wood', 2), ('fall', 2), ('drop', 2), ('cock', 2), ('block', 2), ('shelf', 2), ('barrel', 2)) for i in range(k)]; SLOT = 5.5
def _t(d): return np.arange(int(SR * d)) / SR
def _n(d, seed): return np.random.default_rng(seed).standard_normal(int(SR * d))
def _bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def _lp(x, f, o=2): return sosfilt(butter(o, f, fs=SR, output='sos'), x)
def _env(d, a, tau): t = _t(d); return np.clip(t / a, 0, 1) * np.exp(-t / tau)
def _thump(d, f0, f1, tau, drop=.03): t = _t(d); f = f1 + (f0 - f1) * np.exp(-t / drop); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / tau) * np.clip(t / .0015, 0, 1)
def _sum(*L):
    out = np.zeros(max(int(SR * a) + len(x) for a, x in L))
    for a, x in L: i = int(SR * a); out[i:i + len(x)] += x
    return out
def _room(x, taps, dark=2600, tail=0.0, seed=1):
    """echoes from hard walls: each later one darker and weaker."""
    L = [(0, x)] + [(d, _lp(x, dark / (1 + 4 * d)) * g) for d, g in taps]; y = _sum(*L)
    if tail: ir = _lp(_n(tail, seed) * np.exp(-_t(tail) / (tail * .22)), 1500); ir /= np.sqrt((ir ** 2).sum()); y = _sum((0, y), (.02, fftconvolve(x, ir) * .22))
    return y
def _norm(x, pk=.9): return x / np.abs(x).max() * pk
def _resonate(d, modes, seed=0):
    t = _t(d); r = np.random.default_rng(seed); return sum(g * np.sin(2 * np.pi * f * (1 + r.uniform(-.01, .01)) * t + r.uniform(0, 6)) * np.exp(-t / tau) for f, g, tau in modes)
def shot(s=0):
    crack = _lp(_n(.05, 11 + s), 7500) * _env(.05, .0002, .0035) * 1.5; blast = _lp(_n(.30, 21 + s) * _env(.30, .0008, .030), 2700) * 1.7; body = _lp(_n(.5, 31 + s) * _env(.5, .002, .085), 620) * 2.2; low = _thump(.45, 150, 44, .11, .035) * 1.25
    x = np.tanh(_sum((0, crack), (.0004, blast), (.001, body), (.001, low)) * 1.15); return _norm(_room(x, ((.043, .26), (.088, .25), (.151, .17), (.233, .10), (.36, .05)), 3000, .9, 5 + s), .98)
def jaw(s=0): return _norm(np.tanh(_sum((0, _bp(_n(.03, 41 + s), 1300, 5200) * _env(.03, .0003, .0045) * .9), (.0008, _bp(_n(.12, 51 + s), 240, 1500) * _env(.12, .001, .020) * 1.9), (.001, _thump(.26, 175, 62, .050, .020) * 1.25), (.012, _bp(_n(.05, 61 + s), 600, 2400) * _env(.05, .001, .009) * .55)) * 1.6), .95)
def gut(s=0): return _norm(np.tanh(_sum((0, _bp(_n(.14, 71 + s), 130, 760) * _env(.14, .002, .030) * 2.0), (.001, _thump(.32, 130, 48, .070, .028) * 1.5)) * 1.4), .95)
def block(s=0): return _norm(np.tanh(_sum((0, _bp(_n(.07, 81 + s), 420, 2600) * _env(.07, .0006, .012) * 1.3), (.001, _thump(.18, 190, 92, .036, .015))) * 1.3), .85)
def wood(s=0):
    r = np.random.default_rng(90 + s); L = [(0, _bp(_n(.05, 91 + s), 900, 6000) * _env(.05, .0002, .007) * 1.4), (.0005, _resonate(.25, ((410, .8, .030), (690, .6, .022), (1130, .5, .014), (1870, .3, .009)), s) * np.clip(_t(.25) / .0006, 0, 1))]
    for i in range(9): a = .03 + r.uniform(0, .42) ** 1.2; L.append((a, _resonate(.07, ((r.uniform(700, 2100), .22, .010), (r.uniform(2200, 3900), .10, .006)), i) * r.uniform(.3, 1) * (1 - a)))
    return _norm(_room(_sum(*L), ((.05, .15),)), .85)
def fall(s=0): return _norm(np.tanh(_sum((0, _thump(.45, 105, 40, .095, .03) * 1.6), (.002, _bp(_n(.22, 101 + s), 90, 620) * _env(.22, .003, .045) * 1.7), (.085, _thump(.3, 90, 46, .055) * .7), (.088, _bp(_n(.12, 103 + s), 160, 900) * _env(.12, .002, .024) * .7), (.19, _bp(_n(.10, 105 + s), 200, 900) * _env(.10, .002, .018) * .35)) * 1.3), .95)
_STEEL = ((640, .5, .05), (1480, .8, .07), (2350, .7, .055), (3720, .45, .04), (5150, .25, .025))
def drop(s=0): hit = lambda g, k: np.concatenate([_sum((0, _bp(_n(.02, 111 + k), 1500, 7000) * _env(.02, .0002, .003)), (0, _resonate(.32, _STEEL, k) * .55), (0, _thump(.1, 260, 140, .018) * .8)) * g]); return _norm(_room(_sum((0, hit(1, 1)), (.17, hit(.55, 2)), (.26, hit(.32, 3)), (.315, hit(.16, 4))), ((.06, .12),)), .7)
def cock(s=0): c = lambda g, k, f: _sum((0, _bp(_n(.012, 121 + k), 1800, 8000) * _env(.012, .0001, .0016) * 1.2), (0, _resonate(.06, ((f, .5, .010), (f * 1.9, .35, .007), (f * 3.1, .2, .004)), k))) * g; return _norm(_sum((0, c(.6, 1, 1250)), (.075, c(1, 2, 980))), .6)
def shelf(s=0):
    r = np.random.default_rng(130 + s); L = [(0, _thump(.5, 120, 46, .11, .03) * 1.6), (0, _bp(_n(.2, 131), 140, 1300) * _env(.2, .001, .035) * 1.8), (.002, _resonate(.4, ((155, .9, .08), (238, .8, .06), (372, .6, .04), (590, .4, .025)), 3))]
    for i in range(8): a = .28 + .09 * i + r.uniform(-.03, .03); L.append((a, (_thump(.14, 170, 85, .028) * .55 + np.pad(_bp(_n(.07, 140 + i), 260, 1700) * _env(.07, .001, .013) * .8, (0, int(SR * .14) - int(SR * .07)))) * r.uniform(.45, .9)))
    return _norm(np.tanh(_sum(*L) * 1.1), .95)
def barrel(s=0):
    k = lambda f, g: _sum((0, _resonate(.3, ((f, 1, .055), (f * 1.62, .6, .035), (f * 2.5, .4, .02)), int(f)) * np.clip(_t(.3) / .001, 0, 1)), (0, _bp(_n(.03, int(f)), 500, 3000) * _env(.03, .0004, .005) * .5), (0, _thump(.2, 130, 70, .045) * .7)) * g
    return _norm(_sum((0, k(178, 1)), (.17, k(205, .8)), (.34, k(162, .75)), (.52, k(190, .5)), (.66, k(171, .38)), (.82, k(184, .28)), (1.0, k(175, .18))), .85)
LOUD = dict(shot=.44, jaw=.34, gut=.32, block=.22, wood=.24, fall=.34, drop=.20, cock=.13, shelf=.34, barrel=.26)      # loudest 40 ms of each kind, so takes match
_P = {}; TAKES = dict(shot=(2, 0, 2), jaw=(2, 3, 1), shelf=(1,))      # the takes worth using, best first
def get(name, take=0):
    """-> mono samples at 48 kHz, starting on the hit itself."""
    if os.path.exists(PACK):
        if not _P:
            raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', PACK, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout; a = np.frombuffer(raw, np.float32).astype(float)
            for k, n in enumerate(ORDER): _P[n] = a[int(k * SLOT * SR):int((k + 1) * SLOT * SR)]
        x = _P[f'{name}_{TAKES.get(name, (0, 1))[take % len(TAKES.get(name, (0, 1)))] % sum(n.startswith(name + "_") for n in ORDER)}']; m = np.convolve(np.abs(x), np.ones(96) / 96, 'same'); pk = int(m.argmax()) if name in ('shot', 'jaw', 'gut', 'block', 'fall', 'wood') else int(np.argmax(m > .35 * m.max())); q = m[max(0, pk - int(.06 * SR)):pk + 1]; on = max(0, pk - int(np.argmax(q[::-1] < .22 * m[pk])) - int(.002 * SR)); end = len(x) - int(np.argmax(m[::-1] > .012 * m.max())); y = x[on:end].copy(); k = min(len(y), int(.14 * SR)); y[-k:] *= np.linspace(1, 0, k) ** 2
        e = np.sqrt(np.convolve(y ** 2, np.ones(1920) / 1920, 'same')).max(); y = y * LOUD[name] / e; lim = .97; return lim * np.tanh(y / lim)
    return globals()[name](take)

# ---- second pack: cars and office (sfx/pack2.mp3), 8 s for each take
PACK2 = os.path.join(HERE, 'sfx', 'pack2.mp3'); ORDER2 = [f'{n}_{i}' for n in ('engine', 'idle', 'bump', 'crash', 'skid', 'bell', 'door', 'paper', 'lighter', 'chair') for i in (0, 1)]; SLOT2 = 8.0; _P2 = {}
LOUD2 = dict(engine=.10, idle=.06, bump=.32, crash=.40, skid=.15, bell=.10, door=.13, paper=.06, lighter=.07, chair=.08)
def has2(): return os.path.exists(PACK2)
def raw2(name, take=0):
    if not _P2:
        a = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', PACK2, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
        for k, n in enumerate(ORDER2): _P2[n] = a[int(k * SLOT2 * SR):int((k + 1) * SLOT2 * SR)]
    return _P2[f'{name}_{take}']
def get2(name, take=0, dur=None):
    """a one-shot of the second pack, from its onset; the quiet recording floor after the sound is gated away so nothing hisses."""
    x = raw2(name, take); m = np.convolve(np.abs(x), np.ones(960) / 960, 'same'); on = max(0, int(np.argmax(m > .16 * m.max())) - int(.01 * SR)); y = x[on:].copy(); g = np.convolve((m[on:] > .06 * m.max()).astype(float), np.ones(2880) / 2880, 'same'); y *= np.clip(g * 1.6, 0, 1); end = len(y) - int(np.argmax(m[on:][::-1] > .03 * m.max())); y = y[:min(end + 1200, int(dur * SR) if dur else 1 << 30)]
    k = min(len(y), int(.10 * SR)); y[-k:] *= np.linspace(1, 0, k) ** 2; e = np.sqrt(np.convolve(y ** 2, np.ones(1920) / 1920, 'same')).max(); y *= LOUD2[name] / e; return .97 * np.tanh(y / .97)
def loop2(name, dur, take=0, a=2.0, b=7.5, rate=1.0, rise=0.0):
    """a steady engine of any length: the even part of the take, joined to itself with crossfades; rise bends the pitch over the length."""
    x = _lp(raw2(name, take)[int(a * SR):int(b * SR)], 3200); f = int(.5 * SR); w = np.sin(np.linspace(0, np.pi / 2, f)); n = int(dur * SR * max(1, rate) * (1 + abs(rise))) + 2 * SR; out = x.copy()
    while len(out) < n: out = np.concatenate([out[:-f], out[-f:] * w[::-1] + x[:f] * w, x[f:]])
    t = np.arange(int(dur * SR)) / SR; y = np.interp(np.cumsum(rate * (1 + rise * t / dur)), np.arange(len(out)), out); y = y - .55 * _lp(y, 110) + 1.5 * _bp(y, 170, 1100)      # more of the part that a phone speaker can play
    y *= LOUD2[name] / np.sqrt(np.mean(y ** 2)); k = int(.12 * SR); y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k); return .97 * np.tanh(y / .97)

# ---- third pack: the interview (sfx/pack3.mp3), 5.5 s for each take
PACK3 = os.path.join(HERE, 'sfx', 'pack3.mp3'); ORDER3 = [f'{n}_{i}' for n in ('cuffs', 'knob', 'tick', 'photo', 'grab', 'pencil', 'typing', 'slam') for i in (0, 1)]; _P3 = {}
def has3(): return os.path.exists(PACK3)
def get3(name, take=0, a=0.0, b=5.5, peak=.2, floor=.05):
    """a piece (seconds a..b of the take) with its loudest 40 ms at the given level; pauses between the sounds are made silent."""
    if not _P3:
        q = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', PACK3, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
        for k, n in enumerate(ORDER3): _P3[n] = q[int(k * 5.5 * SR):int((k + 1) * 5.5 * SR)]
    y = _P3[f'{name}_{take}'][int(a * SR):int(b * SR)].copy(); m = np.convolve(np.abs(y), np.ones(960) / 960, 'same'); y *= np.clip(np.convolve((m > floor * m.max()).astype(float), np.ones(2400) / 2400, 'same') * 1.6, 0, 1); k = min(len(y) // 2, int(.02 * SR)); y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k)
    e = np.sqrt(np.convolve(y ** 2, np.ones(1920) / 1920, 'same')).max() + 1e-9; return .97 * np.tanh(y * peak / e / .97)

# ---- fourth pack: the collapsing floor (sfx/pack4.mp3), 5.5 s for each take
PACK4 = os.path.join(HERE, 'sfx', 'pack4.mp3'); ORDER4 = [f'{n}_{i}' for n in ('snap', 'collapse', 'drag', 'catch', 'toll', 'watch', 'coin', 'thud') for i in (0, 1)]; _P4 = {}
def has4(): return os.path.exists(PACK4)
def get4(name, take=0, a=0.0, b=5.5, peak=.2, floor=.05, fade=.02):
    """like get3, for the fourth pack; floor=0 keeps a long decay whole."""
    if not _P4:
        q = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', PACK4, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
        for k, n in enumerate(ORDER4): _P4[n] = q[int(k * 5.5 * SR):int((k + 1) * 5.5 * SR)]
    y = _P4[f'{name}_{take}'][int(a * SR):int(b * SR)].copy(); m = np.convolve(np.abs(y), np.ones(960) / 960, 'same')
    if floor: y *= np.clip(np.convolve((m > floor * m.max()).astype(float), np.ones(2400) / 2400, 'same') * 1.6, 0, 1)
    k = min(len(y) // 2, int(.02 * SR)); j = min(len(y) // 2, int(fade * SR)); y[:k] *= np.linspace(0, 1, k); y[-j:] *= np.linspace(1, 0, j); e = np.sqrt(np.convolve(y ** 2, np.ones(1920) / 1920, 'same')).max() + 1e-9; return .97 * np.tanh(y * peak / e / .97)
