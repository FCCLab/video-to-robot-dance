"""Short lively cut of a real-robot demo for a phone: the picture changes, jumps and shakes on the beats of the song.

  python tiktok_cut.py robot.mp4 four.mp4 song.wav out.mp4 --drop 1.919 --tempo 145.1 [--only-robot]

robot.mp4 = the robot alone, four.mp4 = the four pictures (9:16), both from real_demo.py, song at --song-at.
"""

import argparse
import subprocess

import cv2
import numpy as np

W, H, FPS = 1080, 1920, 30
# beats after the drop: [picture, zoom at the start, zoom at the end, middle of the picture (share of height)]
SHOTS = {
    -99: ("robot", 1.75, 1.95, 0.27),  # before the drop: head and chest, slowly closer
    0: ("robot", 1.0, 1.03, 0.5),
    8: ("four", 1.0, 1.0, 0.5),
    16: ("robot", 1.22, 1.3, 0.36),
    20: ("robot", 1.0, 1.03, 0.5),
    24: ("four", 1.0, 1.0, 0.5),
    28: ("robot", 1.12, 1.0, 0.42),  # the last pose
}

ONLY_ROBOT = {
    -99: ("robot", 1.75, 1.95, 0.27),
    0: ("robot", 1.0, 1.04, 0.5),
    8: ("robot", 1.18, 1.1, 0.38),
    12: ("robot", 1.0, 1.05, 0.5),
    16: ("robot", 1.22, 1.32, 0.36),
    20: ("robot", 1.0, 1.04, 0.5),
    24: ("robot", 1.15, 1.08, 0.38),
    28: ("robot", 1.2, 1.0, 0.42),
}


def colours_apart(image, shift):
    """Red goes left, blue goes right."""
    out = image.copy()
    out[:, :-shift, 2] = image[:, shift:, 2]
    out[:, shift:, 0] = image[:, :-shift, 0]
    return out


def rush(image, strength):
    """Blur towards the middle, as in a fast zoom."""
    total = image.astype(np.float32)
    for k in range(1, 6):
        scale = 1 + strength * k / 5
        total += cv2.warpAffine(image, np.float32([[scale, 0, (1 - scale) * W / 2], [0, scale, (1 - scale) * H * 0.4]]), (W, H))
    return (total / 6).astype(np.uint8)


def frames(path, start):
    size = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", path])
    width, height = map(int, size.decode().strip().split(",")[:2])
    command = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", path, "-r", str(FPS), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    pipe = subprocess.Popen(command, stdout=subprocess.PIPE)
    while len(data := pipe.stdout.read(width * height * 3)) == width * height * 3:
        yield np.frombuffer(data, np.uint8).reshape(height, width, 3)


def view(image, zoom, middle):
    """9:16 part of the picture; zoom 1 = full width."""
    height, width = image.shape[:2]
    wide, tall = width / zoom, width / zoom * H / W
    x = (width - wide) / 2
    y = np.clip(middle * height - tall / 2, 0, height - tall)
    scale = W / wide
    return cv2.warpAffine(image, np.float32([[scale, 0, -x * scale], [0, scale, -y * scale]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def main():
    parser = argparse.ArgumentParser()
    for name in ("robot", "four", "sound", "out"):
        parser.add_argument(name)
    parser.add_argument("--drop", type=float, required=True)
    parser.add_argument("--tempo", type=float, required=True)
    parser.add_argument("--song-at", type=float, default=0.8, help="s, start of the song in the two videos")
    parser.add_argument("--length", type=float, default=16.3)
    parser.add_argument("--only-robot", action="store_true", help="no pictures of the dancer")
    parser.add_argument("--more-effects", action="store_true", help="also rush, shake and colours apart (the user took the version without)")
    args = parser.parse_args()
    shots = ONLY_ROBOT if args.only_robot else SHOTS
    period = 60 / args.tempo
    command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", args.sound]
    command += ["-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p"]
    command += ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", args.out]
    out = subprocess.Popen(command, stdin=subprocess.PIPE)
    starts = sorted(shots)
    for n, (robot, four) in enumerate(zip(frames(args.robot, args.song_at), frames(args.four, args.song_at))):
        t = n / FPS
        if t >= args.length:
            break
        beat = (t + 0.5 / FPS - args.drop) / period
        at = max(k for k in starts if k <= beat)
        name, first, last, middle = shots[at]
        begin = max(0, args.drop + at * period)
        end = min([args.drop + k * period for k in starts if k > at] or [args.length])
        zoom = first + (last - first) * (t - begin) / (end - begin)
        after = (beat % 1) * period
        if 0 <= beat < 31:
            zoom *= 1 + 0.028 * np.exp(-after / 0.09)  # the picture jumps with the kick
        image = view({"robot": robot, "four": four}[name], zoom, middle)
        since, left = t - begin, end - t
        if not args.more_effects:
            pass
        elif at >= 0 and since < 0.2:  # new picture: rush in, shake, colours apart
            power = 1 - since / 0.2
            image = rush(image, 0.16 * power)
            image = np.roll(image, (int(14 * power * np.sin(95 * since)), int(18 * power * np.cos(80 * since))), (0, 1))
            image = colours_apart(image, max(1, int(22 * power)))
        elif 0 < left < 0.1 and end < args.length:  # and rush out of the old one
            image = rush(image, 0.22 * (1 - left / 0.1))
        elif 0 <= beat < 31 and int(beat) % 4 == 2 and after < 0.12:
            image = colours_apart(image, max(1, int(12 * (1 - after / 0.12))))
        light = 0.0
        if beat < 0:
            image = cv2.convertScaleAbs(image, alpha=0.72 + 0.1 * t / args.drop)
        elif at in (0, 16, 28):
            light = (0.75 if at == 0 else 0.4) * np.exp(-(t - begin) / 0.09)
        if light > 0.01:
            image = cv2.addWeighted(image, 1 - light, np.full_like(image, 255), light, 0)
        out.stdin.write(image.tobytes())
    out.stdin.close()
    raise SystemExit(out.wait())


if __name__ == "__main__":
    main()
