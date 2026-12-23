# Shorts Voice Studio

Free, open-source tools that turn a plain phone voice recording into a
clean, loud voiceover for YouTube Shorts and kids songs — no paid
voice editor needed.

Built for small creators who record in a normal reading voice and
cannot afford studio software.

## Features

- **enhance** — clean up a flat reading recording for a Shorts
  voiceover: denoise, EQ, compression, loudness normalisation and
  pitch/emphasis control in editing.
- **kidsong** — turn a reading-style recording into a child-like
  song: phrase splitting, autotune onto a happy pentatonic melody,
  beat-grid timing, child pitch, chorus and reverb.

## Install

```bash
python3 -m venv venv
./venv/bin/pip install librosa pedalboard pyworld pyloudnorm soundfile
```

FFmpeg must be installed on your system.

## Use

```bash
./venv/bin/python voice_studio.py enhance in.wav out.wav
./venv/bin/python voice_studio.py kidsong in.wav out.wav --pitch 4
```

Tune `--pitch 3-6` by ear for each recording.

## Licence

MIT — free to use, copy and modify.
