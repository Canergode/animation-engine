"""An interview at the station, one minute long: extras, a walk towards the lens, insert shots, a man who lies, a grabbed collar, handcuffs.
python examples/interview/scene.py video     # needs ffmpeg;  still 37 = one frame;  qa = the automatic checks"""
import sys, os, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__)) + '/'; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.dirname(HERE)))]
import stage9 as S9; import engine14 as F; from engine14 import *; import engine4, engine5, engine3, engine12, qa14
from interiors3 import police_station; import soundfile as sf, importlib.util
P0 = HERE; sp_ = importlib.util.spec_from_file_location('interview_script', P0 + 'script.py'); SCR = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(SCR)
CAST3['pell'] = dict(skin='e6c2a6', hair='6a5a48', coat='5e5a4c', trousers='3a3834', shoes='1c1a1a', scarf=None, hat='none', hairstyle='short', hatcol='000000', brow='5a4a3a', height=.97, build=.94, jaw='round', iris='6a7a6a', coatlen=.95, vest='6a4a3a', tired=True)
CAST3['clara'] = dict(skin='efccb4', hair='8a4a2a', coat='6a3440', trousers='4a3a3a', shoes='241c18', scarf='c9b08a', hat='none', hairstyle='short', hatcol='000000', brow='6a3a22', height=.9, build=.86, jaw='round', iris='4a6a8a', coatlen=1.15, flare=.8, lashes=True, lips='b04a50', bun=True, legw=.76)
for k_, v_ in CAST3.items(): v_['who'] = k_
XS = make_extras(14, 7); [CAST3[k_].update(who=k_) for k_ in XS]
LN = SCR.SCENES['q1']; META = json.load(open(P0 + 'vo/meta.json')); PH = json.load(open(P0 + 'vo/phon.json')); s, e = [], []; t_ = 0.0
for i, l in enumerate(LN): t_ += l[2]; s.append(t_); say(l[0], t_, P0 + f'vo/q1_{i}.wav', PH[f'vo/q1_{i}.wav']); t_ += META[f'vo/q1_{i}.wav']; e.append(t_)
D = t_ + SCR.TAIL['q1']
for who in ('jake', 'rollins', 'pell', 'clara'): E13 = engine13.life(who, 0, dict(me=[(s[i], e[i], l[1]) for i, l in enumerate(LN) if l[0] == who], them=[(s[i], e[i], l[1]) for i, l in enumerate(LN) if l[0] != who]))
SK = lambda w: CAST3[w]['skin']; CO = lambda w: CAST3[w]['coat']; WARM = dict(dir=(1, -.6), col=(1, .85, .6), k=.5, w=6); COLD = dict(dir=(-1, -.5), col=(.62, .74, 1.0), k=.7, w=6)
def k2(t, a, b, f=.35, g=None): return ease_io(seg(t, a, a + f)) * (1 - ease_io(seg(t, b - (g or f), b)))
# -------- 1. the station: a room full of people
_hall = [None]
def hall_bg(c):
    if _hall[0] is None: S = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); police_station(cairo.Context(S)); _hall[0] = S
    c.set_source_surface(_hall[0], 0, 0); c.paint()
