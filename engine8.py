"""engine8: additions on top of engine7, partly adapted from a friend's fork (fight-ready motion).
 * kinetic_blend + sanitize_pose: kinetic-chain pose transitions ('strike' / 'recoil' / 'dodge' / 'natural') with joint limits
 * separate_positions / draw_depth_sorted: keep characters from standing inside each other, painter's order
 * handheld_camera, film_halation, atmosphere_haze, rain_splashes (visual only - no sound)
 * bruise overlay and hat jolt for fight reactions
Character proportions and line weight stay exactly as in engine7 (no REALISM switch)."""
import math, cairo
from engine7 import *
import engine3, engine7

REALISM = 1.0          # only used by the ported blend code to scale anticipation; does NOT change the character look
_TORSO_KEYS = frozenset(('torso',))
_UARM_KEYS = frozenset(('ua_n', 'ua_f'))
_FARM_KEYS = frozenset(('la_n', 'la_f'))
_ARM_KEYS = _UARM_KEYS | _FARM_KEYS
_HEAD_KEYS = frozenset(('neck',))

def sanitize_pose(pose):
    """Clamp joint angles to realistic human anatomical limits to prevent hyper-extension and self-clipping."""
    p = dict(pose)
    p['torso'] = clamp(p.get('torso', 0.0), -0.42, 0.95)
    p['neck'] = clamp(p.get('neck', 0.0), -0.60, 0.60)
    for side in ('n', 'f'):
        p['th_' + side] = clamp(p.get('th_' + side, 0.0), -1.05, 1.88)
        # Knees cannot hyper-extend forward past ~0.02 rad or fold past -2.25 rad
        p['sh_' + side] = clamp(p.get('sh_' + side, 0.0), -2.25, 0.02)
        p['ua_' + side] = clamp(p.get('ua_' + side, 0.0), -1.25, 2.45)
        # Elbows cannot bend backwards past -0.16 rad or fold into the shoulder past 2.65 rad
        p['la_' + side] = clamp(p.get('la_' + side, 0.0), -0.16, 2.65)
        if 'ft_' + side in p:
            p['ft_' + side] = clamp(p['ft_' + side], -0.68, 1.05)
    return p

def _pose_delta(p0, p1):
    """RMS angular difference (radians) between two pose dicts for proportional motion scaling."""
    keys = set(p0) | set(p1)
    if not keys:
        return 0.0
    sq = sum((p1.get(k, 0.0) - p0.get(k, 0.0)) ** 2 for k in keys)
    return math.sqrt(sq / len(keys))

def kinetic_blend(p0, p1, u, style='natural'):
    """Anatomically proportional kinetic-chain blend between two poses (u in 0..1).
    Styles:
      - 'natural': proportional anticipation/overshoot; legs & torso lead, arms follow, head settles last
      - 'strike':  explosive martial-arts kinetic chain (hips/legs -> torso -> shoulder -> whip forearm)
      - 'recoil':  immediate sharp head/torso impact snap with heavier damped leg/arm recovery
      - 'dodge':   crisp low-center-of-gravity knee/torso drop with fast counter-ready settle"""
    p0, p1 = P(p0), P(p1)
    u = clamp(u)
    real = REALISM
    delta = _pose_delta(p0, p1)
    scale = clamp(delta / 0.55, 0.25, 1.15)
    if style == 'strike':
        # Kinetic chain: hips & torso fire slightly ahead, forearm whips explosively into extension
        k_leg = ease_out(clamp(u / 0.72))
        k_torso = ease_out(clamp((u - 0.04) / 0.72))
        k_uarm = anticipate(clamp((u - 0.08) / 0.74), ant=0.05 * scale, over=0.07 * scale)
        k_farm = anticipate(clamp((u - 0.14) / 0.72), ant=0.04 * scale, over=0.09 * scale)
        k_head = ease_io(clamp((u - 0.06) / 0.80))
    elif style == 'recoil':
        # Immediate impact shock on head & torso, slower heavy limb catch-up
        k_head = ease_out(clamp(u / 0.42)) ** 0.75
        k_torso = ease_out(clamp((u - 0.03) / 0.55)) ** 0.85
        k_uarm = ease_out(clamp((u - 0.08) / 0.75))
        k_farm = ease_out(clamp((u - 0.12) / 0.80))
        k_leg = ease_io(clamp((u - 0.06) / 0.82))
    elif style == 'dodge':
        # Crisp level change: knees & torso commit immediately, guard stays tight
        k_leg = ease_out(clamp(u / 0.65))
        k_torso = ease_out(clamp((u - 0.03) / 0.68))
        k_uarm = ease_io(clamp((u - 0.05) / 0.78))
        k_farm = ease_io(clamp((u - 0.07) / 0.82))
        k_head = ease_out(clamp((u - 0.04) / 0.70))
    else:
        ant = 0.065 * scale * real
        over = 0.075 * scale * real
        k_leg = anticipate(u, ant=ant * 0.6, over=over * 0.5)
        k_torso = anticipate(clamp((u - 0.02 * real) / max(1e-3, 1.0 - 0.02 * real)), ant=ant * 0.8, over=over * 0.75)
        k_uarm = anticipate(clamp((u - 0.06 * real) / max(1e-3, 1.0 - 0.06 * real)), ant=ant, over=over)
        k_farm = anticipate(clamp((u - 0.10 * real) / max(1e-3, 1.0 - 0.10 * real)), ant=ant, over=over * 1.05)
        k_head = anticipate(clamp((u - 0.12 * real) / max(1e-3, 1.0 - 0.12 * real)), ant=ant * 0.7, over=over * 0.8)
    out = {}
    for key in set(p0) | set(p1):
        if key in _HEAD_KEYS:
            kk = k_head
        elif key in _FARM_KEYS:
            kk = k_farm
        elif key in _UARM_KEYS:
            kk = k_uarm
        elif key in _TORSO_KEYS:
            kk = k_torso
        else:
            kk = k_leg
        out[key] = lerp(p0.get(key, 0.0), p1.get(key, 0.0), kk)
    return sanitize_pose(out) if real > 0.05 else out

