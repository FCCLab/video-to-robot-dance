"""2D skeleton of the lead dancer in a video (RTMW whole body: body, feet, hands), on CPU.

  python extract_skeleton.py dance.mp4 --out out/skeleton/name

Writes name.npz (raw + smoothed key points, 133 COCO-WholeBody points) and name.mp4: the source with the skeleton
drawn on it, next to the skeleton alone. No sound.
"""

import argparse
import subprocess
from pathlib import Path

import cv2
import numpy as np
import onnxruntime
from rtmlib import Wholebody
from scipy.signal import savgol_filter

BODY = [(5, 6), (5, 11), (6, 12), (11, 12), (0, 1), (0, 2), (1, 3), (2, 4)]
LEFT = [(5, 7), (7, 9), (11, 13), (13, 15)]
RIGHT = [(6, 8), (8, 10), (12, 14), (14, 16)]
FINGERS = [(0 if j == 0 else 4 * f + j, 4 * f + j + 1) for f in range(5) for j in range(4)]
PALM = [0, 5, 9, 13, 17]  # wrist and finger bases: shows where the hand points and how it is turned
FEET = [(15, 17, 18, 19, (80, 170, 255)), (16, 20, 21, 22, (255, 140, 60))]  # ankle, two toe points, heel
HANDS = {91: (120, 220, 255), 112: (255, 200, 120)}
COLOURS = [(BODY, (235, 235, 235)), (LEFT, (80, 170, 255)), (RIGHT, (255, 140, 60))]  # BGR


def limit_threads(count):
    """rtmlib opens its sessions without options, which takes every core of the machine."""
    session = onnxruntime.InferenceSession

    def limited(*args, **kwargs):
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = count
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        kwargs["sess_options"] = options
        return session(*args, **kwargs)

    onnxruntime.InferenceSession = limited


def lead_box(boxes, previous, width):
    """First frame: the biggest person near the middle; afterwards the box that overlaps the last one most."""
    boxes = np.asarray(boxes, dtype=float).reshape(-1, boxes.shape[-1] if len(boxes) else 4)[:, :4]
    if not len(boxes):
        return previous
    if previous is None:
        middle = np.abs((boxes[:, 0] + boxes[:, 2]) / 2 - width / 2) / width
        return boxes[int(np.argmax((boxes[:, 3] - boxes[:, 1]) * (1 - middle)))]
    low = np.maximum(boxes[:, :2], previous[:2])
    high = np.minimum(boxes[:, 2:], previous[2:])
    inter = np.prod(np.maximum(high - low, 0), axis=1)
    area = np.prod(boxes[:, 2:] - boxes[:, :2], axis=1) + np.prod(previous[2:] - previous[:2]) - inter
    best = int(np.argmax(inter / area))
    return boxes[best] if inter[best] / area[best] > 0.4 else previous


def nearest_box(boxes, spot):
    """The person whose box has its middle nearest to spot (pixels)."""
    boxes = np.asarray(boxes, dtype=float)[:, :4]
    middle = (boxes[:, :2] + boxes[:, 2:]) / 2
    return boxes[int(np.argmin(np.linalg.norm(middle - spot, axis=1)))]


def smooth(points, scores, limit):
    """Fill weak points from their neighbours in time, then a short Savitzky-Golay filter."""
    out = points.copy()
    t = np.arange(len(points))
    for k in range(points.shape[1]):
        good = scores[:, k] > limit
        if good.sum() < 5:
            continue
        for axis in range(2):
            out[:, k, axis] = savgol_filter(np.interp(t, t[good], points[good, k, axis]), 7, 2)
    return out


