"""Engine v4 — extends v3 with: new cast (Inspector Hale, barman, Mrs. Pike), Bob the dog,
action poses (sit, examine, hand-to-chin, reach, hold), props (pipe, magnifier, notebook, coin, cup, pint),
doors, three new locations (crime alley, pub, docks) and cinematic tools (coin insert, flashback, chapter card)."""
from engine3 import *
from interiors3 import floor_boards, paper, jake_office, police_station, OFFICE_LIGHTS, STATION_LIGHTS
import engine3

def star(c, x, y, r, col, n=4, inner=0.32):
    c.save(); c.translate(x, y)
    for i in range(n * 2):
        a = i * math.pi / n - math.pi / 2; rr = r if i % 2 == 0 else r * inner
        (c.move_to if i == 0 else c.line_to)(rr * math.cos(a), rr * math.sin(a))
    c.close_path(); c.set_source_rgba(*col); c.fill(); c.restore()

# ------------------------------------------------------------------ cast
CAST3.update({
    'hale':   dict(skin='e2b494', hair='8a8478', coat='5a5c60', trousers='35363c', shoes='1a1a1a', scarf=None, hat='bowler', hatcol='1e1d22',
                   brow='6a6458', height=1.0, build=1.2, jaw='square', mustache=True, iris='4a4a4a', coatlen=1.2, tired=True),
    'barman': dict(skin='e8bc98', hair='5a3a28', coat='e8e0cc', trousers='2e2a26', shoes='1c1a1a', scarf=None, hat='none', hairstyle='bald',
                   hatcol='000000', brow='5a3a28', height=0.96, build=1.25, jaw='round', mustache=True, iris='5a4030', coatlen=0.9, vest='3a2e26'),
    'stranger': dict(skin='3a3640', hair='1a1a1e', coat='16161c', trousers='16161c', shoes='0a0a0c', scarf=None, hat='fedora', hatcol='0e0e12',
                   band='0e0e12', brow='0e0e12', height=1.04, build=1.0, jaw='square', iris='1a1a1a', coatlen=1.35),
    'pike':   dict(skin='eac4a6', hair='9a9088', coat='4a3a5a', trousers='4a3a5a', shoes='2a2020', scarf='c9b26a', hat='none', hairstyle='short',
                   hatcol='000000', brow='8a8078', height=0.86, build=1.1, jaw='round', glasses=True, iris='5a6070', coatlen=1.45, flare=1.2),
})

# ------------------------------------------------------------------ poses
POSES.update({
    'sit':          dict(torso=0.02, neck=0.0, ua_n=0.2, la_n=1.4, ua_f=0.15, la_f=1.45, th_n=1.5, sh_n=-1.45, th_f=1.45, sh_f=-1.4),
    'sit_lean':     dict(torso=0.18, neck=-0.05, ua_n=0.75, la_n=0.9, ua_f=0.6, la_f=1.0, th_n=1.5, sh_n=-1.45, th_f=1.45, sh_f=-1.4),
    'examine':      dict(torso=0.55, neck=-0.25, ua_n=0.95, la_n=0.25, ua_f=0.55, la_f=0.35, th_n=1.4, sh_n=-1.7, th_f=0.3, sh_f=-1.75),
    'chin':         dict(torso=0.02, neck=0.08, ua_n=0.45, la_n=2.55, ua_f=0.35, la_f=1.55, th_n=0.04, sh_n=-0.02, th_f=-0.04, sh_f=-0.02),
    'reach':        dict(torso=0.08, neck=0.0, ua_n=1.25, la_n=0.15, ua_f=-0.08, la_f=0.15, th_n=0.12, sh_n=-0.04, th_f=-0.1, sh_f=-0.02),
    'hold':         dict(torso=0.03, neck=0.08, ua_n=0.55, la_n=1.35, ua_f=-0.08, la_f=0.15, th_n=0.04, sh_n=-0.02, th_f=-0.04, sh_f=-0.02),
    'notebook':     dict(torso=0.03, neck=0.18, ua_n=0.35, la_n=1.5, ua_f=0.3, la_f=1.55, th_n=0.04, sh_n=-0.02, th_f=-0.04, sh_f=-0.02),
    'lean_bar':     dict(torso=0.12, neck=-0.02, ua_n=1.0, la_n=0.6, ua_f=0.85, la_f=0.65, th_n=0.06, sh_n=-0.02, th_f=-0.06, sh_f=-0.02),
})

