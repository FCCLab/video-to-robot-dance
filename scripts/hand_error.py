"""How far are the hands and the chest of a trained model from its motion? Reads runs saved by dance_sim.py (*_nominal.npz).

  python hand_error.py RUN.npz [RUN.npz ...]
"""

import sys

import choreograph as ch
import mujoco
import numpy as np

HANDS = ("left_wrist_yaw_link", "right_wrist_yaw_link")


def hands_in_chest(model, data, joints):
    """Place and direction of both hands, seen from the chest."""
    data.qpos[:7] = (0, 0, 1, 1, 0, 0, 0)
    data.qpos[7:] = joints
    mujoco.mj_kinematics(model, data)
    chest = model.body("torso_link").id
    turn, middle = data.xmat[chest].reshape(3, 3), data.xpos[chest]
    ids = [model.body(name).id for name in HANDS]
    return [(turn.T @ (data.xpos[i] - middle), turn.T @ data.xmat[i].reshape(3, 3)) for i in ids]


def main():
    model = ch.robot_model()
    data = mujoco.MjData(model)
    for path in sys.argv[1:]:
        run = np.load(path)
        dancing = run["phase"] == 1
        places, angles = [], []
        for real, wanted in zip(run["qpos"][dancing, 7:], run["qref"][dancing]):
            pairs = zip(hands_in_chest(model, data, real), hands_in_chest(model, data, wanted))
            errors = [(np.linalg.norm(p - q), np.arccos(np.clip((np.trace(r.T @ s) - 1) / 2, -1, 1))) for (p, r), (q, s) in pairs]
            places.append([e[0] for e in errors])
            angles.append([e[1] for e in errors])
        place, angle = 100 * np.array(places), np.degrees(angles)
        print(f"{path}: hand {place.mean():.1f} cm (95%: {np.percentile(place, 95):.1f}), ", end="")
        print(f"palm {angle.mean():.1f} deg (95%: {np.percentile(angle, 95):.1f})")


if __name__ == "__main__":
    main()
