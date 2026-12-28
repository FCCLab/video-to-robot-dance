"""Is a fast moment of an arm a jump to another solution?  python swing.py motion side t0 t1 [step]
Prints the arm joints (deg), their summed speed, and the speed of the hand: a jump = fast joints while the hand hardly moves."""
import sys

import mujoco
import numpy as np
from lib import *

import choreograph as ch

name, side, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
step = int(sys.argv[5]) if len(sys.argv) > 5 else 2
q = np.load(name)["qpos"]
m = ch.robot_model()
d = mujoco.MjData(m)
start = 22 if side == "left" else 29
hand, elbow, turn = [], [], []
for pose in q:
    d.qpos[:] = pose
    mujoco.mj_kinematics(m, d)
    middle = (d.body("left_shoulder_pitch_link").xpos + d.body("right_shoulder_pitch_link").xpos) / 2
    hand.append(d.body(f"{side}_wrist_yaw_link").xpos - middle)
    elbow.append(d.body(f"{side}_elbow_link").xpos - middle)
    turn.append(d.body(f"{side}_wrist_yaw_link").xmat.reshape(3, 3).copy())
hand, elbow, turn = np.array(hand), np.array(elbow), np.array(turn)
speed = lambda v: np.r_[0, np.linalg.norm(np.diff(v, axis=0), axis=1)] * 60  # noqa: E731
angle = np.r_[0, [np.arccos(np.clip((np.trace(a.T @ b) - 1) / 2, -1, 1)) for a, b in zip(turn[:-1], turn[1:])]] * 60
joints = np.r_[0, np.linalg.norm(np.diff(q[:, start : start + 7], axis=0), axis=1)] * 60
print("time   sh.pitch roll  yaw elbow w.roll pitch  yaw | joints rad/s  hand m/s  elbow m/s  hand turns rad/s")
for i in range(round(t0 * 60), round(t1 * 60) + 1, step):
    arm = np.degrees(q[i, start : start + 7])
    print(f"{i / 60:6.2f} " + " ".join(f"{v:5.0f}" for v in arm) + f" | {joints[i]:6.1f} {speed(hand)[i]:9.2f} {speed(elbow)[i]:9.2f} {angle[i]:9.1f}")
