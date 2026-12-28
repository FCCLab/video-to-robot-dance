"""The Facebook video in HDR (HLG, 10 bit): the real robot in its own colours, camera still, three small round cards above it
(the same cards as in the TikTok video, camera_moves.py).

  python facebook_hdr.py phone.mov 4.91 <real_demo out>_4_khung_doc.mp4 song.wav out.mp4 [light] [first_row last_row]

4.91 = second of the phone video in which the song starts (printed by real_demo.py); light: see camera_moves.py --light.
first_row, last_row = the part of the phone's picture that is shown: raised hands and shoes must be inside. If it is taller
than the place under the small pictures, it is made smaller and the thin sides are filled with a soft mirror picture.
"""

import subprocess
import sys

import cv2
import numpy as np

import camera_moves
from camera_moves import SMALL, card_masks, frames_hdr, put_cards
from tiktok_cut import FPS, H, W

CEILING = 48  # rows at the top of the phone's picture that go over into the soft ceiling
BEFORE, LENGTH = 0.8, 14.7  # the small pictures start this long before the song


def place(picture, top, end):
    """The whole screen: rows top..end of the phone's picture under the small pictures, soft ceiling above, soft mirrored sides."""
    scale = (H - SMALL) / (end - top)
    height, width = round(picture.shape[0] * scale), round(picture.shape[1] * scale)
    picture = cv2.resize(picture, (width, height), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
    above, left = SMALL - round(top * scale), max(0, (W - width) // 2)
    cut = max(0, (width - W) // 2)
    picture = picture[: H - above, cut : cut + W]
    ceiling = cv2.resize(picture[:CEILING], (picture.shape[1], above + CEILING), interpolation=cv2.INTER_CUBIC)
    image = np.vstack([ceiling[:above], picture])
    image = cv2.copyMakeBorder(image, 0, 0, left, W - picture.shape[1] - left, cv2.BORDER_REFLECT_101)

    def soft(part, step, sigma):
        small = cv2.resize(part, (part.shape[1] // step, part.shape[0] // step), interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(small, (0, 0), sigma), part.shape[1::-1], interpolation=cv2.INTER_CUBIC)

    image = image.astype(np.float32)
    if left:
        at = np.arange(W)
        share = np.clip((left + 8 - np.minimum(at, W - 1 - at)) / 20, 0, 1)[None, :, None]
        image = image * (1 - share) + soft(image, 4, 3) * share
    low = above + CEILING
    share = np.clip((low - np.arange(low)) / CEILING, 0, 1)[:, None, None]
    image[:low] = image[:low] * (1 - share) + soft(image[: low + 40], 8, 7)[:low] * share
    return (image + 0.5).clip(0, 65535).astype(np.uint16)


def main(phone, song, four, sound, out, light="1.8", first_row="110", last_row="1670"):
    light, top, end = float(light), int(first_row), int(last_row)
    robot = frames_hdr(phone, float(song), False, light)
    small = frames_hdr(four, BEFORE, True, light**0.5)
    camera_moves.KIND, camera_moves.PEAK, camera_moves.WHITE = np.uint16, 65535, 0.75 * 65535
    masks = card_masks()
    x265 = "colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc:range=limited:atc-sei=18:aq-mode=3:log-level=error"
    command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr48le", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", sound]
    command += ["-vf", "scale=out_color_matrix=bt2020:in_range=pc:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p10le"]
    command += ["-c:v", "libx265", "-preset", "medium", "-crf", "15", "-maxrate", "40M", "-bufsize", "60M", "-x265-params", x265, "-tag:v", "hvc1"]
    command += ["-color_range", "tv", "-colorspace", "bt2020nc", "-color_primaries", "bt2020", "-color_trc", "arib-std-b67"]
    command += ["-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart+write_colr", out]
    pipe = subprocess.Popen(command, stdin=subprocess.PIPE)
    for _ in range(int(LENGTH * FPS)):
        image = place(next(robot), top, end)
        pipe.stdin.write(put_cards(image, next(small)[:SMALL], [1.0] * 3, masks).tobytes())
    pipe.stdin.close()
    raise SystemExit(pipe.wait())


if __name__ == "__main__":
    main(*sys.argv[1:])
