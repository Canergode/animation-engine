"""Engine v6 motion demo: planted walk + stop with coat/scarf lag, kneel with anticipation, idle life, arms crossed while talking (smoothed visemes + head nods)."""
import sys, os, subprocess
from engine6 import *

D = 17.0
LINES = [(6.4, 'd9', 'david', "Did you find anything, sir?"), (11.0, 'j9', 'jake', "No. Not a footprint. Not a thread. People leave traces, David. Everyone does.")]
VIS = {}; NOD = {}
for st, key, who, txt in LINES:
    tr, dur = viseme_track(f'vo/t9_{key}.wav'); tr = smooth_vis(tr); VIS[key] = (tr, dur); NOD[key] = nods(tr)

def speech(who, t):
    for st, key, w, txt in LINES:
        if w == who:
            tr, dur = VIS[key]; i = int((t - st) * FPS)
            if 0 <= i < len(tr): return tuple(float(v) for v in tr[i]), float(NOD[key][i])
    return None, 0.0

def cur_line(t):
    for st, key, w, txt in LINES:
        dur = VIS[key][1]
        if st - 0.05 <= t <= st + dur + 0.3: return txt, clamp(min((t - st + 0.05) / 0.2, (st + dur + 0.3 - t) / 0.2))
    return None, 0

JT = (1.2, 260, 860, 250); DT = (1.5, 40, 520, 230)
JX = lambda t: travel2(t, *JT)[0]
DX = lambda t: travel2(t, *DT)[0]
JAKE_KEYS = [(0, 'stand'), (4.1, 'reach_back', 0.6), (5.0, 'inspect', 0.55), (5.95, 'kneel_look', 0.85),
             (9.2, 'stand', 0.75), (10.0, 'reach_back', 0.6), (10.85, 'crossed', 0.55)]
def jake_hand(t):
    if 4.65 <= t < 5.0 or 10.55 <= t < 10.85: return 'pocket', None
    if 5.0 <= t < 10.55: return 'relax', 'magnifier'
    return ('fist' if t >= 11.05 else 'relax'), None
DAVID_KEYS = [(0, 'stand'), (6.3, 'present', 0.45), (8.4, 'stand', 0.5), (12.6, 'pockets', 0.6)]

def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    z = lerp(1.05, 1.32, ease_io(seg(t, 4.0, 11.0))); cx = lerp(560, 900, ease_io(seg(t, 0.5, 8.0))); cy = lerp(560, 600, ease_io(seg(t, 4.0, 11.0)))
    c.save(); camera(c, z, cx, cy)
    paint_bg(c, 'alley', crime_alley, focus=1.0 - 0.6 * ease_io(seg(t, 9.8, 11.0)))
    covered_body(c, 1180, 935, 0.85)
    shd = dict(ground=990, k=0.38, sx=0.45, sy=0.14)
    RIM = dict(dir=(-1, -0.4), col=(1.0, 0.85, 0.6), k=0.55, w=6)
    # Bob trots beside Jake
    bx, bmv = travel2(t, 1.25, 180, 760, 250)
    dog(c, bx, 990, 1, 0.8, t=t, walk=bx / 28 if bmv > 0.05 else None, sniff=seg(t, 5.0, 6.0) * (1 - seg(t, 8.5, 9.0)), tail=0.6)
    # David
    dxp, dmv = travel2(t, *DT)
    dv, dn = speech('david', t)
    dpose = pose_track(DAVID_KEYS, t)
    dsw = spring_sway(DX, t)
    actor(c, lambda cc: walker2(cc, 'david', dxp, 990, 1, 0.97, t, move=dmv, stride=0.68, rest=idle(dpose, t, 1.3), sway=dsw,
                                look=(0.7, 0.2), expr='worried' if dv else 'neutral', vis=dv), rim=RIM, shadow=shd)
    # Jake
    jxp, jmv = travel2(t, *JT)
    jv, jn = speech('jake', t)
    jpose = dict(idle(pose_track(JAKE_KEYS, t), t, 0.4, k=0.6))
    jpose['neck'] = jpose.get('neck', 0) + jn
    jsw = spring_sway(JX, t)
    kneeling = 6.3 < t < 9.6
    jh, jprop = jake_hand(t)
    pocketing = 4.15 < t < 5.0 or 10.0 < t < 10.85
    inspecting = 5.2 < t < 5.95
    actor(c, lambda cc: walker2(cc, 'jake', jxp, 990, 1, 1.0, t, move=jmv, stride=0.7, rest=jpose, sway=jsw,
                                look=(0.8, 0.6) if kneeling else (-0.6, 0.7) if pocketing else (0.9, -0.1) if inspecting else (-0.4 if t > 10.2 else 0.9, 0.0),
                                expr='grim' if not kneeling else 'thinking', vis=jv, prop=jprop,
                                hands=(jh, 'fist' if t >= 11.05 else 'relax')), rim=RIM, shadow=shd)
    c.restore()
    apply_light(c, lightmap([((x - cx) * z + W / 2, (y - cy) * z + H / 2, r * z, col, k) for (x, y, r, col, k) in ALLEY_LIGHTS()], ambient=(0.4, 0.42, 0.52)))
    flush_rims(c)
    fog_band(c, t, H * 0.62, 260, 0.14, hexc('aab2ba'), speed=10, seed=2)
    grade(c, (1.0, 0.93, 0.82), 0.4); vignette(c, 0.45); grain(c, t, 0.035); letterbox(c)
    txt, a = cur_line(t)
    if txt: subtitle(c, 'D', txt, a)
    fi = seg(t, 0, 0.4); fo = seg(D - t, 0, 0.5)
    k = min(fi, fo)
    if k < 1: c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 1 - k); c.fill()
    return surf

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for a in sys.argv[2:]: frame(float(a)).write_to_png(f'out/d9_{a}.png')
    else:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-g', '30', 'out/d9_v.tmp.mp4'], stdin=subprocess.PIPE)
        a, b = int(sys.argv[2]) if len(sys.argv) > 2 else 0, int(sys.argv[3]) if len(sys.argv) > 3 else round(D * FPS)
        for i in range(a, b): p.stdin.write(bytes(frame(i / FPS).get_data()))
        p.stdin.close(); p.wait()
        if p.returncode == 0: os.replace('out/d9_v.tmp.mp4', 'out/d9_v.mp4')
        print('done')
