"""Skeleton-only video (body + palms, no fingers) from the key points of extract_skeleton.py.

  python draw_skeleton.py out/skeleton/name.npz out.mp4 [--sound dance.mp4] [--size 1080x1920]
"""

import argparse
import subprocess
from pathlib import Path

import numpy as np

from extract_skeleton import draw


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("points", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--sound", type=Path)
    parser.add_argument("--size", default="1080x1920", help="size of the source video")
    args = parser.parse_args()
    known = np.load(args.points)
    width, height = map(int, args.size.split("x"))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", args.size]
    cmd += ["-r", str(float(known["fps"])), "-i", "-"]
    if args.sound:
        cmd += ["-i", str(args.sound), "-map", "0:v", "-map", "1:a", "-c:a", "copy"]
    cmd += ["-vf", "scale=720:-2", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p"]
    encoder = subprocess.Popen(cmd + ["-movflags", "+faststart", str(args.out)], stdin=subprocess.PIPE)
    for points in known["smooth"]:
        image = np.full((height, width, 3), 18, np.uint8)
        draw(image, [tuple(int(v) for v in p) for p in points], np.ones(len(points), bool))
        encoder.stdin.write(image.tobytes())
    encoder.stdin.close()
    encoder.wait()


if __name__ == "__main__":
    main()
