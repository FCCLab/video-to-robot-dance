"""The wide video for LinkedIn in HDR (HLG, 10 bit): dancer, skeleton, simulation, and large the real robot in its own colours.

  python linkedin_hdr.py phone.mov 4.91 <real_demo out>_4_khung_ngang.mp4 out.mp4 [light]

4.91 = second of the phone video in which the song starts (printed by real_demo.py); light: see camera_moves.py --light.
"""

import subprocess
import sys

import cv2
import numpy as np

from camera_moves import frames_hdr
from tiktok_cut import FPS

BEFORE, LENGTH, PANELS = 0.8, 19.6, 1230


def main(phone, song, wide, out, light="1.8"):
    light = float(light)
    robot = frames_hdr(phone, float(song) - BEFORE, False, light)
    small = frames_hdr(wide, 0, True, light**0.5)
    x265 = "colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc:range=limited:atc-sei=18:aq-mode=3:log-level=error"
    command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr48le", "-s", "1920x1080", "-r", str(FPS), "-i", "-", "-i", wide]
    command += ["-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt2020:in_range=pc:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p10le"]
    command += ["-c:v", "libx265", "-preset", "medium", "-crf", "15", "-maxrate", "40M", "-bufsize", "60M", "-x265-params", x265, "-tag:v", "hvc1"]
    command += ["-color_range", "tv", "-colorspace", "bt2020nc", "-color_primaries", "bt2020", "-color_trc", "arib-std-b67"]
    command += ["-c:a", "copy", "-shortest", "-movflags", "+faststart+write_colr", out]
    pipe = subprocess.Popen(command, stdin=subprocess.PIPE)
    for _ in range(int(LENGTH * FPS)):
        real = next(robot)[170:1845]
        real = cv2.resize(real, (round(1080 * 1080 / 1675), 1080), interpolation=cv2.INTER_AREA)
        left = (real.shape[1] - 1920 + PANELS) // 2
        pipe.stdin.write(np.hstack([next(small)[:, :PANELS], real[:, left : left + 1920 - PANELS]]).tobytes())
    pipe.stdin.close()
    raise SystemExit(pipe.wait())


if __name__ == "__main__":
    main(*sys.argv[1:])
