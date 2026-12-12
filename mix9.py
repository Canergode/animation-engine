import numpy as np, soundfile as sf, wave, math
from scipy.signal import resample_poly, lfilter
import demo9 as dm
from engine6 import planted_x, travel, fk3, CAST3
SR = 48000; DUR = dm.D; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(9)
def lp(x, a): return lfilter([a], [1, -(1 - a)], x)
def add(buf, x, at, g=1.0):
    i = int(at * SR); j = min(N, i + len(x)); buf[i:j] += g * x[:j - i]
def tt(d): return np.arange(int(SR * d)) / SR
voice = np.zeros(N); sfx = np.zeros(N); amb = np.zeros(N); mus = np.zeros(N)
for st, key, who, txt in dm.LINES:
    a, sr = sf.read(f'vo/t9_{key}.wav'); add(voice, resample_poly(a, SR, sr), st)
# footsteps exactly where a foot plants (stance switches)
def steps(who, t0, t1, x0, x1, s):
    out = []; prev = None
    for i in range(int(t0 * 60), int(t1 * 60)):
        tm = i / 60; x, mv = travel(tm, t0, t1, x0, x1)
        if mv < 0.05: prev = None; continue
        wp, xr = planted_x(who, x, 1, s, 0.35 + 0.65 * mv)
        J = fk3(xr, 990, 1, wp, s * CAST3[who].get('height', 1))
        side = 'n' if J['ank_n'][1] > J['ank_f'][1] else 'f'
        if prev and side != prev: out.append(tm)
        prev = side
    return out
for tm in []: add(sfx, lp(rng.standard_normal(int(SR * 0.09)), 0.3) * np.exp(-45 * tt(0.09)), tm, 0.3)
for tm in []: add(sfx, lp(rng.standard_normal(int(SR * 0.08)), 0.25) * np.exp(-50 * tt(0.08)), tm, 0.22)
# kneel rustle, distant city, low music
pass
city = lp(lp(rng.standard_normal(N), 0.003), 0.003); amb += city / np.abs(city).max() * 0.03
def midi(n): return 440 * 2 ** ((n - 69) / 12)
for f, g in ((midi(38), 0.08), (midi(45), 0.04)): mus += np.sin(2 * np.pi * f * t) * g * (0.7 + 0.3 * np.sin(2 * np.pi * 0.13 * t))
for at, n_ in ((0.6, 62), (3.6, 65), (6.6, 60), (9.6, 62), (12.6, 57)):
    x = tt(3); add(mus, (np.sin(2 * np.pi * midi(n_) * x) + 0.3 * np.sin(4 * np.pi * midi(n_) * x)) * np.exp(-1.2 * x) * 0.05, at)
env = np.convolve(np.abs(voice), np.ones(SR // 4) / (SR // 4), 'same'); duck = 1 - 0.5 * np.clip(env / 0.05, 0, 1)
mix = voice + (mus + amb) * duck + sfx
mix *= np.clip(t / 0.4, 0, 1) * np.clip((DUR - t) / 0.6, 0, 1)
mix = np.tanh(mix * 1.1); mix *= 0.9 / np.abs(mix).max()
with wave.open('out/d9_mix.wav', 'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())
print('ok')
