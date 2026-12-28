"""The song of a dance as heard inside a club: kick, bass and hats on its own beats, the room, the people.

  python club_mix.py song.wav out.wav [--drop 1.94] [--tempo 145]

First the song is dull, as from outside the door; at --drop the door opens and the drums start. All added
sounds are made here (no samples); the bass is the song's own bass, so it stays in key. Length and tempo of
the song do not change; a tail of the room follows.
"""

import argparse

import librosa
import numpy as np
import soundfile
from scipy.signal import butter, fftconvolve, sosfiltfilt

SR = 48000
TAIL = 1.6  # s of the room after the song
rng = np.random.default_rng(7)


def band(sound, low=None, high=None, order=2):
    if low and high:
        sos = butter(order, [low, high], "bandpass", fs=SR, output="sos")
    else:
        sos = butter(order, low or high, "highpass" if low else "lowpass", fs=SR, output="sos")
    return sosfiltfilt(sos, sound, axis=0)


def beat_grid(song, tempo, drop):
    """Period and first beat that meet the song's own onsets best, close to the given tempo."""
    hop = 128
    onset = librosa.onset.onset_strength(y=song.mean(1).astype(np.float32), sr=SR, hop_length=hop)
    times = np.arange(len(onset)) * hop / SR
    best = (-1, 0, 0)
    for period in 60 / np.arange(tempo - 3, tempo + 3, 0.05):
        for phase in np.arange(0, period, 0.005):
            beats = np.arange(phase, times[-1], period)
            score = np.interp(beats, times, onset)[beats > 2.5].mean()
            best = max(best, (score, period, phase))
    score, period, phase = best
    first = phase + round((drop - phase) / period) * period
    print(f"tempo {60 / period:.2f}, drop at {first:.3f} s, onsets on the beats {score / onset.mean():.1f} x the mean")
    return period, first


def kick():
    t = np.arange(int(0.34 * SR)) / SR
    pitch = 48 + 130 * np.exp(-t / 0.028)
    body = np.sin(2 * np.pi * np.cumsum(pitch) / SR) * np.exp(-t / 0.13)
    click = band(rng.normal(size=len(t)), 2000) * np.exp(-t / 0.004)
    return np.tanh(2.2 * body + 0.35 * click) * np.minimum(1, (t[-1] - t) / 0.03)


def clap():
    t = np.arange(int(0.25 * SR)) / SR
    shape = np.exp(-t / 0.07)
    for late in (0.0, 0.011, 0.023):
        shape += 1.2 * np.where(t >= late, np.exp(-(t - late) / 0.005), 0)
    return band(rng.normal(size=len(t)), 900, 5000) * shape


def hat(long):
    t = np.arange(int(0.16 * SR)) / SR
    return band(rng.normal(size=len(t)), 7000) * np.exp(-t / (0.05 if long else 0.018))


def room():
    """Echo of a full club: early walls, then a dense tail; the high notes die first."""
    t = np.arange(int(1.3 * SR)) / SR
    echo = np.zeros((len(t), 2))
    for side in range(2):
        for low, high, last in ((60, 250, 0.95), (250, 1500, 0.75), (1500, 5000, 0.5), (5000, 10000, 0.28)):
            noise = band(rng.normal(size=len(t)), low, high)
            echo[:, side] += noise / noise.std() * np.exp(-6.9 * t / last)
        echo[: int(0.012 * SR), side] = 0
        for _ in range(9):
            echo[int(rng.uniform(0.012, 0.07) * SR), side] += rng.choice([-1, 1]) * rng.uniform(8, 22)
    return echo / np.sqrt((echo**2).sum(0))


def voice(length, base, rise, vowel):
    """One person shouting "u-uuu": buzzing pitch through two mouth resonances."""
    t = np.arange(int(length * SR)) / SR
    pitch = base * (1 + rise * np.sin(np.pi * np.minimum(t / length * 1.2, 1))) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t + rng.uniform(0, 6)))
    phase = np.cumsum(pitch) / SR
    buzz = 2 * (phase % 1) - 1 + 0.25 * rng.normal(size=len(t))
    sound = sum(gain * band(buzz, 0.88 * f, 1.12 * f, 1) for f, gain in zip(vowel, (1, 0.5, 0.15)))
    return sound * np.sin(np.pi * np.minimum(t / length, 1)) ** 0.6