def counter(c, x0, x1, y):
    c.rectangle(x0, y, x1 - x0, 260); ink_fill(c, hexc('4a3320'), 5); [(c.rectangle(x0 + 24 + i * 132, y + 44, 104, 180), ink_fill(c, hexc('3c2818'), 3)) for i in range(int((x1 - x0 - 30) // 132))]; c.rectangle(x0 - 16, y - 8, x1 - x0 + 32, 22); ink_fill(c, hexc('6a4a2c'), 4)
def shot_hall(c, t, u):
    z = 1.10 + .02 * u; cx = lerp(880, 1010, ease_io(seg(u, 0, 4))); c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-cx, -560); hall_bg(c)
    def back(q): extra(q, XS[0], 470, 850, 1, .74, t, 'talk', .4); extra(q, XS[1], 600, 852, -1, .74, t, 'listen', 1.3); extra(q, XS[2], 1440, 848, -1, .74, t, 'read', 2.2); extra(q, 'bobby', 1580, 850, 1, .74, t, 'talk', .9); extra(q, XS[4], 1735, 852, -1, .74, t, 'listen', 2.7)
    far(c, back, .26); counter(c, 1240, 2100, 800)
    def mid(q): extra(q, XS[6], 640, 0, 1, .01, t, 'wait', 1.7)
    far(c, mid, .12); x = 640 + 130 * u
    def us(q):
        for w, dx, sd in (('rollins', 196, 1.1), ('jake', 0, .6)): X_ = x + dx; pz, xr = engine6.planted_x(w, X_, 1, 1.0, .9); toon_figure13(q, w, xr, 985, 1, 1.0, dict(pz), t, ('relax', 'relax'), blink_ph=sd, look=(.5, 0), lid=.2, hatshadow=.4, yaw=70)
    engine5.actor(c, us, rim=WARM); c.restore()
    def fg(q): extra(q, XS[9], 240 + 30 * u, 1420, 1, 1.75, t, 'wait', 1.9, yaw=150)
    far(c, fg, .62, (.03, .03, .06), 9); apply_light(c, lightmap([(700, 260, 900, (1, .88, .66), .9), (1400, 260, 900, (1, .88, .66), .85)], (.50, .50, .56))); engine5.flush_rims(c)
# -------- 2. walking towards the lens
HZ = 500; VW = 215
def proj(z, x=0.0): k = 900.0 / z; return W / 2 + x * k, HZ + 330 * k, k
def shot_walk(c, t, u):
    lamps = corridor(c, t, VW * u + 300, hz=HZ); L = []
    for w, x, act, yaw, z0, v in ((XS[3], 350, 'walk', 178, 300, 1), (XS[5], -430, 'read', 40, 2400, 0), ('bobby', 440, 'wait', -30, 3300, 0)):
        z = (z0 + (VW + 190) * u if v else z0 + VW * u)
        if z > 420: L.append((z, w, x, act, yaw))
    for z, w, x, act, yaw in sorted(L, reverse=True):
        X_, Y_, k = proj(z, x); far(c, lambda q: extra(q, w, X_, Y_, 1, k * .98, t, act, x * .01, yaw=yaw, **({'dist': 190 * u * k} if act == 'walk' else {})), min(.6, .12 + z / 9000))
    def us(q):
        for w, x, yaw, sd in (('rollins', 118, -9, 1.1), ('jake', -118, 9, .6)):
            X_, Y_, k = proj(815, x); lean = .55 if t > s[1] - .3 and w == 'rollins' or t < s[1] - .1 and w == 'jake' else .15; toon_figure13(q, w, X_, Y_, 1 if w == 'jake' else -1, k, walk_pose((VW * u + (60 if w == 'rollins' else 0)) * k, k * CAST3[w].get('height', 1), .85), t, ('relax', 'relax'), blink_ph=sd + 3, yaw=yaw + (13 if w == 'jake' else -13) * lean, lid=.2, look=(.3, 0), hatshadow=.45, brow=.1)
    engine5.actor(c, us, rim=WARM); apply_light(c, lightmap(lamps[-4:] + [(960, 330, 900, (1, .88, .66), .55)], (.50, .49, .52))); engine5.flush_rims(c)
# -------- 3. the interview room
TB = (800, 1190, 752)
def room(c, t):
    c.rectangle(0, 0, W, 830); fill(c, hexc('5c6258')); r = random.Random(8)
    for y in range(14):
        for x in range(-1, 17): c.rectangle(x * 122 + (y % 2) * 61, y * 60, 120, 58); q = r.uniform(-.02, .02); fill(c, (.36 + q, .385 + q, .345 + q, 1))
    c.rectangle(0, 560, W, 270); fill(c, hexc('3e4a42')); c.rectangle(0, 554, W, 10); fill(c, hexc('2a332d')); c.rectangle(0, 822, W, 14); fill(c, hexc('1d2420')); c.rectangle(0, 834, W, 260); fill(c, hexc('35332d')); [(c.move_to(960 + i * 90, 834), c.line_to(960 + i * 230, H), c.set_source_rgba(.13, .13, .11, .8), c.set_line_width(2), c.stroke()) for i in range(-14, 15)]
    c.rectangle(1500, 210, 210, 150); ink_fill(c, hexc('1d2434'), 8); [(c.rectangle(1530 + i * 34, 210, 7, 150), fill(c, hexc('14161c'))) for i in range(5)]; c.rectangle(150, 300, 250, 530); ink_fill(c, hexc('3a2718'), 6); c.rectangle(180, 335, 190, 200); ink_fill(c, hexc('2f1f13'), 4); ell(c, 374, 590, 10, 10); ink_fill(c, hexc('b08d3e'), 3)
def table(c, t, photo=True):
    a, b, y = TB
    for x in (a + 26, b - 44): c.rectangle(x, y + 10, 20, 230); ink_fill(c, hexc('4a301c'), 4)
    c.rectangle(a - 20, y - 6, b - a + 40, 22); ink_fill(c, hexc('6a462a'), 5)
    if photo: poly(c, [(985, y - 8), (1060, y - 8), (1076, y - 14), (1003, y - 14)]); ink_fill(c, hexc('e8dfc8'), 2.4)
def lamp(c, t, sw=0.0):
    x, y = 985 + sw * 60, 250; c.move_to(985, 0); c.line_to(x, y - 40); c.set_source_rgba(.06, .06, .07, 1); c.set_line_width(5); c.stroke(); c.save(); c.translate(x, y); c.rotate(-sw * .25); c.move_to(-88, 24); c.curve_to(-66, -44, 66, -44, 88, 24); c.close_path(); ink_fill(c, hexc('2c4438'), 5); ell(c, 0, 24, 86, 12); fill(c, hexc('fff2c8')); c.restore(); return x, y
GR = s[8] - .75; RL = e[9] + .55; HS = RL + 1.0             # grab, let go, the hand on the shoulder
def grabk(t): return ease_out(seg(t, GR, GR + .22)) * (1 - ease_io(seg(t, RL, RL + .6))) if 'ease_out' in globals() else (1 - (1 - seg(t, GR, GR + .22)) ** 3) * (1 - ease_io(seg(t, RL, RL + .6)))
def pell_ex(t, wide=True):
    ex = dict(look=(.5, .1), lid=.16, blink_ph=2.4 if wide else 5.1, curve=-.2); g = grabk(t)
    lie = k2(t, s[4] - 1.2, s[6] - 1.6, .5); mood(ex, lie=.9 * lie); ex['lying'] = lie; fe = ease_io(seg(t, s[6] - 1.6, s[6] - .4)) * (1 - .45 * ease_io(seg(t, s[9] - .6, s[9] + .3))) * (1 - .8 * seg(t, HS, HS + 1)); mood(ex, fear=.75 * fe); sh = k2(t, e[7] - .5, GR + .3, .25); mood(ex, shock=.6 * sh); cr = ease_io(seg(t, s[9] - 1.0, s[9] + .5)) * (1 - .3 * seg(t, HS, HS + 2)); mood(ex, cry=cr)
    if t > s[9]: ex['look'] = (.3, .45)
    if lie > .5 and t < s[4]: ex['look'] = (-.5, .3)
    if g > 0: ex['look'] = (.9, -.25)
    return ex
LAP = {'rest3': 'lap'}
def sit_pose(t): g = grabk(t); p_ = dict(POSES['sit']); p_['torso'] = .06 + .30 * g - .10 * k2(t, e[7] - .3, GR + .1, .3) + .07 * ease_io(seg(t, RL + .1, RL + 1.4)); p_['neck'] = .05 - .42 * g + .30 * ease_io(seg(t, RL + .1, RL + 1.4)); return p_
def two(c, t, u, z=1.2, cx=985, cy=640, push=.02):
    zz = z + push * u; kick = math.exp(-max(0, t - GR - .16) * 7) * (t > GR + .16); c.save(); c.translate(W / 2 + 9 * kick * math.sin(t * 60), H / 2 + 7 * kick * math.sin(t * 71)); c.scale(zz, zz); c.translate(-cx, -cy); room(c, t); g = grabk(t); ps = {}
    def rol(q):
        k = ease_io(seg(t, RL + .2, HS)); X_ = 480 if t < c0[13] else 1430; ex = dict(blink_ph=1.6, look=(.4, .1), lid=.2, hatshadow=.2); mood(ex, doubt=.5 * (1 - k))
        toon_figure13(q, 'rollins', X_, 905, 1 if t < c0[13] else -1, .93, 'stand' and dict(POSES['stand']), t, ('relax', 'relax'), yaw=48 if t < c0[13] else -52, **ex)
    far(c, rol, .22)
    engine4.chair(c, 1336, 866, 1)
    def both(c):
        ps['J'] = J = toon_figure13(c, 'pell', 1330 - 26 * g, 990 - 14 * g, -1, 1.0, sit_pose(t), t, ('relax', 'relax'), yaw=-62, **pell_ex(t), **LAP); nx, ny = J['rx'] + (J['neck'][0] - J['rx']) * .88, J['neck'][1]; col = (nx - 14, ny + 44); ps['col'] = (nx, ny)
        if t > HS - .1: k = ease_io(seg(t, HS - .1, HS + .25)); hand_on(c, J['rx'] + (J['sh'][0] - J['rx']) * .88 + 44, lerp(J['sh'][1] - 50, J['sh'][1] + 12, k), 2.3, .93, SK('rollins'), CO('rollins'), -1)
        table(c, t)
        if g > .75: [pulled_lapel(c, (nx + dx_, ny + 6), w_ + np.array([20, -2]), 1.0, CO('pell'), 1, lo_) for w_, dx_, lo_ in zip(grab_collar((nx, ny), 1)[::-1], (-10, 6), (70, 104))]
        jak(c)
    def jak(q):
        wr = grab_collar(ps['col'], 1)
        p_ = blend(dict(POSES['stand']), {**POSES['stand'], 'torso': .62, 'neck': -.34, 'th_n': .16, 'th_f': -.30}, g); ex = dict(blink_ph=.6, look=(.6, .1), lid=.22, hatshadow=.5); mood(ex, cold=.8 * (1 - g), rage=.9 * g); hand = ('relax', 'relax')
        if t > GR - .3 and g > 0: ex.update(xy_n=(*wr[0], g, -.5, 1.08), xy_f=(*wr[1], g, -.5, 1.08)); hand = ('fist', 'fist')
        ps['jake'] = toon_figure13(q, 'jake', lerp(700, 930, g), 990, 1, 1.0, p_, t, hand, yaw=66, **ex)
    engine5.actor(c, both, rim=WARM); lx, ly = lamp(c, t, .25 * math.sin((t - GR) * 4.4) * math.exp(-max(0, t - GR) * .5) * (t > GR)); c.restore(); f = lambda x, y: ((x - cx) * zz + W / 2, (y - cy) * zz + H / 2); apply_light(c, lightmap([(*f(lx, ly + 330), 640 * zz, (1, .86, .58), 1.1), (*f(lx, ly), 260 * zz, (1, .9, .7), .5)], (.30, .32, .42))); engine5.flush_rims(c)
_dm = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8)
def blurbg(c, z, cx, cy, n=15):
    S = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); q = cairo.Context(S); q.translate(W / 2, H / 2); q.scale(z, z); q.translate(-cx, -cy); room(q, 0); lamp(q, 0); S.flush(); a = np.ndarray((H, W, 4), np.uint8, S.get_data()); a[:] = cv2.blur(cv2.blur(a, (n, n)), (n, n)); S.mark_dirty(); c.set_source_surface(S, 0, 0); c.paint()
