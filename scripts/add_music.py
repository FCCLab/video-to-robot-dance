"""Put music on a dance video, starting when the dance starts.

  python add_music.py gangnam_style                                  # our own 132 BPM electro beat
  python add_music.py gangnam_style --audio song.mp3 --audio-start 70  # your own file, from 70 s in
  python add_music.py gangnam_style --audio song.mp3 --song-bpm 134    # loudest part, tempo + beat matched
"""

import argparse
import subprocess
import wave
from pathlib import Path

import numpy as np

OUT = Path(__file__).parent / "out"
RATE = 48000
BPM = 132.0
FADE_S = 0.6


def beat_phase(log, start, end):
    """Time of the first beat after the dance starts: the pelvis is lowest on the beat."""
    on = (log["t"] >= start) & (log["t"] < end)
    t = log["t"][on] - start
    z = log["qpos"][on, 2]
    z = z - np.convolve(np.pad(z, 25, mode="edge"), np.ones(51) / 51, mode="valid")
    beat = 60 / BPM
    shifts = np.arange(0, beat, 0.005)
    score = [(z * np.cos(2 * np.pi * (t - s) / beat)).sum() for s in shifts]
    return float(shifts[int(np.argmin(score))])


def fit_song(path, song_bpm, seconds, first_beat):
    """Stretch the song to the dance tempo and pick its loudest part with the kick on the dance's beat."""
    target = OUT / "song_132bpm.wav"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-ac", "2", "-ar", str(RATE)]
    subprocess.run(cmd + ["-af", f"atempo={BPM / song_bpm:.6f}", str(target)], check=True)
    with wave.open(str(target), "rb") as f:
        x = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").reshape(-1, 2).mean(1) / 32768

    hop = RATE // 200  # 5 ms
    n = len(x) // hop
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, 1024), 2048)[::hop][:n]
    low = np.abs(np.fft.rfft(frames * np.hanning(2048), axis=1))[:, 1:7].sum(1)  # kick: < 150 Hz
    onset = np.maximum(np.diff(np.log1p(low), prepend=0), 0)

    def pulse(sig, bpm):
        return np.abs((sig * np.exp(-2j * np.pi * np.arange(len(sig)) * bpm / 12000)).sum())

    grid = np.arange(120, 146, 0.05)
    found = float(grid[int(np.argmax([pulse(onset, b) for b in grid]))])

    rms = np.sqrt(np.convolve((x[: n * hop].reshape(n, hop) ** 2).mean(1), np.ones(200) / 200, "same"))
    width = int(seconds * 200)
    energy = np.convolve(rms, np.ones(width), "valid")
    begin = int(np.argmax(energy))
    part = onset[begin : begin + width]
    beat = 60 / BPM * 200
    k = np.arange(len(part))
    shifts = np.arange(0, beat)
    folded = [part[((k - s) % beat) < 4].sum() for s in shifts]
    song_beat = begin / 200 + int(np.argmax(folded)) / 200
    start = song_beat - first_beat
    start += 60 / BPM * np.ceil(max(0.0, -start) / (60 / BPM))
    contrast = max(folded) / np.mean(folded)
    print(f"song tempo after stretch {found:.2f} BPM, uses {start:.2f}-{start + seconds:.2f} s, kick contrast {contrast:.1f}")
    return target, start


def synth(seconds, first_beat):
    """An original four-on-the-floor loop: kick, clap, off-beat hat, saw bass, chord stabs."""
    rng = np.random.default_rng(0)
    out = np.zeros(int((seconds + 1) * RATE))
    beat = 60 / BPM

    def add(at, sound, gain):
        i = int(at * RATE)
        if 0 <= i < len(out):
            n = min(len(sound), len(out) - i)
            out[i : i + n] += gain * sound[:n]

    def axis(length):
        return np.arange(int(length * RATE)) / RATE

    def saw(freq, x):
        return sum(np.sin(2 * np.pi * freq * k * x) / k for k in range(1, 9))

    x = axis(0.28)
    kick = np.sin(2 * np.pi * (48 * x + 5.5 * (1 - np.exp(-x * 28)))) * np.exp(-x * 13)
    x = axis(0.16)
    clap = np.diff(rng.normal(size=len(x) + 1)) * np.exp(-x * 28)
    x = axis(0.05)
    hat = np.diff(rng.normal(size=len(x) + 1)) * np.exp(-x * 90)
    roots = [55.0, 43.65, 65.41, 49.0]  # Am F C G
    minor = [True, False, False, False]
    count = int(seconds / beat) + 1
    for b in range(count):
        at = first_beat + b * beat
        bar = (b // 4) % 4
        root = roots[bar]
        add(at, kick, 0.9)
        if b % 2:
            add(at, clap, 0.22)
        add(at + beat / 2, hat, 0.18)
        for half in (0.5, 0.75):
            x = axis(beat * 0.24)
            add(at + half * beat, saw(root * 2, x) * np.exp(-x * 9), 0.22)
        if b % 4 in (0, 1, 3):
            x = axis(beat * 0.45)
            third = 1.1892 if minor[bar] else 1.2599
            chord = sum(saw(root * 4 * r, x) for r in (1, third, 1.4983))
            add(at + (beat / 2 if b % 4 == 1 else 0), chord * np.exp(-x * 8), 0.07)
    out = np.tanh(out[: int(seconds * RATE)] * 1.2)
    return out * 0.8 / np.abs(out).max()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dance")
    ap.add_argument("--audio", type=Path, help="music file; without it our own beat is made")
    ap.add_argument("--audio-start", type=float, default=0.0, help="second of the song at the dance start")
    ap.add_argument("--song-bpm", type=float, help="tempo of --audio: stretch, align and pick the part")
    ap.add_argument("--name", default="music", help="output suffix")
    ap.add_argument("--credit", default="", help="music credit, saved in the file's comment")
    args = ap.parse_args()

    log = np.load(OUT / f"{args.dance}_nominal.npz")
    dance_t = log["t"][log["phase"] == 1]
    start, end = float(dance_t[0]), float(dance_t[-1]) + 0.02
    length = end - start
    audio, seek = args.audio, args.audio_start
    first = beat_phase(log, start, end)
    if audio is not None and args.song_bpm:
        audio, seek = fit_song(audio, args.song_bpm, length, first)
    if audio is None:
        print(f"first beat {first:.3f} s after the dance starts, {BPM:g} BPM")
        audio, seek = OUT / "beat.wav", 0.0
        with wave.open(str(audio), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(RATE)
            f.writeframes((synth(length, first) * 32767).astype("<i2").tobytes())

    target = OUT / f"{args.dance}_{args.name}.mp4"
    delay = int(start * 1000)
    chain = f"loudnorm=I=-16:TP=-1.5,aresample={RATE},aformat=channel_layouts=stereo,afade=t=out:st={length - FADE_S:.3f}:d={FADE_S},adelay={delay}:all=1,apad"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT / f"{args.dance}.mp4")]
    cmd += ["-ss", str(seek), "-t", f"{length:.3f}", "-i", str(audio)]
    cmd += ["-filter_complex", f"[1:a]{chain}[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy"]
    if args.credit:
        cmd += ["-metadata", f"comment=Music: {args.credit}"]
    cmd += ["-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(target)]
    subprocess.run(cmd, check=True)
    print(target)


if __name__ == "__main__":
    main()
