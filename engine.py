"""Noir animation engine v2 — rigged characters, lighting, atmosphere."""
import math, random, cairo
import numpy as np

W, H, FPS = 1920, 1080, 30
BAR = 138                      # letterbox bar height (2.39:1)

# ------------------------------------------------------------------ math helpers
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def seg(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def ease_io(t): t = clamp(t); return t * t * (3 - 2 * t)
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_in(t): t = clamp(t); return t ** 3
def hexc(h, a=1.0):
    h = h.lstrip('#'); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)
def mix(c1, c2, k): return tuple(lerp(a, b, k) for a, b in zip(c1, c2))
def shade(col, f): return (col[0] * f, col[1] * f, col[2] * f, col[3] if len(col) > 3 else 1)

def fill(c, col): c.set_source_rgba(*col); c.fill()
def stroke(c, col, w):
    c.set_source_rgba(*col); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
def ell(c, x, y, rx, ry, rot=0.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(max(rx, 0.01), max(ry, 0.01)); c.new_sub_path(); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
def rrect(c, x, y, w, h, r):
    r = max(0.1, min(r, w / 2, h / 2))
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); c.close_path()
def poly(c, pts):
    c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.close_path()
def text(c, s, x, y, size, col, face="Crimson Text", bold=False, align='c', spacing=0):
    c.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    if spacing:
        widths = [c.text_extents(ch).x_advance + spacing for ch in s]; tw = sum(widths) - spacing
        xx = x - tw / 2 if align == 'c' else x
        for ch, w_ in zip(s, widths):
            c.move_to(xx, y); c.set_source_rgba(*col); c.show_text(ch); xx += w_
        return
    e = c.text_extents(s)
    tx = x - e.x_advance / 2 if align == 'c' else (x - e.x_advance if align == 'r' else x)
    c.move_to(tx, y); c.set_source_rgba(*col); c.show_text(s)

def camera(c, zoom, cx, cy, clampy=False):
    hw, hh = W / (2 * zoom), H / (2 * zoom)
    cx = min(max(cx, hw), W - hw)
    if clampy: cy = min(max(cy, hh), H - hh)
    c.translate(W / 2, H / 2); c.scale(zoom, zoom); c.translate(-cx, -cy)

# ------------------------------------------------------------------ rig
DIMS = dict(thigh=122, shin=120, torso=180, neck=10, uarm=100, farm=96, head_rx=35, head_ry=44)

POSES = {
    'stand':  dict(torso=0.03, neck=0.0, ua_n=0.10, la_n=0.15, ua_f=-0.08, la_f=0.15, th_n=0.04, sh_n=-0.02, th_f=-0.04, sh_f=-0.02),
    'pockets': dict(torso=0.02, neck=0.0, ua_n=-0.12, la_n=0.75, ua_f=-0.25, la_f=0.75, th_n=0.04, sh_n=-0.02, th_f=-0.05, sh_f=-0.02),
    'crouch': dict(torso=0.32, neck=0.15, ua_n=0.35, la_n=0.6, ua_f=0.1, la_f=0.9, th_n=1.35, sh_n=-1.65, th_f=0.12, sh_f=-1.68),
    'crouch_reach': dict(torso=0.75, neck=-0.2, ua_n=-0.35, la_n=0.05, ua_f=-0.55, la_f=0.6, th_n=1.35, sh_n=-1.65, th_f=0.12, sh_f=-1.68),
    'crouch_look': dict(torso=0.25, neck=-0.1, ua_n=0.6, la_n=2.1, ua_f=0.1, la_f=0.9, th_n=1.35, sh_n=-1.65, th_f=0.12, sh_f=-1.68),
    'salute': dict(torso=0.0, neck=0.0, ua_n=-0.05, la_n=0.05, ua_f=-0.05, la_f=0.05, th_n=0.02, sh_n=0, th_f=-0.02, sh_f=0),
    'point': dict(torso=0.02, neck=0.05, ua_n=1.45, la_n=0.05, ua_f=-0.08, la_f=0.15, th_n=0.05, sh_n=-0.02, th_f=-0.05, sh_f=-0.02),
}