def close(c, t, u, who, yaw, sc, x, y, bg, pose, ex, over=None, hands=('relax', 'relax'), push=.02, light=-1, front=None):
    """a close shot from an angle: the head of the person sits at (x, y)."""
    z = 1 + push * u; hx, hy = 3 * math.sin(t * 1.1), 2.4 * math.sin(t * 1.5 + 1); blurbg(c, bg[0] * z, *bg[1:]); c.save(); c.translate(W / 2 + hx, H / 2 + hy); c.scale(z, z); c.translate(-W / 2, -H / 2); d = 1 if yaw >= 0 else -1; log, engine3.HEAD_LOG = engine3.HEAD_LOG, None
    CAPTURE.update(on=True, got={}); toon_figure13(cairo.Context(_dm), who, 0, 0, d, 1.0, pose, t, hands, **ex); CAPTURE['on'] = False; engine3.HEAD_LOG = log; p, J, pr_ = CAPTURE['got'][who]; hh = -J['head'][1] / p.s; k = sc * p.s
    engine5.actor(c, lambda q: draw_yaw(q, p, dict(J), t, yaw, x - (J['head'][0]) * d / p.s * math.sin(math.radians(yaw)) * k, y + hh * k, s=k, eye=hh - 20) and front and front(q, x, y, k), rim=dict(dir=(-light, -.7), col=(1, .86, .6), k=.6, w=6))
    c.restore(); apply_light(c, lightmap([(x + light * 330, 260, 1050, (1, .84, .56), .95), (x - light * 700, 500, 800, (.45, .55, .85), .45)], (.42, .43, .55))); engine5.flush_rims(c)
    if over: far(c, lambda q: toon_figure13(q, over[0], over[2] + hx * 1.6, over[3], 1, 2.6, dict(POSES[over[4]]), t, blink_ph=8.0, yaw=over[1], mindless=True), .55, (.02, .02, .05), 8)