def draw(image, points, seen, hands="palm"):
    thick = max(2, image.shape[0] // 200)
    for pairs, colour in COLOURS:
        for a, b in pairs:
            if seen[a] and seen[b]:
                cv2.line(image, points[a], points[b], colour, thick, cv2.LINE_AA)
    if seen[[5, 6, 0]].all():
        neck = tuple(int(v) for v in (np.array(points[5]) + points[6]) // 2)
        cv2.line(image, neck, points[0], (235, 235, 235), thick, cv2.LINE_AA)
    for first, colour in HANDS.items() if hands == "palm" else ():
        if seen[[first + k for k in PALM]].all():
            outline = np.array([points[first + k] for k in PALM], np.int32)
            cv2.fillPoly(image, [outline], tuple(int(0.55 * c) for c in colour), cv2.LINE_AA)
            cv2.polylines(image, [outline], True, colour, max(1, thick // 2), cv2.LINE_AA)
    for first, colour in HANDS.items() if hands == "fingers" else ():
        for a, b in FINGERS:
            if seen[first + a] and seen[first + b]:
                cv2.line(image, points[first + a], points[first + b], colour, max(1, thick // 2), cv2.LINE_AA)
    for ankle, big, small, heel, colour in FEET:  # one solid foot, no toes
        if seen[[ankle, big, small, heel]].all():
            tip = tuple(int(v) for v in (np.array(points[big]) + points[small]) // 2)
            outline = np.array([points[ankle], points[heel], tip], np.int32)
            cv2.fillPoly(image, [outline], tuple(int(0.55 * c) for c in colour), cv2.LINE_AA)
            cv2.polylines(image, [outline], True, colour, thick, cv2.LINE_AA)
    for k in range(17):
        if seen[k]:
            cv2.circle(image, points[k], thick, (90, 255, 140), -1, cv2.LINE_AA)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=float, default=2.0, help="weakest key point score that is trusted")
    parser.add_argument("--hands", choices=("none", "palm", "fingers"), default="palm")
    parser.add_argument("--person", type=float, nargs=2, help="who: middle of the person in frame 1, x y from 0 to 1")
    parser.add_argument("--threads", type=int, default=12)
    args = parser.parse_args()
    limit_threads(args.threads)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    model = Wholebody(mode="performance", backend="onnxruntime", device="cpu")
    capture = cv2.VideoCapture(str(args.video))
    fps = capture.get(cv2.CAP_PROP_FPS)
    frames, points, scores, boxes = [], [], [], []
    box = None
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        if len(frames) % 3 == 0:
            found = np.asarray(model.det_model(frame))
            if box is None and args.person:
                box = nearest_box(found, np.array(args.person) * [frame.shape[1], frame.shape[0]])
            box = lead_box(found, box, frame.shape[1])
        p, s = model.pose_model(frame, bboxes=[box])
        points.append(p[0])
        scores.append(s[0])
        boxes.append(box)
        frames.append(cv2.resize(frame, (720, 1280), interpolation=cv2.INTER_AREA))
    scale = np.array([720 / frame_width(capture), 1280 / frame_height(capture)])
    raw, scores = np.array(points), np.array(scores)
    clean = smooth(raw, scores, args.limit)
    np.savez(args.out.with_suffix(".npz"), raw=raw, smooth=clean, scores=scores, boxes=np.array(boxes), fps=fps)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1440x1280"]
    cmd += ["-r", f"{fps}", "-i", "-", "-c:v", "libx264", "-crf", "21", "-pix_fmt", "yuv420p"]
    cmd += ["-movflags", "+faststart", str(args.out.with_suffix(".mp4"))]
    encoder = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, frame in enumerate(frames):
        near = scores[max(0, i - 7) : i + 8]  # seen a moment ago or soon
        seen = near.max(0) > args.limit
        xy = [tuple(int(v) for v in q) for q in clean[i] * scale]
        alone = np.full_like(frame, 18)
        draw(frame, xy, seen, args.hands)
        draw(alone, xy, seen, args.hands)
        encoder.stdin.write(np.hstack([frame, alone]).tobytes())
    encoder.stdin.close()
    encoder.wait()
    groups = {"body": range(5, 13), "knees+ankles": range(13, 17), "feet": range(17, 23), "hands": range(91, 133)}
    for name, keys in groups.items():
        part = scores[:, list(keys)]
        print(f"{name}: median score {np.median(part):.1f}, trusted {np.mean(part > args.limit):.0%}")
    jitter = np.abs(np.diff(raw[:, 5:17], n=2, axis=0)).mean()
    print(f"{len(frames)} frames at {fps:g} fps, raw jitter {jitter:.1f} px, {args.out.with_suffix('.mp4')}")


def frame_width(capture):
    return capture.get(cv2.CAP_PROP_FRAME_WIDTH)


def frame_height(capture):
    return capture.get(cv2.CAP_PROP_FRAME_HEIGHT)


if __name__ == "__main__":
    main()