def separate_positions(xs, min_gap=130.0, radii=None, iterations=6):
    """Enforce minimum horizontal spacing between characters on the same depth lane so they never clip through each other.
    xs: dict {name: x} or list of x values. Returns same type with adjusted x positions."""
    is_dict = isinstance(xs, dict)
    keys = list(xs.keys()) if is_dict else list(range(len(xs)))
    vals = [float(xs[k]) for k in keys]
    n = len(vals)
    if n < 2:
        return dict(xs) if is_dict else list(vals)
    rads = [float(radii.get(k, min_gap * 0.5)) if isinstance(radii, dict) else (float(radii[i]) if radii else min_gap * 0.5)
            for i, k in enumerate(keys)]
    # Sort indices by x to resolve pairwise overlaps deterministically
    order = sorted(range(n), key=lambda idx: vals[idx])
    for _ in range(max(1, int(iterations))):
        moved = False
        for a, b in zip(order, order[1:]):
            req = rads[a] + rads[b]
            gap = vals[b] - vals[a]
            if gap < req:
                push = 0.5 * (req - gap)
                vals[a] -= push
                vals[b] += push
                moved = True
        if not moved:
            break
    if is_dict:
        return {k: vals[i] for i, k in enumerate(keys)}
    return vals

def draw_depth_sorted(entries):
    """Draw scene entities in back-to-front painter's order by their ground Y coordinate.
    entries: iterable of (ground_y, callable) or (ground_y, key, callable).
    Returns dict {key: result} if 3-tuples are used, otherwise list of results."""
    items = list(entries)
    if not items:
        return {}
    keyed = len(items[0]) == 3
    ordered = sorted(enumerate(items), key=lambda pair: (pair[1][0], pair[0]))
    if keyed:
        out = {}
        for _, (_, key, fn) in ordered:
            out[key] = fn()
        return out
    return [fn() for _, (_, fn) in ordered]

def camera_clamped_center(zoom, cx, cy, clampy=False):
    """Return the effective (cx, cy) after clamping to canvas bounds for the given zoom."""
    z = max(zoom, 1e-4)
    hw, hh = W / (2 * z), H / (2 * z)
    if hw < W / 2:
        cx = min(max(cx, hw), W - hw)
    else:
        cx = W / 2
    if clampy:
        cy = min(max(cy, hh), H - hh) if hh < H / 2 else H / 2
    return cx, cy

def handheld_offset(t, amp=1.0, seed=0.0):
    """Organic low-frequency handheld camera breathing: returns (dx, dy, drot_rad)."""
    if amp <= 0:
        return 0.0, 0.0, 0.0
    dx = (math.sin(t * 0.73 + seed) * 3.8 + math.sin(t * 1.91 + seed * 2.1) * 1.6 + math.cos(t * 3.17 + seed * 0.7) * 0.5) * amp
    dy = (math.cos(t * 0.61 + seed * 1.3) * 3.2 + math.sin(t * 1.67 + seed * 0.9) * 1.4 + math.sin(t * 2.83 + seed * 1.7) * 0.4) * amp
    drot = (math.sin(t * 0.53 + seed * 1.9) * 0.0022 + math.cos(t * 1.37 + seed) * 0.0009) * amp
    return dx, dy, drot

