"""TikTok cut whose jolts follow the dance: tiktok_cut.py's pictures, but every hit comes from the robot's own moves.

  python tiktok_moves.py robot.mp4 four.mp4 song.wav out.mp4 --drop 1.919 --tempo 145.1 [--power 1]

The moves are read from the picture (optical flow): when something moves fast, which way, and where. While an arm
swings, the picture first lingers and then snaps after it; when the arm stops in its pose (moved to the nearest
half beat if that is close), the picture jumps towards that place, shakes along the direction of the swing and the
strongest poses stutter. At the poses the picture is exactly on the song again.
"""

import argparse
import subprocess

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

from tiktok_cut import FPS, H, SHOTS, W, colours_apart, frames, rush, view


def moves(pictures, drop, period):
    """[start, hit, strength 0..1, direction (x, y), place (x, y) as share of the picture]"""
    small = [cv2.cvtColor(cv2.resize(p, (216, 414), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY) for p in pictures]
    energy, way, place = [0.0], [np.zeros(2)], [np.array([0.5, 0.4])]
    rows, columns = np.mgrid[0:414, 0:216]
    for before, now in zip(small, small[1:]):
        flow = cv2.calcOpticalFlowFarneback(before, now, None, 0.5, 4, 21, 3, 5, 1.1, 0)
        flow -= np.median(flow.reshape(-1, 2), 0)  # the hand that holds the phone
        size = np.hypot(flow[..., 0], flow[..., 1])
        weight = np.where(size > 1.0, size, 0)
        total = weight.sum()
        energy.append(total / size.size)
        way.append((flow * weight[..., None]).sum((0, 1)) / (total + 1e-6))
        place.append(np.array([(columns * weight).sum() / 216, (rows * weight).sum() / 414]) / total if total > 50 else place[-1])
    energy = gaussian_filter1d(np.array(energy), 1.3)
    peaks, _ = find_peaks(energy, distance=8, prominence=0.12 * np.percentile(energy, 97))
    found = []
    for p in peaks:
        a, b = p, p
        while a > 0 and energy[a] > 0.35 * energy[p] and energy[a - 1] < energy[a] * 1.05:
            a -= 1
        while b < len(energy) - 1 and energy[b] > 0.5 * energy[p] and energy[b + 1] < energy[b] * 1.05:
            b += 1
        hit = b / FPS
        half = drop + round((hit - drop) / (period / 2)) * period / 2
        if abs(half - hit) < 0.11:
            hit = half
        if found and hit - found[-1][1] < 0.24:
            if energy[p] <= found[-1][2]:
                continue
            found.pop()
        window = slice(max(a, p - 4), p + 3)
        direction = np.mean(way[window], 0)
        found.append([a / FPS, hit, energy[p], direction / (np.hypot(*direction) + 1e-6), np.mean(place[p : b + 1], 0)])
    top = np.percentile([f[2] for f in found], 85)
    for f in found:
        f[2] = float(np.clip(f[2] / top, 0.25, 1))
    return [f for f in found if f[1] > drop - 0.05]


def main():
    parser = argparse.ArgumentParser()
    for name in ("robot", "four", "sound", "out"):
        parser.add_argument(name)
    parser.add_argument("--drop", type=float, required=True)
    parser.add_argument("--tempo", type=float, required=True)
    parser.add_argument("--song-at", type=float, default=0.8)
    parser.add_argument("--length", type=float, default=14.7)
    parser.add_argument("--power", type=float, default=1.0, help="strength of the jolts")
    args = parser.parse_args()
    period = 60 / args.tempo
    count = int(args.length * FPS)
    sources = {}
    for name in ("robot", "four"):
        reader = frames(getattr(args, name), args.song_at)
        sources[name] = [next(reader) for _ in range(count + 6)]
        reader.close()
    hits = moves(sources["robot"], args.drop, period)
    order = sorted(range(len(hits)), key=lambda k: -hits[k][2])
    strong = []
    for k in order:  # the strongest poses, never closer than 1 s: flash and stutter
        if len(strong) < 7 and all(abs(hits[k][1] - hits[j][1]) > 1.0 for j in strong):
            strong.append(k)
    for k, (start, hit, power, way, place) in enumerate(hits):
        print(f"{start:5.2f} -> {hit:5.2f} s  beat {(hit - args.drop) / period:5.2f}  strength {power:.2f}  way {way.round(1)}  at {place.round(2)}{'  STRONG' if k in strong else ''}")
    command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", args.sound]
    command += ["-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-maxrate", "13M", "-bufsize", "26M", "-pix_fmt", "yuv420p"]
    command += ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", args.out]
    out = subprocess.Popen(command, stdin=subprocess.PIPE)
    starts = sorted(SHOTS)
    for n in range(count):
        t = n / FPS
        beat = (t + 0.5 / FPS - args.drop) / period
        at = max(k for k in starts if k <= beat)
        name, first, last, middle = SHOTS[at]
        begin = max(0, args.drop + at * period)
        end = min([args.drop + k * period for k in starts if k > at] or [args.length])
        zoom = first + (last - first) * (t - begin) / (end - begin)
        calm = 0.6 if name == "four" else 1.0  # the small pictures must stay readable
        shift, push, apart, blur, light, late = np.zeros(2), 0.0, 0.0, 0.0, 0.0, 0.0
        target = np.array([0.5, 0.4])
        for k, (start, hit, power, way, place) in enumerate(hits):
            since = t + 0.5 / FPS - hit
            power = power * args.power * calm
            if start < t < hit and hit - start > 0.12:  # lingers, then snaps into the pose
                part = (t - start) / (hit - start)
                late = max(late, min(0.13, 0.4 * (hit - start)) * np.sin(np.pi * part**1.4))
                shift += way * 30 * power * part**2
                if part > 0.6:
                    blur = max(blur, 0.07 * power * (part - 0.6) / 0.4)
            if 0 <= since < 0.36:
                fall = np.exp(-since / 0.1)
                push += 0.17 * power * fall
                shift += way * 46 * power * np.exp(-since / 0.11) * np.cos(2 * np.pi * 11 * since)
                shift[1] += 14 * power * fall * np.sin(2 * np.pi * 14 * since)
                apart = max(apart, 20 * power * np.exp(-since / 0.07))
                target = place
                if k in strong:
                    light = max(light, 0.38 * np.exp(-since / 0.05))
                    if since < 0.2 and int(since * FPS) % 4 >= 2:  # stutter: two pictures back, two on
                        late = 0.1
        if 0 <= beat < 31:
            push += 0.02 * np.exp(-(beat % 1) * period / 0.09)
        source = sources[name][int(np.clip(round((t - late) * FPS), 0, count + 5))]
        image = view(source, zoom, middle)
        grow = 1 + push + np.abs(shift / [W, H]).max() * 2.0  # enough larger that no edge shows
        focus = (0.35 * target + 0.65 * np.array([0.5, 0.45])) * [W, H]
        move = (1 - grow) * focus + shift
        move = np.clip(move, [(1 - grow) * W, (1 - grow) * H], 0)
        if grow > 1.002:
            image = cv2.warpAffine(image, np.float32([[grow, 0, move[0]], [0, grow, move[1]]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if blur > 0.01:
            image = rush(image, blur)
        if apart >= 1.5:
            image = colours_apart(image, int(apart))
        if beat < 0:
            image = cv2.convertScaleAbs(image, alpha=0.72 + 0.1 * t / args.drop)
        elif at == 0:
            light = max(light, 0.75 * np.exp(-(t - begin) / 0.09))
        if light > 0.01:
            image = cv2.addWeighted(image, 1 - light, np.full_like(image, 255), light, 0)
        out.stdin.write(image.tobytes())
    out.stdin.close()
    raise SystemExit(out.wait())


if __name__ == "__main__":
    main()
