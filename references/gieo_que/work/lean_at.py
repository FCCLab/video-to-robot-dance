"""Lean, shoulder line and head side of dancer and robot between two times.  python lean_at.py motion t0 t1 [step]"""
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d
from curves import robot
from lib import *
from make_body import BEND, TURNS, dancer_head

name, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
step = float(sys.argv[4]) if len(sys.argv) > 4 else 0.1
H, R = np.load(E / "her_curves.npz"), robot(name)
P = np.load(E / "world.npz")["W"].astype(float)
t = H["t"]
soft = lambda v: gaussian_filter1d(v, 1.0)  # noqa: E731
turns = np.array([TURNS[k] for k in sorted(TURNS)], float)
print("time   lean her rob | shoulder line her rob | hip line her rob | chest turn plan | bend plan | head side her")
for x in np.arange(t0, t1 + 1e-6, step):
    her = [np.interp(x, t, soft(H[k])) for k in ("lean", "chest_roll", "pelvis_roll")]
    rob = [np.interp(x, R["t"], soft(R[k])) for k in ("lean", "chest_roll", "pelvis_roll")]
    turn = np.interp(x, sorted(TURNS), turns[:, 1])
    bend = np.interp(x, sorted(BEND), [BEND[k] for k in sorted(BEND)])
    print(f"{x:6.2f}  {her[0]:5.1f} {rob[0]:5.1f} | {her[1]:5.1f} {rob[1]:5.1f} | {her[2]:5.1f} {rob[2]:5.1f} | {turn:5.0f} | {bend:4.1f} | {np.interp(x, t, dancer_head()) * 100:5.1f}")
