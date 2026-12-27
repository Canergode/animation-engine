"""A complete talking scene in about 20 lines: two characters, an office at night, automatic camera, lip sync and acting.

python scene.py still 2 5.5      -> out/still_2.png, out/still_5.5.png
python scene.py video            -> out/scene.mp4 (with voices)
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import stage9 as S
S.load(HERE)

def build():
    st = S.Stage('s01')
    st.bg = S.office_bg(night=True); st.lights = lambda t: S.OFFICE_LIGHTS(); st.ambient = (0.46, 0.43, 0.5)
    st.wide = (1.12, 900, 598)
    warm = dict(dir=(1, -0.5), col=(1.0, 0.85, 0.6), k=0.55, w=6)
    st.add(S.Actor('david', 'david', 640, 1, 0.97, rim=warm, seed=1.1))
    st.add(S.Actor('jake', 'jake', 1060, -1, rim=warm, seed=0.6))
    return st

def add_voices(st, out):
    """put every line at the time the stage planned for it"""
    n = len(st.T.lines); files = sum((['-i', f'{HERE}/vo/s01_{i}.wav'] for i in range(n)), [])
    delay = ''.join(f'[{i + 1}:a]adelay={round(st.T.s[i] * 1000)}[a{i}];' for i in range(n))
    mix = ''.join(f'[a{i}]' for i in range(n)) + f'amix=inputs={n}:normalize=0,apad[a]'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', out + '.silent.mp4', *files, '-filter_complex', delay + mix,
                    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-shortest', out], check=True)
    os.remove(out + '.silent.mp4')

if __name__ == '__main__':
    os.makedirs(HERE + '/out', exist_ok=True); st = build()
    if sys.argv[1:2] == ['video']:
        out = HERE + '/out/scene.mp4'; S.save_video(st, out + '.silent.mp4'); add_voices(st, out); print(out)
    else:
        for t in sys.argv[2:] or ['2']: S.render_frame(st, float(t)).write_to_png(f'{HERE}/out/still_{t}.png')
