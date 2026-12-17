from array import array
from math import sin, pi, exp, tanh
from pathlib import Path
import random
import sys
import wave

RATE = 22050
ROOT = Path('/opt/sunset-stereo-redesign/design')


def render(name, duration, melody, chords):
    channels = [array('f', [0.0]) * int(RATE * duration) for _ in range(2)]
    rng = random.Random(42)

    def tone(start, midi, length, gain, kind='keys', pan=0.0):
        offset = int(start * RATE)
        frequency = 440 * 2 ** ((midi - 69) / 12)
        velocity = rng.uniform(.88, 1.03)
        drift = rng.uniform(0, 2 * pi)
        for index in range(min(int(length * RATE), len(channels[0]) - offset)):
            t = index / RATE
            phase = 2 * pi * frequency * t
            attack = (1 - exp(-t / .026)) ** 2
            release = min(1, max(0, (length - t) / .55)) ** 2
            if kind == 'bass':
                signal = (sin(phase) + .07 * sin(2 * phase)) * exp(-1.7 * t)
                attack = (1 - exp(-t / .04)) ** 2
            else:
                signal = sin(phase) * exp(-1.05 * t)
                signal += .22 * sin(phase * 2.001) * exp(-2.8 * t)
                signal += .055 * sin(phase * 3.003) * exp(-5.5 * t)
                signal += .025 * sin(phase * 4.998) * exp(-9 * t)
                signal += .13 * sin(phase * 1.0015 + .05 * sin(2 * pi * .6 * t + drift)) * exp(-1.3 * t)
                signal *= .96 + .04 * sin(2 * pi * 3.1 * t + drift)
            sample = signal * gain * velocity * attack * release
            channels[0][offset + index] += sample * (1 - pan * .3)
            channels[1][offset + index] += sample * (1 + pan * .3)

    for start, midi, length in melody:
        tone(start, midi, length, .12, pan=rng.uniform(-.4, .4))
    for start, notes, length in chords:
        for index, note in enumerate(notes):
            tone(start + index * .018 + rng.uniform(0, .009), note, length,
                 .11 if index < 3 else .075, pan=(index - 2) / 3)
        tone(start + .012, notes[0] - 12, min(length, 1.65), .13, 'bass')
    for side, channel in enumerate(channels):
        dry = array('f', channel)
        for delay, gain in [(.047, .13), (.079, .105), (.113, .085), (.163, .065), (.227, .05), (.311, .035), (.419, .025)]:
            offset = int((delay + side * .007) * RATE)
            reflected = 0.0
            for index in range(offset, len(channel)):
                reflected += .12 * (dry[index - offset] - reflected)
                channel[index] += reflected * gain
        coefficient = 1 - exp(-2 * pi * 1450 / RATE)
        first, second = 0.0, 0.0
        for index, sample in enumerate(channel):
            first += coefficient * (sample - first)
            second += coefficient * (first - second)
            channel[index] = second
    peak = max(max(abs(sample) for sample in channel) for channel in channels) or 1
    data = array('h')
    for index in range(len(channels[0])):
        fade = min(1, max(0, (duration - index / RATE) / .65)) ** 2
        for channel in channels:
            data.append(round(tanh(channel[index] / peak * .72) * 24500 * fade))
    if sys.byteorder != 'little':
        data.byteswap()
    with wave.open(str(ROOT / name), 'wb') as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(RATE)
        output.writeframes(data.tobytes())
    print(f'Created {name}: {duration}s, warm electric-piano cue')


render('bonus-award.wav', 3.4,
       [(.16, 64, 1.5), (.55, 67, 1.6), (1.14, 69, 1.9)],
       [(.04, [53, 57, 60, 64, 67], 2.3), (1.12, [48, 55, 59, 62, 64], 2.15)])
render('bonus-complete.wav', 4.3,
       [(.18, 67, 1.8), (.71, 64, 1.8), (1.25, 62, 1.6), (1.9, 60, 2.15)],
       [(.06, [53, 57, 60, 64, 67], 2.1), (.93, [55, 59, 62, 64], 1.9), (1.88, [48, 55, 59, 62, 64], 2.25)])