def people(total, cheers):
    """Talk of the room all the time, and cheers at the given times (time, number of people)."""
    crowd = np.zeros((total, 2))
    for low, high in ((250, 700), (700, 1800), (1800, 3500)):
        for side in range(2):
            slow = band(rng.normal(size=total), None, 5)
            crowd[:, side] += band(rng.normal(size=total), low, high) * np.clip(1 + 0.5 * slow / slow.std(), 0.2, 2) * 300 / low
    crowd *= 0.02 / crowd.std()
    for when, number in cheers:
        group = np.zeros((total, 2))
        for _ in range(number):
            high = rng.random() < 0.55
            sound = voice(rng.uniform(0.6, 1.3), rng.uniform(330, 520) if high else rng.uniform(190, 300), rng.uniform(0.1, 0.45), (rng.uniform(420, 750), rng.uniform(950, 1500), 2700))
            at = int((when + abs(rng.normal(0, 0.14))) * SR)
            sound = sound[: max(0, total - at)]
            right = rng.random()
            group[at : at + len(sound)] += sound[:, None] * [1 - right, right] * rng.uniform(0.3, 1)
        crowd += group * 0.06 / group[np.abs(group).sum(1) > 0].std()
    return crowd


def recorded(song, period, drop, length):
    """No show effects: song and drums from the club's loudspeakers, recorded by a phone among the people."""
    total = len(song)
    t = np.arange(total) / SR
    drums, duck = np.zeros(total), np.ones(total)
    boom, snap, tick = kick(), clap(), hat(True)
    first = drop - int(drop / period) * period
    for k in range(int((length / SR - 0.15 - first) / period) + 1):
        when = first + k * period
        for sound, late, gain in ((boom, 0, 0.42), (snap, 0, 0.09 * (k % 2)), (tick, period / 2, 0.07)):
            at = int((when + late) * SR)
            piece = sound[: max(0, total - at)]
            drums[at : at + len(piece)] += gain * piece
        since = t - when
        inside = (since >= 0) & (since < period)
        duck[inside] = 0.6 + 0.4 * np.clip(since[inside] / (0.6 * period), 0, 1)
    speakers = song * duck[:, None] + drums[:, None]
    speakers = speakers + 0.7 * band(speakers, 50, 140)  # large bass boxes
    speakers = np.tanh(1.6 * speakers / np.percentile(np.abs(speakers), 99.5))
    speakers = 0.75 * speakers.mean(1, keepdims=True) + 0.25 * speakers  # far away: nearly one direction
    echo = room()
    wet = np.stack([fftconvolve(speakers[:, s], echo[:, s])[:total] for s in range(2)], 1)
    wet *= speakers.std() / wet.std()
    heard = 0.7 * band(speakers, None, 6000, 1) + 0.55 * wet
    talk = people(total, [])
    heard += talk * 0.07 * heard.std() / talk.std()
    heard = band(band(heard, 75), None, 7000)  # what the small microphone takes
    level = np.sqrt(np.convolve((heard**2).mean(1), np.ones(7200) / 7200, "same"))
    usual = np.median(level)
    heard *= (np.maximum(level, 0.8 * usual) / usual)[:, None] ** -0.4  # its automatic level; silence stays silent
    return np.tanh(0.95 * heard / np.percentile(np.abs(heard), 99))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("song")
    parser.add_argument("out")
    parser.add_argument("--tempo", type=float, default=145)
    parser.add_argument("--drop", type=float, default=1.94, help="s, about: the nearest beat is taken")
    parser.add_argument("--recorded", action="store_true", help="only as recorded in the club, no show effects")
    args = parser.parse_args()
    song, rate = soundfile.read(args.song, always_2d=True)
    assert rate == SR and song.shape[1] == 2
    length = len(song)
    period, drop = beat_grid(song, args.tempo, args.drop)
    total = length + int(TAIL * SR)
    song = np.pad(song / song.std() * 0.12, ((0, total - length), (0, 0)))
    t = np.arange(total) / SR
    if args.recorded:
        mix = recorded(song, period, drop, length) * np.clip((t[-1] - t) / 0.9, 0, 1)[:, None] ** 1.2
        mix *= np.clip(t / 0.03, 0, 1)[:, None]
        soundfile.write(args.out, 0.89 * mix / np.abs(mix).max(), SR, subtype="PCM_24")
        return
    drums, hats = np.zeros(total), np.zeros(total)

    def put(track, sound, when, gain):
        at = int(when * SR)
        if 0 <= at < total:
            piece = sound[: total - at]
            track[at : at + len(piece)] += gain * piece

    beats = int((length / SR - 0.15 - drop) / period) + 1
    duck, bass_gate = np.ones(total), np.zeros(total)
    boom, snap, tick, open_hat = kick(), clap(), hat(False), hat(True)
    for k in range(beats):
        when = drop + k * period
        rest = k % 16 in (14, 15) and k < beats - 4  # two beats without kick before each new part
        if rest:
            for part in range(4):
                put(drums, snap, when + part * period / 4, 0.05 + 0.02 * (part + 4 * (k % 2)))
            continue
        put(drums, boom, when, 0.62)
        since = t - when
        duck = np.where((since >= 0) & (since < period), np.minimum(duck, 0.38 + 0.62 * np.clip(since / (0.62 * period), 0, 1) ** 1.5), duck)
        if k == beats - 1:
            break
        for part, gain in ((0.25, 0.55), (0.5, 1.0), (0.75, 0.8)):  # rolling bass between the kicks
            inside = (since >= part * period) & (since < (part + 0.22) * period)
            bass_gate[inside] = gain
        if k % 2:
            put(drums, snap, when, 0.2)
        put(hats, open_hat, when + period / 2, 0.16)
        for part in (0.25, 0.75):
            put(hats, tick, when + part * period, 0.07)
    for part in range(1, 5):  # soft claps lead to the drop
        put(drums, snap, drop - part * period / 2, 0.09 - 0.015 * part)

    smooth = np.hanning(int(0.008 * SR))
    bass_gate = np.convolve(bass_gate, smooth / smooth.sum(), "same")
    low = band(song.mean(1), 45, 170)
    low = np.tanh(3 * low / low.std() * 0.5)
    bass = band(low, 40, 420) * bass_gate * 0.34

    opened = np.clip((t - (drop - 0.10)) / 0.10, 0, 1)[:, None]
    outside = band(song, None, 420) * 1.25
    inside = band(song, 110) * duck[:, None]
    music = (1 - opened) * outside + opened * inside
    riser = band(rng.normal(size=total), 1200, 6000) * np.where(t < drop, np.clip(t / drop, 0, 1) ** 3, 0) * 0.06
    dry = music * 0.95 + (drums + bass + hats + riser)[:, None]

    cheers = [(drop - 0.25, 16), (drop + 15 * period, 14), (drop + (beats - 1) * period, 26)]
    crowd = people(total, cheers) * np.where(t[:, None] < drop, 0.5, 1)
    echo = room()
    source = dry + 0.8 * crowd
    source_wet = band(source, 90)  # the lowest notes stay dry: the kick stays firm
    wet = np.stack([fftconvolve(source_wet[:, s], echo[:, s])[:total] for s in range(2)], 1)
    mix = 0.8 * dry + 0.5 * wet + 0.7 * crowd
    mix = band(mix, None, 11000, 1)  # a phone in a full room: less air at the top
    level = np.sqrt(np.convolve((mix**2).mean(1), np.ones(4800) / 4800, "same"))
    mix *= (np.maximum(level, 0.05) / 0.2)[:, None] ** -0.25  # the phone turns loud places down a little
    mix = np.tanh(1.25 * mix / np.percentile(np.abs(mix), 99.5) * 0.85)
    mix *= np.clip((t[-1] - t) / 0.9, 0, 1)[:, None] ** 1.2
    soundfile.write(args.out, 0.89 * mix / np.abs(mix).max(), SR, subtype="PCM_24")
    print(f"{beats} beats, last at {drop + (beats - 1) * period:.2f} s; {total / SR:.2f} s")


if __name__ == "__main__":
    main()