# ------------------------------------------------------------------ props (drawn in the near hand)
PROP_POS = {}
def prop(c, kind, hand, elbow, d, s, t):
    ang = math.atan2(hand[1] - elbow[1], hand[0] - elbow[0])
    c.save(); c.translate(*hand); c.scale(s, s)
    w = OW
    if kind == 'magnifier':
        c.rotate(ang - math.pi / 2 * d * 0.2)
        c.move_to(0, 0); c.line_to(d * 18, 10); c.set_source_rgba(*INK); c.set_line_width(14 + 2 * w); c.stroke()
        c.move_to(0, 0); c.line_to(d * 18, 10); c.set_source_rgba(*hexc('5a3a22')); c.set_line_width(14); c.stroke()
        cx = d * 52; cy = 26
        ell(c, cx, cy, 34, 34); ink_fill(c, hexc('c9b26a'), w)
        ell(c, cx, cy, 26, 26); fill(c, (0.75, 0.85, 0.95, 0.55))
        c.move_to(cx - 12, cy - 14); c.line_to(cx - 2, cy - 20); c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(3); c.stroke()
    elif kind == 'pipe':
        c.translate(d * 6, -4)
        c.move_to(0, 0); c.curve_to(d * 20, -4, d * 34, -2, d * 40, -10); c.set_source_rgba(*INK); c.set_line_width(7 + 2 * w * 0.6); c.stroke()
        c.move_to(0, 0); c.curve_to(d * 20, -4, d * 34, -2, d * 40, -10); c.set_source_rgba(*hexc('3a2618')); c.set_line_width(7); c.stroke()
        rrect(c, d * 34 - 11, -30, 22, 26, 6); ink_fill(c, hexc('6a3e22'), w * 0.7)
        PROP_POS['pipe'] = c.user_to_device(d * 34, -32)
        if not PROP_POS.get('no_inline_smoke'):
            for k in range(3):
                ph = (t * 0.5 + k / 3) % 1
                ell(c, d * 40 + math.sin(ph * 6 + k) * 8, -40 - ph * 70, 6 + ph * 10, 5 + ph * 8); fill(c, (0.85, 0.85, 0.9, 0.35 * (1 - ph)))
    elif kind == 'notebook':
        c.rotate(-0.15 * d)
        rrect(c, -10 * d - (40 if d < 0 else 0), -46, 50, 64, 3); ink_fill(c, hexc('efe6cf'), w * 0.7)
        for k in range(4):
            x0 = -4 * d - (34 if d < 0 else 0)
            c.move_to(x0, -34 + k * 12); c.line_to(x0 + 36, -34 + k * 12); c.set_source_rgba(0.5, 0.45, 0.4, 1); c.set_line_width(1.5); c.stroke()
    elif kind == 'coin':
        c.translate(d * 14, -14)
        ell(c, 0, 0, 13, 13); ink_fill(c, hexc('e8c252'), w * 0.6)
        ell(c, 0, 0, 8, 8); c.set_source_rgba(0.75, 0.55, 0.15, 1); c.set_line_width(1.5); c.stroke()
        if (t * 1.3) % 2.0 < 0.25: star(c, 6, -6, 10, (1, 1, 0.85, 0.9), n=4)
    elif kind == 'cup':
        c.translate(d * 10, -14)
        rrect(c, -16, -18, 32, 28, 4); ink_fill(c, hexc('efe8dc'), w * 0.7)
        c.new_sub_path(); c.arc(d * 18, -4, 8, -1.4, 1.4) if d > 0 else c.arc_negative(-18, -4, 8, -1.74, 1.74)
        c.set_source_rgba(*INK); c.set_line_width(3); c.stroke()
        ell(c, 0, 18, 26, 6); ink_fill(c, hexc('efe8dc'), w * 0.6)
    elif kind == 'pint':
        c.translate(d * 12, -26)
        c.move_to(-17, -32); c.line_to(17, -32); c.line_to(14, 30); c.line_to(-14, 30); c.close_path(); ink_fill(c, hexc('8a4a1a'), w * 0.7)
        c.rectangle(-17, -32, 34, 9); fill(c, hexc('f2e6c8'))
        c.move_to(-9, -20); c.line_to(-7, 22); c.set_source_rgba(1, 1, 1, 0.3); c.set_line_width(3); c.stroke()
    elif kind == 'glass_cloth':
        c.translate(d * 10, -20)
        c.move_to(-14, -26); c.line_to(14, -26); c.line_to(11, 24); c.line_to(-11, 24); c.close_path(); ink_fill(c, (0.85, 0.9, 0.95, 0.6), w * 0.6)
        c.move_to(-20 + 6 * math.sin(t * 6), -6); c.curve_to(0, 10, 10, -10, 26, 14); c.set_source_rgba(*hexc('e8e0cc')); c.set_line_width(10); c.stroke()
    c.restore()
