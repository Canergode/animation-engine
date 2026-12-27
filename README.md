# Toon-Noir Animation Engine

![Two characters talking in a 1945 detective's office, drawn entirely in code](docs/demo.gif)

A 2D animation engine in pure Python. You write a script; it draws the characters, moves their lips to the voice track, chooses camera shots and renders the video. Every frame is drawn in code with [pycairo](https://pycairo.readthedocs.io/): no drawing software, no sprites, no image generation.

It produces *The Sovereign Case*, a 1945 London detective series on the [Jake Marlow](https://www.youtube.com/@JakeMarlow-w8g) YouTube channel, with episodes of 12 minutes and more.

## What it does

- **Script to scene**: a line is `(speaker, text, pause, acting)`. Timing comes from the voice files.
- **Lip sync from audio**: mouth shapes and head nods are extracted from each recording.
- **Acting**: 14 emotions with smooth transitions, listeners who react, and gestures that land on stressed words. Each character has their own manner.
- **Automatic camera**: wide, two-shot, close-up and reaction shots, with slow push-ins on serious lines.
- **Rigged characters**: forward kinematics plus two-bone IK, planted walk cycles, jointed hands.
- **Look**: ink outlines, light maps, rim light, cast shadows, fog, rain, film grain.
- **Fight choreography**: attacks and defences defined as timed beats.

## Quick start

You need Python 3.10+, [ffmpeg](https://ffmpeg.org/) on your PATH and, for the right look, the free *Crimson Text* font. On Linux and macOS, pycairo also needs the cairo library (`libcairo2-dev` or `brew install cairo pkg-config`).

```bash
git clone https://github.com/Canergode/animation-engine.git
cd animation-engine
pip install -r requirements.txt

python examples/mini_episode/scene.py still 2     # one frame
python examples/mini_episode/scene.py video       # the scene above, with voices
```

## Writing a scene

```python
SCENES = {'s01': [
    ('david', "What's wrong with the clock?", 0.4, dict(emo='curious')),
    ('jake',  "Nothing. That's the problem.", 0.6, dict(emo='suspicious', push=True, react={'david': 'surprised'})),
]}
```

```python
st = stage9.Stage('s01')
st.bg = stage9.office_bg(night=True)
st.add(stage9.Actor('david', 'david', 640, 1))
st.add(stage9.Actor('jake', 'jake', 1060, -1))
stage9.save_video(st, 'scene.mp4')
```

| Option | Values |
|---|---|
| `emo` | neutral, calm, focused, suspicious, curious, surprised, stunned, worried, sad, angry, annoyed, amused, warm, cold |
| `arm` | small, offer, both, precise, point, chop, chest, shrug, none. Left out: chosen from the character's manner |
| `react` | what a listener feels, for example `{'david': 'stunned'}` |
| `push` | slow camera move towards the speaker |

The full example is in [`examples/mini_episode`](examples/mini_episode). `make_voices.py` there speaks a new script with the open Kokoro TTS model.

## How the code is organised

The engine grew version by version while the series was being made. Each module builds on the one before it.

| Module | Adds |
|---|---|
| `engine.py`, `engine3.py` | canvas, camera, light, weather; the character renderer |
| `interiors3.py`, `engine4.py` | sets, cast, poses, props |
| `engine5.py`, `engine6.py` | rim light, shadows, lip sync, planted walking |
| `engine7.py`, `engine8.py` | inverse kinematics, gripped props, pose blending |
| `engine9.py` | faster compositing, emotions, listener reactions |
| `engine10.py`, `engine11.py` | gesture planning, wrists, jointed fingers |
| `fight8.py` | fight choreography |
| `stage9.py` | the scene system that ties it together |

## Tests

```bash
python -m unittest discover -s tests -v
```

21 tests check, among other things, that joints never jump between frames, feet stay planted and the fast compositing matches the original.

## Credits

Created by [Caner](https://github.com/Canergode), developed with Claude as an AI coding assistant. The fight system and parts of `engine8.py` are adapted from a friend's fork of this project. Example voices: Kokoro TTS.

MIT licensed, see [LICENSE](LICENSE).
