"""Original deterministic drum synthesis; no downloaded recordings or dependencies."""
import base64
import io
import json
import math
import random
import struct
import wave
from pathlib import Path

RATE = 24000


def encode(seconds, voice):
    noise = random.Random(123)
    phase = 0.0
    previous = 0.0
    values = []
    for i in range(round(seconds * RATE)):
        t = i / RATE
        white = noise.uniform(-1, 1)
        if voice == 'bd':
            phase += 2 * math.pi * (48 + 115 * math.exp(-t * 38)) / RATE
            value = .8 * math.sin(phase) * math.exp(-t * 11) + .05 * white * math.exp(-t * 160)
        elif voice == 'sd':
            value = (.5 * white + .25 * math.sin(2 * math.pi * 180 * t)) * math.exp(-t * 24)
        else:
            value = .28 * (white - previous) * math.exp(-t * 60)
        previous = white
        # Short edge fades avoid discontinuities without a limiter dependency.
        value *= min(1, t * 1500, (seconds - t) * 1000)
        values.append(round(max(-1, min(1, value)) * 32767))
    output = io.BytesIO()
    with wave.open(output, 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(struct.pack('<' + 'h' * len(values), *values))
    return 'data:audio/wav;base64,' + base64.b64encode(output.getvalue()).decode()


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    samples = {f'studio_{name}': [encode(duration, name)] for name, duration in [('bd', .4), ('sd', .25), ('hh', .12)]}
    (root / 'frontend/starter-samples.json').write_text(json.dumps(samples, separators=(',', ':')) + '\n')
