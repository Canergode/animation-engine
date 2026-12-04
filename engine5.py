"""Engine v5 — extends v4 with:
 * actor(): every character on its own layer -> rim light (edge facing the light), soft cast shadow on the floor
 * depth of field: blurred background variants + rack focus
 * viseme lip sync from audio (closed / open / wide / round mouth shapes)
 * particles & fx: pipe smoke, breath vapour, press camera flashes, rain on window glass, light beams, dust motes
 * new cast: WPC Rollins, Max, press reporters
 * new props: pocket watch, newspaper, telephone receiver, press camera, teapot
 * new locations: Victoria Embankment, the empty downstairs flat, pocket-watch insert
"""
from engine4 import *
import engine4, engine3
from PIL import Image, ImageFilter
import soundfile as sf

engine4.PROP_POS['no_inline_smoke'] = True
PROP_POS = engine4.PROP_POS

# ================================================================== cast
CAST3.update({
    'rollins': dict(skin='efcaae', hair='5a3422', coat='1c2236', trousers='5a4440', shoes='111111', scarf=None, hat='wpc', hatcol='161a28',
                    brow='4a2a1c', height=0.9, build=0.86, jaw='round', iris='5a7a5a', coatlen=1.0, flare=0.72, buttons='c8c8d0',
                    lashes=True, lips='a8434e', bun=True, legw=0.74),
    'max':     dict(skin='e6d4c8', hair='121214', coat='15151a', trousers='18181c', shoes='0a0a0a', scarf=None, hat='none', hairstyle='slick',
                    hatcol='000000', brow='121214', height=1.08, build=0.96, jaw='square', iris='9aa4ac', coatlen=1.35),
    'reporter': dict(skin='e0b898', hair='4a3020', coat='6a5a48', trousers='3a3630', shoes='1c1a1a', scarf=None, hat='fedora', hatcol='4a3e30',
                    band='2a2420', brow='3a2818', height=0.95, build=1.05, jaw='round', iris='4a4030', coatlen=1.1),
    'reporter2': dict(skin='d8ae8c', hair='2a2420', coat='4a4e56', trousers='2a2c30', shoes='1c1a1a', scarf='5a6a4a', hat='cap', hatcol='3a3a3e',
                    brow='2a2420', height=0.92, build=1.0, jaw='square', iris='3a3a3a', coatlen=0.9, glasses=False),
})

POSES.update({
    'phone':  dict(torso=0.03, neck=0.06, ua_n=0.32, la_n=2.85, ua_f=-0.08, la_f=0.15, th_n=0.04, sh_n=-0.02, th_f=-0.04, sh_f=-0.02),
    'camera': dict(torso=0.04, neck=0.0, ua_n=1.05, la_n=1.95, ua_f=0.95, la_f=2.05, th_n=0.1, sh_n=-0.02, th_f=-0.1, sh_f=-0.02),
    'read':   dict(torso=0.02, neck=0.22, ua_n=0.7, la_n=1.2, ua_f=0.55, la_f=1.3, th_n=1.5, sh_n=-1.45, th_f=1.45, sh_f=-1.4),
    'watch':  dict(torso=0.06, neck=0.3, ua_n=0.5, la_n=1.55, ua_f=0.45, la_f=1.7, th_n=0.04, sh_n=-0.02, th_f=-0.04, sh_f=-0.02),
    'kneel_touch': dict(torso=0.45, neck=-0.25, ua_n=0.05, la_n=0.35, ua_f=-0.25, la_f=0.95, th_n=1.4, sh_n=-1.7, th_f=0.3, sh_f=-1.75),
    'hands_back': dict(torso=0.0, neck=0.0, ua_n=-0.35, la_n=0.5, ua_f=-0.3, la_f=0.5, th_n=0.05, sh_n=-0.02, th_f=-0.05, sh_f=-0.02),
})

