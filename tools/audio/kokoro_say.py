"""Render Pip's lines with Kokoro TTS (Apache-2.0, hexgrad/Kokoro-82M).

Usage:  tools/tts-venv/bin/python tools/audio/kokoro_say.py VOICE OUT.wav "text" [speed]
Writes 24 kHz mono WAV; ffmpeg does the MP3 encode + loudness match afterwards.
"""
import sys

import numpy as np
import soundfile as sf
from kokoro import KPipeline

voice, out, text = sys.argv[1], sys.argv[2], sys.argv[3]
speed = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
lang = voice[0]  # 'a' = American English, 'b' = British English
pipe = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
chunks = [np.asarray(a) for _, _, a in pipe(text, voice=voice, speed=speed)]
sf.write(out, np.concatenate(chunks), 24000)