def walk_pose(ph, stride=1.0):
    s = math.sin(ph); c2 = math.cos(ph)
    return dict(torso=0.07, neck=-0.03,
                ua_n=-0.38 * s * stride, la_n=0.25 + 0.15 * max(0, -s),
                ua_f=0.38 * s * stride, la_f=0.25 + 0.15 * max(0, s),
                th_n=0.36 * s * stride, sh_n=-0.08 - 0.85 * max(0, c2) * stride,
                th_f=-0.36 * s * stride, sh_f=-0.08 - 0.85 * max(0, -c2) * stride)

def blend(p1, p2, k):
    return {key: lerp(p1.get(key, 0), p2.get(key, 0), k) for key in set(p1) | set(p2)}

def fk(x, ground, d, pose, s):
    """forward kinematics. returns joint dict (screen coords)."""
    D = {k: v * s for k, v in DIMS.items()}
    def go(p, ang, L, up=False):
        return (p[0] + d * math.sin(ang) * L, p[1] + (-math.cos(ang) if up else math.cos(ang)) * L)
    hip = (x, 0.0)
    J = {'hip': hip}
    for side in ('n', 'f'):
        th = pose['th_' + side]; sh = pose['sh_' + side]
        knee = go(hip, th, D['thigh']); ank = go(knee, th + sh, D['shin'])
        J['knee_' + side] = knee; J['ank_' + side] = ank
    low = max(J['ank_n'][1], J['ank_f'][1]) + 10 * s
    dy = ground - low
    for k in list(J): J[k] = (J[k][0], J[k][1] + dy)
    hip = J['hip']
    ta = pose['torso']
    neck = go(hip, ta, D['torso'], up=True); J['neck'] = neck
    sh_pt = go(neck, ta, 22 * s, up=False)
    J['shoulder'] = sh_pt
    for side in ('n', 'f'):
        ua = ta + pose['ua_' + side]; la = ua + pose['la_' + side]
        elb = go(sh_pt, ua, D['uarm']); hand = go(elb, la, D['farm'])
        J['elb_' + side] = elb; J['hand_' + side] = hand
    ha = ta + pose.get('neck', 0)
    hc = go(neck, ha, D['neck'] + D['head_ry'] * 0.9, up=True)
    J['head'] = hc; J['head_ang'] = ha
    return J

CAST = {
    'jake':  dict(skin='e8c4a6', hair='2a1e18', coat='6f6a5e', coat2='565246', trousers='2e2d33', shoes='1c1a1a', scarf='7a1f24',
                  hat='fedora', hatcol='1f1d22', band='5a1418', brow='2a1e18', jaw=1.0),
    'david': dict(skin='dcb594', hair='6b4a33', coat='5a4634', coat2='46362a', trousers='3a3a40', shoes='241c18', scarf=None,
                  hat='cap', hatcol='4a4a3e', brow='5a3d28', mustache=True, jaw=1.15, build=1.12),
    'bobby': dict(skin='e2bc9c', hair='3b2a20', coat='1d2333', coat2='161b28', trousers='1d2333', shoes='111111', scarf=None,
                  hat='helmet', hatcol='161b28', brow='3b2a20', buttons='c9b26a', jaw=1.05, build=1.05),
    'rollins': dict(skin='efcfb6', hair='6a3a2a', coat='2b3148', coat2='222740', trousers='2b3148', shoes='151515', scarf=None,
                    hat='womens', hatcol='222740', brow='5a3020', jaw=0.92, build=0.92, female=True),
}

def limb(c, a, b, w, col):
    c.move_to(*a); c.line_to(*b); stroke(c, col, w)

