"""The dancer's own dance, every move and its own timing, made larger so that it reads on the robot.

  python true_dance.py [--sound dance.mp4] [--beside skeleton.mp4]

Palms and arm shapes: retarget_gmr.py (huongly_g1_tay). Hand positions: measured on the dancer in the picture, frame by
frame, seen from the shoulders. Lean, turn and the ends of the hand paths are exaggerated. Feet stay on the floor.
Writes out/skeleton/huongly_g1_true.npz / _60hz.csv / .mp4.
"""

import argparse
from pathlib import Path

import choreograph as ch
import mujoco
import numpy as np
import polish as po
from essence import chest_angles
from scipy.interpolate import make_interp_spline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

DANCER = ch.OUT / "nu_cuoi_xuan_huongly.npz"


def exaggerate(path, gain, window):
    """Push the turning points of a movement further out, keep its slow drift."""
    return path + gain * (path - gaussian_filter1d(path, window * ch.FPS, axis=0))


def measured_hands(count):
    """(left, right) wrist: metres to the dancer's left and up from the middle of the shoulders, 60 Hz."""
    flat = np.load(DANCER)["smooth"] * [1, -1]
    middle = flat[:, [5, 6]].mean(1)
    height = np.median(np.linalg.norm(middle - flat[:, [15, 16]].mean(1), axis=1))
    hands = np.stack([(flat[:, w] - middle) / height for w in (91, 112)], axis=1) * ch.SHOULDER_HEIGHT
    hands = gaussian_filter1d(hands, 0.8, axis=0)
    at = np.minimum(np.arange(count) / ch.FPS, (len(hands) - 1) / 30)
    return make_interp_spline(np.arange(len(hands)) / 30, hands, k=3)(at)


def body_motion(model, q, args):
    """Hips and chest of the retarget, made larger, on two planted feet."""
    chest = chest_angles(model, q)
    chest = gaussian_filter1d(chest, 0.05 * ch.FPS, axis=0)
    chest[:, 0] = args.body * chest[:, 0]
    chest[:, 2] = args.body * chest[:, 2]
    side = gaussian_filter1d(q[:, 1] - np.median(q[:, 1]), 0.06 * ch.FPS)
    side = np.clip(side, -0.075, 0.075)
    down = gaussian_filter1d(np.percentile(q[:, 2], 95) - q[:, 2], 0.05 * ch.FPS)
    down = np.clip(0.6 * down, 0, 0.07)
    solver, poses = ch.Solver(model), []
    for i in range(len(q)):
        turn, bend, lean = chest[i]
        hips = Rotation.from_euler("ZX", [0.3 * turn, 0.25 * lean], degrees=True)
        solver.aim(np.array([0.02, side[i], ch.STAND - down[i]]), hips, Rotation.from_euler("ZYX", chest[i], degrees=True), {})
        pose = solver.setup.q.copy()
        pose[po.ARM :] = q[i, po.ARM :]
        solver.setup.update(pose)
        solver.loose.set_target(np.r_[solver.natural[: po.ARM], q[i, po.ARM :]])
        pose = solver.run(solver.loose, 60 if i == 0 else 12, arms=False)
        poses.append(np.r_[pose[: po.ARM], q[i, po.ARM :]])
    return np.array(poses)


# Changes to single sections, made after watching them: from, to (s), wrist at least this far out (m) when the hand is
# above `above` (m from the shoulders), and extra smoothing (s) so that small quick moves become fewer and calmer.
SECTIONS = [
    {"from": 7.95, "to": 10.1, "out": 0.145, "above": -0.10, "calm": 0.03},  # 6: hands at the cheeks and chin as danced
]


def adjust(hands):
    t = np.arange(len(hands)) / ch.FPS
    for part in SECTIONS:
        inside = np.clip(np.minimum(t - part["from"], part["to"] - t) / 0.25, 0, 1)
        inside = (inside**2 * (3 - 2 * inside))[:, None]
        calm = gaussian_filter1d(hands, part["calm"] * ch.FPS, axis=0)
        for s, sign in ((0, 1), (1, -1)):
            high = 1 / (1 + np.exp(-(calm[:, s, 1] - part["above"]) / 0.02))
            out = calm[:, s, 0] * sign
            wide = part["out"] + 0.02 * np.logaddexp(0, (out - part["out"]) / 0.02)
            calm[:, s, 0] = sign * (out + high * (wide - out))
        hands = hands + inside[..., None] * (calm - hands)
    return hands


def hand_goals(model, source, q, args):
    """Depth and palm from the retarget, sideways and height from the picture."""
    data = mujoco.MjData(model)
    names = [f"{s}_wrist_yaw_link" for s in ("left", "right")]
    seen = adjust(exaggerate(measured_hands(len(q)), args.reach, 0.25))
    depth, turns = np.empty((len(q), 2)), []
    for i, pose in enumerate(source):
        data.qpos[:] = pose
        mujoco.mj_kinematics(model, data)
        middle = (data.body("left_shoulder_pitch_link").xpos + data.body("right_shoulder_pitch_link").xpos) / 2
        depth[i] = [data.body(n).xpos[0] - middle[0] for n in names]
        turns.append([data.body(n).xmat.reshape(3, 3).copy() for n in names])
    goals = []
    for i, pose in enumerate(q):
        data.qpos[:] = pose
        mujoco.mj_kinematics(model, data)
        middle = (data.body("left_shoulder_pitch_link").xpos + data.body("right_shoulder_pitch_link").xpos) / 2
        row = []
        for s in range(2):
            row.append((middle + [max(depth[i, s], 0.10), *seen[i, s]], turns[i][s]))
        goals.append(row)
    return goals


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sound", type=Path)
    parser.add_argument("--beside", type=Path)
    parser.add_argument("--name", default="huongly_g1_true")
    parser.add_argument("--body", type=float, default=1.5, help="lean and turn of the chest, 1 = as danced")
    parser.add_argument("--reach", type=float, default=0.25, help="how much further the hands go at their turning points")
    parser.add_argument("--gap", type=float, default=0.03)
    parser.add_argument("--accel", type=float, default=200.0)
    parser.add_argument("--jerk", type=float, default=6000.0)
    args = parser.parse_args()
    args.steps, args.damping, args.place, args.loose = 60, 60.0, 0.025, 1.2
    model = ch.robot_model()
    source = po.resample(np.load(ch.OUT / "huongly_g1_tay.npz"), 0.02)
    q = body_motion(model, source, args)
    goals = hand_goals(model, source, q, args)
    q, goals = po.polish(model, q, args, goals)
    po.check(model, q, goals, args.gap)
    ch.report(model, q)
    target = ch.OUT / args.name
    np.savez(f"{target}.npz", qpos=q, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
    ch.video(model, q, Path(f"{target}.mp4"), args.sound, args.beside)


if __name__ == "__main__":
    main()
