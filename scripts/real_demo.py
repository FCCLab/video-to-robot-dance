"""Demo video of a dance on the real robot: phone video + the song at the right moment, alone and beside the dancer.
Internal viewing only: song and dancer belong to others.

  python real_demo.py phone.mp4 --run out/robot_runs/<run>.f32 --dancer out/skeleton/<source>.mp4 \\
      --skeleton huongly --motion huongly_g1_v29b --steps hai_doa_hoa_mua_xuan_ten_buoc.yaml --out out/robot_runs/demo

The arms' speed in the robot's recording is matched with the movement in the phone video; that gives the start of the song.
"""

import argparse
import subprocess
import sys
import wave
from pathlib import Path

import cv2
import numpy as np
import yaml
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter1d, maximum_filter1d, median_filter, minimum_filter1d

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "robot"))
import compare_video as cv  # noqa: E402
import read_run  # noqa: E402

LEAD_IN = 3.0  # s from the start of the dance program to the first moment of the dance (dance.cpp)
RATE, FPS = 48000, 30
W, H, BAND, TAG = 1080, 1920, 150, 60  # one panel, the name of the step above it, the label


def look(path):
    """Filter for the picture of a phone video: an HDR one becomes normal colours, a little brighter."""
    command = ["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=color_transfer", "-of", "csv=p=0"]
    transfer = subprocess.run(command + [str(path)], capture_output=True, text=True, check=True).stdout
    if "arib-std-b67" not in transfer and "smpte2084" not in transfer:
        return ""
    return (
        "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:desat=0,"
        "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,eq=gamma=1.12:contrast=1.06:saturation=1.08,"
    )


