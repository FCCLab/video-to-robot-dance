"""Clean remix of the song of a dance, two styles; the song stays in front, its length and tempo do not change.

  python remix.py song.wav out.wav --style nhe|soi_dong

nhe       = the song with its own drums brought out, soft kick, shaker, warm bass
soi_dong  = dance music: firm kick, bass between the kicks, claps, hats, a short rest before the second half
Both: song alone first, the beat enters at --drop, the last beat rings out in soft echoes.
"""

import argparse

import librosa
import numpy as np
import soundfile
from scipy.signal import fftconvolve

from club_mix import SR, band, beat_grid, clap, hat, kick, rng

TAIL = 1.6


def hall(last, dark):
    """Soft stereo echo without early slaps."""
    t = np.arange(int(1.4 * last * SR)) / SR
    echo = np.stack([band(rng.normal(size=len(t)), 250, dark) for _ in range(2)], 1)
    echo *= (np.exp(-6.9 * t / last) * np.clip(t / 0.02, 0, 1))[:, None]
    return echo / np.sqrt((echo**2).sum(0))


def with_echo(sound, echo):
    return np.stack([fftconvolve(sound[:, s], echo[:, s])[: len(sound)] for s in range(2)], 1)


def soft_kick():
    t = np.arange(int(0.26 * SR)) / SR
    pitch = 52 + 75 * np.exp(-t / 0.022)
    return np.sin(2 * np.pi * np.cumsum(pitch) / SR) * np.exp(-t / 0.085) * np.clip(t / 0.002, 0, 1) * np.clip((t[-1] - t) / 0.03, 0, 1)


def shaker():
    t = np.arange(int(0.09 * SR)) / SR
    return band(rng.normal(size=len(t)), 5500, 13000) * np.clip(t / 0.018, 0, 1) * np.exp(-t / 0.022)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("song")
    parser.add_argument("out")
    parser.add_argument("--style", choices=("nhe", "soi_dong"), required=True)
    parser.add_argument("--tempo", type=float, default=145)
    parser.add_argument("--drop", type=float, default=1.94)
    args = parser.parse_args()
    strong = args.style == "soi_dong"
    song, rate = soundfile.read(args.song, always_2d=True)
    assert rate == SR and song.shape[1] == 2
    length = len(song)
    period, drop = beat_grid(song, args.tempo, args.drop)
    song = song / song.std() * 0.12
    own_drums = np.stack([librosa.effects.hpss(song[:, s].astype(np.float32), margin=(1.0, 2.0))[1] for s in range(2)], 1)
    total = length + int(TAIL * SR)
    pad = ((0, total - length), (0, 0))
    fade = np.clip((length / SR - np.arange(length) / SR) / 0.12, 0, 1)[:, None]
    song, own_drums = np.pad(song * fade, pad), np.pad(own_drums * fade, pad)
    t = np.arange(total) / SR
    beats = int((length / SR - 0.15 - drop) / period) + 1
    low, high = np.zeros(total), np.zeros((total, 2))
    duck, gate = np.ones(total), np.zeros(total)
    boom, snap = kick() if strong else soft_kick(), clap()
    snap = band(snap, 700, 9000) + 0.35 * np.roll(snap, int(0.006 * SR))
    tick, long_hat, shake = hat(False), hat(True), shaker()

    def put(track, sound, when, gain, side=0.5):
        at = int(when * SR)
        if 0 <= at < total:
            piece = sound[: total - at]
            if track.ndim == 2:
                track[at : at + len(piece)] += gain * piece[:, None] * [2 * (1 - side), 2 * side]
            else:
                track[at : at + len(piece)] += gain * piece

    for k in range(beats):
        when, last = drop + k * period, k == beats - 1
        since = t - when
        full = k >= 16  # second half: everything plays
        if strong and k in (14, 15):  # short rest, then the second half
            for part in range(2 if k == 14 else 4):
                put(high, snap, when + part * period / (2 if k == 14 else 4), 0.05 + 0.025 * (k - 14) + 0.012 * part)
            continue
        if strong or k % 2 == 0 or last:
            put(low, boom, when, 0.42 if strong else 0.34)
            inside = (since >= 0) & (since < period)
            depth = 0.4 if strong else 0.15
            duck[inside] = 1 - depth * (1 - np.clip(since[inside] / (0.6 * period), 0, 1)) ** 1.5
        if last:
            break
        if not strong and k % 4 == 3:
            put(low, boom, when + period / 2, 0.22)
        if k % 2:
            put(high, snap, when, 0.12 if strong else 0.055)
        for part in (0, 0.25, 0.5, 0.75) if (strong and full) or not strong else (0.5,):
            sound, gain = (long_hat if part == 0.5 else tick, 0.075 if part == 0.5 else 0.03) if strong else (shake, 0.07 if part == 0.5 else 0.035)
            put(high, sound, when + part * period, gain * rng.uniform(0.85, 1.1), 0.62 if part in (0.25, 0.75) else 0.42)
        for part, gain in ((0.5, 1.0), (0.75, 0.6)) if strong else ((0.0, 0.8), (0.5, 0.8)):
            inside = (since >= part * period) & (since < (part + (0.23 if strong else 0.42)) * period)
            gate[inside] = gain

    smooth = np.hanning(int(0.012 * SR))
    gate = np.convolve(gate, smooth / smooth.sum(), "same")
    bass = band(song.mean(1), 45, 160)
    bass = np.tanh(1.4 * bass / np.percentile(np.abs(bass), 98)) * gate * (0.2 if strong else 0.13)

    front = band(song, 100 if strong else 70)
    front += 0.18 * band(song, 3000, 12000, 1)  # clear voice
    rise = np.where(t < drop, 0.8 + 0.2 * t / drop, 1)[:, None]
    delay = np.zeros_like(front)  # the voice answers itself softly, left and right, three quarters of a beat later
    mid = band(front, 500, 4500)
    for number, gain in ((1, 0.16), (2, 0.09), (3, 0.05)):
        shift = int(number * 0.75 * period * SR)
        delay[shift:, number % 2] += gain * mid[:-shift].mean(1)
    push = band(own_drums, 150) * (0.25 if strong else 0.55) * np.where(t < drop, 0, 1)[:, None]
    music = (front * rise + delay + push) * duck[:, None]
    wet = with_echo(0.1 * front + 0.35 * high, hall(1.1, 7000))
    mix = music + (low + bass)[:, None] + high + wet * duck[:, None]
    mix = band(mix, 28)
    level = np.sqrt(np.convolve((mix**2).mean(1), np.ones(9600) / 9600, "same"))
    usual = np.median(level)
    mix *= (np.maximum(level, 0.7 * usual) / usual)[:, None] ** -0.2
    top = np.percentile(np.abs(mix), 99.7)
    mix = np.tanh(0.8 * mix / top)  # gentle: only the highest peaks are rounded
    mix *= (np.clip((t[-1] - t) / 0.7, 0, 1) * np.clip(t / 0.01, 0, 1))[:, None]
    soundfile.write(args.out, 0.89 * mix / np.abs(mix).max(), SR, subtype="PCM_24")
    bands = [(30, 120), (120, 500), (500, 2000), (2000, 6000), (6000, 14000)]
    for name, sound in (("song", song), ("remix", mix)):
        print(name, "dB per band:", [round(float(20 * np.log10(band(sound[: length], *b).std() / sound[:length].std())), 1) for b in bands])


if __name__ == "__main__":
    main()
