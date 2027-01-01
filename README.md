# Toon-Noir Animation Engine

![Two characters talking in a 1945 detective's office, drawn entirely in code](docs/demo.gif)

A 2D animation engine in pure Python. You write a script; it draws the characters, moves their lips to the voice track, chooses camera shots and renders the video. Every frame is drawn in code with [pycairo](https://pycairo.readthedocs.io/): no drawing software, no sprites, no image generation.

It produces *The Sovereign Case*, a 1945 London detective series on the [Jake Marlow](https://www.youtube.com/@JakeMarlow-w8g) YouTube channel, with episodes of 12 minutes and more.

## What it does

- **Script to scene**: a line is `(speaker, text, pause, acting)`. Timing comes from the voice files.
- **Lip sync from audio**: the phonemes of a line are aligned to the recording, so an *f* tucks the lip, an *m* closes the mouth and an *o* rounds it. Head nods land on stressed syllables.
- **Acting**: 14 emotions with smooth transitions, listeners who react, and gestures that land on stressed words. Each character has their own manner.
- **Automatic camera**: wide, two-shot, close-up and reaction shots, with slow push-ins on serious lines.
- **Rigged characters**: forward kinematics plus two-bone IK, planted walk cycles, jointed hands.
- **Any angle**: the same body drawn from the side, front, back and everything between, with over-the-shoulder shots.
- **Feelings that mix**: fear, tears, doubt or a lie are amounts that can be blended and faded. A liar blinks too often and looks away at the wrong moment.
- **Touch**: a collar grabbed with both fists, a hand on a shoulder, handcuffs, one person holding up another.
- **Extras and insert shots**: generated passers-by with something to do, and close-ups of a photograph, a clock, a notebook or a door knob.
- **Thinking faces**: a breath before speaking, glances away while finding the words, swallowing, small doubts.
- **Props, weather, cars**: doors, glasses, letters, telephones; rain, wet reflections, lightning, light through a window; stairs, ladders and 1940s saloon cars.

![An interview: the suspect panics, the detective grabs his collar](docs/interview.gif)

![Two people talking while they walk towards the camera](docs/walk.gif)

![An over-the-shoulder shot in the detective's office](docs/angles.gif)

![Two cars in the rain](docs/cars.gif)

- **Look**: ink outlines, light maps, rim light, cast shadows, fog, rain, film grain.
- **Physical action**: struggles, tackles, falls, chases. Poses are goals that springs pull the body towards, so weight arrives late and overshoots; feet step when balance is lost, hands grip real points on the other body, and coat, scarf and hat lag behind. Punches chain from hip to shoulder to fist and land on their target; runners have a real flight phase; the same body can be filmed from the side, the front or behind. With motion blur, slow motion and a hand-held camera.

![A fist fight: a duck, a body blow and an uppercut in slow motion](docs/fight.gif)

![A chase through a dark street that ends in a tackle](docs/action.gif)

![A revolver aimed and fired straight at the camera](docs/gun.gif)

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

## Writing an action scene

```python
from engine12 import *
jake  = Puppet('jake',  960, -1, pose='wary')
bobby = Puppet('bobby', 700,  1, pose='wary')
bobby.pose(.3, 'drive').move(.3, 1.4, 980, 'in').hold('n', .3, 2.4, lapel('jake'))   # grabs his coat and pushes
jake.pose(.35, 'driven').move(.35, 1.4, 1190, 'in').jolt(.35, vx=-200, head=7)        # gives way, head snaps
World(jake, bobby, dur=3)                                                             # simulate both together
```

[`examples/action`](examples/action) is a complete chase: `python examples/action/scene.py video`.

[`examples/interview`](examples/interview) is a one-minute scene with voices that uses most of the engine: `python examples/interview/scene.py video`.

## Checking a scene

```python
import qa14
qa14.report(qa14.check(frame, duration))      # frame(t) returns the picture at t seconds
```

The checker looks at the finished pictures and lists faces that overlap, heads cut off by the frame, sudden jumps and things that appear out of nowhere.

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
| `engine12.py` | simulated bodies for action, motion blur, action camera, slow motion |
| `engine13.py` | the simulated body in conversations, any camera angle, thinking faces, props, weather, stairs, cars |
| `engine14.py` | mouth shapes aligned to the recorded speech, mixable feelings (lying, fear, tears), touch, walking towards the lens, extras, insert shots |
| `engine15.py` | floors that break up, a wall and roof beam that come down in dust, hanging and being pulled up, ropes, a faceless silhouette, a bombed courtroom, the inside of a car, macro shots |
| `qa14.py` | automatic checks of a finished scene: overlapping faces, heads cut off by the frame, jumps, things that pop up |
| `sfxlib.py` | layered sound effects for shots, punches, falls and breaking wood; can also use your own recorded packs (`sfx/`, not included) |
| `fight8.py` | the earlier, pose-based fight system |
| `stage9.py` | the scene system that ties it together |

## Tests

```bash
python -m unittest discover -s tests -v
```

56 tests check, among other things, that joints never jump between frames, planted feet do not slide, a grip stays on the coat and the fast compositing matches the original.

## Credits

Created by [Caner](https://github.com/Canergode), developed with Claude as an AI coding assistant. The fight system and parts of `engine8.py` are adapted from a friend's fork of this project. Example voices: Kokoro TTS.

MIT licensed, see [LICENSE](LICENSE).
