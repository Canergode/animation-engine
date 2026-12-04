"""Engine v5 showcase: Embankment (rim light, shadows, breath, pipe smoke, press flashes, DOF),
downstairs flat (Max), office at night (rain on glass, newspaper, pocket watch), pocket-watch insert."""
import sys, os, subprocess
from engine5 import *

SHOTS = [('E', 8.6), ('R', 3.4), ('J', 4.0), ('M', 11.0), ('O', 10.4), ('W', 5.0)]
LINES = {'E': [(2.4, 'j1', 'jake')], 'R': [(0.8, 'r1', 'rollins')], 'J': [(1.1, 'j2', 'jake')],
         'M': [(3.0, 'd1', 'david'), (7.7, 'm1', 'max')], 'O': [(1.2, 'd2', 'david'), (5.6, 'j3', 'jake')]}
TXT = {'j1': "His coat is soaked. The stone under him is soaked. But the coin is dry.", 'r1': "He came back?", 'j2': "Or he never left.",
       'd1': "David James. This is Jake Marlow. He lives upstairs.", 'm1': "I know who he is.",
       'd2': "They're calling him the Sovereign Killer now. Very dramatic.", 'j3': "Newspapers need a name. It makes them feel like they know him."}
VIS = {k: viseme_track(f'vo/t8_{k}.wav') for k in TXT}

def vis(sh, who, t):
    for st, key, nm in LINES.get(sh, []):
        if nm == who:
            tr, d = VIS[key]; i = int((t - st) * FPS)
            if 0 <= i < len(tr): return tuple(float(v) for v in tr[i])
    return None

def cur_line(sh, t):
    for st, key, nm in LINES.get(sh, []):
        d = VIS[key][1]
        if st - 0.05 <= t <= st + d + 0.3:
            return TXT[key], clamp(min((t - st + 0.05) / 0.2, (st + d + 0.3 - t) / 0.2))
    return None, 0

def L2S(lights, z, cx, cy):
    return [((x - cx) * z + W / 2, (y - cy) * z + H / 2, r * z, col, k) for (x, y, r, col, k) in lights]

def head_of(who, x, ground, d, pose, s=1.0):
    sp = CAST3[who]; return engine3.fk3(x, ground, d, pose, s * sp.get('height', 1.0))['head']

def fig(c, who, x, ground, d, s, pose, t, rim, shadow, **ex):
    return actor(c, lambda cc: toon_figure(cc, who, x, ground, d, s, pose, t=t, **ex), rim=rim, shadow=shadow)

COLD = dict(dir=(0.25, -1), col=(0.75, 0.85, 1.0), k=0.75, w=7)
REPORTER_FIRES = [(0.7, 3.1, 6.2), (1.9, 5.0, 7.6)]

def emb_scene(c, t, z, cx, cy, focus, sh):
    c.save(); camera(c, z, cx, cy)
    paint_bg(c, 'emb', embankment, focus=focus, r=10)
    shd = dict(ground=990, k=0.32, sx=-0.25, sy=0.12)
    flashes = []
    for i, (rx, who) in enumerate(((1640, 'reporter'), (1790, 'reporter2'))):
        fig(c, who, rx, 935, -1, 0.82, POSES['camera'], t + i, None, None, prop='camera', look=(-0.3, 0.2), expr='neutral')
        flashes.append(PROP_POS.get('flash'))
    barricade(c)
    covered_body(c, 1040, 930, 0.8)
    ell(c, 1110, 902, 9, 9); ink_fill(c, hexc('e8c252'), 2.5)
    jv = vis(sh, 'jake', t)
    Jj = fig(c, 'jake', 830, 995, 1, 1.0, POSES['kneel_touch'], t, COLD, shd, look=(0.6, 0.5), expr='grim' if jv is None else 'neutral', vis=jv)
    Jh = fig(c, 'hale', 1290, 990, -1, 1.0, POSES['hold'], t + 0.6, COLD, shd, prop='pipe', expr='grim', look=(-0.6, 0.3), blink_ph=1.1)
    pipe = PROP_POS.get('pipe')
    rv = vis(sh, 'rollins', t)
    Jr = fig(c, 'rollins', 1440, 990, -1, 1.0, POSES['stand'], t + 1.7, COLD, shd, look=(-0.7, 0.3), expr='worried' if rv else 'neutral', vis=rv, blink_ph=2.0)
    for J, d, s, ph in ((Jj, 1, 1.0, 0.0), (Jh, -1, 1.0, 1.5), (Jr, -1, 0.9, 2.7)):
        breath(c, t, J, d, s, period=4.4, phase=ph, a=0.2)
    c.restore()
    apply_light(c, lightmap(L2S(EMB_LIGHTS(), z, cx, cy), ambient=(0.55, 0.58, 0.68)))
    flush_rims(c)
    if pipe:
        c.save(); c.identity_matrix(); smoke(c, t, pipe[0], pipe[1], scale=z, a=0.3); c.restore()
    fog_band(c, t, H * 0.58, 240, 0.16, hexc('aab2ba'), speed=12, seed=3)
    for f, fires in zip(flashes, REPORTER_FIRES):
        if f: camera_flash(c, t + {'E': 0, 'R': 8.6, 'J': 12.0}[sh], fires, f)

