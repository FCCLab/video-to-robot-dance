"""Is the weight over the standing foot when the other one lifts?  python weight_at_lift.py motion feet_plan.yaml
For every lift: how far the pushing point (ZMP) and the centre of mass lie inside the sole of the standing foot (mm)."""

import sys

import balance as ba
import choreograph as ch
import mujoco
import numpy as np
import yaml
from lib import OUT
from scipy.spatial import ConvexHull

name = sys.argv[1]
q = np.load(name if "/" in name else OUT / f"{name}.npz")["qpos"]
plan = yaml.safe_load(open(sys.argv[2]))
plan = plan.get("feet", plan)
model = ch.robot_model()
data = mujoco.MjData(model)
zmp, _, _ = ba.true_zmp(model, q)
SOLE = [(-0.05, 0.025), (-0.05, -0.025), (0.12, 0.03), (0.12, -0.03)]


def inside(side, i, p):
    foot = data.body(f"{side}_ankle_roll_link")
    points = np.array([foot.xpos + foot.xmat.reshape(3, 3) @ [x, y, -0.03] for x, y in SOLE])[:, :2]
    hull = ConvexHull(points)
    return -(hull.equations[:, :2] @ p + hull.equations[:, 2]).max() * 1000


rows = []
for step in plan["steps"]:
    if "lift" not in step:
        continue
    stand = "left" if step["foot"] == "right" else "right"
    i = round(step["lift"] * 60)
    data.qpos[:] = q[i]
    mujoco.mj_kinematics(model, data)
    mujoco.mj_comPos(model, data)
    weight = data.subtree_com[0][:2].copy()
    rows.append([step["lift"], step["land"] - step["lift"], inside(stand, i, zmp[i]), inside(stand, i, weight)])
rows = np.array(rows)
print(f"{len(rows)} lifts; pushing point in the standing sole at the lift: {(rows[:, 2] > 0).sum()}, worst {rows[:, 2].min():.0f} mm")
print(f"centre of mass over the standing sole at the lift: {(rows[:, 3] > 0).sum()}; within 3 cm of it: {(rows[:, 3] > -30).sum()}; farthest {rows[:, 3].min():.0f} mm")
print("lift s | in the air s | pushing point mm | centre of mass mm")
for row in rows[np.argsort(rows[:, 3])][:14]:
    print(f"  {row[0]:6.2f}  {row[1]:.2f}  {row[2]:5.0f}  {row[3]:5.0f}")
