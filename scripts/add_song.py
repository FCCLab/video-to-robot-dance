"""Put a whole generated song on the dance video: tempo set to 132 BPM, the song's beat on the dance's steps.

  python add_song.py out/model_takes/female_short_24s_1.wav --name tet_song
"""

import argparse
import subprocess
from pathlib import Path

import numpy as np

from add_music import BPM, OUT, RATE, beat_phase

FPS = 200  # onset frames per second


def load(path, tempo=1.0):
    cmd = ["ffmpeg", "-loglevel", "error", "-i", str(path), "-af", f"atempo={tempo:.6f}", "-ac", "1"]
    raw = subprocess.run(cmd + ["-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4")


def onsets(x):
    hop = RATE // FPS
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, 1024), 2048)[::hop]
    low = np.abs(np.fft.rfft(frames * np.hanning(2048), axis=1))[:, 1:7].sum(1)
    return np.maximum(np.diff(np.log1p(low), prepend=0), 0)


def tempo_of(on):
    grid = np.arange(110, 155, 0.02)
    k = np.arange(len(on))
    power = [abs((on * np.exp(-2j * np.pi * k * b / (60 * FPS))).sum()) for b in grid]
    return float(grid[int(np.argmax(power))])


def phase_of(on):
    """Time of the song's beat (0 .. one beat), and how clear it is."""
    beat = 60 / BPM * FPS
    k = np.arange(len(on))
    folded = [on[((k - s) % beat) < 4].sum() for s in np.arange(0, beat)]
    return int(np.argmax(folded)) / FPS, max(folded) / np.mean(folded)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("song", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--begin", type=float, default=0.6, help="earliest video second for the song's start")
    args = parser.parse_args()
    log = np.load(OUT / "gangnam_style_nominal.npz")
    dance_t = log["t"][log["phase"] == 1]
    start, end = float(dance_t[0]), float(dance_t[-1]) + 0.02
    total = float(log["t"][-1]) + 0.02
    step = start + beat_phase(log, start, end)
    found = tempo_of(onsets(load(args.song)))
    x = load(args.song, BPM / found)
    on = onsets(x)
    phase, contrast = phase_of(on)
    beat = 60 / BPM
    delay = args.begin + (step - phase - args.begin) % beat
    print(f"song {found:.2f} BPM, beat contrast {contrast:.1f}, {len(x) / RATE:.1f} s long, starts at {delay:.3f} s")
    third = len(on) // 3
    for i in range(3):
        part = np.where((np.arange(len(on)) // third) == i, on, 0)
        off = (phase_of(part)[0] - phase + beat / 2) % beat - beat / 2
        print(f"  part {i + 1}: beat {off * 1000:+.0f} ms from the step")
    target = OUT / f"gangnam_style_{args.name}.mp4"
    chain = f"atempo={BPM / found:.6f},loudnorm=I=-15:TP=-1.5,aresample={RATE},aformat=channel_layouts=stereo"
    chain += f",adelay={round(delay * 1000)}:all=1,apad,afade=t=out:st={total - 0.7:.2f}:d=0.7"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT / "gangnam_style.mp4"), "-i", str(args.song)]
    cmd += ["-filter_complex", f"[1:a]{chain}[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac"]
    cmd += ["-b:a", "192k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(target)]
    subprocess.run(cmd, check=True)
    print(target)


if __name__ == "__main__":
    main()