def shot(c, sh, t):
    if sh == 'E':
        k = ease_io(t / 8.6); emb_scene(c, t, lerp(1.0, 1.1, k), lerp(980, 1060, k), 560, 1.0, sh)
    elif sh == 'R':
        hx, hy = head_of('rollins', 1440, 990, -1, POSES['stand'])
        emb_scene(c, t + 8.6, lerp(2.5, 2.6, t / 3.4), hx - 120, hy + 70, 0.0, sh)
    elif sh == 'J':
        hx, hy = head_of('jake', 830, 995, 1, POSES['kneel_touch'])
        f = 1 - ease_io(seg(t, 0.2, 1.3))
        emb_scene(c, t + 12.0, lerp(2.2, 2.35, t / 4.0), hx + 150, hy + 60, f, sh)
    elif sh == 'M':
        push = ease_io(seg(t, 6.6, 9.0))
        z, cx, cy = lerp(1.0, 1.6, push), lerp(960, 1180, push), lerp(560, 470, push)
        c.save(); camera(c, z, cx, cy)
        paint_bg(c, 'flat', downstairs_flat)
        door(c, 40, 330, 200, 490, ease_io(seg(t, 0.1, 1.2)))
        shd = dict(ground=995, k=0.45, sx=0.55, sy=0.2)
        enter = ease_io(seg(t, 0.6, 2.6))
        dx_ = lerp(-260, 0, enter); moving = 0.02 < enter < 0.98
        def wp(ph): return blend(POSES['stand'], walk3(ph), 1.0 if moving else 0.0)
        WARM = dict(dir=(1, -0.35), col=(1.0, 0.8, 0.55), k=0.55, w=6)
        dv = vis('M', 'david', t)
        fig(c, 'david', 400 + dx_, 995, 1, 0.95, wp(dx_ / 45), t, WARM, shd, look=(0.6, 0.0), expr='worried', vis=dv, sway=-0.5 if moving else 0)
        fig(c, 'jake', 610 + dx_, 995, 1, 1.0, wp(dx_ / 50 + 1), t, WARM, shd, look=(0.7, -0.05), expr='grim' if t < 7 else 'suspicious')
        dog(c, 790 + dx_ * 1.1, 995, 1, 0.8, t=t, walk=dx_ / 30 if moving else None, look_up=0.0, tail=0.2)
        mv = vis('M', 'max', t)
        fig(c, 'max', 1290, 995, -1, 1.0, POSES['hands_back'], t, dict(dir=(-1, -0.25), col=(1.0, 0.82, 0.6), k=1.0, w=9), shd,
            look=(-0.75, -0.05), lid=0.42, expr='neutral', vis=mv, blink_ph=3.3)
        c.restore()
        apply_light(c, lightmap(L2S(FLAT_LIGHTS() + [(120, 560, 500, (1.0, 0.85, 0.6), 0.7 * ease_io(seg(t, 0.1, 1.2)))], z, cx, cy), ambient=(0.34, 0.33, 0.4)))
        flush_rims(c)
        lx, ly = (1490 - cx) * z + W / 2, (220 - cy) * z + H / 2
        light_beam(c, [(lx - 140 * z, ly), (lx + 140 * z, ly), (lx - 40 * z, ly + 760 * z), (lx - 520 * z, ly + 760 * z)], col=(0.6, 0.7, 1.0), a=0.1, t=t)
        dust(c, t, [(lx - 140 * z, ly), (lx + 140 * z, ly), (lx - 40 * z, ly + 760 * z), (lx - 520 * z, ly + 760 * z)], n=50, a=0.45, col=(0.75, 0.82, 1.0))
    elif sh == 'O':
        z, cx, cy = lerp(1.05, 1.15, t / 10.4), 1000, 560
        c.save(); camera(c, z, cx, cy)
        paint_bg(c, 'office', jake_office)
        window_rain(c, 1300, 210, 300, 350, t, light=(0.7, 0.8, 1.0))
        shd = dict(ground=990, k=0.35, sx=0.4, sy=0.14)
        LAMP = dict(dir=(-1, -0.6), col=(1.0, 0.82, 0.55), k=0.6, w=6)
        chair(c, 560, 790, d=1)
        dv = vis('O', 'david', t)
        fig(c, 'david', 560, 990, 1, 0.95, POSES['read'], t, LAMP, shd, prop='newspaper', look=(0.5, 0.5) if dv is None else (0.7, -0.1), expr='neutral', vis=dv)
        jv = vis('O', 'jake', t)
        WATCH['time'] = (20, 59, int(t * 1) % 60)
        fig(c, 'jake', 1180, 990, -1, 1.0, POSES['watch'] if t < 5.2 else POSES['stand'], t, dict(dir=(1, -0.5), col=(0.6, 0.7, 1.0), k=0.7, w=7), shd,
            prop='pocketwatch' if t < 5.2 else None, look=(-0.3, 0.8) if t < 5.2 else (-0.7, 0.1), expr='grim', vis=jv)
        dog(c, 1400, 990, -1, 0.8, t=t, sit=1.0, tail=0.3)
        c.restore()
        apply_light(c, lightmap(L2S(OFFICE_LIGHTS(), z, cx, cy), ambient=(0.3, 0.3, 0.4)))
        flush_rims(c)
    else:  # W: pocket watch insert
        c.rectangle(0, 0, W, H); fill(c, hexc('120e0c'))
        g = cairo.RadialGradient(W / 2, H / 2, 50, W / 2, H / 2, 800); g.add_color_stop_rgba(0, 0.32, 0.22, 0.12, 1); g.add_color_stop_rgba(1, 0.05, 0.04, 0.04, 1)
        c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
        sec = 56 + int(t)
        h, m, s_ = (21, 0, sec - 60) if sec >= 60 else (20, 59, sec)
        c.save(); c.translate(W / 2 + 80, H / 2 + 30); c.rotate(-0.06 + 0.02 * math.sin(t * 0.8)); c.scale(lerp(1.0, 1.06, t / 5), lerp(1.0, 1.06, t / 5))
        watch_face(c, 0, 0, 300, h, m, s_)
        c.restore()
        bloom(c, W / 2 - 60, H / 2 - 150, 300, (1, 0.9, 0.7), 0.4)
    grade(c, (1.0, 0.93, 0.82), 0.6 if sh not in ('E', 'R', 'J') else 0.3)
    vignette(c, 0.45)
    grain(c, t, 0.04)
    letterbox(c)
    txt, a = cur_line(sh, t)
    if txt: subtitle(c, 'D', txt, a)

