"""Distance between the VISIBLE arms (rubber hand, wrist, forearm), surface to surface, not hulls and not capsules.

python hand_gap.py name ... [--limit 30]
"""

import sys

import mujoco
import numpy as np
from lib import OUT
from scipy.spatial import cKDTree

import choreograph as ch

LIMIT = 0.03
SPACING = 0.003
model = ch.robot_model()
data = mujoco.MjData(model)
rng = np.random.default_rng(0)


def surface(geom):
    """Points about 3 mm apart on the mesh, in the frame of the geom."""
    mesh = model.geom_dataid[geom]
    a, n = model.mesh_vertadr[mesh], model.mesh_vertnum[mesh]
    f, k = model.mesh_faceadr[mesh], model.mesh_facenum[mesh]
    corner = model.mesh_vert[a : a + n][model.mesh_face[f : f + k]]
    cross = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    area = 0.5 * np.linalg.norm(cross, axis=1)
    count = max(300, int(area.sum() / SPACING**2))
    pick = rng.choice(len(area), count, p=area / area.sum())
    u, v = rng.random((2, count))
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    c = corner[pick]
    return c[:, 0] + u[:, None] * (c[:, 1] - c[:, 0]) + v[:, None] * (c[:, 2] - c[:, 0])


def parts(side):
    names = (
        f"{side}_rubber_hand",
        f"{side}_wrist_yaw_link",
        f"{side}_wrist_pitch_link",
        f"{side}_wrist_roll_link",
        f"{side}_elbow_link",
    )
    return {
        n: [g for g in range(model.ngeom) if model.geom_group[g] == 1 and model.body(model.geom_bodyid[g]).name == n]
        for n in names
    }


LEFT, RIGHT = parts("left"), parts("right")
POINTS = {g: surface(g) for part in (LEFT, RIGHT) for geoms in part.values() for g in geoms}


def placed(geom):
    return POINTS[geom] @ data.geom_xmat[geom].reshape(3, 3).T + data.geom_xpos[geom]


def gaps(q):
    """Per frame: smallest distance (m, at most 0.1) and between which two parts."""
    least, pair = np.full(len(q), 0.1), [""] * len(q)
    for i, x in enumerate(q):
        data.qpos[:] = x
        mujoco.mj_kinematics(model, data)
        for a_name, a_geoms in LEFT.items():
            for b_name, b_geoms in RIGHT.items():
                for a in a_geoms:
                    for b in b_geoms:
                        if (
                            np.linalg.norm(data.geom_xpos[a] - data.geom_xpos[b]) - model.geom_rbound[a] - model.geom_rbound[b]
                            > least[i]
                        ):
                            continue
                        if mujoco.mj_geomDistance(model, data, a, b, 0.1, None) > least[i]:
                            continue
                        d = cKDTree(placed(a)).query(placed(b), distance_upper_bound=0.1)[0].min()
                        if d < least[i]:
                            least[i], pair[i] = d, f"{a_name.replace('_link', '')} / {b_name.replace('_link', '')}"
    return least, pair


if __name__ == "__main__":
    limit = float(sys.argv[sys.argv.index("--limit") + 1]) / 1000 if "--limit" in sys.argv else LIMIT
    for name in [n for n in sys.argv[1:] if not n.startswith("--") and not n.replace(".", "").isdigit()]:
        least, pair = gaps(np.load(OUT / f"{name}.npz")["qpos"])
        close = np.flatnonzero(least < limit)
        print(
            f"{name}: least {1000 * least.min():.0f} mm at {least.argmin() / 60:.2f} s ({pair[int(least.argmin())]}); under {1000 * limit:.0f} mm in {len(close)} frames; under 5 mm (touching) in {int((least < 0.005).sum())} frames"
        )
        for g in np.split(close, np.flatnonzero(np.diff(close) > 3) + 1) if len(close) else []:
            k = g[least[g].argmin()]
            print(f"   {g[0] / 60:5.2f}-{g[-1] / 60:5.2f} s: {1000 * least[k]:3.0f} mm at {k / 60:5.2f}  {pair[k]}")
