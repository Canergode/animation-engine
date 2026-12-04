# Jake Marlow – Toon-Noir Animation Engine

![Preview](docs/preview.jpg)

A small 2D animation engine written in pure Python, used to produce the 1945 London detective series on the **Jake Marlow** YouTube channel.
Every frame is drawn procedurally with [pycairo](https://pycairo.readthedocs.io/) and encoded with ffmpeg. No drawing software, no sprites.

## Features

- **Rigged characters**: forward-kinematics skeleton, walk and run cycles, poses (sit, kneel, examine, phone, read…), front, back and 3/4 views
- **Toon-noir look**: thick ink outlines with a subtle line boil, flat colour plus one cel-shadow tone, inked backgrounds
- **Faces**: almond eyes with blinking and saccades, expression presets (grim, suspicious, worried, smirk…)
- **Lip sync from audio**: per-frame visemes (closed / open / wide / round) extracted from the voice track
- **Lighting**: light maps, rim light on every character, soft cast shadows, bloom, film grade, grain, letterbox
- **Depth of field**: blurred background variants and rack focus
- **Atmosphere & FX**: rain, rain on window glass, fog, pipe smoke, breath vapour, press camera flashes, light beams, dust motes
- **Locations**: crime alley, pub, docks, detective's office, police station, Victoria Embankment, an empty flat
- **Cast & props**: detective, partner, inspector, constable, reporters, a dog; pipe, magnifier, notebook, coin, pocket watch, newspaper, telephone, camera…

## Structure

| File | Contents |
|---|---|
| `engine.py` | Base: canvas size, maths helpers, camera, poses, lighting, rain, fog, grain, subtitles |
| `engine3.py` | Toon character renderer: body, hands, head, eyes, mouth, hats and hair |
| `interiors3.py` | Office and police station backgrounds |
| `engine4.py` | Extra cast, poses, props, the dog, doors, locations, cinematic cards |
| `engine5.py` | Rim light and shadow layers, depth of field, visemes, particles, new cast, props and locations |
| `demo8.py` | 42-second showcase scene (renders the video) |
| `tts8.py` | Generates the demo voice lines with Kokoro TTS |
| `mix8.py` | Builds the demo soundtrack (voices, ambience, effects, music) |

## Requirements

- Python 3.10+
- ffmpeg on your PATH
- The **Crimson Text** font installed (used for subtitles and titles)
- Python packages: `pip install -r requirements.txt`
- For voices: the Kokoro model files `kokoro-v1.0.onnx` and `voices-v1.0.bin` in a `models/` folder (download them from the kokoro-onnx project; they are not included in this repository)

## Usage

```bash
# 1. voice lines -> vo/
python tts8.py

# 2. preview single frames -> out/d8_<shot>_<time>.png
python demo8.py still E@4 M@9 O@3

# 3. render every shot -> out/d8_<shot>.mp4
python demo8.py video

# 4. soundtrack -> out/d8_mix.wav
python mix8.py

# 5. join shots and add sound
cd out
printf "file 'd8_%s.mp4'\n" E R J M O W > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c copy video.mp4
ffmpeg -i video.mp4 -i d8_mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -shortest demo.mp4
```

## Minimal example

```python
from engine5 import *

surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
c = cairo.Context(surf)
paint_bg(c, 'emb', embankment)
actor(c, lambda cc: toon_figure(cc, 'jake', 900, 990, 1, 1.0, POSES['stand'], t=0, expr='grim'),
      rim=dict(dir=(0.3, -1), col=(0.75, 0.85, 1.0), k=0.7), shadow=dict(ground=990, k=0.35))
apply_light(c, lightmap(EMB_LIGHTS(), ambient=(0.55, 0.58, 0.68)))
flush_rims(c)
surf.write_to_png('frame.png')
```

## License

MIT – see `LICENSE`.