# ================================================================== props
WATCH = {'time': (9, 0, 0)}   # h, m, s shown on the pocket watch prop
def watch_face(c, x, y, r, h, m, sec, open_k=1.0, engraving='J.M.'):
    """gold hunter pocket watch, drawn at (x,y) radius r. open_k: 0 closed lid, 1 open."""
    gold = hexc('d9b04a'); dark = hexc('7a5a1a')
    c.save(); c.translate(x, y)
    # chain + crown
    c.move_to(0, -r * 1.12); c.curve_to(-r * 0.6, -r * 1.9, -r * 1.6, -r * 1.7, -r * 2.4, -r * 1.1)
    c.set_source_rgba(*dark); c.set_line_width(r * 0.07); c.set_dash([r * 0.09, r * 0.05]); c.stroke(); c.set_dash([])
    rrect(c, -r * 0.12, -r * 1.2, r * 0.24, r * 0.22, r * 0.05); ink_fill(c, gold, max(2, r * 0.03))
    ell(c, 0, 0, r * 1.02, r * 1.02); ink_fill(c, gold, max(2, r * 0.04))
    ell(c, 0, 0, r * 0.9, r * 0.9); fill(c, shade(gold, 0.82))
    if open_k < 0.5:
        ell(c, 0, 0, r * 0.82, r * 0.82); fill(c, gold)
        for k in range(12):
            a = k * math.pi / 6; c.move_to(math.cos(a) * r * 0.3, math.sin(a) * r * 0.3); c.line_to(math.cos(a) * r * 0.78, math.sin(a) * r * 0.78)
            c.set_source_rgba(*dark[:3], 0.5); c.set_line_width(r * 0.015); c.stroke()
        text(c, engraving, 0, r * 0.08, r * 0.34, dark, face='Crimson Text', bold=True)
    else:
        ell(c, 0, 0, r * 0.84, r * 0.84); fill(c, hexc('f1ead6'))
        for k in range(60):
            a = k * math.pi / 30; L = 0.12 if k % 5 == 0 else 0.05
            c.move_to(math.sin(a) * r * 0.8, -math.cos(a) * r * 0.8); c.line_to(math.sin(a) * r * (0.8 - L), -math.cos(a) * r * (0.8 - L))
            c.set_source_rgba(*INK); c.set_line_width(r * (0.022 if k % 5 == 0 else 0.008)); c.stroke()
        for k, num in enumerate(['XII', 'III', 'VI', 'IX']):
            a = k * math.pi / 2
            text(c, num, math.sin(a) * r * 0.56, -math.cos(a) * r * 0.56 + r * 0.07, r * 0.17, INK, face='Crimson Text', bold=True)
        ell(c, 0, r * 0.38, r * 0.16, r * 0.16); c.set_source_rgba(*INK); c.set_line_width(r * 0.01); c.stroke()
        def hand(a, L, wd, col=INK):
            c.move_to(-math.sin(a) * r * 0.08, math.cos(a) * r * 0.08); c.line_to(math.sin(a) * L, -math.cos(a) * L)
            c.set_source_rgba(*col); c.set_line_width(wd); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
        hand((h % 12 + m / 60) * math.pi / 6, r * 0.42, r * 0.05)
        hand((m + sec / 60) * math.pi / 30, r * 0.66, r * 0.03)
        sa = sec * math.pi / 30; c.save(); c.translate(0, r * 0.38)
        c.move_to(0, 0); c.line_to(math.sin(sa) * r * 0.14, -math.cos(sa) * r * 0.14); c.set_source_rgba(0.6, 0.1, 0.1, 1); c.set_line_width(r * 0.012); c.stroke(); c.restore()
        ell(c, 0, 0, r * 0.04, r * 0.04); fill(c, INK)
        # glass glint
        c.move_to(-r * 0.6, -r * 0.3); c.curve_to(-r * 0.5, -r * 0.6, -r * 0.3, -r * 0.7, -r * 0.05, -r * 0.75)
        c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(r * 0.06); c.stroke()
    c.restore()

