"""Skeleton + video -> what happens when: the measured half of a dance analysis (the meaning is read from it by eye / LLM).

  python analyse_moves.py nu_cuoi_xuan_huongly dance.mp4 --beat 0.4154 --first 0.21

Finds the key poses (both hands slow or turning back) and writes out/skeleton/<name>_moves.md, one line per key pose:
where each hand is (height, side), elbow angle, how the body leans, even or not; and <name>_moves_N.png, the same
poses cut out of the video with the skeleton drawn on them, for reading palms and meaning.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

OUT = Path(__file__).parent / "out/skeleton"
SHOULDER, ELBOW, WRIST, HIP = (5, 6), (7, 8), (9, 10), (11, 12)  # left, right
LINES = [(5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12), (11, 12), (11, 13), (13, 15), (12, 14), (14, 16)]
HEIGHTS = [(-0.9, "above the head"), (-0.45, "at the face"), (-0.1, "at the chin"), (0.25, "at the chest"), (0.6, "at the belly")]


def height(y):
    return next((name for limit, name in HEIGHTS if y < limit), "low")


def side(x):
    return "across" if x < -0.35 else "at the middle" if x < 0.15 else "own side" if x < 0.75 else "far out"


def measure(points):
    """Per frame: wrists relative to the shoulder middle in torso lengths, elbow angles and lean in deg."""
    middle, hips = points[:, SHOULDER].mean(1), points[:, HIP].mean(1)
    torso = np.median(np.linalg.norm(middle - hips, axis=1))
    hands = (points[:, WRIST] - middle[:, None]) / torso  # x to the right of the picture, y down
    upper = points[:, SHOULDER] - points[:, ELBOW]
    fore = points[:, WRIST] - points[:, ELBOW]
    cosine = (upper * fore).sum(2) / np.linalg.norm(upper, axis=2) / np.linalg.norm(fore, axis=2)
    spine = middle - hips
    return hands, np.degrees(np.arccos(np.clip(cosine, -1, 1))), np.degrees(np.arctan2(spine[:, 0], -spine[:, 1]))


def key_poses(hands, fps):
    speed = np.linalg.norm(np.gradient(gaussian_filter1d(hands, 1.5, axis=0), axis=0), axis=2).sum(1) * fps
    speed = gaussian_filter1d(speed, 1.2)
    found, _ = find_peaks(-speed, distance=round(0.17 * fps), prominence=0.12)
    return found, speed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("video")
    parser.add_argument("--beat", type=float, required=True, help="s")
    parser.add_argument("--first", type=float, default=0.0, help="s, first beat")
    args = parser.parse_args()
    points = np.load(OUT / f"{args.name}.npz")["smooth"][..., :2]
    film = cv2.VideoCapture(args.video)
    fps = film.get(cv2.CAP_PROP_FPS)
    scale = fps / 30.0  # skeletons are 30 Hz
    hands, elbows, lean = measure(points)
    poses, speed = key_poses(hands, 30)
    lines = ["| s | beat | left hand | right hand | elbows L/R | lean | arms | speed |", "|---|---|---|---|---|---|---|---|"]
    for i in poses:
        (lx, ly), (rx, ry) = hands[i]
        even = "even" if abs(lx + rx) < 0.25 and abs(ly - ry) < 0.2 else "one higher" if abs(ly - ry) > 0.4 else "uneven"
        to = "straight" if abs(lean[i]) < 3 else f"{abs(lean[i]):.0f} deg to " + ("picture right" if lean[i] > 0 else "picture left")
        lines.append(
            f"| {i / 30:.2f} | {(i / 30 - args.first) / args.beat + 1:.1f} | {height(ly)}, {side(lx)} | {height(ry)}, {side(-rx)} "
            f"| {elbows[i, 0]:.0f}/{elbows[i, 1]:.0f} | {to} | {even} | {speed[i]:.1f} |"
        )
    text = "\n".join(lines) + "\n"
    (OUT / f"{args.name}_moves.md").write_text(text)
    print(text)

    tiles = []
    for i in poses:
        film.set(cv2.CAP_PROP_POS_FRAMES, round(i * scale))
        ok, image = film.read()
        if not ok:
            break
        p = points[i]
        size = np.linalg.norm(p[[5, 6]].mean(0) - p[[11, 12]].mean(0)) * 1.5
        x, y = p[[5, 6]].mean(0)
        pad = cv2.copyMakeBorder(image, 600, 600, 600, 600, cv2.BORDER_CONSTANT)
        a, b = int(y - 1.0 * size + 600), int(x - size + 600)
        plain = cv2.resize(pad[a : a + int(2 * size), b : b + int(2 * size)], (330, 330))
        drawn = np.zeros_like(plain)
        spot = ((p - [x - size, y - size]) * 330 / (2 * size)).astype(int)
        for u, v in LINES:
            cv2.line(drawn, spot[u].tolist(), spot[v].tolist(), (0, 200, 255) if v % 2 else (255, 160, 60), 4)
        for u, v in [(k, k + 1) for h in (91, 112) for f in range(5) for k in range(h + 1 + 4 * f, h + 4 + 4 * f)]:
            if len(spot) > v:
                cv2.line(drawn, spot[u].tolist(), spot[v].tolist(), (120, 255, 120), 2)
        cv2.putText(plain, f"{i / 30:.2f}", (6, 28), 0, 0.9, (0, 255, 255), 2)
        tiles.append(np.vstack([plain, drawn]))
    for k in range(0, len(tiles), 24):
        page = tiles[k : k + 24]
        page += [np.zeros_like(page[0])] * (-len(page) % 8)
        cv2.imwrite(str(OUT / f"{args.name}_moves_{k // 24}.png"), np.vstack([np.hstack(page[r : r + 8]) for r in range(0, len(page), 8)]))


if __name__ == "__main__":
    main()
