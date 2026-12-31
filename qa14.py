"""qa14: looks at a finished scene the way an impatient viewer would and lists what is wrong.
   issues = check(frame_function, duration) ; frame_function(t) must return a cairo ImageSurface."""
import numpy as np, cv2, engine3
W, H, BAR = 1920, 1080, 138
def _small(F): F.flush(); a = np.ndarray((F.get_height(), F.get_width(), 4), np.uint8, F.get_data()); return cv2.resize(a[:, :, :3], (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32)
def check(frame, dur, t0=0.0, fps=15, ignore=(), bar=BAR):
    """heads: overlapping, cut off by the edge, jumping. picture: something that appears or vanishes in one frame. ignore = [(from, to, kind)]."""
    out, prev, imgs, heads = [], None, [], []; ts = np.arange(t0, dur, 1 / fps); skip = lambda t, k: any(a <= t <= b and q in (k, 'all') for a, b, q in ignore)
    for t in ts:
        engine3.HEAD_LOG = log = []; F = frame(float(t)); engine3.HEAD_LOG = None; imgs.append(_small(F)); hd = {}
        for w, x, y, r, view, tg in log:
            if r > 14: hd[w] = (x, y, r, view)               # the last drawing of a person counts (captures are off screen)
        heads.append(hd)
    G = [float(np.abs(imgs[i] - imgs[i - 1]).mean()) if i else 0.0 for i in range(len(imgs))]; med = np.median(G[1:]) + .3; cut = [i > 0 and G[i] > max(9.0, med * 5) for i in range(len(G))]
    for i, t in enumerate(ts):
        L = list(heads[i].items())
        for a in range(len(L)):
            n, (x, y, r, v) = L[a]
            if -r < x < W + r and bar - r < y < H - bar + r and r < 260:
                if y - r * 1.05 < bar and y > bar and v != 'back' and not skip(t, 'cut'): out.append((round(float(t), 2), 'cut', n, f'head leaves the frame at the top by {bar - y + r * 1.05:.0f} px'))
            for b in range(a + 1, len(L)):
                m, (x2, y2, r2, v2) = L[b]; d = np.hypot(x - x2, y - y2)
                if .62 < r / r2 < 1.6 and d < .62 * (r + r2) and not skip(t, 'overlap'): out.append((round(float(t), 2), 'overlap', f'{n}+{m}', f'faces overlap, {d:.0f} px apart'))
            if i and not cut[i] and n in heads[i - 1]:
                x0, y0, r0, _ = heads[i - 1][n]; j = np.hypot(x - x0, y - y0) / r
                if j > 1.0 * 15 / fps and not skip(t, 'jump'): out.append((round(float(t), 2), 'jump', n, f'head moves {j:.1f} head sizes in one step'))
        if 1 < i < len(ts) - 2 and not (cut[i] or cut[i + 1] or cut[i - 1]):
            D = lambda p, q: cv2.blur(np.abs(imgs[p] - imgs[q]).mean(2), (13, 13)); now = D(i, i - 1); before = D(i - 1, i - 2); after = D(i + 1, i); stay = D(i + 1, i - 1); k = now - 2.2 * np.maximum(before, after)
            if k.max() > 26 and stay[np.unravel_index(k.argmax(), k.shape)] > 20 and not skip(t, 'pop'): yy, xx = np.unravel_index(k.argmax(), k.shape); out.append((round(float(t), 2), 'pop', '', f'something appears or vanishes near x={xx * 6}, y={yy * 6}'))
    return out
def report(issues, gap=.5):
    """one line per fault, not one per frame."""
    G = []
    for t, k, w, m in issues:
        q = next((g for g in G if g[1] == k and g[2] == w and t - g[4] <= gap), None)
        if q: q[4] = t
        else: G.append([t, k, w, m, t])
    for a, k, w, m, b in G: print(f'{a:6.2f}-{b:6.2f}  {k:8s} {w:14s} {m}')
    print(len(G), 'fault(s)'); return G
