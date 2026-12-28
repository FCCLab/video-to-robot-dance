"""Smallest distance of the hands and forearms to the head, chest, pelvis and legs, with the VISIBLE meshes (convex hulls), not only the collision shapes.

python near.py name ...
"""

import sys

import mujoco
import numpy as np
from lib import OUT

import choreograph as ch

model = ch.robot_model()
data = mujoco.MjData(model)


def body_name(geom):
    return model.body(model.geom_bodyid[geom]).name


def mesh_name(geom):
    if model.geom_type[geom] != mujoco.mjtGeom.mjGEOM_MESH:
        return str(mujoco.mjtGeom(model.geom_type[geom])).split("_")[-1].lower()
    return model.mesh(model.geom_dataid[geom]).name


if "--list" in sys.argv:
    for geom in range(model.ngeom):
        collides = bool(model.geom_contype[geom] or model.geom_conaffinity[geom])
        print(geom, body_name(geom), mesh_name(geom), "collides" if collides else "visible only", "group", model.geom_group[geom])
    sys.exit()

LIMIT = 0.12
visible = [g for g in range(model.ngeom) if model.geom_group[g] == 1]
hands = {s: [g for g in visible if body_name(g) == f"{s}_rubber_hand"] for s in ("left", "right")}
forearms = {s: [g for g in visible if body_name(g).startswith((f"{s}_wrist", f"{s}_elbow"))] for s in ("left", "right")}
head = [g for g in visible if "head" in mesh_name(g)]
chest = [g for g in visible if body_name(g) == "torso_link" and g not in head]
pelvis = [g for g in visible if body_name(g) in ("pelvis", "waist_yaw_link", "waist_roll_link")]
legs = [g for g in visible if any(x in body_name(g) for x in ("hip", "knee"))]
print(
    "head shapes:",
    [(mesh_name(g), "collides" if model.geom_contype[g] or model.geom_conaffinity[g] else "visible only") for g in head],
)

PAIRS = {}
for s in ("left", "right"):
    for label, group in (("hand", hands[s]), ("forearm", forearms[s])):
        for part, geoms in (("head", head), ("chest", chest), ("pelvis", pelvis), ("legs", legs)):
            PAIRS[f"{s} {label} - {part}"] = [(a, b) for a in group for b in geoms]
PAIRS["left hand - right hand"] = [(a, b) for a in hands["left"] for b in hands["right"]]
PAIRS["left arm - right arm"] = [(a, b) for a in hands["left"] + forearms["left"] for b in hands["right"] + forearms["right"]]

for name in [n for n in sys.argv[1:] if not n.startswith("--")]:
    q = np.load(OUT / f"{name}.npz")["qpos"]
    least = {k: np.full(len(q), LIMIT) for k in PAIRS}
    for i, x in enumerate(q):
        data.qpos[:] = x
        mujoco.mj_kinematics(model, data)
        for key, pairs in PAIRS.items():
            for a, b in pairs:
                reach = np.linalg.norm(data.geom_xpos[a] - data.geom_xpos[b]) - model.geom_rbound[a] - model.geom_rbound[b]
                if model.geom_rbound[b] > 0 and reach > least[key][i]:
                    continue
                least[key][i] = min(least[key][i], mujoco.mj_geomDistance(model, data, a, b, LIMIT, None))
    print(name)
    for key, values in least.items():
        k = int(values.argmin())
        close = np.flatnonzero(values < 0.0)
        spans = (
            []
            if not len(close)
            else [
                (round(g[0] / 60, 2), round(g[-1] / 60, 2), round(1000 * values[g].min()))
                for g in np.split(close, np.flatnonzero(np.diff(close) > 3) + 1)
            ]
        )
        print(f"  {key:24s} least {1000 * values[k]:6.1f} mm at {k / 60:5.2f} s; inside in {len(close)} frames {spans[:14]}")