def prop5(c, kind, hand, elbow, d, s, t):
    w = OW
    if kind == 'pocketwatch':
        c.save(); c.translate(*hand); c.scale(s, s); c.translate(d * 16, -16)
        c.scale(0.5, 0.5); h, m, sec = WATCH['time']; watch_face(c, 0, 0, 40, h, m, sec); c.restore()
        PROP_POS['pocketwatch'] = c.user_to_device(hand[0] + d * 16 * s, hand[1] - 16 * s)
    elif kind == 'newspaper':
        c.save(); c.translate(*hand); c.scale(s, s); c.translate(d * 6, -70); c.rotate(-0.05 * d)
        x0 = -40 if d > 0 else -150
        c.move_to(x0, 0); c.line_to(x0 + 190, -6); c.line_to(x0 + 186, 150); c.line_to(x0 - 2, 156); c.close_path(); ink_fill(c, hexc('e6dfcc'), w * 0.7)
        c.move_to(x0 + 95, -3); c.line_to(x0 + 93, 153); c.set_source_rgba(0.55, 0.5, 0.42, 1); c.set_line_width(2); c.stroke()
        text(c, 'THE DAILY', x0 + 95, 14, 13, (0.15, 0.13, 0.12, 1), face='Crimson Text', bold=True)
        text(c, 'SOVEREIGN', x0 + 95, 38, 22, (0.1, 0.08, 0.08, 1), face='Crimson Text', bold=True)
        text(c, 'KILLER STRIKES', x0 + 95, 58, 15, (0.1, 0.08, 0.08, 1), face='Crimson Text', bold=True)
        text(c, 'WESTMINSTER', x0 + 95, 76, 15, (0.1, 0.08, 0.08, 1), face='Crimson Text', bold=True)
        c.rectangle(x0 + 10, 86, 70, 50); fill(c, (0.45, 0.42, 0.38, 1))
        for k in range(6):
            c.move_to(x0 + 104, 90 + k * 9); c.line_to(x0 + 176, 90 + k * 9); c.set_source_rgba(0.5, 0.47, 0.42, 1); c.set_line_width(2); c.stroke()
        c.restore()
    elif kind == 'receiver':
        c.save(); c.translate(*hand); c.scale(s, s); c.rotate(-0.3 * d)
        c.move_to(d * 4, 6); c.line_to(d * 4, -40); c.set_source_rgba(*INK); c.set_line_width(14 + 2 * w); c.stroke()
        c.move_to(d * 4, 6); c.line_to(d * 4, -40); c.set_source_rgba(0.08, 0.08, 0.09, 1); c.set_line_width(14); c.stroke()
        ell(c, d * 4, -46, 16, 12); ink_fill(c, (0.1, 0.1, 0.11, 1), w * 0.8)
        c.move_to(d * 4, 6); c.curve_to(d * 20, 60, -d * 40, 80, -d * 30, 160); c.set_source_rgba(0.1, 0.08, 0.08, 1); c.set_line_width(3); c.stroke()
        c.restore()
    elif kind == 'camera':
        c.save(); c.translate(*hand); c.scale(s, s); c.translate(d * 20, -36)
        rrect(c, -30, -24, 60, 50, 5); ink_fill(c, (0.12, 0.12, 0.13, 1), w * 0.8)
        ell(c, d * 30, 0, 14, 16); ink_fill(c, (0.2, 0.2, 0.22, 1), w * 0.6); ell(c, d * 30, 0, 7, 8); fill(c, (0.5, 0.6, 0.75, 0.8))
        c.move_to(-d * 8, -24); c.line_to(-d * 8, -50); c.set_source_rgba(*INK); c.set_line_width(4); c.stroke()
        c.arc(-d * 8, -60, 18, 0, 2 * math.pi); ink_fill(c, (0.78, 0.78, 0.82, 1), w * 0.6)
        ell(c, -d * 8, -60, 6, 6); fill(c, (1, 1, 0.95, 1))
        PROP_POS['flash'] = c.user_to_device(-d * 8, -60)
        c.restore()
    elif kind == 'teapot':
        c.save(); c.translate(*hand); c.scale(s, s); c.translate(d * 26, 10)
        ell(c, 0, 0, 34, 28); ink_fill(c, hexc('e8e2d6'), w * 0.8)
        c.move_to(d * 30, 0); c.curve_to(d * 50, -6, d * 54, -20, d * 62, -26); c.set_source_rgba(*INK); c.set_line_width(10 + 2 * w * 0.6); c.stroke()
        c.move_to(d * 30, 0); c.curve_to(d * 50, -6, d * 54, -20, d * 62, -26); c.set_source_rgba(*hexc('e8e2d6')); c.set_line_width(10); c.stroke()
        ell(c, 0, -28, 14, 6); ink_fill(c, hexc('d8d0c2'), w * 0.6)
        c.move_to(-20, -40); c.line_to(-4, -40)
        c.restore()
    else:
        prop(c, kind, hand, elbow, d, s, t)
engine3.PROP_HOOK['fn'] = prop5

