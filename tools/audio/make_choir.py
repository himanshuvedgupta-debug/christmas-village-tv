"""Synthesised street choir for the carollers: soprano melody, alto a diatonic third below, sustained bass,
6 slightly detuned singers per part on sung vowels (aah / ooh) with vibrato, breath and a church-like reverb.
Public-domain melodies (Silent Night 1818, We Wish You a Merry Christmas, traditional). No downloads.
Run with Blender's bundled Python (has numpy):
  /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 tools/audio/make_choir.py <out.wav>
"""
import sys, wave
import numpy as np

SR = 32000
rng = np.random.default_rng(3)
NOTE = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
SCALE = [0, 2, 4, 5, 7, 9, 11]                     # C major


def midi(n): return NOTE[n[:-1]] + 12 * (int(n[-1]) + 1)
def hz(m): return 440.0 * 2 ** ((m - 69) / 12.0)


def third_below(m):                                 # diatonic third below in C major
    pc, octv = m % 12, m // 12
    if pc not in SCALE: return m - 4
    i = SCALE.index(pc) - 2
    return (octv - (1 if i < 0 else 0)) * 12 + SCALE[i % 7]


VOWELS = {'ee': ((280, 1.0, 60), (2250, 0.35, 120), (3000, 0.15, 150)), 'i': ((400, 1.0, 70), (1950, 0.4, 110), (2550, 0.15, 140)),
          'e': ((530, 1.0, 80), (1850, 0.45, 110), (2500, 0.12, 140)), 'uh': ((640, 1.0, 90), (1200, 0.5, 100), (2400, 0.1, 140)),
          'aw': ((570, 1.0, 80), (850, 0.55, 90), (2400, 0.08, 140)), 'er': ((480, 1.0, 80), (1350, 0.5, 100), (1700, 0.3, 120)),
          'ah': ((800, 1.0, 90), (1150, 0.5, 100), (2900, 0.12, 140)),
          'oo': ((350, 1.0, 70), (700, 0.35, 90), (2500, 0.05, 140)),
          'oh': ((500, 1.0, 80), (850, 0.5, 90), (2600, 0.08, 140))}


def consonant(out, start, kind, amp):
    if not kind: return
    n = int({'s': 0.09, 't': 0.03, 'h': 0.07, 'k': 0.04, 'n': 0.07, 'm': 0.07, 'w': 0.06, 'l': 0.05, 'r': 0.05, 'j': 0.05}.get(kind, 0.04) * SR)
    t = np.arange(n) / SR
    if kind in 'stkh':
        lo, hi = {'s': (4000, 9000), 't': (2500, 7000), 'k': (1500, 4000), 'h': (500, 3000)}[kind]
        spec = np.fft.rfft(rng.normal(0, 1, n)); f = np.fft.rfftfreq(n, 1 / SR); spec[(f < lo) | (f > hi)] = 0
        sig = np.fft.irfft(spec, n) * np.sin(np.pi * t / t[-1]) * (0.5 if kind == 'h' else 0.9)
    else:                                         # voiced onsets (n, m, w, l, r, y): a short low hum
        sig = np.sin(2 * np.pi * 180 * t) * 0.25 * np.sin(np.pi * t / t[-1])
    i = max(0, int((start - n / SR * 0.6) * SR)); m = min(n, len(out) - i)
    out[i:i + m] += sig[:m] * amp


def sing(out, start, dur, f0, vowel, amp, singers=6):
    v2 = None
    if isinstance(vowel, tuple): vowel, v2 = vowel
    n = int((dur + 0.35) * SR); t = np.arange(n) / SR
    env = np.minimum(1, t / 0.12) * np.clip((dur + 0.3 - t) / 0.3, 0, 1)
    seg = np.zeros(n)
    for _ in range(singers):
        det = 2 ** (rng.uniform(-9, 9) / 1200)
        vib = 1 + 0.006 * np.sin(2 * np.pi * rng.uniform(5.0, 6.2) * t + rng.uniform(0, 6)) * np.minimum(1, t / 0.4)
        ph = 2 * np.pi * np.cumsum(f0 * det * vib) / SR + rng.uniform(0, 6)
        mixv = np.clip((t - dur * 0.45) / (dur * 0.4 + 1e-3), 0, 1) if v2 else 0.0     # diphthong glide (night: ah -> ee)
        for k in range(1, int(4200 / f0) + 1):      # harmonics shaped by the vowel's formants
            fk = k * f0
            a = sum(g * np.exp(-((fk - F) / bw) ** 2 / 2) for F, g, bw in VOWELS[vowel]) + 0.02
            if v2: a = a * (1 - mixv) + (sum(g * np.exp(-((fk - F) / bw) ** 2 / 2) for F, g, bw in VOWELS[v2]) + 0.02) * mixv
            seg += a / k ** 0.6 * np.sin(k * ph)
    seg += rng.normal(0, 0.015, n) * singers        # breath
    i = int(start * SR); m = min(n, len(out) - i)
    out[i:i + m] += (seg * env * amp / singers)[:m]


