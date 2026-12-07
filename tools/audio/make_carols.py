"""Generate music-box arrangements of public-domain carols and small sound effects (pure Python, no downloads).
Melodies: Jingle Bells (1857), Silent Night (1818), Deck the Halls (traditional), We Wish You a Merry Christmas (traditional).
Usage: python3 tools/audio/make_carols.py <out_dir>   (writes .wav; convert to .mp3 with ffmpeg)
"""
import math, random, struct, sys, wave, os

SR = 22050
OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
os.makedirs(OUT, exist_ok=True)
NOTE = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}

def freq(n):
    name, octv = n[:-1], int(n[-1])
    return 440.0 * 2 ** ((NOTE[name] + 12 * (octv + 1) - 69) / 12.0)

def up(seq, octaves=1):
    return [(n[:-1] + str(int(n[-1]) + octaves) if n != 'R' else n, d) for n, d in seq]

def music_box(buf, start, f, amp=0.32, decay=1.4):
    """Plucked comb tone: fundamental + bright partials + slight inharmonic tine, exponential decay."""
    parts = ((1.0, 1.0), (2.0, 0.32), (3.0, 0.12), (4.17, 0.06), (5.4, 0.03))
    n = int(SR * decay * 2.2)
    for i in range(n):
        t = i / SR
        env = (1 - math.exp(-t * 400)) * math.exp(-t * 3.2 / decay)
        s = 0.0
        for m, a in parts:
            s += a * math.sin(2 * math.pi * f * m * t) * math.exp(-t * (m - 1) * 1.6)
        j = start + i
        if j < len(buf):
            buf[j] += amp * env * s

def render(seq, bpm, name, bass=None, repeats=1):
    beat = 60.0 / bpm
    total = sum(d for _, d in seq) * beat * repeats + 3.0
    buf = [0.0] * int(total * SR)
    t = 0.0
    for r in range(repeats):
        for n, d in seq:
            if n != 'R':
                music_box(buf, int(t * SR), freq(n))
            t += d * beat
    if bass:  # soft low notes on downbeats: (beat_position, note)
        bt = 0.0
        for r in range(repeats):
            for pos, n in bass:
                music_box(buf, int((bt + pos * beat) * SR), freq(n), amp=0.16, decay=2.2)
            bt += sum(d for _, d in seq) * beat
    # light room reverb: two feedback delays
    for dly, g in ((int(0.087 * SR), 0.28), (int(0.131 * SR), 0.22)):
        for i in range(dly, len(buf)):
            buf[i] += g * buf[i - dly]
    peak = max(1e-6, max(abs(x) for x in buf))
    write(name, [x / peak * 0.85 for x in buf])

def write(name, data):
    path = os.path.join(OUT, name + '.wav')
    with wave.open(path, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, x)) * 32767)) for x in data))
    print('wrote', path)

E, F, G, C, D = 'E4', 'F4', 'G4', 'C4', 'D4'
jingle = [(E,1),(E,1),(E,2),(E,1),(E,1),(E,2),(E,1),(G,1),(C,1.5),(D,.5),(E,4),
          (F,1),(F,1),(F,1.5),(F,.5),(F,1),(E,1),(E,1),(E,.5),(E,.5),(E,1),(D,1),(D,1),(E,1),(D,2),(G,2),
          (E,1),(E,1),(E,2),(E,1),(E,1),(E,2),(E,1),(G,1),(C,1.5),(D,.5),(E,4),
          (F,1),(F,1),(F,1.5),(F,.5),(F,1),(E,1),(E,1),(E,.5),(E,.5),(G,1),(G,1),(F,1),(D,1),(C,4)]
silent = [('G4',1.5),('A4',.5),('G4',1),('E4',3),('G4',1.5),('A4',.5),('G4',1),('E4',3),
          ('D5',2),('D5',1),('B4',3),('C5',2),('C5',1),('G4',3),
          ('A4',2),('A4',1),('C5',1.5),('B4',.5),('A4',1),('G4',1.5),('A4',.5),('G4',1),('E4',3),
          ('A4',2),('A4',1),('C5',1.5),('B4',.5),('A4',1),('G4',1.5),('A4',.5),('G4',1),('E4',3),
          ('D5',2),('D5',1),('F5',1.5),('D5',.5),('B4',1),('C5',3),('E5',3),
          ('C5',1),('G4',1),('E4',1),('G4',1.5),('F4',.5),('D4',1),('C4',6)]
deck_a = [('G4',1.5),('F4',.5),('E4',1),('D4',1),('C4',1),('D4',1),('E4',1),('C4',1),
          ('D4',.5),('E4',.5),('F4',.5),('D4',.5),('E4',1.5),('D4',.5),('C4',1),('B3',1),('C4',2)]
deck = deck_a + deck_a + [('D4',1.5),('E4',.5),('F4',1),('D4',1),('E4',1.5),('F4',.5),('G4',1),('D4',1),
        ('E4',.5),('F#4',.5),('G4',1),('A4',.5),('B4',.5),('C5',1),('B4',1),('A4',1),('G4',2),
        ('G4',1.5),('F4',.5),('E4',1),('D4',1),('C4',1),('D4',1),('E4',1),('C4',1),
        ('A4',.5),('A4',.5),('A4',.5),('A4',.5),('G4',1.5),('F4',.5),('E4',1),('D4',1),('C4',2)]
wish = [('G4',1),('C5',1),('C5',.5),('D5',.5),('C5',.5),('B4',.5),('A4',1),('A4',1),('A4',1),
        ('D5',1),('D5',.5),('E5',.5),('D5',.5),('C5',.5),('B4',1),('G4',1),('G4',1),
        ('E5',1),('E5',.5),('F5',.5),('E5',.5),('D5',.5),('C5',1),('A4',1),('G4',.5),('G4',.5),
        ('A4',1),('D5',1),('B4',1),('C5',2),('R',1)]

render(up(jingle), 150, 'carol-jingle-bells', bass=[(i * 4, 'C3' if (i % 4) not in (2,) else 'G2') for i in range(16)], repeats=2)
render(up(silent), 96, 'carol-silent-night', bass=[(i * 6, 'C3' if i % 4 != 2 else 'G2') for i in range(12)])
render(up(deck), 132, 'carol-deck-the-halls', bass=[(i * 4, 'C3' if i % 2 == 0 else 'G2') for i in range(16)])
render(up(wish), 140, 'carol-we-wish-you', bass=[(1 + i * 3, ['C3', 'F2', 'G2', 'C3'][i % 4]) for i in range(10)], repeats=2)

# sound effects
buf = [0.0] * int(SR * 1.2)
for k, n in enumerate(('C6', 'E6', 'G6', 'C7', 'E7')):
    music_box(buf, int(k * 0.07 * SR), freq(n), amp=0.25, decay=0.8)
pk = max(abs(x) for x in buf); write('sfx-chime', [x / pk * 0.8 for x in buf])
random.seed(1); buf = []; lp = 0.0
for i in range(int(SR * 0.6)):
    t = i / SR; lp += (random.uniform(-1, 1) - lp) * (0.25 * math.exp(-t * 4) + 0.02)
    buf.append(lp * math.exp(-t * 7) * (1 - math.exp(-t * 300)))
pk = max(abs(x) for x in buf); write('sfx-splat', [x / pk * 0.8 for x in buf])
