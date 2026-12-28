"""Leg joints (deg), lowest and highest corner of the sole (mm) and place of the foot between two times.
python leg_at.py motion.npz side t0 t1 [step]"""
import sys

import mujoco
import numpy as np
from lib import *

import choreograph as ch

name, side, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
step = int(sys.argv[5]) if len(sys.argv) > 5 else 1
q = np.load(name)["qpos"]
m = ch.robot_model()
d = mujoco.MjData(m)
start = 7 if side == "left" else 13
foot = m.body(f"{side}_ankle_roll_link").id
balls = [g for g in range(m.ngeom) if m.geom_bodyid[g] == foot and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_SPHERE]
print("time   hip pitch roll  yaw  knee ankle pitch roll | sole corners mm | ankle x y z cm | pelvis x y z cm")
for i in range(round(t0 * 60), round(t1 * 60) + 1, step):
    d.qpos[:] = q[i]
    mujoco.mj_kinematics(m, d)
    leg = np.degrees(q[i, start : start + 6])
    low = sorted((d.geom_xpos[g][2] - m.geom_size[g][0]) * 1000 for g in balls)
    print(f"{i / 60:6.2f} " + " ".join(f"{v:6.1f}" for v in leg) + " | " + " ".join(f"{v:5.1f}" for v in low) + " | " + " ".join(f"{v * 100:6.1f}" for v in d.xpos[foot]) + " | " + " ".join(f"{v * 100:6.1f}" for v in q[i, :3]))