def phone_stream(path, start, width, height, colours=None, grade=None):
    """The phone video from a second on, picture by picture; the last one stays."""
    chain = f"fps={FPS},{grade + ',' if grade else look(path)}scale={width}:{height}:flags=lanczos:in_color_matrix=bt709"
    command = ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", str(path)]
    if colours:
        size = f"scale={width}:{height}:flags=lanczos:in_color_matrix=bt2020,format=rgb24"  # planar gbrp swaps the channels
        command += ["-i", str(colours), "-filter_complex", f"[0:v]fps={FPS},{size}[v];[1:v]format=rgb24[c];[v][c]haldclut"]
    else:
        command += ["-vf", chain]
    pipe = subprocess.Popen(command + ["-pix_fmt", "bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    frame = None
    while True:
        raw = pipe.stdout.read(width * height * 3)
        if len(raw) == width * height * 3:
            frame = np.frombuffer(raw, np.uint8).reshape(height, width, 3)
        yield frame


def phone_frames(path, width, height, grey=False):
    kind = "gray" if grey else "bgr24"
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps={FPS},scale={width}:{height}"]
    raw = subprocess.run(command + ["-pix_fmt", kind, "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape((-1, height, width) if grey else (-1, height, width, 3))


def start_in_phone_video(path, run):
    """Second of the phone video in which the dance program starts, and how well the two movements agree."""
    small = phone_frames(path, 90, 160, grey=True).astype(float)
    moved = np.r_[0, np.abs(np.diff(small, axis=0))[:, 20:100].mean((1, 2))]
    moved = np.log(np.convolve(moved, np.ones(3) / 3, "same") + 0.05)
    at = np.arange(len(moved)) / FPS
    time = run["t"] - run["t"][run["phase"] == 1][0]
    speed = np.log(np.abs(run["dq"][:, 15:]).sum(1) + 2 * np.abs(run["dq"][:, 12:15]).sum(1) + 0.3)
    best = (-1.0, 0.0)
    for start in np.arange(-5, at[-1] - 10, 1 / 120):
        inside = (at - start > LEAD_IN - 0.8) & (at - start < time[-1] - 4.2)
        if inside.sum() > 12 * FPS:
            best = max(best, (np.corrcoef(moved[inside], np.interp(at[inside] - start, time, speed))[0, 1], start))
    return best[1], best[0]


def robot_lag(run):
    """How far the real arms are behind the dance, s."""
    on = run["phase"] == 1
    want, real = run["want"][on][150:1050, 15:], run["q"][on][:, 15:]
    return 0.02 * int(np.argmin([np.abs(real[150 + k : 1050 + k] - want).mean() for k in range(15)]))


def song_once(path, seconds, fade=1.0):
    """The song as it is, once, faded out at its own end; silence after it. Never repeated (user, 2026-12-28)."""
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "2", "-ar", str(RATE), "-f", "s16le", "-"]
    raw = subprocess.run(command, capture_output=True, check=True).stdout
    song = np.frombuffer(raw, "<i2").reshape(-1, 2)[: int(seconds * RATE)] / 32768
    n = int(fade * RATE)
    song[-n:] *= np.linspace(1, 0, n)[:, None]
    print(f"song: {len(song) / RATE:.2f} s")
    return np.vstack([song, np.zeros((int(seconds * RATE) - len(song), 2))])


def around_the_arms(points, spare=12):
    """The narrowest frame that always holds the whole dancer: its width, and its middle, which follows slowly."""
    x = points[:427, :, 0]  # the rest is the fade to black
    body = x[:, [5, 6, 11, 12]].mean(1)
    left = np.minimum(median_filter(x.min(1), 5), body - 165)  # 165: the dress
    right = np.maximum(median_filter(x.max(1), 5), body + 165)
    left = gaussian_filter1d(minimum_filter1d(left, 49), 12)
    right = gaussian_filter1d(maximum_filter1d(right, 49), 12)
    middle = (left + right) / 2
    return (right - left).max() + 2 * spare, np.r_[middle, np.full(len(points) - len(middle), middle[-1])]


class Four:
    """Four pictures in one: dancer, her skeleton, the robot in the simulation, and large the real robot."""

    CUT = 170, 1845  # rows of the phone picture that stay
    # name: size of the video, one small panel, rows of the dancer's video in it, height of the real robot
    SHAPES = {"doc": ((1080, 1920), (360, 460), 1180, 1460), "ngang": ((1920, 1080), (410, 1080), 1500, 1080)}

    def __init__(self, skeleton, sim, points):
        self.robots = []
        for _, panel, *_ in self.SHAPES.values():
            grow = 2 if panel[1] < 640 else 1  # drawn larger, then made small: smooth edges
            cv.WIDE, cv.HEIGHT = grow * panel[0], grow * panel[1]
            robot = cv.Robot(sim)
            robot.camera.distance = 2.15 * max(1, 0.5625 / (panel[0] / panel[1]))  # the arms fit in
            robot.camera.lookat[2] = 0.72
            robot.fps = 50  # dance_sim.py; it stands for 2 s first
            self.robots.append(robot)
        self.skeleton = cv.Clip(skeleton)  # draw_skeleton.py, hands and feet as triangles; 720 wide, at the right
        _, self.middle = around_the_arms(points)

    def pictures(self, dancer, shown, t, height, real):
        before = cv.WIDTH, cv.HEIGHT
        x = self.middle[min(int(shown * 30), len(self.middle) - 1)]
        scale = 720 / dancer.shape[1]
        lines = self.skeleton.read(shown)[:, -720:]
        real = real[slice(*self.CUT)]
        for robot, ((width, tall), panel, seen, large) in zip(self.robots, self.SHAPES.values()):
            cv.WIDTH, cv.HEIGHT = panel
            small = [cv.cut(dancer, (x, height), seen), cv.cut(lines, (x * scale, height * scale), seen * scale)]
            small.append(cv2.resize(robot.read(max(t + 2.0, 0)), panel, interpolation=cv2.INTER_AREA))
            row = np.hstack(small)
            wide = width if tall > width else width - row.shape[1]
            fitted = cv2.resize(real, (round(large * W / len(real)), large), interpolation=cv2.INTER_AREA)
            if fitted.shape[1] < wide:  # the free strips at the sides: the same picture, blurred
                back = cv2.resize(cv2.GaussianBlur(cv2.resize(real, (108, 146)), (0, 0), 5), (wide, large))
                left = (wide - fitted.shape[1]) // 2
                back[:, left : left + fitted.shape[1]] = fitted
                fitted = back
            else:
                left = (fitted.shape[1] - wide) // 2
                fitted = fitted[:, left : left + wide]
            yield np.vstack([row, fitted]) if tall > width else np.hstack([row, fitted])
        cv.WIDTH, cv.HEIGHT = before


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phone", type=Path)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--dancer", type=Path, required=True)
    parser.add_argument("--sound", type=Path, help="file with the song, same time as --dancer; default: --dancer")
    parser.add_argument("--skeleton", required=True)
    parser.add_argument("--motion", required=True)
    parser.add_argument("--steps", type=Path, required=True)
    parser.add_argument("--before", type=float, default=0.8, help="s of standing before the song")
    parser.add_argument("--colours", type=Path, help="colour table of phone_colours.py, for an HDR phone video")
    parser.add_argument("--grade", help="ffmpeg filters instead of --colours: HDR to normal colours in full precision, no blotches")
    parser.add_argument("--narrow", action="store_true", help="the dancer's picture only as wide as the arms need")
    parser.add_argument("--skeleton-video", type=Path, help="with --sim: also <out>_4_khung_doc / _ngang.mp4, see Four")
    parser.add_argument("--ring", action="store_true", help="with --sim: only <out>_4_khung_vong.mp4, large pictures for camera_moves.py --album")
    parser.add_argument("--sim", type=Path, help="out/<dance>_nominal.npz of dance_sim.py")
    parser.add_argument("--no-text", action="store_true", help="no names of the steps, no labels; files <out>_khong_chu*")
    parser.add_argument("--dancer-until", type=float, default=1e9, help="s, this picture stays (before a fade to black)")
    parser.add_argument("--after", type=float, default=0.3, help="s after the end of the dance")
    parser.add_argument("--out", type=Path, required=True, help="writes <out>.mp4 and <out>_canh_ban_goc.mp4")
    args = parser.parse_args()
    global BAND, TAG
    if args.ring:  # dancer, skeleton, simulation, real robot, 720 x 1280 each
        Four.SHAPES = {"vong": ((2880, 1280), (720, 1280), 1560, 1280)}
    if args.no_text:
        BAND, TAG = 0, 0
        args.out = args.out.with_name(args.out.name + "_khong_chu")

    run = read_run.load(args.run)
    start, likeness = start_in_phone_video(args.phone, run)
    lag = robot_lag(run)
    zero = start + LEAD_IN + lag
    motion = np.load(cv.OUT / f"{args.motion}.npz")
    fps = float(motion["fps"])
    source = motion["source_time"] if "source_time" in motion else np.arange(len(motion["qpos"])) / fps
    length = len(source) / fps
    print(f"program starts at {start:.2f} s of the phone video (likeness {likeness:.2f}), arms {lag:.2f} s behind,"
          f" song starts at {zero:.2f} s, dance {length:.2f} s")

    seconds = args.before + length + args.after
    sound = np.vstack([np.zeros((int(args.before * RATE), 2)), song_once(args.sound or args.dancer, length + args.after)])
    song = args.out.with_suffix(".wav")
    with wave.open(str(song), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())

    steps = sorted(yaml.safe_load(args.steps.read_text()).items())
    phone = phone_stream(args.phone, max(zero - args.before, 0), W, H, args.colours, args.grade)
    dancer = cv.Clip(args.dancer)
    points = np.load(cv.OUT / f"{args.skeleton}.npz")["smooth"]
    top, bottom = points[:, 0, 1], points[:, [15, 16], 1].max(1)
    middle = np.stack([points[:, [5, 6, 11, 12], 0].mean(1), (top + bottom) / 2], axis=1)
    middle = gaussian_filter1d(middle, 15, axis=0)
    tall = 1.6 * np.median(bottom - top)
    left = W
    if args.narrow:
        wide, middle[:, 0] = around_the_arms(points)
        left = round(wide / tall * H / 2) * 2
        print(f"dancer: {wide:.0f} of the video's pixels wide, {left} in the demo")
    four = Four(args.skeleton_video, args.sim, points) if args.sim else None
    cv.WIDTH, cv.HEIGHT = left, H

    def band(width, index):
        if not BAND:
            return np.zeros((0, width, 3), np.uint8)
        image = Image.new("RGB", (width, BAND), (25, 25, 30))
        draw = ImageDraw.Draw(image)
        name, meaning = steps[index][1] if index >= 0 else ("Hái đóa hoa mùa xuân", "robot G1 thật")
        cv.write_text(draw, (0, 6, width, 88), name, 54, (255, 220, 70))
        cv.write_text(draw, (0, 90, width, 144), meaning, 33, (230, 230, 230), bold=False)
        return np.array(image)[:, :, ::-1]

    def tag(text, colour, wide=W):
        if not TAG:
            return np.zeros((0, wide, 3), np.uint8)
        image = Image.new("RGB", (wide, TAG), colour)
        cv.write_text(ImageDraw.Draw(image), (0, 0, wide, TAG), text, 36, (255, 255, 255))
        return np.array(image)[:, :, ::-1]

    def writer(path, width, height):
        command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{height}"]
        command += ["-r", str(FPS), "-i", "-", "-i", str(song), "-c:a", "aac", "-b:a", "192k", "-shortest"]
        command += ["-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p"]
        command += ["-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709"]
        command += ["-color_trc", "bt709", "-color_range", "tv"]
        return subprocess.Popen(command + ["-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)

    alone = writer(args.out.with_suffix(".mp4"), W, BAND + H)
    beside = writer(args.out.with_name(args.out.name + "_canh_ban_goc.mp4"), left + W, BAND + TAG + H)
    pipes = [alone, beside]
    fours = []
    if four:
        for name, (size, *_) in Four.SHAPES.items():
            fours.append(writer(args.out.with_name(f"{args.out.name}_4_khung_{name}.mp4"), *size))
        pipes += fours
    tags = np.hstack([tag("Video gốc", (60, 60, 60), left), tag("Robot G1 thật", cv.COLOURS[1])])
    bands = {(w, i): band(w, i) for w in (W, left + W) for i in range(-1, len(steps))}
    for n in range(int(seconds * FPS)):
        t = n / FPS - args.before
        robot = next(phone)
        shown = float(source[min(max(round(t * fps), 0), len(source) - 1)])
        shown = min(shown, args.dancer_until)
        index = sum(s <= t for s, _ in steps) - 1 if t < length else -1
        picture, at = dancer.read(shown), min(int(shown * 30), len(middle) - 1)
        person = cv.cut(picture, middle[at], tall)
        if four:
            for image, pipe in zip(list(four.pictures(picture, shown, t, middle[at, 1], robot)), fours):
                pipe.stdin.write(image.tobytes())
        alone.stdin.write(np.vstack([bands[W, index], robot]).tobytes())
        beside.stdin.write(np.vstack([bands[left + W, index], tags, np.hstack([person, robot])]).tobytes())
    for pipe in pipes:
        pipe.stdin.close()
        pipe.wait()


if __name__ == "__main__":
    main()
