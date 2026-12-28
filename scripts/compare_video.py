"""Dancer | old robot | new robot, with the name of the current step on top of the video.

  python compare_video.py dance.mp4 --skeleton NAME --robots "cũ (v1)=NAME_g1" "mới (v2)=NAME_g1_v2" \\
      --steps NAME_ten_buoc.yaml --out out/skeleton/NAME_so_sanh.mp4 [--start 1.6 --end 4.2 --slow 2]

steps yaml: start in s -> [name of the step, what it imitates]; the step lasts until the next start.
"""

import argparse
import subprocess
from pathlib import Path

import cv2
import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d

OUT = Path(__file__).parent / "out/skeleton"
WIDE = 600  # panel width with --wide
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"
FPS, HEIGHT, WIDTH, BAND = 30, 720, 406, 90
COLOURS = [(200, 40, 40), (20, 130, 50), (40, 80, 200)]


class Clip:
    """A video read forward by time."""

    def __init__(self, path):
        self.video = cv2.VideoCapture(str(path))
        self.fps, self.at, self.frame = self.video.get(cv2.CAP_PROP_FPS), -1, None

    def read(self, t):
        if round(t * self.fps) < self.at:  # the ending goes backwards
            self.at = round(t * self.fps) - 1
            self.video.set(cv2.CAP_PROP_POS_FRAMES, self.at + 1)
        while self.at < round(t * self.fps):
            ok, frame = self.video.read()
            if not ok:
                return self.frame  # past the end: the last picture stays
            self.frame, self.at = frame, self.at + 1
        return self.frame


class Robot:
    """The robot drawn from its joint angles, in a wide picture that follows it sideways."""

    def __init__(self, path):
        import choreograph as ch
        import mujoco

        self.mujoco, self.model = mujoco, ch.robot_model()
        self.q, self.fps = np.load(path)["qpos"], ch.FPS
        self.data = mujoco.MjData(self.model)
        self.renderer = mujoco.Renderer(self.model, HEIGHT, WIDE)
        self.camera = mujoco.MjvCamera()
        self.camera.azimuth, self.camera.elevation, self.camera.distance = 180, -6, 2.6
        self.camera.lookat[:] = [0, 0, 0.78]
        self.side = gaussian_filter1d(self.q[:, 1], 0.4 * self.fps)

    def read(self, t):
        i = round(t * self.fps)
        i = min(i, len(self.q) - 1)
        self.data.qpos[:] = self.q[i]
        self.camera.lookat[1] = self.side[i]
        self.mujoco.mj_forward(self.model, self.data)
        self.renderer.update_scene(self.data, self.camera)
        return self.renderer.render()[:, :, ::-1]


def cut(frame, middle, height=None):
    """9:16 piece of this height (default: all) around the middle (x, y)."""
    h, w = frame.shape[:2]
    height = min(h, round(w * HEIGHT / WIDTH), round(height or h))
    width = round(height * WIDTH / HEIGHT)
    left = int(np.clip(middle[0] - width / 2, 0, w - width))
    top = int(np.clip(middle[1] - height / 2, 0, h - height))
    return cv2.resize(frame[top : top + height, left : left + width], (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)


def write_text(draw, box, text, size, colour, bold=True):
    """Centred in box (x0, y0, x1, y1), smaller if it does not fit."""
    while True:
        font = ImageFont.truetype(FONT % ("-Bold" if bold else ""), size)
        if draw.textlength(text, font=font) <= box[2] - box[0] - 20 or size < 10:
            break
        size -= 1
    draw.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), text, font=font, fill=colour, anchor="mm")


def main():
    global WIDTH
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("--skeleton", required=True, help="the crop follows this dancer")
    parser.add_argument("--robots", nargs="+", required=True, help="label=name in out/skeleton")
    parser.add_argument("--steps", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float, default=1e9)
    parser.add_argument("--slow", type=float, default=1.0, help="2 = half speed, without sound")
    parser.add_argument("--sound", type=Path, help="default: of the video")
    parser.add_argument("--wide", action="store_true", help="wide panels, for dances with side steps or spread arms")
    args = parser.parse_args()
    if args.wide:
        WIDTH = WIDE

    steps = sorted(yaml.safe_load(args.steps.read_text()).items())
    points = np.load(OUT / f"{args.skeleton}.npz")["smooth"]
    top, bottom = points[:, 0, 1], points[:, [15, 16], 1].max(1)  # nose, lower ankle
    middle = np.stack([points[:, [5, 6, 11, 12], 0].mean(1), (top + bottom) / 2], axis=1)
    middle = gaussian_filter1d(middle, 15, axis=0)
    height = 1.6 * np.median(bottom - top)  # room for raised arms; a dancer far away is enlarged
    labels = ["Video gốc"] + [r.split("=")[0] for r in args.robots]
    clips = [Clip(args.video)] + [
        Robot(OUT / f"{r.split('=')[1]}.npz") if args.wide else Clip(OUT / f"{r.split('=')[1]}.mp4") for r in args.robots
    ]
    width = WIDTH * len(clips)

    def band(index):
        image = Image.new("RGB", (width, BAND), (25, 25, 30))
        draw = ImageDraw.Draw(image)
        if index >= 0:
            name, meaning = steps[index][1]
            write_text(draw, (0, 4, width, 54), name, 34, (255, 220, 70))
            write_text(draw, (0, 54, width, 86), meaning, 20, (230, 230, 230), bold=False)
        return np.array(image)[:, :, ::-1]

    def tag(text, colour):
        image = Image.new("RGB", (WIDTH, 34), colour)
        write_text(ImageDraw.Draw(image), (0, 0, WIDTH, 34), text, 20, (255, 255, 255))
        return np.array(image)[:, :, ::-1]

    bands = {i: band(i) for i in range(-1, len(steps))}
    tags = np.hstack([tag(l, (60, 60, 60) if i == 0 else COLOURS[(i - 1) % 3]) for i, l in enumerate(labels)])
    command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{BAND + 34 + HEIGHT}"]
    command += ["-r", str(FPS), "-i", "-"]
    if args.slow == 1:
        command += ["-ss", str(args.start), "-i", str(args.sound or args.video), "-map", "0:v", "-map", "1:a?", "-c:a", "aac", "-shortest"]
    command += ["-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(args.out)]
    pipe = subprocess.Popen(command, stdin=subprocess.PIPE)
    # a dance with an ending of its own (add_ending.py --back-to) says which moment of the video belongs to each frame
    newest = np.load(OUT / f"{args.robots[-1].split('=')[1]}.npz")
    source = newest["source_time"] if "source_time" in newest else None
    total = len(points) / 30 if source is None else len(source) / float(newest["fps"])
    n = 0
    while (t := args.start + n / FPS / args.slow) < min(args.end, total):
        shown = t if source is None else source[min(round(t * float(newest["fps"])), len(source) - 1)]
        frames = [clip.read(shown) for clip in clips[:-1]] + [clips[-1].read(t)]
        if any(f is None for f in frames):
            break
        dancer = cut(frames[0], middle[min(int(shown * 30), len(middle) - 1)], height)
        robots = [cut(f, (f.shape[1] / 2, f.shape[0] / 2)) for f in frames[1:]]
        now = sum(start <= t for start, _ in steps) - 1
        pipe.stdin.write(np.vstack([bands[now], tags, np.hstack([dancer, *robots])]).tobytes())
        n += 1
    pipe.stdin.close()
    pipe.wait()
    print(f"{args.out}: {n / FPS:.1f} s")


if __name__ == "__main__":
    main()
