"""Numbers that the analysis says about the new motion, taken from the motion file.  python claims.py motion"""
import sys

import mujoco
import numpy as np
from lib import *
from scipy.spatial.transform import Rotation

import choreograph as ch

q = np.load(sys.argv[1] if "/" in sys.argv[1] else OUT / f"{sys.argv[1]}.npz")["qpos"]
m = ch.robot_model()
d = mujoco.MjData(m)
chest, hips, feet, wrists, tips, middle = [], [], {"left": [], "right": []}, [], [], []
for pose in q:
    d.qpos[:] = pose
    mujoco.mj_kinematics(m, d)
    chest.append(Rotation.from_matrix(d.body("torso_link").xmat.reshape(3, 3)).as_euler("ZYX", degrees=True))
    hips.append(Rotation.from_quat(pose[3:7], scalar_first=True).as_euler("ZYX", degrees=True))
    for side in feet:
        feet[side].append(d.body(f"{side}_ankle_roll_link").xpos.copy())
    middle.append((d.body("left_shoulder_roll_link").xpos + d.body("right_shoulder_roll_link").xpos) / 2)
    row, point = [], []
    for side in ("left", "right"):
        body = d.body(f"{side}_wrist_yaw_link")
        row.append(body.xpos - middle[-1])
        point.append(body.xpos + 0.17 * body.xmat.reshape(3, 3)[:, 0] - middle[-1])
    wrists.append(row), tips.append(point)
chest, hips, middle = np.array(chest), np.array(hips), np.array(middle)
wrists, tips = np.array(wrists), np.array(tips)
feet = {k: np.array(v) for k, v in feet.items()}
at = lambda t: round(t * 60)  # noqa: E731
part = lambda a, b: slice(at(a), at(b) + 1)  # noqa: E731


def turn(a, b):
    y, h = chest[part(a, b), 0], hips[part(a, b), 0]
    return f"chest turned {y.min():.0f}..{y.max():.0f} (hips {h.min():.0f}..{h.max():.0f}); lean {chest[part(a, b), 2].min():.0f}..{chest[part(a, b), 2].max():.0f}; bow {chest[part(a, b), 1].min():.0f}..{chest[part(a, b), 1].max():.0f}"


print("turn: + = to the left; lean: + = to the right; bow: + = forward (deg)")
for title, a, b in (
    ("2 thrown open", 5.6, 6.3), ("3 right hand", 7.2, 7.6), ("3 left hand", 8.05, 8.5), ("4 right", 9.0, 9.35), ("4 middle", 9.5, 9.7), ("4 left", 10.0, 10.25),
    ("5 V", 11.2, 11.5), ("6 right", 12.85, 13.1), ("6 left", 13.6, 13.95), ("7 bow", 14.6, 14.9), ("7 right open", 14.8, 15.1), ("8 clap right", 16.6, 17.0), ("8 left", 17.7, 18.0), ("8 smile", 17.4, 18.3),
    ("10 clap right", 20.4, 20.7), ("10 left", 21.5, 21.8), ("11 bow", 22.1, 22.9), ("13 left hand up", 25.9, 26.4), ("13 right hand up", 26.95, 27.3), ("16 left hand up", 33.5, 34.0), ("16 right hand up", 34.5, 34.9),
    ("17 first", 37.3, 37.6), ("17 second", 38.0, 38.5), ("19 first", 40.9, 41.3), ("19 second", 41.8, 42.3), ("20 right 1", 44.6, 45.0), ("20 right 2", 45.55, 45.95), ("20 left 1", 48.4, 48.8), ("20 left 2", 49.4, 49.8),
    ("21 walk", 50.4, 52.2), ("22", 52.4, 53.6), ("23", 54.3, 55.3), ("24 knee", 55.55, 55.9),
):
    print(f"  {title:18s} {a:5.2f}-{b:5.2f}: {turn(a, b)}")
print("feet: distance forward/left from where the foot stood, and height over standing (cm)")
for title, side, start, a, b in (
    ("2 heel out", "right", 5.3, 5.6, 6.2), ("3 right heel", "right", 7.0, 7.2, 7.5), ("3 left heel", "left", 7.9, 8.1, 8.45), ("7 right leg up", "right", 14.45, 14.6, 14.9), ("7 right heel", "right", 14.45, 15.0, 15.1), ("11 left kick", "left", 22.5, 22.6, 23.1), ("11 right kick", "right", 23.5, 23.7, 24.1),
    ("13 right heel", "right", 25.7, 26.0, 26.4), ("13 left heel", "left", 26.7, 26.9, 27.2), ("15 left kick", "left", 30.0, 30.2, 30.6), ("15 right kick", "right", 31.0, 31.1, 31.5), ("23 left knee", "left", 53.6, 53.7, 54.2), ("24 right knee", "right", 55.3, 55.4, 56.0),
):
    way = (feet[side][part(a, b)] - feet[side][at(start)]) * 100
    far = way[np.abs(way[:, 1]).argmax()]
    print(f"  {title:15s} farthest to the side {far[1]:+.0f} cm, forward {way[:, 0].min():+.0f}..{way[:, 0].max():+.0f}, highest {way[:, 2].max():.0f} cm")
both = (feet["left"] + feet["right"]) / 2 * 100
print("walk forward 50.3-52.45:", (both[at(52.45)] - both[at(50.3)]).round(0)[:2], "cm; whole dance x", both[:, 0].min().round(), both[:, 0].max().round(), "y", both[:, 1].min().round(), both[:, 1].max().round())
for a, b in ((37.1, 38.85), (40.8, 42.55), (44.5, 46.35), (48.3, 50.05)):
    print(f"  side steps {a}-{b}: {both[at(b), 1] - both[at(a), 1]:+.0f} cm")
wide = np.linalg.norm(feet["left"][:, :2] - feet["right"][:, :2], axis=1) * 100
print(f"feet apart: median {np.median(wide):.1f} cm, widest {wide.max():.0f} at {wide.argmax() / 60:.2f}")
rest = np.linalg.norm(np.gradient(q[:, 7:], axis=0), axis=1) * 60
still = np.flatnonzero(rest > 0.05)[-1] / 60
print(f"last joint movement over 0.05 rad/s at {still:.2f} s; the file ends at {len(q) / 60:.2f} s")
print("robot, left hand tip over the shoulders (cm) at the temple 11.8, 19.37, 39.4:", [np.round(tips[at(t), 0, 2] * 100, 1) for t in (11.8, 19.37, 39.4)], "visor about 13-15")