def draw_head(c, J, d, s, spec, ex, t):
    hx, hy = J['head']; ang = J['head_ang']
    skin = hexc(spec['skin']); rx, ry = DIMS['head_rx'] * s * spec.get('jaw', 1) ** 0.3, DIMS['head_ry'] * s
    c.save(); c.translate(hx, hy); c.rotate(d * ang * 0.35); c.scale(d, 1)
    # neck
    rrect(c, -11 * s, ry * 0.5, 22 * s, 30 * s, 8 * s); fill(c, shade(skin, 0.85))
    # hair back
    if spec.get('female'):
        ell(c, -10 * s, 6 * s, rx * 1.05, ry * 1.05); fill(c, hexc(spec['hair']))
    # head shape (slightly squarer jaw)
    c.move_to(-rx, -ry * 0.2)
    c.curve_to(-rx, -ry * 1.05, rx, -ry * 1.05, rx * 1.02, -ry * 0.2)
    c.curve_to(rx * 1.05, ry * 0.45, rx * 0.55 * spec.get('jaw', 1), ry * 1.0, 0, ry * 1.0)
    c.curve_to(-rx * 0.55 * spec.get('jaw', 1), ry * 1.0, -rx * 0.95, ry * 0.4, -rx, -ry * 0.2); c.close_path()
    head_path = c.copy_path()
    c.save(); c.clip_preserve(); fill(c, skin)
    # back-side shading
    c.rectangle(-rx * 1.2, -ry * 1.2, rx * 0.75, ry * 2.4); fill(c, (0, 0, 0, 0.16))
    c.restore()
    # ear
    ell(c, -rx * 0.55, 2 * s, 6 * s, 9 * s); fill(c, shade(skin, 0.85))
    # nose
    poly(c, [(rx * 0.62, -6 * s), (rx * 1.12, 10 * s), (rx * 0.68, 13 * s)]); fill(c, shade(skin, 0.9))
    # eyes
    blink = ((t + ex.get('blink_ph', 0)) % 4.1) < 0.12
    eo = 0.12 if blink else ex.get('eye', 1.0)
    look = ex.get('look', 0.0)
    for ex_, sz in ((rx * 0.42, 1.0), (-rx * 0.12, 0.8)):
        ell(c, ex_ + look * 2 * s, -4 * s, 4.2 * s * sz, max(0.6, 4.6 * s * sz * eo)); fill(c, hexc('1a1410'))
        if eo > 0.5:
            ell(c, ex_ + look * 2 * s + 1.4 * s, -5.6 * s, 1.3 * s, 1.3 * s); fill(c, (1, 1, 1, 0.8))
    # brows
    bl = ex.get('brow', 0.0)
    for ex_, sz in ((rx * 0.42, 1.0), (-rx * 0.12, 0.8)):
        c.move_to(ex_ - 7 * s * sz, -13 * s - bl * 3 * s + (2 * s if ex_ > 0 and bl < 0 else 0)); c.line_to(ex_ + 7 * s * sz, -14 * s - bl * 3 * s)
        stroke(c, hexc(spec['brow']), 3.2 * s)
    # mouth
    talk = ex.get('talk', 0.0)
    mx = rx * 0.35
    if talk > 0.08:
        ell(c, mx, 21 * s, 6 * s, (1.5 + 5 * talk) * s); fill(c, hexc('3a1a16'))
    else:
        mood = ex.get('mouth', 0.0)
        c.move_to(mx - 9 * s, 20 * s + mood * 2 * s); c.curve_to(mx - 3 * s, 21 * s - mood * 2 * s, mx + 3 * s, 21 * s - mood * 2 * s, mx + 8 * s, 19 * s)
        stroke(c, shade(skin, 0.55), 2.4 * s)
    if spec.get('mustache'):
        c.move_to(mx - 12 * s, 15 * s); c.curve_to(mx - 4 * s, 11 * s, mx + 6 * s, 11 * s, mx + 13 * s, 16 * s); stroke(c, hexc(spec['hair']), 5 * s)
    # hair (front)
    hair = hexc(spec['hair'])
    c.move_to(-rx * 1.02, -ry * 0.15); c.curve_to(-rx * 1.0, -ry * 1.1, rx * 0.9, -ry * 1.15, rx * 0.95, -ry * 0.45)
    c.curve_to(rx * 0.4, -ry * 0.62, -rx * 0.2, -ry * 0.55, -rx * 0.55, -ry * 0.1); c.close_path(); fill(c, hair)
    # hats
    hat = spec.get('hat'); hc = hexc(spec.get('hatcol', '222222'))
    if hat == 'fedora':
        c.save(); c.new_path(); c.append_path(head_path); c.clip()
        g = cairo.LinearGradient(0, -ry * 0.62, 0, 4 * s); g.add_color_stop_rgba(0, 0, 0, 0, 0.6 * ex.get('brimshade', 1)); g.add_color_stop_rgba(1, 0, 0, 0, 0)
        c.rectangle(-rx * 1.3, -ry * 0.62, rx * 2.6, ry * 0.7); c.set_source(g); c.fill(); c.restore()
    if hat == 'fedora':
        ell(c, 4 * s, -ry * 0.62, rx * 1.75, 7 * s); fill(c, hc)
        c.move_to(-rx * 0.95, -ry * 0.6); c.curve_to(-rx * 1.0, -ry * 1.55, rx * 1.0, -ry * 1.6, rx * 1.0, -ry * 0.6); c.close_path(); fill(c, hc)
        c.move_to(-rx * 0.3, -ry * 1.4); c.curve_to(0, -ry * 1.22, rx * 0.2, -ry * 1.22, rx * 0.45, -ry * 1.4); stroke(c, shade(hc, 0.6), 3 * s)
        c.rectangle(-rx * 0.97, -ry * 0.82, rx * 1.97, 7 * s); fill(c, hexc(spec.get('band', '111111')))

    elif hat == 'cap':
        c.move_to(-rx * 1.05, -ry * 0.5); c.curve_to(-rx * 1.0, -ry * 1.3, rx * 1.1, -ry * 1.25, rx * 1.05, -ry * 0.55); c.close_path(); fill(c, hc)
        ell(c, rx * 0.85, -ry * 0.55, rx * 0.65, 6 * s, 0.1); fill(c, shade(hc, 0.8))
    elif hat == 'helmet':
        c.move_to(-rx * 1.0, -ry * 0.45); c.curve_to(-rx * 1.05, -ry * 2.1, rx * 1.05, -ry * 2.1, rx * 1.0, -ry * 0.45); c.close_path(); fill(c, hc)
        ell(c, 0, -ry * 0.45, rx * 1.15, 6 * s); fill(c, shade(hc, 0.8))
        ell(c, 0, -ry * 1.75, 5 * s, 5 * s); fill(c, hexc('c9b26a'))
        star = [(0, -ry * 1.25)]; ell(c, 0, -ry * 1.15, 8 * s, 9 * s); fill(c, hexc('c9b26a'))
    elif hat == 'womens':
        c.move_to(-rx * 0.9, -ry * 0.75); c.curve_to(-rx * 0.6, -ry * 1.35, rx * 0.8, -ry * 1.35, rx * 1.0, -ry * 0.8); c.close_path(); fill(c, hc)
        ell(c, rx * 0.1, -ry * 0.8, rx * 1.2, 5 * s, -0.08); fill(c, hc)
    c.restore()

