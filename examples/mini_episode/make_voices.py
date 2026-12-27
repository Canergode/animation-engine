"""Speak every line of script.py with Kokoro TTS and store the wav files and their lengths in vo/.
Only needed when you change the script: the repository already contains the voices of this example.
Usage: python make_voices.py kokoro-v1.0.onnx voices-v1.0.bin"""
import json, os, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from script import SCENES, VOICE

HERE = os.path.dirname(os.path.abspath(__file__))

def main():
    tts, lengths = Kokoro(sys.argv[1], sys.argv[2]), {}
    os.makedirs(HERE + '/vo', exist_ok=True)
    for sid, lines in SCENES.items():
        for i, line in enumerate(lines):
            voice, speed = VOICE[line[0]]
            audio, rate = tts.create(line[1], voice=voice, speed=speed, lang='en-gb')
            loud = np.where(np.abs(audio) > 0.01)[0]
            audio = audio[max(0, loud[0] - 600): loud[-1] + 1200]      # trim silence
            name = f'vo/{sid}_{i}.wav'
            sf.write(f'{HERE}/{name}', audio, rate); lengths[name] = len(audio) / rate
    json.dump(lengths, open(HERE + '/vo/meta.json', 'w'), indent=1)

if __name__ == '__main__':
    main()
