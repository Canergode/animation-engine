"""1945 interiors for the toon-noir engine. Static layers -> cached + inked."""
import math, random, cairo
from engine3 import *

def floor_boards(c, y0, col, col2, plank=70):
    c.rectangle(0, y0, W, H - y0); fill(c, hexc(col))
    vx = W / 2
    for i in range(-30, 31):
        x0 = vx + i * plank * 0.55; x1 = vx + i * plank * 2.2
        c.move_to(x0, y0); c.line_to(x1, H); stroke(c, hexc(col2), 2)
    for k, yy in enumerate((y0 + 30, y0 + 75, y0 + 140, y0 + 230)):
        c.move_to(0, yy); c.line_to(W, yy); stroke(c, hexc(col2, 0.5), 1.5)

def paper(c, x, y, w, h, rot, col='e8dfc8', lines=4, photo=False):
    c.save(); c.translate(x, y); c.rotate(rot)
    c.rectangle(-w / 2 + 4, -h / 2 + 5, w, h); fill(c, (0, 0, 0, 0.25))
    c.rectangle(-w / 2, -h / 2, w, h); fill(c, hexc(col))
    if photo:
        c.rectangle(-w / 2 + 6, -h / 2 + 6, w - 12, h - 22); fill(c, hexc('3a3836'))
        ell(c, 0, -h * 0.12, w * 0.16, h * 0.18); fill(c, hexc('6a6660'))
        c.rectangle(-w * 0.28, h * 0.02, w * 0.56, h * 0.2); fill(c, hexc('6a6660'))
    else:
        for k in range(lines):
            c.move_to(-w / 2 + 8, -h / 2 + 14 + k * 11); c.line_to(w / 2 - 8 - (k % 2) * 14, -h / 2 + 14 + k * 11); stroke(c, hexc('8a8070'), 2)
    ell(c, 0, -h / 2 + 5, 5, 5); fill(c, hexc('c0302a'))
    c.restore()
    return (x - math.sin(rot) * (-h / 2 + 5), y + math.cos(rot) * (-h / 2 + 5))