def draw_figure(c, who, x, ground, d=1, s=1.0, pose=None, t=0.0, **ex):
    spec = CAST[who]
    pose = pose or POSES['stand']
    b = spec.get('build', 1.0)
    J = fk(x, ground, d, pose, s)
    coat, coat2 = hexc(spec['coat']), hexc(spec['coat2'])
    trou, shoe = hexc(spec['trousers']), hexc(spec['shoes'])
    lw = 30 * s * b
    # far arm
    limb(c, J['shoulder'], J['elb_f'], lw * 0.95, shade(coat2, 0.85)); limb(c, J['elb_f'], J['hand_f'], lw * 0.85, shade(coat2, 0.85))
    ell(c, J['hand_f'][0], J['hand_f'][1], 10 * s, 11 * s); fill(c, shade(hexc(spec['skin']), 0.7))
    # legs (far, near)
    for side, f in (('f', 0.75), ('n', 1.0)):
        limb(c, J['hip'], J['knee_' + side], 30 * s * b, shade(trou, f)); limb(c, J['knee_' + side], J['ank_' + side], 26 * s * b, shade(trou, f))
        ax, ay = J['ank_' + side]
        ell(c, ax + d * 12 * s, ay + 4 * s, 22 * s, 9 * s); fill(c, shade(shoe, f))
    # coat torso + skirt
    hip = J['hip']; neck = J['neck']; sh = J['shoulder']
    ta = pose['torso']
    perp = (math.cos(ta), d * math.sin(ta))  # perpendicular to torso axis (approx)
    wsh, whip = 40 * s * b, 34 * s * b
    p_sl = (sh[0] - perp[0] * wsh, sh[1] - perp[1] * wsh); p_sr = (sh[0] + perp[0] * wsh, sh[1] + perp[1] * wsh)
    p_hl = (hip[0] - perp[0] * whip, hip[1] - perp[1] * whip - 8 * s); p_hr = (hip[0] + perp[0] * whip, hip[1] + perp[1] * whip - 8 * s)
    kn, kf = J['knee_n'], J['knee_f']
    if who != 'bobby' or True:
        skirt_len = 0.75
        bx = lerp(hip[0], (kn[0] + kf[0]) / 2, skirt_len); by = lerp(hip[1], max(kn[1], kf[1]), skirt_len) + 18 * s
        flare = 46 * s * b
        sk = [p_hl, p_hr, (bx + flare, by), (bx - flare, by)]
        if spec.get('female'): sk = [p_hl, p_hr, (bx + flare * 1.05, by + 10 * s), (bx - flare * 1.05, by + 10 * s)]
        poly(c, sk); fill(c, coat2)
    poly(c, [p_sl, p_sr, p_hr, p_hl]); fill(c, coat)
    c.save(); poly(c, [p_sl, p_sr, p_hr, p_hl]); c.clip()
    # shading on back half
    poly(c, [p_sl, (sh[0] - perp[0] * wsh * 0.2, sh[1]), (hip[0] - perp[0] * whip * 0.2, hip[1]), p_hl]) if d > 0 else poly(c, [p_sr, (sh[0] + perp[0] * wsh * 0.2, sh[1]), (hip[0] + perp[0] * whip * 0.2, hip[1]), p_hr])
    fill(c, (0, 0, 0, 0.18))
    c.restore()
    # lapels / belt / buttons
    lap = shade(coat, 0.78)
    c.move_to(neck[0] - 12 * s, neck[1] + 6 * s); c.line_to(lerp(neck[0], hip[0], 0.45) + d * 6 * s, lerp(neck[1], hip[1], 0.45)); stroke(c, lap, 5 * s)
    c.move_to(neck[0] + 14 * s, neck[1] + 6 * s); c.line_to(lerp(neck[0], hip[0], 0.45) + d * 10 * s, lerp(neck[1], hip[1], 0.45)); stroke(c, lap, 5 * s)
    by_ = lerp(neck[1], hip[1], 0.82); bx_ = lerp(neck[0], hip[0], 0.82)
    if who in ('jake',):
        c.move_to(p_hl[0] + (bx_ - hip[0]), by_); c.line_to(p_hr[0] + (bx_ - hip[0]), by_); stroke(c, shade(coat, 0.6), 9 * s)
        c.rectangle(bx_ + d * 4 * s - 7 * s, by_ - 7 * s, 14 * s, 14 * s); stroke(c, hexc('8a7a50'), 2.5 * s)
    if spec.get('buttons'):
        for k in range(5):
            yy = lerp(neck[1] + 20 * s, hip[1] - 10 * s, k / 4); xx = lerp(neck[0], hip[0], k / 4) + d * 8 * s
            ell(c, xx, yy, 3.5 * s, 3.5 * s); fill(c, hexc(spec['buttons']))
    if spec.get('scarf'):
        sc = hexc(spec['scarf'])
        ell(c, neck[0] + d * 2 * s, neck[1] + 4 * s, 22 * s, 10 * s); fill(c, sc)
        c.move_to(neck[0] + d * 10 * s, neck[1] + 8 * s); c.line_to(neck[0] + d * 16 * s, neck[1] + 70 * s); stroke(c, sc, 14 * s)
    # near arm
    limb(c, J['shoulder'], J['elb_n'], lw, coat); limb(c, J['elb_n'], J['hand_n'], lw * 0.9, coat)
    c.move_to(J['elb_n'][0], J['elb_n'][1]); c.line_to(J['hand_n'][0], J['hand_n'][1]); stroke(c, (1, 1, 1, 0.05), lw * 0.3)
    glove = ex.get('glove', who == 'jake')
    ell(c, J['hand_n'][0], J['hand_n'][1], 11 * s, 12 * s); fill(c, hexc('2a2422') if glove else hexc(spec['skin']))
    draw_head(c, J, d, s, spec, ex, t)
    return J

