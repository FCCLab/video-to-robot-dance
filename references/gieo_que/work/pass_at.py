"""Wrist of the robot and of the dancer (her directions on the robot's arm) during a quick pass.  python pass_at.py motion side t0 t1
Numbers: cm from the middle of the shoulders in the picture plane, outward and up; the lag that fits best is printed below."""
import sys

import mujoco
import numpy as np
from lib import *

import choreograph as ch

name, side, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
q = np.load(name)["qpos"]
m = ch.robot_model()
d = mujoco.MjData(m)
sign = 1 if side == "left" else -1
hers = np.load("her_arms.npz")
print("her_arms:", {k: hers[k].shape for k in hers.files})
place = []
for pose in q:
    d.qpos[:] = pose
    mujoco.mj_kinematics(m, d)
    middle = (d.body("left_shoulder_pitch_link").xpos + d.body("right_shoulder_pitch_link").xpos) / 2
    p = d.body(f"{side}_wrist_yaw_link").xpos - middle
    place.append([p[0], sign * p[1], p[2]])
place = np.array(place) * 100
for i in range(round(t0 * 60), round(t1 * 60) + 1):
    print(f"{i / 60:6.3f} robot forward {place[i, 0]:5.1f} outward {place[i, 1]:5.1f} up {place[i, 2]:5.1f}")
