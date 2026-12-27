"""engine9: faster finishing layers, acting (emotions, listener reactions), close-up hands. Builds on engine8."""
import math, random, cairo, cv2, numpy as np
from engine8 import *
import engine, engine3, engine5
cv2.setNumThreads(1)          # scenes are rendered in parallel processes

# ================================================================== fast full-frame layers (same maths as engine.py)
def _view(c):
    s = c.get_target(); s.flush()
    return s, np.ndarray((s.get_height(), s.get_width(), 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
def lightmap(lights, ambient=(0.2, 0.22, 0.32)):
    """light colours are smooth, so they are drawn at quarter size; apply_light scales them up."""
    L = cairo.ImageSurface(cairo.FORMAT_RGB24, W // 4, H // 4); lc = cairo.Context(L); lc.scale(0.25, 0.25)
    lc.set_source_rgb(*ambient); lc.paint(); lc.set_operator(cairo.OPERATOR_ADD)
    for (x, y, r, col, k) in lights:
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, col[0] * k, col[1] * k, col[2] * k, 1)
        g.add_color_stop_rgba(0.35, col[0] * k * 0.55, col[1] * k * 0.55, col[2] * k * 0.55, 1)
        g.add_color_stop_rgba(1, 0, 0, 0, 1)
        lc.rectangle(x - r, y - r, 2 * r, 2 * r); lc.set_source(g); lc.fill()
    return L
def apply_light(c, L):
    L.flush(); a = np.ndarray((H // 4, W // 4, 4), np.uint8, L.get_data(), strides=(L.get_stride(), 4, 1)).copy(); a[..., 3] = 255
    s, f = _view(c); cv2.multiply(f, cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR), dst=f, scale=1 / 255.0); s.mark_dirty()
_MAPS = {}
def vignette(c, a=0.55):
    k = round(a, 3)
    if k not in _MAPS:
        m = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); mc = cairo.Context(m); mc.set_source_rgb(1, 1, 1); mc.paint(); engine.vignette(mc, a)
        _MAPS[k] = _view(mc)[1].copy()
    s, f = _view(c); cv2.multiply(f, _MAPS[k], dst=f, scale=1 / 255.0); s.mark_dirty()
def grade(c, rgb=(1.0, 0.93, 0.82), k=1.0):
    r, g, b = (lerp(1, v, k) for v in rgb)
    if max(r, g, b) > 1.0: r, g, b = min(r, 1.0), min(g, 1.0), min(b, 1.0)
    s, f = _view(c); cv2.multiply(f, (b, g, r, 1.0), dst=f); s.mark_dirty()
_GR = []
def grain(c, t, a=0.07):
    if not _GR:
        rng = np.random.default_rng(3)
        for i in range(6):
            n = (rng.random((270, 480)) * 255).astype(np.uint8); v = cv2.resize(n, (W, H), interpolation=cv2.INTER_NEAREST).astype(np.int16) * 2 - 255
            z = np.zeros((H, W), np.uint8)
            _GR.append(tuple(cv2.merge([p, p, p, z]) for p in (np.clip(v, 0, 255).astype(np.uint8), np.clip(-v, 0, 255).astype(np.uint8))))
    pos, neg = _GR[int(t * 24) % 6]
    s, f = _view(c); m = cv2.min(f, cv2.bitwise_not(f)); k = a / 255.0       # overlay blend = d + a*(2n-1)*min(d, 1-d)
    cv2.add(f, cv2.multiply(m, pos, scale=k), dst=f); cv2.subtract(f, cv2.multiply(m, neg, scale=k), dst=f); s.mark_dirty()
def fog_band(c, *a, **k):
    """fog is all soft gradients: drawn at quarter size and scaled up."""
    m = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 4 + 1, H // 4 + 1); mc = cairo.Context(m); mc.scale(0.25, 0.25); engine.fog_band(mc, *a, **k)
    c.save(); c.identity_matrix(); c.scale(4, 4); c.set_source_surface(m, 0, 0); p = c.get_source(); p.set_filter(cairo.FILTER_BILINEAR); p.set_extend(cairo.EXTEND_PAD); c.paint(); c.restore()
def _blur(a, r): return a if r < 1 else cv2.blur(a, (2 * r + 1, 2 * r + 1), borderType=cv2.BORDER_REPLICATE)
engine5._box_blur = _blur

# ================================================================== acting
FACE_KEYS = ('lid', 'brow', 'brow_l', 'brow_r', 'furrow', 'sad', 'wide', 'curve', 'gasp', 'lean', 'head', 'tilt')
def _e(**k): return {q: k.get(q, 0.0) for q in FACE_KEYS}
EMO = {      # lean/head = body and head angle (+ forward/down)
    'neutral':    _e(lid=0.12),
    'calm':       _e(lid=0.24, furrow=0.1),
    'focused':    _e(lid=0.34, furrow=0.6, brow=-0.35, lean=0.03, head=0.03),
    'suspicious': _e(lid=0.42, brow_l=-0.7, brow_r=1.0, furrow=0.4, curve=-0.25, tilt=0.05),
    'curious':    _e(lid=0.04, brow_l=1.3, brow_r=0.3, wide=0.2, tilt=0.07, lean=0.03),
    'surprised':  _e(lid=0.0, brow=1.7, wide=1.0, gasp=1.0, lean=-0.06, head=-0.05),
    'stunned':    _e(lid=0.0, brow=1.2, sad=0.5, wide=0.9, lean=-0.04),
    'worried':    _e(lid=0.1, brow=0.5, sad=1.0, curve=-0.6, head=0.02),
    'sad':        _e(lid=0.42, sad=1.1, curve=-0.8, lean=0.03, head=0.13),
    'angry':      _e(lid=0.2, brow=-0.7, furrow=1.4, curve=-0.7, lean=0.06),
    'annoyed':    _e(lid=0.42, brow=-0.3, furrow=0.8, curve=-0.45),
    'amused':     _e(lid=0.26, brow_r=0.7, curve=0.65),
    'warm':       _e(lid=0.22, brow=0.4, curve=0.6, head=0.02),
    'cold':       _e(lid=0.32, brow=-0.15, curve=0.12),
}
# resting face, how strongly feelings show, how much they nod while listening
TEMPER = {'jake': ('calm', 0.75, 0.0), 'david': ('neutral', 1.0, 1.0), 'hale': ('annoyed', 0.9, 0.35), 'rollins': ('neutral', 0.85, 0.7), 'max': ('cold', 0.15, 0.0)}
_WORDS = [('sad', ('wife', 'my son', 'letter', 'bombing', 'funeral', 'buried')), ('angry', ('enough', 'damn', 'how dare', 'get out')),
          ('worried', ('sorry', 'afraid', 'scared', 'are you sure')), ('surprised', ('impossible', 'how could', 'came back')),
          ('amused', ('funny', 'always sure', 'try not to')), ('focused', ('dry', 'signature', 'pattern', 'look at', 'practice', 'blood'))]
def auto_emotion(text):
    """a sensible default from the words; write dict(emo=...) in the script to decide yourself."""
    q = text.lower()
    for emo, ws in _WORDS:
        if any(w in q for w in ws): return emo
    if q.startswith('...'): return 'worried'
    if q.rstrip().endswith('?'): return 'curious'
    return None
def auto_reaction(text):
    q = text.lower()
    if any(w in q for w in ('dead', 'died', 'killed', 'bombing', 'body', 'never left')): return 'stunned'
    if q.rstrip().endswith('?'): return None
    return 'curious' if any(w in q for w in ('coin', 'pin', 'secret', 'nobody')) else None
def mix(a, b, k): return {q: a[q] + (b[q] - a[q]) * k for q in FACE_KEYS}
def face_at(who, keys, t):
    """keys = [(time, emotion, seconds)] in order; every change eases from whatever the face was doing."""
    rest, gain, _ = TEMPER.get(who, ('neutral', 1.0, 0.5)); r = EMO[rest]; f = r
    for t0, emo, dur in keys:
        if t < t0: break
        f = mix(f, mix(r, EMO[emo], gain) if emo else r, ease_io(clamp((t - t0) / dur)))
    return f
def pauses(track, fps=FPS, need=0.22):
    """[(start, end)] seconds inside a line where the speaker takes a breath."""
    out = []; a = None; op = track[:, 0]
    for i, v in enumerate(op):
        if v < 0.12: a = i if a is None else a
        else:
            if a and (i - a) / fps >= need: out.append((a / fps, i / fps))
            a = None
    return out
def nod_at(times, t):
    """small double nod starting at each time."""
    v = 0.0
    for t0 in times:
        u = t - t0
        if 0 < u < 0.9: v += 0.11 * math.sin(math.pi * u / 0.45) ** 2 * (1 - 0.45 * (u > 0.45))
    return v

# ================================================================== close-up hands
def _limb(c, pts, w0, w1, col, ol=None):
    """tapered finger along a bend (3 points): col pass, or the ink pass when ol is given."""
    c.new_path()
    for i in range(141):
        u = i / 140; x, y = [(1 - u) ** 2 * pts[0][j] + 2 * u * (1 - u) * pts[1][j] + u * u * pts[2][j] for j in (0, 1)]
        c.new_sub_path(); c.arc(x, y, lerp(w0, w1, u) / 2 + (ol or 0), 0, math.tau)
    c.set_source_rgba(*(INK[:3] if ol else col[:3]), 1); c.fill()
def _nail(c, x, y, a, r, skin):
    c.save(); c.translate(x, y); c.rotate(a); ell(c, 0, 0, r * 0.62, r * 0.85); c.set_source_rgba(*[min(1, v * 1.1 + 0.05) for v in skin[:3]], 1); c.fill_preserve()
    c.set_source_rgba(*INK[:3], 0.55); c.set_line_width(2.5); c.stroke(); c.restore()
def hand_close(c, x, y, s=1.0, skin='e8c4a0', sleeve='8a7a5c', pose='point', angle=0.0, flip=1, cuff='e8e2d0', glove=None):
    """Hand coming in from above; (x, y) is where the fingertip (point) or the pinched object (pinch) is.
    flip=-1 mirrors it. glove = colour for a gloved hand."""
    col = hexc(glove or skin); dark = shade(col, 0.82); ol = 5
    c.save(); c.translate(x, y); c.rotate(angle); c.scale(s * flip, s)
    if pose == 'pinch': idx, th = [(-6, -205), (-62, -105), (-8, -14)], [(66, -190), (74, -86), (14, -10)]
    else: idx, th = [(-10, -210), (-26, -120), (0, -24)], [(74, -205), (72, -140), (30, -104)]
    # sleeve, then the whole hand as one silhouette (ink pass first, colour pass after) so no seams show
    c.move_to(-56, -455); c.line_to(148, -455); c.line_to(170, -1500); c.line_to(-84, -1500); c.close_path(); ink_fill(c, hexc(sleeve), ol * 1.2)
    c.move_to(78, -455); c.line_to(148, -455); c.line_to(170, -1500); c.line_to(92, -1500); c.close_path(); fill(c, (0.08, 0.05, 0.16, 0.25))
    curled = [[(100, -290), (134, -200), (98, -168)], [(72, -270), (104, -160), (70, -140)], [(38, -260), (66, -140), (36, -120)]]
    for i, f in enumerate(curled):
        cc = dark if i < 2 else shade(col, 0.9); _limb(c, f, 50, 40, cc, ol); _limb(c, f, 50, 40, cc)
    def palm(grow):
        c.move_to(-6 - grow, -475); c.curve_to(-4 - grow, -400, -42 - grow, -350, -36 - grow, -262)
        c.curve_to(-30, -214 + grow, 92, -206 + grow, 124 + grow, -262); c.curve_to(138 + grow, -340, 100 + grow, -400, 98 + grow, -475); c.close_path()
    idx, th = [(-10, -262), *idx[1:]], [(92, -312), *th[1:]]
    _limb(c, idx, 52, 34, col, ol); palm(ol); c.set_source_rgba(*INK[:3], 1); c.fill()
    palm(0); fill(c, col)
    _limb(c, idx, 52, 34, col)
    def crease(x, y, w):
        c.move_to(x - w, y + 2); c.curve_to(x - w * 0.3, y - 3, x + w * 0.3, y - 3, x + w, y + 2); c.set_line_width(3); c.set_source_rgba(*INK[:3], 0.4); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    for kx, ky in ((28, -246), (62, -248), (94, -258)): crease(kx, ky, 8)
    mid = [0.25 * idx[0][j] + 0.5 * idx[1][j] + 0.25 * idx[2][j] for j in (0, 1)]; crease(mid[0], mid[1] - 26, 11); crease(mid[0] + 1, mid[1] - 18, 9)
    _limb(c, th, 56, 38, col, ol); _limb(c, th, 56, 38, col)
    c.save(); palm(-1); c.clip(); ell(c, th[0][0] - 2, th[0][1], 38, 42); fill(c, col); c.restore()          # thumb root melts into the hand
    c.save(); palm(0); c.clip(); c.move_to(66, -480); c.curve_to(76, -400, 100, -330, 88, -190); c.line_to(200, -190); c.line_to(200, -480); c.close_path(); fill(c, (0.08, 0.05, 0.16, 0.16)); c.restore()
    crease(lerp(th[0][0], th[2][0], 0.45) + 10, lerp(th[0][1], th[2][1], 0.55), 10)
    if not glove:
        n = idx[2]; _nail(c, n[0] - 2, n[1] + 3, 0.12, 13, col)
        if pose == 'pinch': _nail(c, th[2][0] + 5, th[2][1] - 1, -0.35, 13, col)
    rrect(c, -46, -492, 184, 46, 10); ink_fill(c, hexc(cuff) if not glove else shade(col, 1.25), ol)
    c.restore()