# ------------------------------------------------------------------ world: London street
def rnd_for(seed): return random.Random(seed)

def london_street(c, t, lamp_x=1240, rubble=True, bigben=True):
    # sky
    g = cairo.LinearGradient(0, 0, 0, 760); g.add_color_stop_rgba(0, *hexc('1b2230')); g.add_color_stop_rgba(1, *hexc('3a4352'))
    c.rectangle(0, 0, W, 780); c.set_source(g); c.fill()
    # far skyline
    r = rnd_for(4); x = -40
    far = hexc('2a313d')
    while x < W:
        w = r.uniform(80, 170); h = r.uniform(120, 260)
        c.rectangle(x, 640 - h, w, h + 20); fill(c, far)
        for k in range(r.randint(1, 3)):
            c.rectangle(x + r.uniform(10, w - 20), 640 - h - r.uniform(15, 35), 10, 40); fill(c, far)
        x += w
    if bigben:
        bx = 1560
        c.rectangle(bx - 38, 230, 76, 420); fill(c, hexc('262c38'))
        poly(c, [(bx - 44, 230), (bx + 44, 230), (bx, 120)]); fill(c, hexc('262c38'))
        c.rectangle(bx - 3, 60, 6, 70); fill(c, hexc('262c38'))
        ell(c, bx, 300, 26, 26); fill(c, hexc('c9b98a', 0.55))
        c.move_to(bx, 300); c.line_to(bx, 284); stroke(c, hexc('262c38'), 3); c.move_to(bx, 300); c.line_to(bx + 11, 304); stroke(c, hexc('262c38'), 3)
    fog_band(c, t, 470, 260, 0.55, hexc('5b6573'), speed=8)
    # terraced houses (mid)
    r = rnd_for(9); x = -20
    bricks = ['5a3b30', '4f3a33', '603f2e', '4a3830']
    i = 0
    while x < W + 100:
        w = r.uniform(240, 320)
        if rubble and 600 < x < 900:
            # bombed gap
            c.rectangle(x, 470, 26, 290); fill(c, hexc('4a3830')); c.rectangle(x + w - 30, 520, 30, 240); fill(c, hexc('4a3830'))
            poly(c, [(x, 760), (x + 30, 690), (x + 80, 700), (x + 130, 660), (x + 190, 690), (x + w, 720), (x + w, 760)]); fill(c, hexc('3a302b'))
            for k in range(14):
                rx = x + r.uniform(0, w); ry = r.uniform(690, 760)
                poly(c, [(rx, ry), (rx + r.uniform(10, 30), ry - r.uniform(5, 20)), (rx + r.uniform(20, 40), ry)]); fill(c, hexc(r.choice(['4a3c35', '5a4a40', '3a2f2a'])))
            x += w; i += 1; continue
        top = r.uniform(300, 360)
        col = hexc(bricks[i % 4])
        c.rectangle(x, top, w, 760 - top); fill(c, col)
        for yy in range(int(top), 760, 14):
            c.move_to(x, yy); c.line_to(x + w, yy); stroke(c, shade(col, 0.85), 1.2)
        c.rectangle(x - 6, top - 14, w + 12, 16); fill(c, hexc('3a3230'))
        for k in range(2):
            c.rectangle(x + w * (0.2 + 0.45 * k), top - 50, 22, 40); fill(c, hexc('3a3230'))
        for row in range(2):
            for k in range(2):
                wx = x + w * (0.15 + 0.45 * k); wy = top + 40 + row * 150
                lit = r.random() < 0.3
                c.rectangle(wx - 6, wy - 6, w * 0.3 + 12, 100 + 12); fill(c, hexc('2a2422'))
                c.rectangle(wx, wy, w * 0.3, 100); fill(c, hexc('e8b46a') if lit else hexc('1a1e26'))
                if lit:
                    c.move_to(wx + w * 0.15, wy); c.line_to(wx + w * 0.15, wy + 100); stroke(c, hexc('2a2422'), 4)
        # door
        dx = x + w * 0.42
        c.rectangle(dx, 640, 60, 120); fill(c, hexc('1e1a1a'))
        c.rectangle(dx - 10, 755, 80, 10); fill(c, hexc('4a4440'))
        x += w; i += 1
    # pavement + street
    c.rectangle(0, 760, W, 40); fill(c, hexc('3e3e44'))
    c.rectangle(0, 798, W, 8); fill(c, hexc('55555c'))
    g = cairo.LinearGradient(0, 806, 0, H + 300); g.add_color_stop_rgba(0, *hexc('2c2d33')); g.add_color_stop_rgba(1, *hexc('1e1f24'))
    c.rectangle(0, 806, W, H + 300 - 806); c.set_source(g); c.fill()
    r = rnd_for(2)
    y = 812; row = 0
    while y < H + 300:
        hgt = 8 + (y - 806) * 0.06; wst = 30 + (y - 806) * 0.25
        off = (row % 2) * wst / 2
        xx = -off
        while xx < W:
            rrect(c, xx + 2, y, wst - 4, hgt - 2, hgt * 0.3); fill(c, hexc('34353c') if r.random() > 0.4 else hexc('2f3036'))
            xx += wst
        y += hgt; row += 1
    gas_lamp(c, lamp_x, 800)

