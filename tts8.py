import os
import soundfile as sf
os.makedirs('vo', exist_ok=True)
from kokoro_onnx import Kokoro
k = Kokoro('models/kokoro-v1.0.onnx', 'models/voices-v1.0.bin')
L = {'j1': ('bm_george', "His coat is soaked. The stone under him is soaked. But the coin is dry.", 0.95),
     'r1': ('bf_emma', "He came back?", 1.0),
     'j2': ('bm_george', "Or he never left.", 0.9),
     'd1': ('bm_lewis', "David James. This is Jake Marlow. He lives upstairs.", 1.0),
     'm1': ('bm_fable', "I know who he is.", 0.88),
     'd2': ('bm_lewis', "They're calling him the Sovereign Killer now. Very dramatic.", 1.0),
     'j3': ('bm_george', "Newspapers need a name. It makes them feel like they know him.", 0.95)}
for key, (v, txt, sp) in L.items():
    a, sr = k.create(txt, voice=v, speed=sp, lang='en-gb'); sf.write(f'vo/t8_{key}.wav', a, sr); print(key, round(len(a) / sr, 2))
