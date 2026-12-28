"""How much grip the floor must give: sideways force over upward force, from the path of the centre of mass.
python grip.py motion [motion ...]"""

import sys

import choreograph as ch
import mujoco
import numpy as np
from lib import OUT
from scipy.ndimage import gaussian_filter1d

model = ch.robot_model()
data = mujoco.MjData(model)
for name in sys.argv[1:]:
    q = np.load(name if "/" in name else OUT / f"{name}.npz")["qpos"]
    weight = np.zeros((len(q), 3))
    for i, pose in enumerate(q):
        data.qpos[:] = pose
        mujoco.mj_kinematics(model, data)
        mujoco.mj_comPos(model, data)
        weight[i] = data.subtree_com[0]
    speed = np.gradient(gaussian_filter1d(weight, 1.0, axis=0), axis=0) * 60
    push = np.gradient(speed, axis=0) * 60 + [0, 0, 9.81]
    grip = np.linalg.norm(push[:, :2], axis=1) / push[:, 2]
    top = [round(float(i) / 60, 2) for i in np.argsort(-grip)[:40:8]]
    print(f"{name}: grip needed median {np.median(grip):.2f}, 99% {np.quantile(grip, 0.99):.2f}, most {grip.max():.2f} (at {top}); centre of mass fastest {np.linalg.norm(speed[:, :2], axis=1).max():.2f} m/s")
