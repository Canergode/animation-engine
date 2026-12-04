import numpy as np, soundfile as sf, wave
from scipy.signal import resample_poly, lfilter
import os
os.makedirs('out', exist_ok=True)
SR = 48000
SHOTS = [('E', 8.6), ('R', 3.4), ('J', 4.0), ('M', 11.0), ('O', 10.4), ('W', 5.0)]
LINES = {'E': [(2.4, 'j1')], 'R': [(0.8, 'r1')], 'J': [(1.1, 'j2')], 'M': [(3.0, 'd1'), (7.7, 'm1')], 'O': [(1.2, 'd2'), (5.6, 'j3')]}
OFF = {}; acc = 0
for sh, D in SHOTS: OFF[sh] = acc; acc += round(D * 30) / 30
DUR = acc; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(8)
def tt(d): return np.arange(int(SR * d)) / SR
def add(buf, x, at, g=1.0):
    i = int(at * SR); j = min(N, i + len(x)); buf[i:j] += g * x[:j - i]
def lp(x, a): return lfilter([a], [1, -(1 - a)], x)
def midi(n): return 440 * 2 ** ((n - 69) / 12)
def span(a, b): return int(a * SR), int(b * SR)
voice = np.zeros(N); sfx = np.zeros(N); amb = np.zeros(N); mus = np.zeros(N)
for sh, ls in LINES.items():
    for st, key in ls:
        a, sr = sf.read(f'vo/t8_{key}.wav'); add(voice, resample_poly(a, SR, sr), OFF[sh] + st)
# --- Embankment (E,R,J): low river swell + soft wind, distant gull, flash pops
a0, a1 = span(0, OFF['M'])
wind = lp(lp(rng.standard_normal(N), 0.004), 0.004); wind /= np.abs(wind).max()
amb[a0:a1] += wind[a0:a1] * 0.05
for k in range(8):
    x = tt(2.0); add(amb, np.sin(2 * np.pi * rng.uniform(55, 80) * x) * np.sin(np.pi * x / 2.0) ** 2 * 0.05, k * 2.0)
x = tt(0.5); gull = np.sin(2 * np.pi * np.cumsum(1400 - 500 * x / 0.5) / SR) * np.sin(np.pi * x / 0.5) * 0.02
add(amb, gull, 4.6); add(amb, gull, 5.2, 0.7)
for at in (0.7, 3.1, 6.2, 1.9, 5.0, 7.6):
    x = tt(0.25); pop = lp(rng.standard_normal(len(x)), 0.4) * np.exp(-40 * x) * 0.25 + np.sin(2 * np.pi * 3000 * x) * np.exp(-60 * x) * 0.05
    add(sfx, pop, at)
# --- Downstairs flat (M): door creak, footsteps, low dog growl
m = OFF['M']
x = tt(1.1); creak = np.sin(2 * np.pi * np.cumsum(180 + 90 * np.sin(2 * np.pi * 2.5 * x)) / SR) * np.exp(-1.8 * x) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 35 * x)))
add(sfx, lp(creak, 0.25), m + 0.1, 0.1)
for k in range(7): add(sfx, lp(rng.standard_normal(int(SR * 0.09)), 0.25) * np.exp(-40 * tt(0.09)), m + 0.7 + k * 0.29, 0.22)
x = tt(1.4); growl = np.sin(2 * np.pi * np.cumsum(85 + 15 * np.sin(2 * np.pi * 9 * x)) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * x)) * np.sin(np.pi * x / 1.4)
add(sfx, lp(growl, 0.2), m + 9.4, 0.12)
# --- Office (O): soft rain on glass (low-passed, quiet), clock tick
o = OFF['O']; a0, a1 = span(o, OFF['W'])
rn = lp(lp(rng.standard_normal(N), 0.05), 0.08)
amb[a0:a1] += rn[a0:a1] * 0.06 * np.clip((t[a0:a1] - o) / 0.6, 0, 1)
for k in range(10):
    x = tt(0.04); add(sfx, np.sin(2 * np.pi * 2400 * x) * np.exp(-120 * x), o + 0.5 + k, 0.03)
# --- Watch insert (W): loud close ticks, chime at 9
w = OFF['W']
for k in range(5):
    x = tt(0.05); add(sfx, (np.sin(2 * np.pi * 3200 * x) + 0.6 * np.sin(2 * np.pi * 5100 * x)) * np.exp(-110 * x), w + k * 1.0, 0.09)
for j, n_ in enumerate((79, 76, 72)):
    x = tt(2.5); add(sfx, (np.sin(2 * np.pi * midi(n_) * x) + 0.4 * np.sin(2 * np.pi * midi(n_ + 12) * x)) * np.exp(-1.6 * x) * 0.07, w + 4.0 + j * 0.35)
# --- music: low string drone, piano notes, swell into Max reveal and watch
for f, g in ((midi(38), 0.09), (midi(45), 0.045), (midi(50), 0.03)):
    mus += np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.2 * t)) * g * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * t))
for at, n_ in ((0.5, 62), (3.0, 65), (6.0, 60), (9.0, 62), (12.5, 58), (16.5, 62), (19.0, 61), (22.0, 57), (27.5, 62), (30.5, 60), (34.0, 57)):
    x = tt(3); add(mus, (np.sin(2 * np.pi * midi(n_) * x) + 0.3 * np.sin(4 * np.pi * midi(n_) * x)) * np.exp(-1.2 * x) * 0.06, at)
x = tt(3.0); add(mus, (np.sin(2 * np.pi * midi(37) * x) + 0.5 * np.sin(2 * np.pi * midi(44) * x)) * np.minimum(1, x / 2.2) * np.exp(-0.4 * x) * 0.12, m + 6.4)
x = tt(4.0); add(mus, (np.sin(2 * np.pi * midi(26) * x) + 0.6 * np.sin(2 * np.pi * midi(38) * x)) * np.exp(-0.8 * x) * 0.25, m + 7.6)
env = np.convolve(np.abs(voice), np.ones(SR // 4) / (SR // 4), 'same')
duck = 1 - 0.5 * np.clip(env / 0.05, 0, 1)
mix = voice * 1.0 + (mus + amb) * duck + sfx
fade = np.clip(t / 0.6, 0, 1) * np.clip((DUR - t) / 1.0, 0, 1)
mix = np.tanh(mix * fade * 1.15); mix *= 0.9 / np.abs(mix).max()
st = (np.stack([mix, mix], 1) * 32767).astype(np.int16)
with wave.open('out/d8_mix.wav', 'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes(st.tobytes())
print(DUR)
