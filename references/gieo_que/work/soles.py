"""Moments where a sole is under the floor, or a knee is (nearly) at its straight limit.  python soles.py motion [motion ...]"""
import sys

import mujoco
import numpy as np
from lib import *

import choreograph as ch

m = ch.robot_model()
d = mujoco.MjData(m)
feet = {s: m.body(f"{s}_ankle_roll_link").id for s in ("left", "right")}
balls = {s: [g for g in range(m.ngeom) if m.geom_bodyid[g] == b and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_SPHERE] for s, b in feet.items()}
for name in sys.argv[1:]:
    q = np.load(name)["qpos"]
    low = np.zeros((len(q), 2))
    for i, pose in enumerate(q):
        d.qpos[:] = pose
        mujoco.mj_kinematics(m, d)
        for k, s in enumerate(feet):
            low[i, k] = min(d.geom_xpos[g][2] - m.geom_size[g][0] for g in balls[s]) * 1000
    knees = np.degrees(q[:, [10, 16]])
    print(name, "lowest sole", low.min().round(1), "mm; knee smallest", knees.min().round(1), "median", np.median(knees).round(1))
    for k, s in enumerate(feet):
        for label, bad in (("under the floor (< -0.5 mm)", low[:, k] < -0.5), ("knee under 12 deg", knees[:, k] < 12)):
            at = np.flatnonzero(bad)
            runs = np.split(at, np.flatnonzero(np.diff(at) > 1) + 1) if len(at) else []
            print("  ", s, label, ", ".join(f"{r[0] / 60:.2f}-{r[-1] / 60:.2f}" for r in runs) or "never")
