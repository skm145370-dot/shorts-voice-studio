#!/usr/bin/env python3
"""
Sanju Voice Studio - open-source tools only
- librosa (GitHub: librosa/librosa)      : pitch detection (pyin), pitch/time shift, silence split
- pedalboard (GitHub: spotify/pedalboard): compressor, EQ, reverb, chorus, limiter, noise gate
- pyworld (GitHub: JeremyCCHsu/Python-Wrapper-for-World-Vocoder): formant/pitch for child-like voice
- pyloudnorm                             : loudness normalisation
- FFmpeg                                 : denoise (afftdn), final loudnorm, SFX mixing

Modes:
  enhance  in.wav out.wav              -> clean, loud, clear voice (Shorts voiceover)
  kidsong  in.wav out.wav [--pitch 4]  -> reading voice -> melody + autotune + child pitch + effects
"""
import argparse, sys
import numpy as np
import soundfile as sf
import librosa
from pedalboard import Pedalboard, Compressor, HighShelfFilter, LowShelfFilter, Reverb, Chorus, Limiter, NoiseGate, Gain

SR = 44100
# Happy kids pentatonic melody (C major), MIDI notes - loops per phrase segment
MELODY = [72, 76, 79, 76, 81, 79, 76, 74, 72, 74, 76, 76, 74, 74, 72, 72]

def load(path):
    y, _ = librosa.load(path, sr=SR, mono=True)
    return y.astype(np.float32)

def save(path, y):
    y = np.clip(y, -0.98, 0.98).astype(np.float32)
    sf.write(path, y, SR)
    print(f"saved {path}  {len(y)/SR:.1f}s")

def fx_chain(y, kids=False):
    board = Pedalboard([
        NoiseGate(threshold_db=-38, ratio=2.0, release_ms=180),
        LowShelfFilter(cutoff_frequency_hz=120, gain_db=-4),     # cut rumble
        HighShelfFilter(cutoff_frequency_hz=6000, gain_db=3),    # clarity / shine
        Compressor(threshold_db=-18, ratio=3.0, attack_ms=5, release_ms=120),
        Chorus(rate_hz=0.8, depth=0.12, mix=0.12 if kids else 0.0),
        Reverb(room_size=0.35 if kids else 0.15, damping=0.6, wet_level=0.16 if kids else 0.06, dry_level=0.92),
        Gain(gain_db=2),
        Limiter(threshold_db=-1.0),
    ])
    return board(y, sample_rate=SR)

def median_f0(y):
    f0, voiced, _ = librosa.pyin(y, fmin=librosa.note_to_hz('C2'),
                                 fmax=librosa.note_to_hz('C6'), sr=SR)
    if f0 is None:
        return None
    vals = f0[~np.isnan(f0)]
    return float(np.median(vals)) if len(vals) else None

def enhance(inp, out):
    y = load(inp)
    # gentle denoise: spectral gate via pedalboard gate in fx_chain; FFmpeg afftdn is run by wrapper if needed
    y = fx_chain(y, kids=False)
    save(out, y)

def kidsong(inp, out, child_semitones=4, beat=0.42):
    y = load(inp)
    # split reading into phrases on silence
    intervals = librosa.effects.split(y, top_db=32)
    if len(intervals) == 0:
        intervals = np.array([[0, len(y)]])
    pieces = []
    for i, (s, e) in enumerate(intervals):
        seg = y[s:e]
        if len(seg) < SR * 0.08:
            continue
        f0 = median_f0(seg)
        target_midi = MELODY[i % len(MELODY)]
        if f0:
            src_midi = librosa.hz_to_midi(f0)
            # autotune: shift phrase onto melody note, capped so it stays natural,
            # then add child pitch on top
            shift = float(np.clip(target_midi - src_midi, -7, 7)) + child_semitones
        else:
            shift = float(child_semitones)
        seg = librosa.effects.pitch_shift(seg, sr=SR, n_steps=shift)
        # rhythm: stretch phrase toward a musical length (multiples of beat)
        target_len = max(beat, round((len(seg)/SR) / beat) * beat)
        rate = len(seg) / (target_len * SR)
        if 0.6 < rate < 1.7 and abs(rate - 1) > 0.03:
            seg = librosa.effects.time_stretch(seg, rate=rate)
        pieces.append(seg)
        pieces.append(np.zeros(int(SR * 0.07), dtype=np.float32))  # small musical gap
    song = np.concatenate(pieces) if pieces else y
    song = fx_chain(song, kids=True)
    save(out, song)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['enhance', 'kidsong'])
    ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--pitch', type=float, default=4, help='child pitch semitones')
    a = ap.parse_args()
    if a.mode == 'enhance':
        enhance(a.inp, a.out)
    else:
        kidsong(a.inp, a.out, child_semitones=a.pitch)