def render(sh, t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    c.set_source_rgb(0, 0, 0); c.paint()
    shot(c, sh, t)
    D = dict(SHOTS)[sh]
    fi = 0.4 if sh in ('E', 'M', 'O', 'W') else 0.0
    fo = 0.4 if sh in ('J', 'M', 'O', 'W') else 0.0
    k = min(seg(t, 0, fi) if fi else 1, seg(D - t, 0, fo) if fo else 1)
    if k < 1: c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 1 - k); c.fill()
    return surf

if __name__ == '__main__':
    os.makedirs('out', exist_ok=True)
    if sys.argv[1] == 'still':
        for a in sys.argv[2:]:
            sh, tt = a.split('@'); render(sh, float(tt)).write_to_png(f'out/d8_{sh}_{tt}.png')
    else:
        for sh in sys.argv[2:] or [s for s, _ in SHOTS]:
            D = dict(SHOTS)[sh]
            p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                  '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-g', '30', f'out/d8_{sh}.tmp.mp4'], stdin=subprocess.PIPE)
            for i in range(round(D * FPS)): p.stdin.write(bytes(render(sh, i / FPS).get_data()))
            p.stdin.close(); p.wait()
            if p.returncode == 0: os.replace(f'out/d8_{sh}.tmp.mp4', f'out/d8_{sh}.mp4')
            print('done', sh, flush=True)