JB, PB = (1.9, 545, 470), (1.9, 1480, 460)
def pell_cu(c, t, u, sc=1.9, over=True, y=470): close(c, t, u, 'pell', -34, sc, 1010, y, PB, sit_pose(t), {**pell_ex(t, False), **LAP}, over=('jake', 152, 300, 1960, 'stand') if over else None, light=-1, push=.03)
def jake_cu(c, t, u, sc=1.8, push=.03, over=True):
    ex = dict(blink_ph=6.2, look=(.45, .1), lid=.24, hatshadow=.55); mood(ex, cold=.9); close(c, t, u, 'jake', 34, sc, 900, 470, JB, dict(POSES['stand']), ex, over=('pell', -152, 1640, 1900, 'stand') if over else None, light=1, push=push)
def beg(c, t, u):
    def fists(q, x, y, k):
        n = (x - 6 * k, y + 124 * k + 3 * math.sin(t * 17)); fs_ = ((n[0] - 58 * k, n[1] - 6 * k), (n[0] - 44 * k, n[1] + 40 * k)); [pulled_lapel(q, (x + dx_ * k, y + 84 * k), f_, k, CO('pell'), 1, lo_) for f_, dx_, lo_ in zip(fs_, (-8, 8), (72, 108))]
        for a, b in (((n[0] - 520, n[1] + 330), (n[0] - 58 * k, n[1] - 6 * k)), ((n[0] - 420, n[1] + 460), (n[0] - 44 * k, n[1] + 40 * k))): a, b = np.array(a), np.array(b); v = (b - a) / np.hypot(*(b - a)); engine12._chain(q, [(a, 40 * k), (b - v * 24 * k, 29 * k)], hexc(CO('jake')), k * .8); hand11(q, tuple(b - v * 12 * k), tuple(b - v * 60 * k), 1, k * 1.22, 'fist', hexc(SK('jake')))
    ex = pell_ex(t, False); ex['look'] = (.5, -.1 + .5 * k2(t, s[9] + .2, s[9] + 1.6, .4)); p_ = sit_pose(t); p_['torso'] = .20; p_['neck'] = -.10 + .1 * math.sin(t * 1.3); close(c, t, u, 'pell', -48, 2.05, 1010, 450, PB, p_, {**ex, **LAP}, light=-1, push=.025, front=fists)
