"""The wishes of the user, measured on two motions.  python wishes.py old new"""

import sys

import choreograph as ch
import mujoco
import numpy as np
from lib import OUT

FPS = 60
model = ch.robot_model()
data = mujoco.MjData(model)


def hands(q):
    """Per frame and side: wrist from the middle of the shoulders (chest frame), palm direction in the world."""
    place, palm = np.zeros((len(q), 2, 3)), np.zeros((len(q), 2, 3))
    for i, pose in enumerate(q):
        data.qpos[:] = pose
        mujoco.mj_kinematics(model, data)
        middle = (data.body("left_shoulder_roll_link").xpos + data.body("right_shoulder_roll_link").xpos) / 2
        chest = data.body("torso_link").xmat.reshape(3, 3)
        for k, side in enumerate(("left", "right")):
            body = data.body(f"{side}_wrist_yaw_link")
            place[i, k] = chest.T @ (body.xpos - middle)
            palm[i, k] = body.xmat.reshape(3, 3)[:, 1] * (1 if side == "right" else -1)
    return place, palm


motions = {name: np.load(name if "/" in name else OUT / f"{name}.npz")["qpos"] for name in sys.argv[1:3]}
found = {name: hands(q) for name, q in motions.items()}
for name, (place, palm) in found.items():
    print(f"== {name}")
    row = [f"{t:.2f}: L {palm[round(t * FPS), 0, 2]:.2f} R {palm[round(t * FPS), 1, 2]:.2f}" for t in (16.9, 17.4, 17.83, 20.6, 21.1, 21.62)]
    print("  (a) coins, palm up (1 = straight up):  " + "   ".join(row))
    row = [f"{t:.2f}: L {palm[round(t * FPS), 0, 0]:.2f} R {palm[round(t * FPS), 1, 0]:.2f}" for t in (28.25, 28.33, 35.85, 35.93)]
    print("  (b) what can I say, palm forward (1 = straight to the audience):  " + "   ".join(row))
    end = motions[name][-1, 22:]
    speed = np.abs(np.diff(motions[name][:, 22:], axis=0)).max(1) * FPS
    print(f"  (c) arms at the end: {np.degrees(end).round().astype(int).tolist()}; arms still from {np.flatnonzero(speed > 0.05)[-1] / FPS:.2f} s")
    wrist = place[:, :, 2]
    for title, k, a, b in (("right arm", 1, 52.2, 54.1), ("left arm", 0, 54.1, 56.0)):
        part = wrist[round(a * FPS) : round(b * FPS), k]
        print(f"      {title}: highest {part.max() * 100:.0f} cm over the shoulders at {a + part.argmax() / FPS:.2f} s, then down to {part[part.argmax():].min() * 100:.0f} cm")
old, new = (found[name][0] for name in sys.argv[1:3])
part = slice(0, round(5.05 * FPS))
apart = np.linalg.norm(old[part] - new[part], axis=2) * 100
print(f"(e) step 1, wrist of the new motion against the old one (chest frame): median {np.median(apart):.1f} cm, 90% {np.quantile(apart, 0.9):.1f} cm")