def gas_lamp(c, x, base):
    c.rectangle(x - 6, base - 360, 12, 360); fill(c, hexc('16171a'))
    c.rectangle(x - 14, base - 20, 28, 20); fill(c, hexc('16171a'))
    c.move_to(x, base - 360); c.line_to(x + 30, base - 380); stroke(c, hexc('16171a'), 6)
    poly(c, [(x - 22, base - 420), (x + 22, base - 420), (x + 16, base - 360), (x - 16, base - 360)]); fill(c, hexc('f5d58a'))
    poly(c, [(x - 28, base - 420), (x + 28, base - 420), (x, base - 445)]); fill(c, hexc('16171a'))
    c.rectangle(x - 18, base - 362, 36, 6); fill(c, hexc('16171a'))
LAMP_POS = lambda x: (x, 800 - 390)

def fog_band(c, t, y, h, a, col, speed=10, seed=1):
    r = rnd_for(seed)
    for i in range(9):
        x = (r.uniform(0, W + 600) + t * speed * r.uniform(0.6, 1.4)) % (W + 600) - 300
        rx = r.uniform(250, 450); yy = y + r.uniform(-h * 0.3, h * 0.3)
        g = cairo.RadialGradient(x, yy, 10, x, yy, rx)
        g.add_color_stop_rgba(0, col[0], col[1], col[2], a); g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        c.save(); c.translate(0, 0); c.rectangle(x - rx, yy - rx, 2 * rx, 2 * rx); c.set_source(g); c.fill(); c.restore()

