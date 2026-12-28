"""Colour table for an HDR (HLG) phone video of the robot: neutral grey floor, calmer blue lights, contrast like the
dancer's video (user, 2026-12-28: less yellow, less blue on the head, same tone as the original).

  python phone_colours.py phone.mov --floor-at 5 --floor 350 560 470 800 --out out/robot_runs/x.png

--floor: x0 y0 x1 y1 of plain grey floor in the picture scaled to 480x853. Use the table with real_demo.py --colours.
"""

import argparse
import subprocess
from pathlib import Path

import cv2
import numpy as np

TO_NORMAL = (
    "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:desat=0,zscale=t=bt709:m=gbr:r=pc,format=gbrp"
)


def run(command, shape):
    raw = subprocess.run(["ffmpeg", "-v", "error", *command, "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(*shape, 3).astype(np.float32) / 255


def neutral(x, grey):
    return np.clip(x**2.2 * (grey.mean() / grey), 0, 1) ** (1 / 2.2)


def calm_blue(x, saturation, value):
    h = cv2.cvtColor(x.astype(np.float32), cv2.COLOR_RGB2HSV)
    part = np.clip(1 - np.maximum(np.abs(h[..., 0] - 205) - 38, 0) / 22, 0, 1) * np.clip((h[..., 1] - 0.12) / 0.2, 0, 1)
    h[..., 1] *= 1 - (1 - saturation) * part
    h[..., 2] *= 1 - (1 - value) * part
    return cv2.cvtColor(h, cv2.COLOR_HSV2RGB)


def no_glow(x, blue, green):
    """The head's blue lamps hardly reach the red channel: blue and green may only be this much stronger than red."""
    red = x[..., :1] + 0.02
    lamp = np.clip((red - 0.55) / 0.2, 0, 1)  # the lamps themselves: white
    limit = red * (1 + (np.array([1.0, green, blue]) - 1) * (1 - 0.85 * lamp))
    over = np.maximum(x - limit, 0)
    return np.where(over > 0, limit + 0.12 * (1 - lamp) * over, x)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phone", type=Path)
    parser.add_argument("--floor-at", type=float, default=5.0)
    parser.add_argument("--floor", type=int, nargs=4, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--gamma", type=float, default=1.02)
    parser.add_argument("--contrast", type=float, default=1.18)
    parser.add_argument("--glow", type=float, nargs=2, default=[1.28, 1.1], help="most blue and green, times red")
    parser.add_argument("--only-yellow", action="store_true", help="only take the yellow away, blue stays as it is")
    args = parser.parse_args()

    tagged = "setparams=color_primaries=bt2020:color_trc=arib-std-b67:colorspace=gbr:range=pc,"
    plain = run(["-f", "lavfi", "-i", "haldclutsrc=level=8", "-frames:v", "1"], (512, 512))
    normal = run(["-f", "lavfi", "-i", "haldclutsrc=level=8", "-frames:v", "1", "-vf", f"format=gbrp,{tagged}{TO_NORMAL}"], (512, 512))
    picture = run(["-ss", str(args.floor_at), "-i", str(args.phone), "-frames:v", "1", "-vf",
                   "scale=480:853:in_color_matrix=bt2020"], (853, 480))
    x0, y0, x1, y1 = args.floor
    floor = picture[y0:y1, x0:x1].reshape(-1, 3)
    at = np.round(floor * 63).astype(int)
    grey_plain = (floor**2.2).mean(0)
    grey_normal = (normal.reshape(-1, 3)[at[:, 0] + 64 * at[:, 1] + 4096 * at[:, 2]] ** 2.2).mean(0)
    print("floor, linear rgb:", grey_plain.round(3), grey_normal.round(3))
    a = calm_blue(neutral(normal, grey_normal), 0.6, 0.92)
    b = np.clip(calm_blue(neutral(plain, grey_plain), 0.75, 1.0), 0, 1) ** (1 / 1.16)
    y = np.clip((a + b) / 2, 0, 1) ** (1 / args.gamma)
    y = np.clip((y - 0.6) * args.contrast + 0.6, 0, 1)
    y = np.clip(no_glow(y, *args.glow), 0, 1)
    if args.only_yellow:
        y = np.clip((neutral(normal, grey_normal) ** (1 / 1.08) - 0.6) * 1.08 + 0.6, 0, 1)
    cv2.imwrite(str(args.out), cv2.cvtColor((y * 255).round().astype(np.uint8), cv2.COLOR_RGB2BGR))


if __name__ == "__main__":
    main()