def jake_office(c, items=True):
    # wallpaper
    c.rectangle(0, 0, W, 800); fill(c, hexc('2e3a33'))
    for x in range(0, W, 46):
        c.rectangle(x, 0, 18, 800); fill(c, hexc('34423a'))
        for y in range(30, 600, 90):
            ell(c, x + 32, y + (x // 46 % 2) * 45, 4, 6); fill(c, hexc('3c4a40'))
    # wainscot
    c.rectangle(0, 600, W, 200); fill(c, hexc('4e3626'))
    for x in range(0, W, 160):
        rrect(c, x + 18, 625, 124, 150, 4); stroke(c, hexc('3a281c'), 4)
    c.rectangle(0, 592, W, 14); fill(c, hexc('6a4a32'))
    c.rectangle(0, 786, W, 20); fill(c, hexc('3a281c'))
    # case board
    c.rectangle(230, 200, 540, 360); fill(c, hexc('5a3e28'))
    c.rectangle(246, 216, 508, 328); fill(c, hexc('a8804f'))
    r = random.Random(11)
    for k in range(260):
        ell(c, r.uniform(250, 750), r.uniform(220, 540), 2, 2); fill(c, hexc('94703f'))
    pins = []
    for (x, y, w, h, rot, ph) in ((320, 290, 90, 110, -0.06, True), (470, 270, 110, 80, 0.04, False), (640, 300, 80, 100, 0.08, True),
                                   (330, 460, 100, 70, 0.05, False), (520, 430, 90, 110, -0.05, True), (680, 470, 100, 70, -0.08, False)):
        pins.append(paper(c, x, y, w, h, rot, photo=ph))
    for a, b in ((0, 1), (1, 2), (0, 4), (4, 2), (3, 4), (4, 5), (1, 4)):
        c.move_to(*pins[a]); c.line_to(*pins[b]); stroke(c, hexc('b02a2a'), 2.5)
    for p in pins: ell(c, p[0], p[1], 6, 6); fill(c, hexc('d8382f'))
    # map pinned top-right of board
    # window with blackout tape + curtains
    wx, wy, ww, wh = 1300, 210, 300, 350
    c.rectangle(wx - 16, wy - 16, ww + 32, wh + 32); fill(c, hexc('3a281c'))
    g = cairo.LinearGradient(0, wy, 0, wy + wh); g.add_color_stop_rgba(0, *hexc('1a2236')); g.add_color_stop_rgba(1, *hexc('2c3650'))
    c.rectangle(wx, wy, ww, wh); c.set_source(g); c.fill()
    r = random.Random(5)
    for k in range(9):
        bx = wx + 10 + k * 33; bh = r.uniform(40, 120)
        c.rectangle(bx, wy + wh - bh, 30, bh); fill(c, hexc('121828'))
        if r.random() < 0.4: c.rectangle(bx + 8, wy + wh - bh + 14, 8, 10); fill(c, hexc('8a7040'))
    c.move_to(wx + ww / 2, wy); c.line_to(wx + ww / 2, wy + wh); stroke(c, hexc('3a281c'), 12)
    c.move_to(wx, wy + wh / 2); c.line_to(wx + ww, wy + wh / 2); stroke(c, hexc('3a281c'), 12)
    for (x0, y0, x1, y1) in ((wx, wy, wx + ww / 2, wy + wh / 2), (wx + ww / 2, wy, wx, wy + wh / 2), (wx + ww / 2, wy, wx + ww, wy + wh / 2), (wx + ww, wy, wx + ww / 2, wy + wh / 2),
                             (wx, wy + wh / 2, wx + ww / 2, wy + wh), (wx + ww / 2, wy + wh / 2, wx, wy + wh), (wx + ww / 2, wy + wh / 2, wx + ww, wy + wh), (wx + ww, wy + wh / 2, wx + ww / 2, wy + wh)):
        c.move_to(x0, y0); c.line_to(x1, y1); stroke(c, hexc('d8cfb0', 0.8), 7)
    for side in (-1, 1):
        cx = wx - 40 if side < 0 else wx + ww + 40
        c.move_to(cx - 55, 160); c.line_to(cx + 55, 160); c.curve_to(cx + 30 * side + 40, 400, cx + 50, 600, cx + 60, 640)
        c.line_to(cx - 60, 640); c.curve_to(cx - 50, 600, cx - 30 * side - 40, 400, cx - 55, 160); c.close_path(); fill(c, hexc('5a1a1e'))
        for k in range(3):
            c.move_to(cx - 30 + k * 30, 170); c.curve_to(cx - 30 + k * 30, 400, cx - 25 + k * 32, 560, cx - 30 + k * 34, 635); stroke(c, hexc('3e1014'), 4)
    c.rectangle(wx - 110, 150, ww + 220, 14); fill(c, hexc('2a1c12'))
    # bookshelf
    c.rectangle(1700, 170, 230, 630); fill(c, hexc('3e2a1c'))
    r = random.Random(8)
    for row in range(5):
        y = 200 + row * 118
        c.rectangle(1712, y + 100, 206, 12); fill(c, hexc('2a1c12'))
        x = 1716
        while x < 1900:
            w = r.uniform(14, 26); h = r.uniform(70, 98)
            c.rectangle(x, y + 100 - h, w, h); fill(c, hexc(r.choice(['5a1a1e', '2a3a4a', '4a3a22', '2e4030', '6a5a3a', '1e1e24'])))
            c.move_to(x + 3, y + 100 - h + 12); c.line_to(x + w - 3, y + 100 - h + 12); stroke(c, hexc('c9b26a', 0.6), 2)
            x += w + 2
    # floor + rug
    floor_boards(c, 800, '35261a', '24180f')
    ell(c, 980, 950, 620, 95); fill(c, hexc('5a2420'))
    ell(c, 980, 950, 560, 78); stroke(c, hexc('8a5a2a'), 5)
    # desk (behind characters' line)
    c.rectangle(830, 700, 430, 22); fill(c, hexc('4a3020'))
    c.rectangle(850, 722, 390, 120); fill(c, hexc('3e2818'))
    for k in range(2):
        rrect(c, 870 + k * 200, 740, 170, 40, 3); stroke(c, hexc('2a1a10'), 3); ell(c, 955 + k * 200, 760, 6, 4); fill(c, hexc('c9b26a'))
    # desk items: papers, candlestick telephone, banker's lamp, tea cup
    if items:
        for k in range(3): paper(c, 1080 + k * 18, 690 - k * 3, 90, 14, 0.04 * k - 0.03, lines=0)
        c.rectangle(1200, 640, 12, 60); fill(c, hexc('16161a')); ell(c, 1206, 700, 24, 7); fill(c, hexc('16161a'))
        ell(c, 1206, 632, 14, 9); fill(c, hexc('16161a')); c.move_to(1212, 650); c.curve_to(1240, 640, 1240, 610, 1226, 600); stroke(c, hexc('16161a'), 7)
        rrect(c, 1218, 590, 14, 26, 5); fill(c, hexc('16161a'))
    # lamp
    c.rectangle(918, 640, 8, 60); fill(c, hexc('8a7a40')); ell(c, 922, 700, 30, 8); fill(c, hexc('8a7a40'))
    c.move_to(870, 640); c.curve_to(880, 600, 965, 600, 975, 640); c.close_path(); fill(c, hexc('1f5a3a'))
    c.move_to(872, 640); c.line_to(973, 640); stroke(c, hexc('c9b26a'), 4)
    if items:
        ell(c, 1000, 696, 22, 7); fill(c, hexc('e8e0d0')); c.rectangle(985, 676, 30, 20); fill(c, hexc('e8e0d0'))
        c.move_to(1015, 682); c.curve_to(1028, 682, 1028, 694, 1014, 693); stroke(c, hexc('e8e0d0'), 4)
OFFICE_LIGHTS = lambda: [(922, 660, 760, (1.0, 0.82, 0.55), 1.15), (1450, 380, 620, (0.45, 0.55, 0.8), 0.55)]

def police_station(c):
    c.rectangle(0, 0, W, 800); fill(c, hexc('cdc4a2'))
    for x in range(0, W, 7): c.rectangle(x, 0, 2, 540); fill(c, hexc('c2b994', 0.5))
    c.rectangle(0, 540, W, 260); fill(c, hexc('3e5a48'))
    c.rectangle(0, 532, W, 14); fill(c, hexc('2c4033'))
    c.rectangle(0, 784, W, 18); fill(c, hexc('1e2a22'))
    # stains
    r = random.Random(3)
    for k in range(10):
        ell(c, r.uniform(0, W), r.uniform(150, 520), r.uniform(30, 90), r.uniform(20, 60)); fill(c, hexc('a89c78', 0.15))
    # frosted door
    c.rectangle(170, 250, 270, 550); fill(c, hexc('4a3a2a'))
    c.rectangle(195, 280, 220, 230); fill(c, hexc('aeb8b4'))
    for k in range(40):
        ell(c, r.uniform(200, 410), r.uniform(285, 505), r.uniform(6, 16), r.uniform(4, 10)); fill(c, (1, 1, 1, 0.12))
    text(c, "C.I.D.", 305, 400, 46, hexc('2a2a2a'), face='Crimson Text', bold=True)
    text(c, "PRIVATE", 305, 445, 24, hexc('2a2a2a'), face='Crimson Text')
    c.rectangle(195, 530, 220, 250); fill(c, hexc('3e3020'))
    ell(c, 400, 560, 9, 9); fill(c, hexc('c9b26a'))
    # map of London
    c.rectangle(560, 200, 460, 300); fill(c, hexc('3a2e22'))
    c.rectangle(572, 212, 436, 276); fill(c, hexc('e2d8b8'))
    c.move_to(572, 360); c.curve_to(680, 300, 740, 430, 820, 380); c.curve_to(880, 340, 930, 420, 1008, 390); stroke(c, hexc('6a8aa8'), 16)
    for k in range(26):
        x = r.uniform(580, 1000); y = r.uniform(220, 480)
        c.move_to(x, y); c.line_to(x + r.uniform(-60, 60), y + r.uniform(-40, 40)); stroke(c, hexc('a89a78'), 1.5)
    for (x, y) in ((660, 300), (720, 410), (800, 280), (870, 450), (930, 330), (760, 340), (980, 260)):
        ell(c, x, y, 7, 7); fill(c, hexc('c0302a'))
    text(c, "LONDON", 790, 240, 26, hexc('3a2e22'), face='Crimson Text', bold=True)
    # clock
    ell(c, 1200, 240, 52, 52); fill(c, hexc('2a2a2a')); ell(c, 1200, 240, 44, 44); fill(c, hexc('efe8d6'))
    for k in range(12):
        a = k * math.pi / 6; c.move_to(1200 + 36 * math.cos(a), 240 + 36 * math.sin(a)); c.line_to(1200 + 41 * math.cos(a), 240 + 41 * math.sin(a)); stroke(c, hexc('2a2a2a'), 3)
    c.move_to(1200, 240); c.line_to(1200 + 20, 240 - 14); stroke(c, hexc('2a2a2a'), 5)
    c.move_to(1200, 240); c.line_to(1200 - 4, 240 - 32); stroke(c, hexc('2a2a2a'), 3)
    # notice board with posters
    c.rectangle(1100, 330, 300, 180); fill(c, hexc('8a6a40'))
    for (x, y, rot, t_) in ((1160, 410, -0.05, "WANTED"), (1260, 400, 0.04, "NOTICE"), (1350, 420, -0.03, "")):
        c.save(); c.translate(x, y); c.rotate(rot)
        c.rectangle(-42, -60, 84, 120); fill(c, hexc('e8dfc8'))
        if t_: text(c, t_, 0, -38, 16, hexc('2a2a2a'), face='Crimson Text', bold=True)
        c.rectangle(-26, -26, 52, 50); fill(c, hexc('5a5650'))
        for k in range(3): c.move_to(-30, 34 + k * 8); c.line_to(30, 34 + k * 8); stroke(c, hexc('8a8070'), 2)
        c.restore()
    # filing cabinets
    for k in range(3):
        x = 1520 + k * 120
        c.rectangle(x, 420, 112, 380); fill(c, hexc('5a6458'))
        for d_ in range(4):
            rrect(c, x + 8, 432 + d_ * 92, 96, 82, 4); stroke(c, hexc('3e463c'), 3)
            c.rectangle(x + 40, 462 + d_ * 92, 32, 8); fill(c, hexc('b8b090'))
            c.rectangle(x + 46, 448 + d_ * 92, 20, 10); fill(c, hexc('e8dfc8'))
    # floor: linoleum
    c.rectangle(0, 800, W, H - 800); fill(c, hexc('3a3a34'))
    vx = W / 2
    for i in range(-25, 26):
        c.move_to(vx + i * 50, 800); c.line_to(vx + i * 190, H); stroke(c, hexc('2c2c28'), 2)
    for yy in (830, 880, 950, 1040):
        c.move_to(0, yy); c.line_to(W, yy); stroke(c, hexc('2c2c28'), 2)
    # desk with typewriter (left)
    c.rectangle(520, 690, 420, 22); fill(c, hexc('5a4430')); c.rectangle(540, 712, 380, 120); fill(c, hexc('4a3624'))
    rrect(c, 640, 630, 130, 62, 8); fill(c, hexc('1e1e22')); rrect(c, 650, 606, 110, 30, 6); fill(c, hexc('2a2a30'))
    c.rectangle(660, 580, 90, 34); fill(c, hexc('e8dfc8'))
    for k in range(3):
        for j in range(8): ell(c, 655 + j * 14, 650 + k * 12, 4, 4); fill(c, hexc('c9c2a8'))
    for k in range(2): paper(c, 840 + k * 16, 682, 90, 14, 0.03 * k, lines=0)
    # pendant lamps
    for x in (760, 1400):
        c.move_to(x, 138); c.line_to(x, 180); stroke(c, hexc('1a1a1a'), 4)
        c.move_to(x - 70, 230); c.curve_to(x - 60, 180, x + 60, 180, x + 70, 230); c.close_path(); fill(c, hexc('2e4a3a'))
        ell(c, x, 230, 70, 10); fill(c, hexc('f5e2a8'))
STATION_LIGHTS = lambda: [(760, 260, 820, (1.0, 0.9, 0.7), 1.0), (1400, 260, 820, (1.0, 0.9, 0.7), 0.95)]