# ================================================================== layers: rim light + cast shadow
RIMS = []
def _box_blur(a, r):
    if r < 1: return a
    for ax in (0, 1):
        pad = [(0, 0), (0, 0)]; pad[ax] = (r + 1, r)
        cs = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax)
        a = (np.take(cs, range(2 * r + 1, cs.shape[ax]), axis=ax) - np.take(cs, range(0, cs.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return a

def _shift(a, dx, dy):
    out = np.zeros_like(a); h, w = a.shape
    xs0, xs1 = max(0, dx), min(w, w + dx); ys0, ys1 = max(0, dy), min(h, h + dy)
    out[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx] = a[ys0:ys1, xs0:xs1]
    return out

def actor(c, draw, rim=None, shadow=None):
    """draw(cc) -> J draws one character. rim=dict(dir=(dx,dy) toward the light, col=(r,g,b), k, w px);
    shadow=dict(ground=world y of the floor, k=opacity, sx=shear, sy=length toward camera)."""
    m = c.get_matrix()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cc = cairo.Context(surf); cc.set_matrix(m)
    J = draw(cc)
    surf.flush()
    arr = np.ndarray((H, W, 4), np.uint8, surf.get_data(), strides=(surf.get_stride(), 4, 1))
    A = arr[..., 3]
    small = A[::4, ::4]
    ys, xs = np.nonzero(small > 8)
    if len(xs) == 0:
        return J
    x0, x1 = max(0, xs.min() * 4 - 24), min(W, xs.max() * 4 + 28); y0, y1 = max(0, ys.min() * 4 - 24), min(H, ys.max() * 4 + 28)
    if shadow:
        gy = m.transform_point(0, shadow['ground'])[1]
        a4 = _box_blur(small.astype(np.float32) / 255.0, 3)
        a8 = np.ascontiguousarray((np.clip(a4, 0, 1) * 255).astype(np.uint8))
        hh, ww = a8.shape; stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_A8, ww)
        buf = np.zeros((hh, stride), np.uint8); buf[:, :ww] = a8
        ms = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_A8, ww, hh, stride)
        shx, sy = shadow.get('sx', 0.35), shadow.get('sy', 0.16)
        c.save(); c.identity_matrix()
        c.rectangle(0, gy - 6, W, H - gy + 6); c.clip()
        c.transform(cairo.Matrix(1, 0, -shx, -sy, shx * gy, gy * (1 + sy)))
        c.scale(4, 4); c.set_source_rgba(0.02, 0.02, 0.05, shadow.get('k', 0.4)); c.mask_surface(ms, 0, 0)
        c.restore()
    c.save(); c.identity_matrix(); c.set_source_surface(surf, 0, 0); c.paint(); c.restore()
    if rim:
        af = A[y0:y1, x0:x1].astype(np.float32) / 255.0
        dx, dy = rim.get('dir', (-1, -0.4)); n = math.hypot(dx, dy) or 1; dx, dy = dx / n, dy / n
        zoom = math.hypot(m.xx, m.yx)
        wpx = rim.get('w', 7) * zoom; inset = OW * zoom * 0.9
        solid = (af > 0.5).astype(np.float32)
        outer = _shift(solid, int(round(dx * wpx)), int(round(dy * wpx)))      # value of pixel lying toward the light
        inner = _shift(solid, int(round(dx * inset)), int(round(dy * inset)))     # pixel is inside past the ink line
        band = solid * inner * (1 - _shift(solid, int(round(dx * (wpx + inset))), int(round(dy * (wpx + inset)))))
        band = _box_blur(band, max(1, int(zoom)))
        k = rim.get('k', 0.8); col = rim.get('col', (0.75, 0.85, 1.0))
        hh, ww = band.shape
        out = np.zeros((hh, ww, 4), np.uint8)
        for ch, v in zip((2, 1, 0), col): out[..., ch] = np.clip(band * v * k * 255, 0, 255)
        out[..., 3] = np.clip(band * k * 255, 0, 255)
        RIMS.append((cairo.ImageSurface.create_for_data(memoryview(np.ascontiguousarray(out)), cairo.FORMAT_ARGB32, ww, hh), x0, y0, out))
    return J

def flush_rims(c):
    c.save(); c.identity_matrix(); c.set_operator(cairo.OPERATOR_ADD)
    for surf, x, y, _ in RIMS: c.set_source_surface(surf, x, y); c.paint()
    c.restore(); RIMS.clear()

# ================================================================== depth of field
_BLUR = {}
def blurred_bg(key, draw, r=9):
    k = (key, r)
    if k not in _BLUR:
        src = cached_bg(key, draw); src.flush()
        arr = np.ndarray((H, W, 4), np.uint8, src.get_data(), strides=(src.get_stride(), 4, 1)).copy()
        im = Image.frombuffer('RGBA', (W, H), arr.tobytes(), 'raw', 'BGRA', 0, 1).filter(ImageFilter.GaussianBlur(r))
        out = np.ascontiguousarray(np.array(im)[..., [2, 1, 0, 3]])
        _BLUR[k] = (cairo.ImageSurface.create_for_data(memoryview(out), cairo.FORMAT_ARGB32, W, H), out)
    return _BLUR[k][0]

def paint_bg(c, key, draw, focus=1.0, r=9):
    """focus 1 = sharp background, 0 = fully blurred (shallow depth of field). values between = rack focus."""
    if focus > 0.01:
        c.set_source_surface(cached_bg(key, draw), 0, 0); c.paint()
    if focus < 0.99:
        c.set_source_surface(blurred_bg(key, draw, r), 0, 0); c.paint_with_alpha(1 - focus)

# ================================================================== visemes
def viseme_track(path, fps=FPS):
    """per-frame (open, wide, round) from a voice wav: energy -> open, spectral centroid -> wide (ee/s) vs round (oo/oh),
    short closures before plosive onsets (m/b/p)."""
    a, sr = sf.read(path)
    if a.ndim > 1: a = a.mean(1)
    hop = sr // fps; n = len(a) // hop + 1
    rms = np.zeros(n); cen = np.zeros(n)
    win = np.hanning(hop * 2)
    freqs = np.fft.rfftfreq(hop * 2, 1 / sr)
    for k in range(n):
        seg_ = a[k * hop: k * hop + hop * 2]
        if len(seg_) < hop * 2: seg_ = np.pad(seg_, (0, hop * 2 - len(seg_)))
        rms[k] = np.sqrt(np.mean(seg_ ** 2))
        sp = np.abs(np.fft.rfft(seg_ * win)); band = (freqs > 150) & (freqs < 6000)
        cen[k] = (sp[band] * freqs[band]).sum() / (sp[band].sum() + 1e-9)
    op = np.clip(rms / (np.percentile(rms, 90) + 1e-6), 0, 1) ** 0.8
    c_ = np.clip((cen - 900) / 1800, 0, 1)
    wide = np.clip((c_ - 0.45) * 2.2, 0, 1) * (op > 0.12)
    rnd = np.clip((0.35 - c_) * 2.8, 0, 1) * (op > 0.12)
    for k in range(1, n):               # closure before sharp onset
        if op[k] - op[k - 1] > 0.45 and op[k - 1] < 0.25: op[k - 1] = 0.0
    sm = lambda x: np.convolve(x, [0.2, 0.6, 0.2], 'same')
    op = sm(op); wide = sm(wide); rnd = sm(rnd)
    return np.stack([op, wide, rnd], 1), len(a) / sr

# ================================================================== particles & fx
def _puff(c, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col[:3], a); g.add_color_stop_rgba(0.55, *col[:3], a * 0.55); g.add_color_stop_rgba(1, *col[:3], 0)
    c.rectangle(x - r, y - r, 2 * r, 2 * r); c.set_source(g); c.fill()

def smoke(c, t, x, y, rate=3.0, life=3.6, rise=60, spread=26, size=9, col=(0.82, 0.82, 0.86), a=0.28, wind=10, seed=1, scale=1.0):
    """curling smoke column from a point (pipe bowl, cigarette, chimney). coordinates in current user space."""
    base = math.floor(t * rate); n = int(life * rate) + 2
    for i in range(base - n, base + 1):
        rr = random.Random(seed * 7919 + i); age = t - i / rate
        if age < 0 or age > life: continue
        k = age / life
        ph = rr.uniform(0, 6.28)
        px = x + (wind * age + math.sin(age * 1.6 + ph) * spread * k + rr.uniform(-2, 2)) * scale
        py = y - rise * age * (1 - 0.2 * k) * scale
        _puff(c, px, py, size * (0.7 + 3.0 * k) * scale, col, a * min(1, age / 0.35) * (1 - k) ** 1.6)

def breath(c, t, J, d, s, period=4.2, phase=0.0, a=0.22, cold=1.0):
    """visible breath in cold air: a soft puff from the mouth every `period` seconds."""
    hx, hy = J['head']; mx, my = hx + d * 34 * s, hy + 46 * s
    ph = ((t + phase) % period)
    if ph > 1.6: return
    for k in range(6):
        age = ph - k * 0.06
        if age < 0: continue
        kk = age / 1.6
        _puff(c, mx + d * (20 + 90 * kk) * s, my - 14 * kk * s + math.sin(age * 5 + k) * 5 * s, (8 + 34 * kk) * s, (0.9, 0.92, 0.96), a * cold * (1 - kk) ** 1.5 * min(1, age / 0.12))

def flash_k(t, fires, decay=11.0):
    k = 0.0
    for tf in fires:
        if t >= tf: k = max(k, math.exp(-(t - tf) * decay) * (1.0 if t - tf > 0.03 else (t - tf) / 0.03))
    return k

def camera_flash(c, t, fires, pos, k_screen=0.28):
    """press flash bulbs: bright burst at pos (device coords) + whole-frame pop. call after lighting."""
    k = flash_k(t, fires)
    if k <= 0.005: return 0.0
    c.save(); c.identity_matrix()
    bloom(c, pos[0], pos[1], 420, (1, 1, 1), 1.6 * k)
    star(c, pos[0], pos[1], 90 * k, (1, 1, 1, 0.9 * k), n=4, inner=0.12)
    c.set_operator(cairo.OPERATOR_ADD); c.rectangle(0, 0, W, H); c.set_source_rgba(0.9, 0.92, 1.0, k_screen * k); c.fill()
    c.restore()
    return k

_DROPS = {}
def window_rain(c, x, y, w, h, t, n_static=90, n_run=14, seed=4, light=(1.0, 0.95, 0.85)):
    """rain on a window pane: beaded droplets + drops sliding down with wet trails. user coordinates."""
    c.save(); c.rectangle(x, y, w, h); c.clip()
    r = random.Random(seed)
    for i in range(n_static):
        px, py, rad = x + r.random() * w, y + r.random() * h, r.uniform(1.5, 4.5)
        life = r.uniform(3, 8); ph = (t + r.random() * life) % life
        al = min(1, ph / 0.4, (life - ph) / 0.4)
        ell(c, px, py, rad, rad * 1.15); fill(c, (0.08, 0.1, 0.14, 0.35 * al))
        ell(c, px - rad * 0.3, py - rad * 0.35, rad * 0.4, rad * 0.4); fill(c, (*light, 0.55 * al))
    for i in range(n_run):
        rr = random.Random(seed * 31 + i)
        sp = rr.uniform(40, 120); px = x + rr.random() * w; per = (h + 80) / sp + rr.uniform(0.5, 3)
        ph = (t + rr.random() * per) % per; py = y - 20 + ph * sp
        wob = math.sin(py * 0.05 + i) * 3
        g = cairo.LinearGradient(0, py - 160, 0, py)
        g.add_color_stop_rgba(0, 0.6, 0.65, 0.75, 0); g.add_color_stop_rgba(1, 0.6, 0.65, 0.75, 0.25)
        c.move_to(px, py - 160); c.curve_to(px + 4, py - 100, px - 3 + wob, py - 50, px + wob, py); c.set_source(g); c.set_line_width(2.5); c.stroke()
        ell(c, px + wob, py, 4, 5); fill(c, (0.08, 0.1, 0.14, 0.5))
        ell(c, px + wob - 1.2, py - 1.6, 1.6, 1.6); fill(c, (*light, 0.8))
    c.restore()

def light_beam(c, pts, col=(1.0, 0.92, 0.75), a=0.16, seed=0, t=0.0):
    """volumetric shaft of light through a window: pts = 4 corners (top two at the window). call after lighting."""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts
    c.save(); c.set_operator(cairo.OPERATOR_ADD)
    g = cairo.LinearGradient((x0 + x1) / 2, (y0 + y1) / 2, (x2 + x3) / 2, (y2 + y3) / 2)
    flick = 1 + 0.06 * math.sin(t * 1.3 + seed)
    g.add_color_stop_rgba(0, *col, a * flick); g.add_color_stop_rgba(1, *col, 0)
    poly(c, pts); c.set_source(g); c.fill(); c.restore()

def dust(c, t, region, n=40, a=0.5, seed=2, col=(1, 0.95, 0.85)):
    """slow floating dust motes, visible only inside region polygon (use with light_beam)."""
    c.save(); poly(c, region); c.clip(); c.set_operator(cairo.OPERATOR_ADD)
    xs = [p[0] for p in region]; ys = [p[1] for p in region]
    r = random.Random(seed)
    for i in range(n):
        bx, by = r.uniform(min(xs), max(xs)), r.uniform(min(ys), max(ys)); sp = r.uniform(0.2, 0.6); ph = r.uniform(0, 6)
        px = bx + math.sin(t * sp + ph) * 30 + t * 6; py = by + math.cos(t * sp * 0.7 + ph) * 20 - t * 3
        rad = r.uniform(1.2, 2.8); tw = 0.5 + 0.5 * math.sin(t * 2 + ph * 3)
        ell(c, px, py, rad, rad); fill(c, (*col, a * tw))
    c.restore()

# ================================================================== locations
def embankment(c):
    """Victoria Embankment, foggy dawn: Thames, far bank, Westminster in mist, granite parapet, dolphin lamps, bench, barricade."""
    g = cairo.LinearGradient(0, 0, 0, 560); g.add_color_stop_rgba(0, *hexc('5a6474')); g.add_color_stop_rgba(1, *hexc('9aa2a8'))
    c.rectangle(0, 0, W, 560); c.set_source(g); c.fill()
    # Westminster + Big Ben silhouette in fog (far right)
    col = hexc('7a8290')
    c.rectangle(1180, 330, 520, 200); fill(c, col)
    for k in range(14): c.rectangle(1190 + k * 37, 300 + (k % 3) * 8, 14, 40); fill(c, col)
    c.rectangle(1560, 140, 70, 400); fill(c, col)
    poly(c, [(1550, 145), (1640, 145), (1595, 60)]); fill(c, col)
    ell(c, 1595, 200, 24, 24); fill(c, hexc('b0b4b4'))
    c.rectangle(1300, 230, 40, 300); fill(c, col); poly(c, [(1295, 232), (1345, 232), (1320, 190)]); fill(c, col)
    # far bank buildings, fainter
    r = random.Random(4)
    x = -20
    while x < 1180:
        w_ = r.uniform(60, 160); h_ = r.uniform(60, 170); c.rectangle(x, 520 - h_, w_, h_ + 40); fill(c, hexc('858c98')); x += w_ + r.uniform(-10, 20)
    fog = cairo.LinearGradient(0, 380, 0, 560); fog.add_color_stop_rgba(0, 0.72, 0.75, 0.78, 0); fog.add_color_stop_rgba(1, 0.72, 0.75, 0.78, 0.7)
    c.rectangle(0, 380, W, 180); c.set_source(fog); c.fill()
    # river
    g = cairo.LinearGradient(0, 540, 0, 700); g.add_color_stop_rgba(0, *hexc('7a8490')); g.add_color_stop_rgba(1, *hexc('3e4652'))
    c.rectangle(0, 540, W, 170); c.set_source(g); c.fill()
    for k in range(70):
        yy = r.uniform(550, 700); ww = r.uniform(30, 140) * (yy - 520) / 180
        c.move_to(r.uniform(0, W), yy); c.rel_line_to(ww, 0); stroke(c, (0.75, 0.8, 0.85, 0.25), 2)
    # granite parapet with balusters
    c.rectangle(0, 690, W, 26); fill(c, hexc('8a8478'))
    c.rectangle(0, 716, W, 110); fill(c, hexc('6e685e'))
    for k in range(48):
        bx = 10 + k * 40
        c.move_to(bx + 8, 722); c.curve_to(bx - 2, 760, bx + 30, 760, bx + 20, 820); c.line_to(bx + 8, 820)
        c.curve_to(bx - 4, 790, bx + 26, 770, bx + 8, 722); fill(c, hexc('5a554c'))
    c.rectangle(0, 812, W, 20); fill(c, hexc('7a7468'))
    # pavement
    g = cairo.LinearGradient(0, 830, 0, H); g.add_color_stop_rgba(0, *hexc('5a5a5e')); g.add_color_stop_rgba(1, *hexc('3a3a40'))
    c.rectangle(0, 830, W, H - 830); c.set_source(g); c.fill()
    for k in range(9):
        yy = 830 + (k ** 1.6) * 7
        c.move_to(0, yy); c.line_to(W, yy); stroke(c, (0.2, 0.2, 0.24, 0.5), 2)
    for k in range(5):
        ell(c, r.uniform(200, 1700), r.uniform(900, 1040), r.uniform(80, 200), r.uniform(10, 20)); fill(c, (0.6, 0.65, 0.72, 0.25))
    # dolphin lamp posts
    for lx in (330, 1520):
        c.rectangle(lx - 14, 380, 28, 450); fill(c, hexc('2a3a34'))
        ell(c, lx, 830, 40, 12); fill(c, hexc('2a3a34'))
        for sd in (-1, 1):
            c.move_to(lx, 560); c.curve_to(lx + sd * 50, 600, lx + sd * 40, 700, lx + sd * 10, 800); stroke(c, hexc('22302a'), 12)
        poly(c, [(lx - 30, 380), (lx + 30, 380), (lx + 22, 330), (lx - 22, 330)]); fill(c, hexc('2a3a34'))
        ell(c, lx, 345, 18, 22); fill(c, hexc('f2dca0'))
        poly(c, [(lx - 36, 330), (lx + 36, 330), (lx, 300)]); fill(c, hexc('22302a'))
    # bench (cast iron + wood slats)
    bx, by = 820, 880
    for k in range(3): c.rectangle(bx, by - 70 + k * 18, 340, 10); fill(c, hexc('6a4a30'))
    for k in range(2): c.rectangle(bx - 10, by + k * 14, 360, 10); fill(c, hexc('6a4a30'))
    for sx in (bx + 10, bx + 320):
        c.move_to(sx, by - 80); c.curve_to(sx - 10, by, sx + 10, by + 30, sx, by + 70); stroke(c, hexc('1e2622'), 9)
def barricade(c):
    """police sawhorse barricade, drawn in front of the crowd."""
    for xx in (1560, 1800):
        c.move_to(xx - 40, 960); c.line_to(xx, 870); c.line_to(xx + 40, 960); stroke(c, hexc('3a3a3a'), 8)
    c.rectangle(1500, 868, 360, 34); fill(c, hexc('e8e2d0'))
    for k in range(9): poly(c, [(1500 + k * 40, 868), (1520 + k * 40, 868), (1500 + k * 40 + 4, 902), (1484 + k * 40, 902)]); fill(c, hexc('1a1a1a'))
    rrect(c, 1612, 872, 136, 26, 3); fill(c, hexc('e8e2d0'))
    text(c, 'POLICE', 1680, 891, 22, (0.1, 0.1, 0.15, 1), face='Crimson Text', bold=True)
EMB_LIGHTS = lambda: [(330, 345, 520, (1.0, 0.86, 0.6), 0.55), (1520, 345, 520, (1.0, 0.86, 0.6), 0.55), (1100, 300, 1400, (0.75, 0.8, 0.9), 0.45)]

def downstairs_flat(c):
    """the empty lower floor: bare plaster, boarded window with moonlight, crates, dust-sheeted furniture, oil lamp on a crate."""
    c.rectangle(0, 0, W, H); fill(c, hexc('2a2622'))
    c.rectangle(0, 0, W, 820); fill(c, hexc('4a443c'))
    r = random.Random(12)
    for k in range(22):   # damp patches, cracks
        ell(c, r.uniform(0, W), r.uniform(60, 760), r.uniform(40, 160), r.uniform(20, 80)); fill(c, (0.18, 0.16, 0.13, 0.18))
    for k in range(7):
        x, y = r.uniform(200, 1800), r.uniform(80, 600); c.move_to(x, y)
        for j in range(5): x += r.uniform(-30, 30); y += r.uniform(15, 40); c.line_to(x, y)
        stroke(c, (0.15, 0.12, 0.1, 0.6), 2)
    # picture-rail + skirting
    c.rectangle(0, 170, W, 10); fill(c, hexc('3a342e')); c.rectangle(0, 790, W, 34); fill(c, hexc('3a3028'))
    # boarded window (right) with moon cracks
    wx, wy, ww, wh = 1340, 220, 300, 380
    c.rectangle(wx - 16, wy - 16, ww + 32, wh + 32); fill(c, hexc('2a2420'))
    c.rectangle(wx, wy, ww, wh); fill(c, hexc('a8b8d0'))
    for k in range(6):
        yy = wy + 10 + k * 62; c.save(); c.translate(wx + ww / 2, yy + 22); c.rotate(r.uniform(-0.06, 0.06))
        c.rectangle(-ww / 2 - 20, -24, ww + 40, 44); fill(c, hexc('5a4a38'))
        for nx in (-ww / 2, ww / 2 - 6): ell(c, nx, 0, 3, 3); fill(c, hexc('2a2a2a'))
        c.restore()
    # floorboards
    floor_boards(c, 820, '3a3028', '2e261e')
    # dust-sheeted furniture (armchair + tall cabinet) and crates
    c.move_to(680, 820); c.curve_to(660, 660, 720, 600, 790, 630); c.curve_to(840, 600, 900, 600, 930, 660)
    c.curve_to(960, 720, 965, 790, 960, 830); c.close_path(); fill(c, hexc('c8c0b0'))
    for k in range(4): c.move_to(700 + k * 70, 640); c.curve_to(710 + k * 70, 720, 690 + k * 70, 790, 710 + k * 70, 830); stroke(c, (0.55, 0.5, 0.45, 0.8), 3)
    c.move_to(1700, 830); c.line_to(1690, 300); c.curve_to(1720, 270, 1860, 270, 1880, 300); c.line_to(1890, 830); c.close_path(); fill(c, hexc('bcb4a4'))
    for k in range(3): c.move_to(1720 + k * 50, 310); c.curve_to(1730 + k * 50, 500, 1715 + k * 50, 700, 1735 + k * 50, 830); stroke(c, (0.55, 0.5, 0.45, 0.8), 3)
    for (x, y, w_, h_) in ((1500, 700, 220, 150), (1560, 560, 170, 140), (1740, 720, 180, 130), (1020, 740, 160, 110)):
        c.rectangle(x, y, w_, h_); fill(c, hexc('7a5a38'))
        c.rectangle(x, y, w_, 14); fill(c, hexc('8a6a44'))
        c.move_to(x + 10, y + h_ / 2); c.line_to(x + w_ - 10, y + h_ / 2); stroke(c, hexc('4a3420'), 3)
    # oil lamp on the small crate
    lx, ly = 1100, 740
    c.rectangle(lx - 18, ly - 12, 36, 12); fill(c, hexc('8a7040'))
    ell(c, lx, ly - 30, 20, 22); fill(c, (0.95, 0.85, 0.6, 0.85))
    c.rectangle(lx - 10, ly - 70, 20, 22); fill(c, (0.9, 0.9, 0.85, 0.5))
    ell(c, lx, ly - 34, 6, 10); fill(c, hexc('fff0b0'))
FLAT_LIGHTS = lambda: [(1100, 700, 820, (1.0, 0.78, 0.45), 1.25), (1490, 400, 600, (0.55, 0.65, 0.95), 0.55)]
