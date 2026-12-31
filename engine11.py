"""engine11: hands that hold up in close shots (one silhouette, tapered three-joint fingers, thin lines between them) and a walk whose
arms swing from the shoulder with the elbow and wrist trailing. An arm that is gesturing or carrying something keeps doing so while walking."""
import math, cairo
from engine10 import *
import engine3, engine6, engine7

# ================================================================== hands
_BASE = [(16.5, -7.6, 7.6, 21), (18.5, -2.6, 7.8, 24), (17.8, 2.5, 7.4, 22), (15.0, 7.2, 6.4, 17)]      # x, y, width, length: index .. little
#            per finger (angle, bend at 1st joint, bend at 2nd)                                         thumb (angle, bend, length)
HANDS11 = {
    'relax': ([(0.02, 0.30, 0.30), (0.05, 0.36, 0.36), (0.10, 0.42, 0.40), (0.16, 0.46, 0.45)], (-0.42, 0.40, 1.0)),
    'open':  ([(-0.26, 0.05, 0.08), (-0.08, 0.05, 0.05), (0.09, 0.05, 0.05), (0.30, 0.05, 0.08)], (-1.05, 0.25, 1.05)),
    'palm':  ([(-0.34, -0.06, -0.12), (-0.18, -0.06, -0.12), (-0.03, -0.05, -0.10), (0.14, -0.04, -0.08)], (-1.15, 0.12, 1.05)),
    'pinch': ([(0.10, -0.50, -0.62), (0.12, 0.10, 0.16), (0.26, 0.16, 0.20), (0.44, 0.18, 0.24)], (-0.50, 0.42, 1.42)),
    'chop':  ([(-0.02, 0.03, 0.03), (0.0, 0.03, 0.03), (0.03, 0.03, 0.03), (0.07, 0.04, 0.04)], (-0.62, 0.40, 0.9)),
    'point': ([(-0.03, 0.02, 0.03), (0.25, 1.75, 1.0), (0.28, 1.8, 1.0), (0.30, 1.8, 1.0)], (-0.15, 0.55, 1.0)),
}
def _finger_pts(b, f):
    x, y, w, L = b; a, c1, c2 = f; out = [(x - 5, y * 0.92, w), (x, y, w)]
    for part, bend, k in ((0.42, 0.0, 0.98), (0.32, c1, 0.92), (0.26, c2, 0.78)):
        a += bend; x += math.cos(a) * L * part; y += math.sin(a) * L * part; out.append((x, y, w * k))
    return out
def _blob(c, pts, g):
    """rounded tapered chain through the joints."""
    for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 0.9))
        for i in range(n + 1): u = i / n; c.new_sub_path(); c.arc(lerp(x0, x1, u), lerp(y0, y1, u), lerp(w0, w1, u) / 2 + g, 0, math.tau)
def _palm(c, g):
    c.new_sub_path(); c.move_to(-3, -7.8 - g); c.curve_to(2, -9 - g, 9, -12.6 - g, 17, -11.6 - g); c.curve_to(22 + g, -10.5 - g, 22.5 + g, 9 + g, 15, 10.6 + g)
    c.curve_to(8, 11.8 + g, 1, 8.8 + g, -3, 8.0 + g); c.close_path()