engine3.PROP_HOOK['fn'] = prop

# ------------------------------------------------------------------ Bob the dog
def dog(c, x, ground, d=1, s=1.0, t=0.0, walk=None, sniff=0.0, sit=0.0, tail=1.0, look_up=0.0):
    """Bob: a scruffy beagle-like terrier. walk = phase (radians) or None."""
    boil_seed(t)
    body = hexc('c08a52'); white = hexc('efe6d6'); dark = hexc('5a3a22')
    c.save(); c.translate(x, ground); c.scale(d * s, s)
    bob = abs(math.sin(walk)) * 3 if walk is not None else 0
    hy = -96 + bob + sit * 20
    # legs (far pair first)
    def leg(x0, ph, col, back=False):
        a = 0.35 * math.sin(ph) if walk is not None else 0.0
        if sit > 0 and back:
            noodle(c, [(x0, hy + 30), (x0 + 22, -14), (x0 + 30, -6)], 18, col, 1.0)
            return
        knee = (x0 + math.sin(a) * 30, hy + 30 + 32)
        foot = (x0 + math.sin(a) * 40 + (6 if back else 4), -6)
        noodle(c, [(x0, hy + 20), knee, foot], 17, col, 1.0)
        ell(c, foot[0] + 6, -4, 12, 7); ink_fill(c, col, OW)
    p = walk or 0.0
    leg(-44, p + math.pi, shade(body, 0.75), back=True); leg(34, p, shade(white, 0.8))
    # tail
    wag = math.sin(t * 14) * 0.5 * tail
    tx, ty = -62, hy - 6
    noodle(c, [(tx, ty), (tx - 26, ty - 30 + 10 * wag), (tx - 30 + 22 * wag, ty - 62)], 12, body, 1.0)
    # body
    c.save(); c.translate(0, hy); c.rotate(-0.12 * sit)
    ell(c, -6, 0, 70, 38); ink_fill(c, body, OW)
    c.save(); ell(c, -6, 0, 70, 38); c.clip()
    ell(c, 30, 26, 52, 26); fill(c, white)
    ell(c, -30, -26, 34, 18); fill(c, dark)
    c.rectangle(-80, 0, 160, 60); fill(c, SHADOW)
    c.restore(); c.restore()
    leg(-30, p, body, back=True); leg(48, p + math.pi, white)
    # head
    hx, hyy = 66, hy - 34 + 30 * sniff - 10 * look_up
    c.save(); c.translate(hx, hyy); c.rotate(0.55 * sniff - 0.25 * look_up + 0.04 * math.sin(t * 2.3))
    ell(c, 0, 0, 36, 32); ink_fill(c, body, OW)
    c.move_to(14, -8); c.curve_to(58, -6, 66, 10, 58, 22); c.curve_to(40, 30, 20, 26, 8, 18); c.close_path(); ink_fill(c, white, OW)
    ell(c, 60, 4, 9, 8); ink_fill(c, INK, OW * 0.5)
    ell(c, 58, 2, 3, 2); fill(c, (1, 1, 1, 0.6))
    if sniff > 0.3:
        for k in range(2):
            ph = (t * 3 + k * 0.5) % 1
            c.new_sub_path(); c.arc(76 + ph * 20, 8, 6 + ph * 10, -0.6, 0.6); c.set_source_rgba(1, 1, 1, 0.5 * (1 - ph)); c.set_line_width(2.5); c.stroke()
    ell(c, 14, -8, 6, 7); fill(c, (0.97, 0.95, 0.9, 1)); ell(c, 16, -8, 3.2, 3.6); fill(c, INK)
    c.move_to(6, -18); c.line_to(22, -20); c.set_source_rgba(*dark); c.set_line_width(4); c.stroke()
    flap = 0.15 * math.sin(t * 7) if walk is not None else 0.03 * math.sin(t * 2)
    c.save(); c.translate(-14, -20); c.rotate(0.35 + flap)
    c.move_to(0, 0); c.curve_to(-30, 6, -32, 44, -14, 56); c.curve_to(-2, 50, 8, 20, 10, 4); c.close_path(); ink_fill(c, dark, OW)
    c.restore()
    c.restore()
    # collar
    c.save(); c.translate(hx - 34, hy - 16)
    ell(c, 0, 0, 10, 22); ink_fill(c, hexc('7a1f24'), OW * 0.7); ell(c, 4, 20, 6, 6); ink_fill(c, hexc('c9b26a'), OW * 0.5)
    c.restore()
    c.restore()