SYL = {'si': ('s', 'ee'), 'lent': ('l', 'e'), 'night': ('n', ('ah', 'ee')), 'ho': ('h', 'aw'), 'ly': ('l', 'ee'), 'all': ('', 'aw'),
       'is': ('', 'i'), 'calm': ('k', 'ah'), 'bright': ('', ('ah', 'ee')), 'round': ('r', 'ah'), 'yon': ('j', 'aw'), 'vir': ('', 'er'),
       'gin': ('', 'i'), 'mo': ('m', 'uh'), 'ther': ('', 'er'), 'and': ('', 'ah'), 'child': ('', ('ah', 'ee')), 'in': ('', 'i'),
       'fant': ('', 'uh'), 'so': ('s', 'aw'), 'ten': ('t', 'e'), 'der': ('', 'er'), 'mild': ('m', ('ah', 'ee')), 'sleep': ('s', 'ee'),
       'hea': ('h', 'e'), 'ven': ('', 'e'), 'peace': ('', 'ee'), 'we': ('w', 'ee'), 'wish': ('w', 'i'), 'you': ('j', 'uh'),
       'a': ('', 'uh'), 'mer': ('m', 'er'), 'ry': ('r', 'ee'), 'christ': ('k', 'i'), 'mas': ('m', 'uh'), 'hap': ('h', 'ah'),
       'py': ('', 'ee'), 'new': ('n', 'uh'), 'year': ('j', 'ee'), '-': ('', None)}


def song(melody, bpm, bass, words, out, t0):
    beat = 60.0 / bpm; t = t0; last = 'ah'
    for i, (n, d) in enumerate(melody):
        if n != 'R':
            c, v = SYL[words[i % len(words)]]; v = v or last; last = v if isinstance(v, str) else v[1]; m = midi(n)
            consonant(out, t, c, 0.35)
            sing(out, t, d * beat * 0.95, hz(m), v, 0.5)
            sing(out, t, d * beat * 0.95, hz(third_below(m)), v, 0.32)
        t += d * beat
    bt = t0
    for pos, n, d in bass:
        sing(out, bt + pos * beat, d * beat, hz(midi(n)), 'oh', 0.3, 4)
    return t


silent = [('G4',1.5),('A4',.5),('G4',1),('E4',3),('G4',1.5),('A4',.5),('G4',1),('E4',3),
          ('D5',2),('D5',1),('B4',3),('C5',2),('C5',1),('G4',3),
          ('A4',2),('A4',1),('C5',1.5),('B4',.5),('A4',1),('G4',1.5),('A4',.5),('G4',1),('E4',3),
          ('A4',2),('A4',1),('C5',1.5),('B4',.5),('A4',1),('G4',1.5),('A4',.5),('G4',1),('E4',3),
          ('D5',2),('D5',1),('F5',1.5),('D5',.5),('B4',1),('C5',3),('E5',3),
          ('C5',1),('G4',1),('E4',1),('G4',1.5),('F4',.5),('D4',1),('C4',6)]
sil_bass = [(i * 6, n, 6) for i, n in enumerate(['C3', 'C3', 'G2', 'C3', 'F2', 'C3', 'F2', 'C3', 'G2', 'C3', 'C3', 'C3'])]
wish = [('G4',1),('C5',1),('C5',.5),('D5',.5),('C5',.5),('B4',.5),('A4',1),('A4',1),('A4',1),
        ('D5',1),('D5',.5),('E5',.5),('D5',.5),('C5',.5),('B4',1),('G4',1),('G4',1),
        ('E5',1),('E5',.5),('F5',.5),('E5',.5),('D5',.5),('C5',1),('A4',1),('G4',.5),('G4',.5),
        ('A4',1),('D5',1),('B4',1),('C5',2),('R',1)]
wish_bass = [(1 + i * 3, n, 3) for i, n in enumerate(['C3', 'F2', 'D3', 'G2', 'E3', 'A2', 'F2', 'G2', 'C3'])]

total = 115.0
out = np.zeros(int(total * SR))
SN = 'si - lent night ho - ly night all is calm all is bright round yon vir - gin mo ther and child ho ly in - fant so ten der mild sleep in hea - ven ly peace sleep in hea ven ly - peace'.split()   # one syllable per melody note (46)
WW = 'we wish you a mer ry christ mas we wish you a mer ry christ mas we wish you a mer ry christ mas and a hap py new year -'.split()
end = song(silent, 84, sil_bass, SN, out, 0.5)
song(wish + wish, 132, wish_bass + [(p + 31, n, d) for p, n, d in wish_bass], WW, out, end + 2.0)

# church-like reverb: exponentially decaying noise impulse, convolved via FFT
ir_t = np.arange(int(2.2 * SR)) / SR
ir = rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t / 0.55); ir[0] = 6.0; ir /= np.abs(ir).sum() / 8
L = len(out) + len(ir); N = 1 << (L - 1).bit_length()
wet = np.fft.irfft(np.fft.rfft(out, N) * np.fft.rfft(ir, N), N)[:len(out)]
mix = 0.6 * out + 0.55 * wet
mix /= np.abs(mix).max() / 0.85
with wave.open(sys.argv[1], 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', sys.argv[1], round(len(mix) / SR, 1), 's')