_LINE = 1.15
def _paint(c, col): c.set_source_rgba(*col[:3], 1); c.fill()
def hand11(c, wrist, elbow, d, s, kind, col):
    if kind == 'pocket': return _hand6(c, wrist, elbow, d, s, kind, col)
    if engine3.PROP_HOOK.get('gloves'): col = engine3.PROP_HOOK['gloves']
    ang = math.atan2(wrist[1] - elbow[1], wrist[0] - elbow[0]); ol = OW * 0.82 * min(1.0, 2.2 / max(s, .01)); dk = shade(col, 0.86); glove = bool(engine3.PROP_HOOK.get('gloves'))
    c.save(); c.translate(*wrist); c.rotate(ang); c.scale(s, s * d); c.new_path(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
    line = (*INK[:3], 1) if not glove else (*shade(col, 0.45)[:3], 1)
    if kind == 'fist':
        fs = [[(6, -7.4 + 5.6 * i, 7.0), (20.5 - 1.0 * abs(i - 1.2), -7.4 + 5.6 * i, 7.4 - 0.6 * (i == 3))] for i in range(4)]; th = [(3, -7, 8.6), (10, -10.2, 8), (18, -3.4, 6.8)]
        _palm(c, ol - 1); _paint(c, INK)
        for q in fs + [th]: _blob(c, q, ol)
        _paint(c, INK); _palm(c, -1); _paint(c, col)
        for i, q in reversed(list(enumerate(fs))): _blob(c, q, _LINE * 0.6); _paint(c, line); _blob(c, q, -0.3); _paint(c, col if i < 2 else shade(col, 0.93))
        c.save(); _palm(c, -0.2); c.clip(); c.rectangle(-6, -13, 13, 26); _paint(c, col); c.restore()
        _blob(c, th, _LINE); _paint(c, line); _blob(c, th, 0); _paint(c, col); ell(c, 3, -5.2, 5, 4.4); _paint(c, col)
        c.restore(); return
    fg, (ta, tb, tl) = HANDS11.get(kind, HANDS11['relax'])
    F = [_finger_pts(b, f) for b, f in zip(_BASE, fg)]
    x, y = 5.0, -7.0; T = [(x - 2, y + 3, 9.5), (x, y, 9.2)]
    for part, bend, w in ((10.5, 0.0, 8.2), (8.0, tb, 6.4)): ta += bend; x += math.cos(ta) * part * tl; y += math.sin(ta) * part * tl; T.append((x, y, w))
    for q in F + [T]: _blob(c, q, ol)                      # one outline around everything ...
    _palm(c, ol); _paint(c, INK)
    order = (3, 2, 1, 0) if kind != 'point' else (0, 3, 2, 1)
    for i in order:                                        # ... and only thin lines between the fingers
        _blob(c, F[i], _LINE); _paint(c, line); _blob(c, F[i], 0); _paint(c, col if i < 2 else (shade(col, 0.95) if i == 2 else shade(col, 0.88)))
    if kind == 'point': ell(c, 23.5, 1.5, 4.5, 5); _paint(c, col)
    _palm(c, 0); _paint(c, col)
    c.save(); _palm(c, 0); c.clip(); c.move_to(-8, 5.5); c.curve_to(4, 5, 12, 8, 24, 5.5); c.line_to(24, 16); c.line_to(-8, 16); c.close_path(); fill(c, (*SHADOW[:3], SHADOW[3] * 0.55)); c.restore()
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(1.1); c.set_source_rgba(*line[:3], 0.6)
    if kind not in ('palm', 'open'):                       # knuckles on the back of the hand, a crease in an open palm
        for bx, by, _, _ in _BASE[:3]: c.move_to(bx - 1.6, by + 1.6); c.line_to(bx - 0.4, by - 1.2)
    else: c.move_to(7, -6.5); c.curve_to(10, -1, 9, 4, 4, 7)
    c.stroke()
    _blob(c, T, _LINE); _paint(c, line); _blob(c, T, 0); _paint(c, col)
    c.save(); _palm(c, -0.4); c.clip(); ell(c, 3.4, -4.4, 6.4, 5.4); _paint(c, col); c.restore()
    if not glove and kind not in ('palm', 'open') and abs(c.user_to_device_distance(1, 0)[0]) + abs(c.user_to_device_distance(1, 0)[1]) > 1.5:
        for q in ([T] if kind != 'point' else [T, F[0]]):  # nails only show when the camera is near
            (x0, y0, _), (x1, y1, w) = q[-2:]; a = math.atan2(y1 - y0, x1 - x0); c.save(); c.translate(x1 + math.cos(a) * 0.6, y1 + math.sin(a) * 0.6); c.rotate(a)
            ell(c, 0, -0.4, 2.3, 1.7); c.set_source_rgba(*[min(1, v * 1.08 + 0.05) for v in col[:3]], 1); c.fill_preserve(); c.set_source_rgba(*INK[:3], 0.4); c.set_line_width(0.6); c.stroke(); c.restore()
    c.restore()
_hand6 = engine6.toon_hand6
engine3.toon_hand = hand11; toon_hand = hand11

# ================================================================== walking arms
_walk3 = engine3.walk3
def walk11(ph, stride=1.0):
    """legs as before; arms swing opposite to the legs, further forward than back, the elbow opens behind and folds in front, the hand drags."""
    p = _walk3(ph, stride); k = 0.45 + 0.55 * stride
    for side, q in (('n', ph), ('f', ph + math.pi)):
        sw = -math.sin(q - 0.12); late = -math.sin(q - 0.55); later = -math.sin(q - 1.0)
        p['ua_' + side] = (0.06 + 0.40 * sw) * k
        p['la_' + side] = 0.16 + (0.30 * (0.5 + 0.5 * late) ** 1.4 + 0.05) * k
        p['wr_' + side] = -0.22 * (later - late) * k * 2.0 + 0.06
    p['torso'] = p['torso'] + 0.012 * math.sin(ph) * stride
    return p
engine6.walk3 = walk11
def walker11(c, who, x, ground, d, s, t, move=1.0, rest=None, stride=1.0, **ex):
    rest = engine6.P(rest or 'stand')
    if move <= 0.001: return toon_figure(c, who, x, ground, d, s, rest, t=t, **ex)
    k = ease_io(move); wp, xr = planted_x(who, x, d, s, stride); pose = blend({**{'wr_n': 0.0, 'wr_f': 0.0}, **rest}, wp, k)
    for side in 'nf':                                      # a raised forearm (gesture, notebook, pipe) stays up, bobbing a little with the steps
        hold = ease_io(clamp((rest['la_' + side] - 0.45) / 0.4))
        if hold > 0:
            for j in ('ua_', 'la_', 'wr_'): pose[j + side] = lerp(pose[j + side], rest.get(j + side, 0.0) + (0.10 * (wp[j + side] - 0.06) if j == 'ua_' else 0.0), hold)
    return toon_figure(c, who, lerp(x, xr, k), ground, d, s, pose, t=t, **ex)