def sheet_body(c, x, y, s=1.0):
    c.move_to(x - 150 * s, y)
    c.curve_to(x - 140 * s, y - 40 * s, x - 90 * s, y - 52 * s, x - 60 * s, y - 40 * s)
    c.curve_to(x - 20 * s, y - 30 * s, x + 30 * s, y - 46 * s, x + 80 * s, y - 38 * s)
    c.curve_to(x + 130 * s, y - 30 * s, x + 150 * s, y - 15 * s, x + 160 * s, y)
    c.close_path(); fill(c, hexc('b9b6ae'))
    for k in range(4):
        xx = x - 80 * s + k * 50 * s
        c.move_to(xx, y - 30 * s); c.curve_to(xx + 10 * s, y - 15 * s, xx + 5 * s, y - 5 * s, xx + 15 * s, y); stroke(c, hexc('8f8c85'), 2.5 * s)
    # shoe sticking out
    ell(c, x + 168 * s, y - 8 * s, 16 * s, 9 * s); fill(c, hexc('1c1a1a'))

def sovereign(c, x, y, s=1.0, glint=0.0, rot=0.0):
    c.save(); c.translate(x, y); c.rotate(rot)
    ell(c, 0, 0, 13 * s, 13 * s); fill(c, hexc('d4a43a'))
    ell(c, 0, 0, 10 * s, 10 * s); stroke(c, hexc('a87a22'), 1.5 * s)
    ell(c, -2 * s, -1 * s, 5 * s, 6 * s); fill(c, hexc('b8892c'))
    c.restore()
    if glint > 0:
        for a in (0, math.pi / 2):
            c.save(); c.translate(x + 5 * s, y - 5 * s); c.rotate(a + 0.3)
            poly(c, [(-30 * s * glint, 0), (0, -2.5 * s), (30 * s * glint, 0), (0, 2.5 * s)]); fill(c, (1, 0.95, 0.75, 0.9 * glint)); c.restore()

# ------------------------------------------------------------------ lighting & post
def lightmap(lights, ambient=(0.2, 0.22, 0.32)):
    L = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); lc = cairo.Context(L)
    lc.set_source_rgb(*ambient); lc.paint()
    lc.set_operator(cairo.OPERATOR_ADD)
    for (x, y, r, col, k) in lights:
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, col[0] * k, col[1] * k, col[2] * k, 1)
        g.add_color_stop_rgba(0.35, col[0] * k * 0.55, col[1] * k * 0.55, col[2] * k * 0.55, 1)
        g.add_color_stop_rgba(1, 0, 0, 0, 1)
        lc.rectangle(x - r, y - r, 2 * r, 2 * r); lc.set_source(g); lc.fill()
    return L