# -------- 4. led away, seen from behind
def shot_away(c, t, u):
    lamps = corridor(c, t, 300, hz=HZ, seed=9); L = [(2100, XS[8], -430, 40), (2700, XS[10], 420, -50)]
    for z, w, x, yaw in reversed(L): X_, Y_, k = proj(z, x); far(c, lambda q: extra(q, w, X_, Y_, 1 if yaw > 0 else -1, k, t, 'listen', x * .01, yaw=yaw), .25)
    z = 800 + 175 * u; got = {}
    def us(q):
        X_, Y_, k = proj(z, -78); st_ = lambda w, o: walk_pose((175 * u + o) * 1.0, CAST3[w].get('height', 1), .75)
        def cuffs(c_, p, J, f_, yaw, s_, t2): got['el'] = max((f_(-6, q_ * 66, 392)[0] for q_ in (-1, 1)), key=lambda z_: z_[0]); handcuffs(c_, np.array(J['got_n']) - [0, 6 * s_], np.array(J['got_f']) - [0, 6 * s_], s_ * 1.0)
        P_ = st_('pell', 0); P_['neck'] = P_.get('neck', 0) + .25; toon_figure13(q, 'pell', X_, Y_, 1, k, P_, t, ('fist', 'fist'), blink_ph=9.0, yaw=176, mindless=True, grip3={'n': (-52, 24, 318), 'f': (-52, -24, 318)}, after=cuffs)
        X2, Y2, k = proj(z, 92); toon_figure13(q, 'rollins', X2, Y2, 1, k, st_('rollins', 70), t, ('relax', 'fist'), blink_ph=9.5, yaw=172, mindless=True, xy_f=(got['el'][0] + 6 * k, got['el'][1], 1.0, .6))
    engine5.actor(c, us, rim=WARM); apply_light(c, lightmap(lamps[-4:], (.46, .46, .52))); engine5.flush_rims(c)
