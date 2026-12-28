"""Place of wrist and finger tips from the middle of the shoulders (cm: forward, outward, up; world axes, turned with the
chest) for the dancer x 0.84 and for robots.  python hand_place.py motion[,motion] t [t ...]"""
import sys

import mujoco
import numpy as np
from lib import *

import choreograph as ch

m = ch.robot_model()
d = mujoco.MjData(m)
her = np.load(E / "her_arms.npz") if (E / "her_arms.npz").exists() else None
P = np.load(E / "world.npz")["W"].astype(float)
names = sys.argv[1].split(",")
times = [float(x) for x in sys.argv[2:]]
motions = {n: np.load(n)["qpos"] for n in names}


def robot(q):
    d.qpos[:] = q
    mujoco.mj_kinematics(m, d)
    shoulders = [d.body(f"{s}_shoulder_pitch_link").xpos.copy() for s in ("left", "right")]
    middle = (shoulders[0] + shoulders[1]) / 2
    left = shoulders[0] - shoulders[1]
    yaw = np.arctan2(-left[0], left[1])
    turn = np.array([[np.cos(yaw), np.sin(yaw), 0], [-np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
    rows = []
    for s, sign in (("left", 1), ("right", -1)):
        wrist = turn @ (d.body(f"{s}_wrist_yaw_link").xpos - middle)
        hand = d.body(f"{s}_wrist_yaw_link").xmat.reshape(3, 3)
        tip = wrist + turn @ (hand @ np.array([0.17, 0, 0]))
        elbow = turn @ (d.body(f"{s}_elbow_link").xpos - middle)
        for p in (elbow, wrist, tip):
            p[1] *= sign
        rows.append((elbow, wrist, tip))
    return rows


show = lambda p: " ".join(f"{v * 100:4.0f}" for v in p)
for t in times:
    for n, q in motions.items():
        rows = robot(q[round(t * 60)])
        k = round(t * 30)
        text = f"{t:6.2f} {n.split('/')[-1]:14s}"
        for i, s in enumerate("LR"):
            a, b = P[k, 11 + i] if False else (P[k, 5 + i], P[k, 9 + i])
            middle = (P[k, 5] + P[k, 6]) / 2
            sign = 1 if i == 0 else -1
            text += f" | {s} her wrist out/up {84 * sign * (b - middle)[0]:4.0f} {84 * (b - middle)[1]:4.0f}  robot elbow {show(rows[i][0])}  wrist {show(rows[i][1])}  tip {show(rows[i][2])}"
        print(text)