# ------------------------------------------------------------------ doors
def door(c, x, y, w, h, k=0.0, col='4a3020', glass=True, hinge='left', label=None):
    """a wooden door that swings open (k 0..1); the opening shows darkness."""
    c.rectangle(x - 14, y - 14, w + 28, h + 14); fill(c, hexc('2a1c12'))
    c.rectangle(x, y, w, h); fill(c, hexc('0e0c12'))
    vis = math.cos(k * math.pi * 0.48)
    dw = w * vis
    dx = x if hinge == 'left' else x + w - dw
    c.save(); c.rectangle(dx, y, dw, h); c.clip()
    c.translate(dx, y); c.scale(max(vis, 0.01), 1)
    c.rectangle(0, 0, w, h); fill(c, hexc(col))
    for (px, py, pw, ph) in ((18, 20, w - 36, h * 0.36), (18, h * 0.46, w - 36, h * 0.48)):
        rrect(c, px, py, pw, ph, 4); stroke(c, shade(hexc(col), 0.7), 5)
    if glass:
        rrect(c, 26, 28, w - 52, h * 0.36 - 16, 4); fill(c, (0.75, 0.8, 0.78, 0.6))
        if label: text(c, label, w / 2, 28 + h * 0.18, 28, (0.15, 0.15, 0.15, 1), face='Crimson Text', bold=True)
    ell(c, w - 22 if hinge == 'left' else 22, h * 0.55, 8, 8); fill(c, hexc('c9b26a'))
    c.restore()
    c.rectangle(dx, y, dw, h); c.set_source_rgba(*INK); c.set_line_width(4); c.stroke()

# ------------------------------------------------------------------ locations
def crime_alley(c):
    """narrow brick alley at night: wet cobbles, wall lamp, crates, bins."""
    c.rectangle(0, 0, W, H); fill(c, hexc('14161e'))
    # far end: street glow
    g = cairo.LinearGradient(0, 200, 0, 800); g.add_color_stop_rgba(0, *hexc('2a3242')); g.add_color_stop_rgba(1, *hexc('4a4e58'))
    c.rectangle(820, 150, 280, 650); c.set_source(g); c.fill()
    for side in (-1, 1):
        # brick walls in perspective
        x_near = 0 if side < 0 else W; x_far = 820 if side < 0 else 1100
        poly(c, [(x_near, 0), (x_far, 150), (x_far, 800), (x_near, H)]); fill(c, hexc('4a2c24' if side < 0 else '442822'))
        for row in range(26):
            yy0 = row * 44
            k = yy0 / H
            y_near = yy0; y_far = 150 + (800 - 150) * k
            c.move_to(x_near, y_near); c.line_to(x_far, y_far); c.set_source_rgba(0.15, 0.08, 0.06, 0.6); c.set_line_width(2.5); c.stroke()
        r = random.Random(7 if side < 0 else 9)
        for k in range(40):
            f = r.uniform(0.05, 0.9); y = r.uniform(0.05, 0.95)
            xx = lerp(x_near, x_far, f); yy = lerp(lerp(0, 150, f), lerp(H, 800, f), y)
            ell(c, xx, yy, 18 * (1 - f * 0.7), 8 * (1 - f * 0.7)); fill(c, hexc('5a3a30', 0.6))
    # drainpipe + wall lamp (left)
    c.rectangle(560, 40, 18, 900); fill(c, hexc('2a2a30'))
    c.move_to(560, 300); c.line_to(640, 300); stroke(c, hexc('1e1e22'), 8)
    c.move_to(620, 300); c.line_to(600, 340); c.line_to(660, 340); c.line_to(640, 300); c.close_path(); fill(c, hexc('1e1e22'))
    ell(c, 630, 345, 16, 9); fill(c, hexc('ffd58a'))
    # ground: cobbles
    poly(c, [(0, H), (820, 800), (1100, 800), (W, H)]); fill(c, hexc('2a2c34'))
    r = random.Random(3)
    for k in range(320):
        f = r.random() ** 1.6
        y = lerp(800, H, f); half = lerp(140, 960, f)
        x = 960 + r.uniform(-half, half)
        ell(c, x, y, 20 * (0.3 + f), 8 * (0.3 + f)); fill(c, hexc('3a3c46'))
    for k in range(5):
        ell(c, r.uniform(500, 1400), r.uniform(880, 1040), r.uniform(60, 160), r.uniform(10, 22)); fill(c, (0.45, 0.5, 0.65, 0.35))
    # crates + bin (right)
    for (x, y, w_, h_) in ((1460, 760, 170, 140), (1520, 640, 140, 120), (1300, 800, 130, 110)):
        c.rectangle(x, y, w_, h_); fill(c, hexc('6a4a2c'))
        for k in range(3): c.move_to(x, y + (k + 1) * h_ / 4); c.line_to(x + w_, y + (k + 1) * h_ / 4); stroke(c, hexc('4a3020'), 3)
        c.move_to(x, y); c.line_to(x + w_, y + h_); stroke(c, hexc('4a3020'), 4)
    rrect(c, 360, 760, 130, 170, 10); fill(c, hexc('3a3e44'))
    ell(c, 425, 760, 70, 16); fill(c, hexc('4a4e54'))
    for k in range(4): c.move_to(375 + k * 32, 790); c.line_to(375 + k * 32, 920); stroke(c, hexc('2a2e34'), 3)
