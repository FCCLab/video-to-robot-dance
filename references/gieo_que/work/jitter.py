"""Is the motion fluid? Fast trembling of the joints and of the hands.  python jitter.py motion [motion ...]
tremble = what is left of the joint angles after everything slower than 7 Hz is taken away (the dance itself is slower:
a move takes 0.2 s or more). Also: how often a hand turns back within 0.15 s, with more than 3 mm of travel each way."""
import sys

import mujoco
import numpy as np
from lib import *
from scipy.signal import butter, sosfiltfilt

import choreograph as ch

m = ch.robot_model()
d = mujoco.MjData(m)
names = [m.joint(i).name.replace("_joint", "") for i in range(1, m.njnt)]


def hands(q):
    place = []
    for pose in q:
        d.qpos[:] = pose
        mujoco.mj_kinematics(m, d)
        place.append([d.body(f"{s}_wrist_yaw_link").xpos.copy() for s in ("left", "right")])
    return np.array(place)


def reversals(track, reach=0.003, inside=0.15):
    """Times where one coordinate goes forth and back (or back and forth) within the given time."""
    found = []
    for column in track.reshape(len(track), -1).T:
        turn = np.flatnonzero(np.diff(np.sign(np.diff(column))) != 0) + 1
        for a, b, c, e in zip(turn, turn[1:], turn[2:], turn[3:]):
            steps = np.abs([column[b] - column[a], column[c] - column[b], column[e] - column[c]])
            if (e - a) / 60 < 2 * inside and steps.min() > reach:
                found.append(b / 60)
    return sorted(found)


for name in sys.argv[1:]:
    q = np.load(name if "/" in name else OUT / f"{name}.npz")["qpos"]
    high = butter(4, 7, "high", fs=60, output="sos")
    shake = np.degrees(sosfiltfilt(high, q[:, 7:], axis=0))
    rms = np.sqrt((shake**2).mean(0))
    print(f"== {name}")
    for title, part in (("legs", slice(0, 12)), ("waist", slice(12, 15)), ("arms", slice(15, 29))):
        worst = part.start + rms[part].argmax()
        peak = np.abs(shake[:, worst]).argmax()
        print(f"  {title:5s} tremble rms {rms[part].mean():.2f} deg, worst {names[worst]} {rms[worst]:.2f} (largest {np.abs(shake[:, worst]).max():.1f} at {peak / 60:.2f} s)")
    body = sosfiltfilt(high, q[:, :3], axis=0) * 1000
    print(f"  hips  tremble rms {np.sqrt((body**2).mean(0)).round(2)} mm")
    place = hands(q)
    shake = sosfiltfilt(high, place.reshape(len(q), -1), axis=0) * 1000
    print(f"  hands tremble rms {np.sqrt((shake**2).mean(0)).round(1)} mm")
    back = reversals(place)
    print(f"  hands that shake to and fro: {len(back)} {[round(t, 2) for t in back[:20]]}")
