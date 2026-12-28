from lib import *
import mujoco, choreograph as ch

model = ch.robot_model()


def run(name):
    q = np.load(name if "/" in name else OUT / f"{name}.npz")["qpos"]
    data = mujoco.MjData(model)
    out = {}
    names = [model.body(b).name for b in range(model.nbody)]
    P = np.empty((len(q), model.nbody, 3))
    M = np.empty((len(q), model.nbody, 3, 3))
    com = np.empty((len(q), 3))
    for i, x in enumerate(q):
        data.qpos[:] = x
        mujoco.mj_kinematics(model, data)
        mujoco.mj_comPos(model, data)
        P[i] = data.xpos
        M[i] = data.xmat.reshape(-1, 3, 3)
        com[i] = data.subtree_com[0]
    return q, P, M, com, {n: k for k, n in enumerate(names)}


if __name__ == "__main__":
    q, P, M, com, B = run(BASE)
    print(list(B))
    i = 0
    for n in [
        "pelvis",
        "left_hip_pitch_link",
        "left_hip_roll_link",
        "left_knee_link",
        "left_ankle_roll_link",
        "torso_link",
        "left_shoulder_pitch_link",
        "left_shoulder_roll_link",
        "left_elbow_link",
        "left_wrist_yaw_link",
        "head_link",
    ]:
        if n in B:
            print(n, P[i, B[n]].round(3))
    # head mesh?
    for g in range(model.ngeom):
        if model.geom_bodyid[g] == B["torso_link"]:
            print(
                "torso geom",
                g,
                model.geom(g).name,
                model.geom_type[g],
                model.geom_pos[g].round(3),
                model.geom_rbound[g].round(3),
                model.geom_dataid[g],
                model.mesh(model.geom_dataid[g]).name if model.geom_dataid[g] >= 0 else "",
            )
    print(
        "waist joints range",
        [(model.joint(j).name, np.degrees(model.jnt_range[j]).round(1).tolist()) for j in range(1, model.njnt)],
    )
    print("waist qpos v20 range deg", np.degrees(q[:, 19:22]).min(0).round(1), np.degrees(q[:, 19:22]).max(0).round(1))