def apply_light(c, L):
    c.save(); c.set_operator(cairo.OPERATOR_MULTIPLY); c.set_source_surface(L, 0, 0); c.paint(); c.restore()

def bloom(c, x, y, r, col, k):
    c.save(); c.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *col[:3], 0.55 * k); g.add_color_stop_rgba(0.3, *col[:3], 0.18 * k); g.add_color_stop_rgba(1, *col[:3], 0)
    c.rectangle(x - r, y - r, 2 * r, 2 * r); c.set_source(g); c.fill(); c.restore()

_RAIN = [(random.Random(7).uniform(0, 1), ) for _ in range(1)]
def rain(c, t, lights, n=260, a=0.35, wind=-0.18, seed=5):
    r = rnd_for(seed)
    for i in range(n):
        x0 = r.uniform(-100, W + 100); sp = r.uniform(1500, 2100); ln = r.uniform(25, 45)
        y = (r.uniform(0, H) + t * sp) % (H + 100) - 50
        x = x0 + wind * y
        lit = 0
        for (lx, ly, lr, col, k) in lights:
            dd = math.hypot(x - lx, y - ly)
            if dd < lr: lit = max(lit, (1 - dd / lr) * k)
        al = a * (0.35 + 1.4 * lit)
        c.move_to(x, y); c.line_to(x + wind * ln, y + ln); stroke(c, (0.85, 0.88, 0.95, min(al, 0.9)), 1.6)

def puddle_reflection(c, x, y, w, col, k):
    c.save(); c.set_operator(cairo.OPERATOR_ADD)
    r = random.Random(11)
    for i in range(16):
        xx = x + r.uniform(-w / 2, w / 2) * (1 - abs(r.uniform(-1, 1)) * 0.5)
        ln = r.uniform(60, 200); a = 0.22 * k * (1 - abs(xx - x) / (w / 2 + 1))
        g = cairo.LinearGradient(0, y, 0, y + ln); g.add_color_stop_rgba(0, *col[:3], a); g.add_color_stop_rgba(1, *col[:3], 0)
        c.move_to(xx, y); c.line_to(xx, y + ln); c.set_source(g); c.set_line_width(r.uniform(3, 9)); c.stroke()
    c.restore()

_GRAIN = []
def grain(c, t, a=0.07):
    if not _GRAIN:
        rng = np.random.default_rng(3)
        for i in range(6):
            n = (rng.random((270, 480)) * 255).astype(np.uint8)
            arr = np.zeros((270, 480, 4), np.uint8); arr[..., 0] = n; arr[..., 1] = n; arr[..., 2] = n; arr[..., 3] = 255
            surf = cairo.ImageSurface.create_for_data(memoryview(arr), cairo.FORMAT_ARGB32, 480, 270)
            _GRAIN.append((surf, arr))
    surf = _GRAIN[int(t * 24) % len(_GRAIN)][0]
    c.save(); c.scale(4, 4); c.set_source_surface(surf, 0, 0); c.get_source().set_filter(cairo.FILTER_NEAREST)
    c.set_operator(cairo.OPERATOR_OVERLAY); c.paint_with_alpha(a); c.restore()

def vignette(c, a=0.55):
    g = cairo.RadialGradient(W / 2, H / 2, 350, W / 2, H / 2, 1150)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, a)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()

def grade(c, rgb=(1.0, 0.93, 0.82), k=1.0):
    c.save(); c.set_operator(cairo.OPERATOR_MULTIPLY)
    c.rectangle(0, 0, W, H); c.set_source_rgb(lerp(1, rgb[0], k), lerp(1, rgb[1], k), lerp(1, rgb[2], k)); c.fill(); c.restore()

def letterbox(c):
    c.rectangle(0, 0, W, BAR); fill(c, (0, 0, 0, 1)); c.rectangle(0, H - BAR, W, BAR); fill(c, (0, 0, 0, 1))

def subtitle(c, sp, line, a):
    if a <= 0 or not line: return
    c.select_font_face("Crimson Text", cairo.FONT_SLANT_ITALIC if sp == 'N' else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(44)
    e = c.text_extents(line)
    x = W / 2 - e.x_advance / 2; y = H - BAR + 70
    c.move_to(x, y); c.text_path(line); c.set_source_rgba(0, 0, 0, 0.8 * a); c.set_line_width(5); c.stroke()
    c.move_to(x, y); c.set_source_rgba(0.95, 0.92, 0.85, a); c.show_text(line)
