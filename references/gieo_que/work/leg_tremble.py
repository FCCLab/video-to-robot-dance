"""Moments where a leg joint moves faster than a dance move needs.  python leg_tremble.py motion [limit deg]"""
import sys

import numpy as np
from lib import *
from scipy.signal import butter, sosfiltfilt

import choreograph as ch

name = sys.argv[1]
limit = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
q = np.load(name if "/" in name else OUT / f"{name}.npz")["qpos"]
m = ch.robot_model()
names = [m.joint(i).name.replace("_joint", "") for i in range(1, m.njnt)]
sos = butter(4, 7, "high", fs=60, output="sos")
shake = np.degrees(sosfiltfilt(sos, q[:, 7:19], axis=0))
speed = np.gradient(q[:, 7:19], axis=0) * 60
force = np.gradient(speed, axis=0) * 60
groups = []
for i in np.flatnonzero(np.abs(shake).max(1) > limit):
    if groups and i - groups[-1][-1] < 8:
        groups[-1].append(i)
    else:
        groups.append([i])
print(f"{name}: {len(groups)} moments over {limit} deg")
for g in groups:
    part = np.abs(shake[g])
    f, j = np.unravel_index(part.argmax(), part.shape)
    i = g[f]
    a, b = max(i - 8, 0), min(i + 9, len(q))
    print(f"  {i / 60:6.2f} s {names[j]:20s} {part[f, j]:.1f} deg, speed up to {np.abs(speed[a:b, j]).max():4.1f} rad/s, acceleration up to {np.abs(force[a:b, j]).max():4.0f} rad/s2 | " + " ".join(f"{v:4.0f}" for v in np.degrees(q[a:b, 7 + j])))