def handheld_camera(c, zoom, cx, cy, t, amp=1.0, clampy=False, seed=0.0):
    """Apply camera() plus subtle handheld breathing and micro-roll. Returns effective (cx, cy)."""
    dx, dy, drot = handheld_offset(t, amp=amp, seed=seed)
    ccx, ccy = camera_clamped_center(zoom, cx + dx / max(zoom, 1e-4), cy + dy / max(zoom, 1e-4), clampy=clampy)
    c.translate(W / 2, H / 2)
    if abs(drot) > 1e-6:
        c.rotate(drot)
    c.scale(zoom, zoom)
    c.translate(-ccx, -ccy)
    return ccx, ccy

def rain_splashes(c, t, y_min=860, y_max=1040, n=36, a=0.35, seed=13):
    """Expanding wet ripples and micro-droplet splashes where rain hits the ground."""
    r = rnd_for(seed)
    c.save()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(n):
        period = r.uniform(0.35, 0.85)
        ph = ((t + r.uniform(0, period)) % period) / period
        x = r.uniform(40, W - 40)
        y = r.uniform(y_min, y_max)
        persp = 0.55 + 0.65 * clamp((y - y_min) / max(y_max - y_min, 1.0))
        rad = (4.0 + 18.0 * ease_out(ph)) * persp
        alpha = a * (1.0 - ph) ** 1.4
        if alpha < 0.01:
            continue
        ell(c, x, y, rad, rad * 0.28)
        c.set_source_rgba(0.82, 0.87, 0.95, alpha)
        c.set_line_width(1.4 * persp)
        c.stroke()
        if ph < 0.35:
            up = math.sin(ph / 0.35 * math.pi) * 14.0 * persp
            c.move_to(x - 2 * persp, y); c.line_to(x - 4 * persp, y - up)
            c.move_to(x + 2 * persp, y); c.line_to(x + 4 * persp, y - up * 0.85)
            c.set_source_rgba(0.88, 0.92, 0.98, alpha * 1.2)
            c.set_line_width(1.2 * persp)
            c.stroke()
    c.restore()

def atmosphere_haze(c, y_top=180, y_bot=860, col=(0.55, 0.62, 0.72), a=0.16):
    """Soft aerial-perspective haze gradient separating background planes from foreground."""
    if a <= 0:
        return
    c.save()
    g = cairo.LinearGradient(0, y_top, 0, y_bot)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], a * 0.35)
    g.add_color_stop_rgba(0.65, col[0], col[1], col[2], a)
    g.add_color_stop_rgba(1, col[0], col[1], col[2], 0.0)
    c.rectangle(0, y_top, W, y_bot - y_top)
    c.set_source(g)
    c.fill()
    c.restore()

def film_halation(c, lights, k=0.22):
    """Subtle 35mm film halation: warm red-amber outer halo around bright light sources."""
    if k <= 0 or not lights:
        return
    c.save()
    c.set_operator(cairo.OPERATOR_ADD)
    for (x, y, r, col, lk) in lights:
        if lk < 0.45:
            continue
        hr = min(r * 0.45, 260.0)
        strength = k * lk
        g = cairo.RadialGradient(x, y, 0, x, y, hr)
        g.add_color_stop_rgba(0.0, min(1.0, col[0] * 1.05), col[1] * 0.82, col[2] * 0.55, 0.24 * strength)
        g.add_color_stop_rgba(0.4, min(1.0, col[0] * 1.0), col[1] * 0.45, col[2] * 0.25, 0.11 * strength)
        g.add_color_stop_rgba(1.0, col[0], 0.0, 0.0, 0.0)
        c.rectangle(x - hr, y - hr, 2 * hr, 2 * hr)
        c.set_source(g)
        c.fill()
    c.restore()

def transform_lights(lights, zoom, cx, cy, clampy=False):
    ccx, ccy = camera_clamped_center(zoom, cx, cy, clampy=clampy)
    return [((x - ccx) * zoom + W / 2, (y - ccy) * zoom + H / 2, r * zoom, col, k) for (x, y, r, col, k) in lights]

# ------------------------------------------------------------------ bruise overlay on the cheek (fight damage, 0..1)
_orig_head = engine3.toon_head
def _head_with_bruise(c, J, d, s, spec, ex, t):
    out = _orig_head(c, J, d, s, spec, ex, t)
    b = float(ex.get('bruise', 0.0) or 0.0)
    if b > 0.05:
        hx, hy = J['head']; tilt = J['head_ang'] * 0.6 + ex.get('tilt', 0)
        c.save(); c.translate(hx, hy); c.rotate(d * tilt)
        cx_, cy_ = d * 30 * s, 22 * s
        g = cairo.RadialGradient(cx_, cy_, 0, cx_, cy_, 20 * s)
        g.add_color_stop_rgba(0, 0.45, 0.16, 0.24, 0.42 * clamp(b)); g.add_color_stop_rgba(1, 0.45, 0.16, 0.24, 0)
        c.arc(cx_, cy_, 20 * s, 0, math.tau); c.set_source(g); c.fill()
        c.restore()
    return out
engine3.toon_head = _head_with_bruise