ALLEY_LIGHTS = lambda: [(630, 350, 760, (1.0, 0.82, 0.5), 1.1), (960, 300, 600, (0.5, 0.58, 0.8), 0.5)]

def covered_body(c, x, y, s=1.0):
    """a body under a sheet: only the outline and one shoe show. no injuries shown."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-230, 10); c.curve_to(-220, -40, -150, -44, -120, -30); c.curve_to(-60, -60, 40, -50, 90, -36)
    c.curve_to(150, -40, 200, -30, 230, 0); c.line_to(240, 20); c.line_to(-240, 24); c.close_path()
    ink_fill(c, hexc('d8d4c8'), OW)
    for k in range(4):
        c.move_to(-160 + k * 90, -30); c.curve_to(-140 + k * 90, -6, -150 + k * 90, 10, -140 + k * 90, 20); c.set_source_rgba(0.6, 0.58, 0.55, 0.8); c.set_line_width(3); c.stroke()
    c.move_to(236, 0); c.curve_to(262, -6, 272, 8, 262, 20); c.line_to(234, 20); c.close_path(); ink_fill(c, hexc('1c1a1a'), OW * 0.8)
    c.restore()

def pub_interior(c):
    """'The Crown & Anchor' — warm, smoky, wood panels, bar counter, bottles, mirror."""
    c.rectangle(0, 0, W, 800); fill(c, hexc('3a2418'))
    for x in range(0, W, 120):
        rrect(c, x + 10, 160, 100, 420, 4); stroke(c, hexc('2a180e'), 5)
    c.rectangle(0, 580, W, 220); fill(c, hexc('4a2c1a'))
    # back bar with mirror and shelves
    rrect(c, 980, 170, 820, 380, 6); fill(c, hexc('2a1a10'))
    rrect(c, 1000, 190, 780, 140, 4); fill(c, hexc('6a7078'))
    c.move_to(1020, 200); c.line_to(1120, 200); c.line_to(1040, 320); c.close_path(); fill(c, (1, 1, 1, 0.12))
    text(c, "THE CROWN & ANCHOR", 1390, 280, 40, hexc('d8b860'), face='Crimson Text', bold=True)
    r = random.Random(12)
    for row, y in enumerate((420, 530)):
        c.rectangle(1000, y, 780, 12); fill(c, hexc('5a3a22'))
        x = 1010
        while x < 1770:
            w_ = r.uniform(22, 34); h_ = r.uniform(60, 90); col = r.choice(['2e4a2a', '5a2a1a', '6a5020', '2a3a4a', '8a7a40'])
            rrect(c, x, y - h_, w_, h_, 6); fill(c, hexc(col, 0.95)); c.rectangle(x + w_ * 0.35, y - h_ - 18, w_ * 0.3, 20); fill(c, hexc(col))
            ell(c, x + w_ * 0.3, y - h_ * 0.6, 3, 10); fill(c, (1, 1, 1, 0.25))
            x += w_ + 8
    # dartboard + framed picture
    ell(c, 300, 330, 70, 70); fill(c, hexc('1a1a1a')); ell(c, 300, 330, 52, 52); fill(c, hexc('d8c8a0')); ell(c, 300, 330, 30, 30); fill(c, hexc('2a6a3a'))
    ell(c, 300, 330, 10, 10); fill(c, hexc('a02a2a'))
    rrect(c, 520, 240, 200, 150, 4); fill(c, hexc('8a6a2a')); rrect(c, 534, 254, 172, 122, 2); fill(c, hexc('4a5a6a'))
    poly(c, [(540, 370), (600, 300), (650, 340), (700, 290), (700, 370)]); fill(c, hexc('2e3a44'))
    # wall lamps
    for x in (440, 860):
        c.rectangle(x - 4, 180, 8, 40); fill(c, hexc('2a1a10'))
        c.move_to(x - 34, 260); c.curve_to(x - 30, 210, x + 30, 210, x + 34, 260); c.close_path(); fill(c, hexc('c9a060'))
    floor_boards(c, 800, '3e2618', '2a180e', plank=80)

def bar_counter(c, x0=900, x1=W + 20, top=720):
    rrect(c, x0, top, x1 - x0, 30, 6); fill(c, hexc('6a3e22'))
    c.rectangle(x0 + 10, top + 30, x1 - x0 - 20, 300); fill(c, hexc('4a2a16'))
    for x in range(int(x0) + 30, int(x1), 160):
        rrect(c, x, top + 60, 130, 220, 4); stroke(c, hexc('3a2010'), 5)
    c.rectangle(x0, top + 270, x1 - x0, 14); fill(c, hexc('c9a060'))
    for x in (1180, 1260, 1340):
        c.rectangle(x - 6, top - 80, 12, 80); fill(c, hexc('c9a060')); rrect(c, x - 10, top - 110, 20, 36, 6); fill(c, hexc('2a1a10'))
PUB_LIGHTS = lambda: [(440, 240, 620, (1.0, 0.75, 0.45), 1.0), (860, 240, 620, (1.0, 0.75, 0.45), 1.0), (1390, 300, 800, (1.0, 0.8, 0.5), 0.8)]

def pub_table(c, x, y=760, w=360):
    ell(c, x, y, w / 2, 26); ink_fill(c, hexc('5a3420'), 3)
    c.rectangle(x - 14, y + 20, 28, 160); fill(c, hexc('3a2214'))
    ell(c, x, y + 180, 90, 16); fill(c, hexc('2a180e'))

def chair(c, x, y_seat, d=1, back=True):
    c.rectangle(x - 50, y_seat, 100, 16); fill(c, hexc('4a2c18'))
    for dx in (-42, 34): c.rectangle(x + dx, y_seat + 16, 10, 140); fill(c, hexc('3a2214'))
    if back: c.rectangle(x - d * 56, y_seat - 170, 12, 186); fill(c, hexc('4a2c18'))

def docks(c, t=0.0):
    """night docks on the Thames: warehouse wall, cranes, bollards, crates, water."""
    g = cairo.LinearGradient(0, 0, 0, 700); g.add_color_stop_rgba(0, *hexc('10141e')); g.add_color_stop_rgba(1, *hexc('2a3242'))
    c.rectangle(0, 0, W, 700); c.set_source(g); c.fill()
    ell(c, 1560, 170, 60, 60); fill(c, hexc('d8d4c0', 0.9))
    soft = cairo.RadialGradient(1560, 170, 40, 1560, 170, 300); soft.add_color_stop_rgba(0, 0.85, 0.85, 0.75, 0.25); soft.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.rectangle(0, 0, W, 700); c.set_source(soft); c.fill()
    # far bank silhouettes + cranes
    for (x, w_, h_) in ((0, 300, 180), (280, 220, 240), (520, 380, 150), (880, 260, 210), (1500, 420, 170)):
        c.rectangle(x, 600 - h_, w_, h_); fill(c, hexc('161a24'))
    for x in (700, 1260):
        c.rectangle(x, 260, 22, 340); fill(c, hexc('12151e'))
        poly(c, [(x - 160, 270), (x + 260, 250), (x + 260, 266), (x - 160, 290)]); fill(c, hexc('12151e'))
        c.move_to(x + 220, 266); c.line_to(x + 220, 420); stroke(c, hexc('12151e'), 3)
    # water
    c.rectangle(0, 600, W, 160); fill(c, hexc('1a2230'))
    r = random.Random(4)
    for k in range(60):
        x = (r.uniform(0, W) + t * r.uniform(5, 15)) % W; y = r.uniform(610, 750)
        c.move_to(x, y); c.line_to(x + r.uniform(20, 70), y); c.set_source_rgba(0.6, 0.65, 0.75, 0.25); c.set_line_width(2); c.stroke()
    c.move_to(1560, 610); c.line_to(1560, 760); c.set_source_rgba(0.85, 0.85, 0.7, 0.15); c.set_line_width(40); c.stroke()
    # quay
    c.rectangle(0, 760, W, H - 760); fill(c, hexc('3a3630'))
    for x in range(0, W, 90): c.move_to(x, 760); c.line_to(x - 40, H); stroke(c, hexc('2e2a26'), 3)
    c.rectangle(0, 756, W, 12); fill(c, hexc('5a564e'))
    for x in (380, 1160):
        rrect(c, x - 26, 700, 52, 70, 12); fill(c, hexc('1e1e22')); ell(c, x, 700, 32, 10); fill(c, hexc('2e2e34'))
    for (x, y, w_, h_) in ((1500, 620, 200, 150), (1640, 520, 160, 110), (80, 640, 180, 130)):
        c.rectangle(x, y, w_, h_); fill(c, hexc('4a3a28'))
        for k in range(2): c.move_to(x, y + (k + 1) * h_ / 3); c.line_to(x + w_, y + (k + 1) * h_ / 3); stroke(c, hexc('3a2a1a'), 3)
    # warehouse lamp
    c.rectangle(900, 360, 10, 400); fill(c, hexc('1a1a1e'))
    c.move_to(860, 370); c.line_to(950, 370); c.line_to(930, 340); c.line_to(880, 340); c.close_path(); fill(c, hexc('1a1a1e'))
    ell(c, 905, 374, 22, 8); fill(c, hexc('ffd58a'))
DOCK_LIGHTS = lambda: [(905, 380, 700, (1.0, 0.8, 0.5), 1.0), (1560, 170, 900, (0.6, 0.65, 0.85), 0.5)]

# ------------------------------------------------------------------ cinematic tools
def coin_insert(c, t, spin=True):
    """extreme close-up of a gold sovereign on wet cobbles: slow turn, glint."""
    c.rectangle(0, 0, W, H); fill(c, hexc('1c1e26'))
    r = random.Random(2)
    for k in range(80):
        ell(c, r.uniform(0, W), r.uniform(0, H), r.uniform(60, 160), r.uniform(30, 70)); fill(c, hexc('262832'))
    for k in range(10):
        ell(c, r.uniform(0, W), r.uniform(0, H), r.uniform(80, 220), r.uniform(10, 30)); fill(c, (0.4, 0.45, 0.6, 0.2))
    sx = abs(math.cos(t * 0.6)) * 0.85 + 0.15 if spin else 1.0
    c.save(); c.translate(W / 2, H / 2 + 10); c.scale(sx, 1)
    R = 300
    ell(c, 10, 18, R, R); fill(c, (0, 0, 0, 0.45))
    g = cairo.RadialGradient(-90, -110, 40, 0, 0, R); g.add_color_stop_rgba(0, *hexc('fff0a8')); g.add_color_stop_rgba(0.55, *hexc('e2b440')); g.add_color_stop_rgba(1, *hexc('9a6a18'))
    ell(c, 0, 0, R, R); c.set_source(g); c.fill_preserve(); c.set_source_rgba(*INK); c.set_line_width(8); c.stroke()
    for k in range(72):
        a = k * math.pi / 36; c.move_to((R - 6) * math.cos(a), (R - 6) * math.sin(a)); c.line_to((R - 20) * math.cos(a), (R - 20) * math.sin(a))
        c.set_source_rgba(0.55, 0.38, 0.08, 0.8); c.set_line_width(3); c.stroke()
    ell(c, 0, 0, R - 40, R - 40); c.set_source_rgba(0.6, 0.42, 0.1, 0.7); c.set_line_width(4); c.stroke()
    # a horseman and dragon motif, simplified to shapes (generic, not a real coin face)
    c.set_source_rgba(0.62, 0.44, 0.1, 0.9)
    ell(c, -30, -30, 90, 46); c.fill()
    c.move_to(30, -60); c.curve_to(70, -120, 110, -110, 100, -60); c.close_path(); c.fill()
    c.move_to(-110, -10); c.line_to(-150, 90); c.line_to(-120, 90); c.line_to(-80, 0); c.close_path(); c.fill()
    c.move_to(40, 0); c.line_to(70, 100); c.line_to(100, 100); c.line_to(70, -10); c.close_path(); c.fill()
    c.move_to(-60, -80); c.line_to(-20, -180); c.line_to(-6, -176); c.line_to(-40, -74); c.close_path(); c.fill()
    ell(c, -20, -110, 26, 30); c.fill()
    c.move_to(-200, 150); c.curve_to(-120, 110, -40, 170, 40, 130); c.curve_to(100, 100, 160, 140, 200, 120); c.set_line_width(14); c.stroke()
    text(c, "1925", 0, 230, 54, (0.55, 0.38, 0.08, 0.9), face='Crimson Text', bold=True)
    c.restore()
    gl = (t * 0.6) % (math.pi)
    if 0.9 < gl < 1.4:
        k = math.sin((gl - 0.9) / 0.5 * math.pi)
        star(c, W / 2 - 140 * sx, H / 2 - 150, 70 * k, (1, 1, 0.9, 0.95 * k), n=4, inner=0.18)

def flashback(c, t, k=1.0, seed=0):
    """sepia memory filter: desaturate, warm tint, soft vignette, scratches and flicker."""
    if k <= 0: return
    c.save(); c.set_operator(cairo.OPERATOR_HSL_SATURATION); c.rectangle(0, 0, W, H); c.set_source_rgba(0.5, 0.5, 0.5, k); c.fill(); c.restore()
    c.save(); c.set_operator(cairo.OPERATOR_MULTIPLY); c.rectangle(0, 0, W, H); c.set_source_rgba(1.0, 0.86, 0.66, k); c.fill(); c.restore()
    g = cairo.RadialGradient(W / 2, H / 2, 300, W / 2, H / 2, 1100); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0.25, 0.15, 0.05, 0.75 * k)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    r = random.Random(int(t * 12) + seed)
    for i in range(3):
        if r.random() < 0.6:
            x = r.uniform(0, W); c.move_to(x, 0); c.line_to(x + r.uniform(-10, 10), H); c.set_source_rgba(1, 0.95, 0.85, 0.15 * k); c.set_line_width(r.uniform(1, 2.5)); c.stroke()
    for i in range(8):
        ell(c, r.uniform(0, W), r.uniform(0, H), r.uniform(1, 3), r.uniform(1, 3)); fill(c, (0.1, 0.05, 0, 0.5 * k))
    c.rectangle(0, 0, W, H); c.set_source_rgba(1, 0.95, 0.8, 0.04 * k * r.random()); c.fill()

def chapter_card(c, t, chapter, title, sub=None):
    c.rectangle(0, 0, W, H); fill(c, hexc('0c0b0e'))
    a1 = ease_out(seg(t, 0.2, 1.0)); a2 = ease_out(seg(t, 0.8, 1.8)); a3 = ease_out(seg(t, 1.6, 2.4))
    text(c, chapter.upper(), W / 2, 420, 34, (0.85, 0.75, 0.5, a1), face='Crimson Text', bold=False)
    lw = 260 * a1
    c.move_to(W / 2 - lw, 455); c.line_to(W / 2 + lw, 455); c.set_source_rgba(0.85, 0.75, 0.5, 0.6 * a1); c.set_line_width(2); c.stroke()
    text(c, title, W / 2, 560, 96, (0.95, 0.92, 0.85, a2), face='Crimson Text', bold=True)
    if sub: text(c, sub, W / 2, 640, 36, (0.75, 0.72, 0.65, a3), face='Crimson Text', bold=False)
    grain(c, t, 0.06)

# ------------------------------------------------------------------ run cycle + turning
def run3(ph, stride=1.0):
    """run: strong forward lean, high knees, bent arms pumping, flight phase."""
    out = dict(torso=0.28 + 0.03 * math.cos(2 * ph), neck=-0.18)
    for side, p in (('n', ph), ('f', ph + math.pi)):
        sp = math.sin(p); cp = math.cos(p)
        out['th_' + side] = (0.75 * sp + 0.15) * stride
        out['sh_' + side] = -(0.25 + 1.55 * max(0.0, math.sin(p + 1.3)) ** 1.2) * stride
        out['ft_' + side] = -0.3 * max(0.0, sp) + 0.5 * max(0.0, -sp)
        out['ua_' + side] = -0.75 * math.sin(p - 0.2) * stride
        out['la_' + side] = 1.35 + 0.25 * math.sin(p)
    return out

def run_lift(ph):
    """extra body lift for the flight phase (pixels at scale 1)."""
    return 14 * max(0.0, math.cos(2 * ph))

def turn_figure(c, who, x, ground, k, d=1, s=1.0, t=0.0, side_pose=None, front_arms=(0.12, 0.15, 0.12, 0.15), **ex):
    """turn from side view (k=0) to front view (k=1) as limited animation does:
    a quick squash on the old view, swap at the middle, unsquash on the new one."""
    k = clamp(k)
    sq = 1 - 0.32 * math.sin(math.pi * k)
    c.save(); c.translate(x, 0); c.scale(sq, 1); c.translate(-x, 0)
    if k < 0.5:
        ex2 = dict(ex); lk = ex2.get('look', (d * 0.5, 0)); ex2['look'] = (lerp(lk[0], 0, k * 2), lk[1])
        J = toon_figure(c, who, x, ground, d, s, side_pose or POSES['stand'], t=t, **ex2)
    else:
        J = toon_figure_front(c, who, x, ground, s, t=t, arms=front_arms, **ex)
    c.restore()
    if 0.3 < k < 0.7:   # small motion lines sell the turn
        a = math.sin(math.pi * (k - 0.3) / 0.4)
        for i in range(3):
            yy = ground - (260 + i * 60) * s
            c.move_to(x - d * 70 * s, yy); c.line_to(x - d * 120 * s, yy); c.set_source_rgba(1, 1, 1, 0.35 * a); c.set_line_width(4 * s); c.stroke()
    return J