# -------- 5. carried home: one person holds up another
def shot_carry(c, t, u):
    z = 1.12 + .012 * u; cx = 900 + 16 * u; c.save(); c.translate(W / 2, H / 2 + 20); c.scale(z, z); c.translate(-cx, -640); engine4.docks(c, t); far(c, lambda q: [extra(q, 'bobby', 1650, 880, -1, .78, t, 'wait', 1.2), extra(q, XS[11], 1790, 884, -1, .78, t, 'listen', 2.0)], .30); x = 620 + 52 * u; G_ = 985; yaw = 34; k = 1.0
    ch = 66 * u + 5 * math.sin(u * 5.6); sw = .018 * math.sin(u * 5.6); PJ = walk_pose(52 * u / math.sin(math.radians(yaw)) + 40, 1.0, .55); PC = walk_pose(52 * u / math.sin(math.radians(yaw)), .9, .45, 'clara'); PC['torso'] += .16; PC['neck'] = PC.get('neck', 0) + .30 - .28 * k2(t, s[12] - .4, e[12] + .6, .5); PJ['torso'] += .08; J_ = {}
    ej = dict(blink_ph=4.1, look=(.6, .15), lid=.24, hatshadow=.45); mood(ej, kind=.8); ec = dict(blink_ph=4.7, look=(-.3, .3) if t > s[12] - .4 else (.1, .7), lid=.1); mood(ec, weak=.9 - .4 * k2(t, s[12] - .3, D, .5), cry=.35, relief=.5 * ease_io(seg(t, s[12], s[12] + 1)))
    log, engine3.HEAD_LOG = engine3.HEAD_LOG, None; q0 = cairo.Context(_dm); xj, xc = x, x + 128; jj = toon_figure13(q0, 'jake', xj, G_, 1, k, PJ, t, blink_ph=4.1, yaw=yaw, skiparm=('n', 'f'), mindless=True); jc = toon_figure13(q0, 'clara', xc, G_, 1, k, PC, t, blink_ph=4.7, yaw=yaw, skiparm=('n', 'f'), mindless=True); engine3.HEAD_LOG = log
    sj, sc = jj['sh_f'] if jj['sh_f'][0] > jj['sh_n'][0] else jj['sh_n'], jc['sh_n'] if jc['sh_n'][0] < jc['sh_f'][0] else jc['sh_f']; qj = 'f' if jj['sh_f'][0] > jj['sh_n'][0] else 'n'; qc = 'n' if jc['sh_n'][0] < jc['sh_f'][0] else 'f'; so = jj['sh_n' if qj == 'f' else 'sh_f']; co = jc['sh_f' if qc == 'n' else 'sh_n']
    def us(q):
        waist = np.array([xc + 40, sc[1] + 138]); nk = np.array([xj + 4, sj[1] - 16]); engine12._chain(q, [(sj, 35), ((sj + waist) / 2 + [0, 26], 31), (waist, 27)], shade(hexc(CO('jake')), .82), 1.0); engine12._chain(q, [(sc, 28), ((sc + nk) / 2 + [6, -12], 27), (nk, 25)], hexc(CO('clara')), 1.0)
        toon_figure13(q, 'clara', xc, G_, 1, k, PC, t, ('relax', 'relax'), yaw=yaw, skiparm=(qc,), **ec); toon_figure13(q, 'jake', xj, G_, 1, k, PJ, t, ('relax', 'relax'), yaw=yaw, skiparm=(qj,), **ej)
        hand_on(q, waist[0] + 10, waist[1] + 4, -.25, .98, SK('jake'), None, 1); hand_on(q, so[0] - 2, so[1] + 26, 1.9, .86, SK('clara'), CO('clara'), -1)
    engine5.actor(c, us, rim=COLD); c.restore(); apply_light(c, lightmap([(420, 330, 1000, (.60, .72, 1), .75), (1350, 520, 900, (1, .82, .54), .85)], (.40, .43, .60))); engine5.flush_rims(c)
