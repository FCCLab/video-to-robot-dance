"""Does the robot's palm face the same way as the dancer's? Compared in the picture, frame by frame.

  python check_palms.py huongly gmr [more suffixes]

facing: +1 palm to the camera, -1 back of the hand, 0 edge on. For the dancer it comes from the 2D hand points only
(turning direction and size of the triangle wrist - index - little finger), not from the depth estimate.
"""

import sys

import mujoco
import numpy as np
from scipy.ndimage import gaussian_filter1d

import retarget_gmr as rg


def turn(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def dancer(name):
    flat = np.load(rg.OUT / f"nu_cuoi_xuan_{name}.npz")["smooth"] * [1, -1]
    size = gaussian_filter1d(np.linalg.norm(flat[:, rg.SHO].mean(1) - flat[:, rg.ANK].mean(1), axis=1), 20)
    result = []
    for side, first in enumerate(rg.HAND):
        ahead = (flat[:, first + 9] - flat[:, first]) / size[:, None]
        thumb = (flat[:, first + 5] - flat[:, first + 17]) / size[:, None]
        ahead, thumb = (v / np.percentile(np.linalg.norm(v, axis=1), 97) for v in (ahead, thumb))
        result.append((ahead, turn(ahead, thumb) * (1 if side == 0 else -1)))
    return result


def robot(name, suffix):
    saved = np.load(rg.OUT / f"{name}_g1_{suffix}.npz")
    q = saved["qpos"][:: round(int(saved["fps"]) / 30)]
    model = mujoco.MjModel.from_xml_path(str(rg.G1_XML))
    data = mujoco.MjData(model)
    axes = np.empty((len(q), 2, 3, 3))
    for i, pose in enumerate(q):
        data.qpos[:] = pose
        mujoco.mj_kinematics(model, data)
        for side, word in enumerate(("left", "right")):
            axes[i, side] = data.body(f"{word}_wrist_yaw_link").xmat.reshape(3, 3)
    fingers, thumb = axes[..., 1:, 0], axes[..., 1:, 2]
    return [(fingers[:, s], turn(fingers[:, s], thumb[:, s]) * (1 if s == 0 else -1)) for s in range(2)]


def main():
    name = sys.argv[1]
    human = dancer(name)
    for suffix in sys.argv[2:]:
        for side, (ours, theirs) in enumerate(zip(robot(name, suffix), human)):
            clear = np.abs(theirs[1]) > 0.3
            same = np.sign(ours[1]) == np.sign(theirs[1])
            long = np.linalg.norm(theirs[0], axis=1) > 0.5
            angle = np.degrees(np.abs(np.arctan2(turn(ours[0], theirs[0]), (ours[0] * theirs[0]).sum(1))))[long]
            wrong = np.flatnonzero(clear & ~same)
            starts = wrong[np.r_[True, np.diff(wrong) > 1]] if len(wrong) else []
            print(
                f"{suffix:8s} {('left', 'right')[side]:5s} palm on the right side {np.mean(same[clear]):4.0%} of {clear.sum()} clear frames,"
                f" facing error {np.abs(ours[1] - theirs[1]).mean():.2f}, finger direction off {np.median(angle):.0f} deg"
                f" (90%: {np.percentile(angle, 90):.0f}); wrong from s {[round(float(s) / 30, 1) for s in starts]}"
            )


if __name__ == "__main__":
    main()
