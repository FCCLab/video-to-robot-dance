"""Arm joints (deg) of a motion at given times, one line per time and side.  python joints_at.py motion.npz t [t ...]"""
import sys

import numpy as np

q = np.load(sys.argv[1])["qpos"]
names = ["sh.pitch", "sh.roll", "sh.yaw", "elbow", "w.roll", "w.pitch", "w.yaw"]
print("              " + " ".join(f"{n:>8s}" for n in names))
for side, start in (("left", 22), ("right", 29)):
    for t in sys.argv[2:]:
        row = np.degrees(q[round(float(t) * 60), start : start + 7])
        print(f"{side:5s} {float(t):6.2f}  " + " ".join(f"{v:8.0f}" for v in row))