NT = ['A. Pell, 34. No fixed work.', 'Left the pub at ten.', 'Walked home in the rain.', 'Coat: dry.']
c0 = [0, 3.7, e[2] + .25, e[2] + 2.75, e[2] + 4.45, s[3] - 1.55, e[3] + .55, e[4] + .45, e[5] + .4, s[6] - .55, e[6] + .45, e[7] + .5, GR - .35, s[9] - .45, e[9] + .3, s[10] - .5, e[10] + .45, s[11] - 1.6, D]
SH = [shot_hall, shot_walk, lambda c, t, u: ins_note(c, u, t, NT, (.15, 1.15), (1.5, 1.85)), lambda c, t, u: ins_knob(c, u, t, CO('jake'), SK('jake')), lambda c, t, u: two(c, t, u, 1.06, 960, 600), lambda c, t, u: ins_photo(c, u, t, 'clara', CO('jake'), SK('jake'), (1.0, 1.3)), pell_cu, jake_cu,
      lambda c, t, u: ins_clock(c, u, t), lambda c, t, u: pell_cu(c, t, u, 2.15, False), lambda c, t, u: jake_cu(c, t, u, 2.05, .035, False), lambda c, t, u: pell_cu(c, t, u, 2.35, False), lambda c, t, u: two(c, t, u, 1.52, 1090, 560, .03), beg, lambda c, t, u: two(c, t, u, 1.25, 1040, 610), lambda c, t, u: ins_cuffs(c, u, t, SK('pell'), CO('pell'), SK('rollins'), CO('rollins'), (.95, 1.75)), shot_away, shot_carry]
def frame(t):
    S = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(S); i = next((k for k in range(len(SH)) if t < c0[k + 1]), len(SH) - 1); SH[i](c, t, t - c0[i]); vignette(c, .42); grade(c, (1.0, .97, .92), .6); grain(c, t, .03); letterbox(c); k = min(seg(t, 0, .5), seg(D - t, 0, .9), clamp(abs(t - c0[17]) / .35))
    if k < 1: c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 1 - k); c.fill()
    for a, b, l in zip(s, e, LN): S9.sub2(c, False, l[1], clamp(min((t - a + .05) / .15, (b + .3 - t) / .2)))
    return S
if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'info': print('D', round(D, 2), 's', [round(q, 2) for q in s], 'cuts', [round(q, 2) for q in c0], 'GR', GR, 'RL', RL)
    elif m == 'sheet':
        a, b, d_ = map(float, sys.argv[2:5]); ts = np.arange(a, min(b, D), d_); O = cairo.ImageSurface(cairo.FORMAT_RGB24, 5 * 384, -(-len(ts) // 5) * 164); o = cairo.Context(O)
        for i, u in enumerate(ts): f = frame(float(u)); o.save(); o.rectangle(i % 5 * 384, i // 5 * 164, 380, 160); o.clip(); o.translate(i % 5 * 384, i // 5 * 164 - 27); o.scale(380 / W, 380 / W); o.set_source_surface(f, 0, 0); o.paint(); o.restore(); text(o, f'{u:.2f}', i % 5 * 384 + 30, i // 5 * 164 + 20, 18, (1, 1, 0, 1))
        O.write_to_png(sys.argv[5])
    elif m == 'still': frame(float(sys.argv[2])).write_to_png('still.png'); print('still.png')
    elif m == 'qa': qa14.report(qa14.check(frame, D if len(sys.argv) < 4 else float(sys.argv[3]), float(sys.argv[2]) if len(sys.argv) > 2 else 0, ignore=[(c0[2], c0[4], 'pop'), (c0[5], c0[6], 'all'), (c0[15], c0[16], 'pop'), (GR, GR + .3, 'jump'), (GR, GR + .3, 'pop')]))
    else:
        n = round(D * 30); sr = 24000; mix = np.zeros(int(D * sr) + sr)
        for i, q in enumerate(s): v, sr = sf.read(P0 + f'vo/q1_{i}.wav'); k = int(q * sr); mix[k:k + len(v)] += v
        sf.write('interview.wav', mix[:int(D * sr)], sr); p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-i', 'interview.wav', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', 'interview.mp4'], stdin=subprocess.PIPE)
        for i in range(n):
            p.stdin.write(bytes(frame(i / 30).get_data()))
            if i % 150 == 0: print(f'{i}/{n}', flush=True)
        p.stdin.close(); assert p.wait() == 0; print('interview.mp4')
