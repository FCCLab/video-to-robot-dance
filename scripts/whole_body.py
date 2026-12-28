"""Dance with the whole body: hips, knees and chest by a body plan, then the arms by a touch_up plan.

  python whole_body.py huongly_g1_v20 --body hai_doa_hoa_mua_xuan_v22_than.yaml \
      --arms hai_doa_hoa_mua_xuan_v22_tay.yaml --name huongly_g1_v22 [--sound music.wav]

With --start huongly_g1_v24 the joints of that finished dance are the start of the search and only bend towards the new arm
plan; without it route.py chooses the arm solutions of the whole dance again, and may take another one far from your change.

Body plan, one line per turning point of the dancer's hip or height:
  time s: [side, drop, pelvis_roll, pelvis_yaw, waist_yaw, waist_roll, waist_pitch]   (m, m, then degrees)
The feet stay where they are; the legs follow by inverse kinematics.
"""

import argparse
import sys
from pathlib import Path

import choreograph as ch
import numpy as np
import polish as po
import touch_up
import yaml
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

WAIST = slice(po.ARM - 3, po.ARM)
BACK = 0.0025  # m per degree of bending forward: the hips go back, so the weight stays over the feet


def ease(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def move_body(model, dance, plan):
    """The dance with hips, legs and waist of the plan; outside its keys the old ones fade in again."""
    times = np.arange(len(dance)) / ch.FPS
    keys = np.array(sorted(plan["keys"]), float)
    values = np.array([plan["keys"][k] for k in sorted(plan["keys"])], float)
    tracks = PchipInterpolator(keys, values)(np.clip(times, keys[0], keys[-1]))
    tracks = gaussian_filter1d(tracks, plan.get("blur", 0.035) * ch.FPS, axis=0, mode="nearest")

    solver = ch.Solver(model)
    solver.setup.update(solver.natural)
    moved = []
    for i, (side, drop, roll, yaw, *waist) in enumerate(tracks):
        hips = np.array([0.02 - BACK * waist[2], side, ch.STAND - drop])
        hip_turn = Rotation.from_euler("ZX", [yaw, roll], degrees=True)
        chest_turn = hip_turn * Rotation.from_euler("ZXY", waist, degrees=True)  # order of the waist joints
        solver.aim(hips, hip_turn, chest_turn, {})
        pose = solver.setup.q.copy()
        pose[WAIST], pose[po.ARM :] = np.radians(waist), dance[i, po.ARM :]
        solver.setup.update(pose)
        solver.loose.set_target(np.r_[solver.natural[: po.ARM], pose[po.ARM :]])
        pose = solver.run(solver.loose, 80 if i == 0 else 14, arms=False)
        pose[WAIST], pose[po.ARM :] = np.radians(waist), dance[i, po.ARM :]
        moved.append(pose)
    moved = np.array(moved)

    share = ease(np.minimum((times - keys[0] + 0.6) / 0.6, (keys[-1] + 0.8 - times) / 0.8))[:, None]
    same_side = np.sign((moved[:, 3:7] * dance[:, 3:7]).sum(1))[:, None]
    moved[:, 3:7] *= same_side
    mixed = dance + share * (moved - dance)
    mixed[:, 3:7] /= np.linalg.norm(mixed[:, 3:7], axis=1, keepdims=True)
    return mixed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance")
    parser.add_argument("--body", type=Path, required=True)
    parser.add_argument("--arms", type=Path, required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--start", help="finished dance with the SAME body plan: keep its arm solutions, change only what the arm plan says")
    parser.add_argument("--sound", type=Path)
    parser.add_argument("--soft", type=float, default=0.03, help="s, last blur of the arm joints")
    args = parser.parse_args()
    model = ch.robot_model()
    dance = np.load(ch.OUT / f"{args.dance}.npz")["qpos"]
    target = ch.OUT / args.name
    body = f"{args.name}_than"
    moved = move_body(model, dance, yaml.safe_load(args.body.read_text()))
    if args.start:
        moved[:, po.ARM :] = np.load(ch.OUT / f"{args.start}.npz")["qpos"][:, po.ARM :]
    np.savez(ch.OUT / f"{body}.npz", qpos=moved, fps=ch.FPS)

    video, ch.video = ch.video, lambda *_, **__: None  # filmed once, at the end
    sys.argv = ["touch_up.py", body, str(args.arms), "--name", args.name]
    sys.argv += ["--flow", "0.05", "--steps", "120", "--calm"] + ([] if args.start else ["--route"])
    touch_up.main()

    q = np.load(f"{target}.npz")["qpos"]
    bodies, goals = po.Bodies(model, 0.03), []
    for pose in q:
        bodies.pose(pose)
        goals.append(bodies.hands())
    q[:, po.ARM :] = gaussian_filter1d(q[:, po.ARM :], args.soft * ch.FPS, axis=0, mode="nearest")
    settings = argparse.Namespace(gap=0.03, accel=380.0, jerk=14000.0, damping=60.0, steps=70, place=0.05, loose=1.5)
    q, _ = po.polish(model, q, settings)
    po.check(model, q, goals, settings.gap)
    ch.report(model, q)
    np.savez(f"{target}.npz", qpos=q, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
    video(model, q, Path(f"{target}.mp4"), args.sound, None)


if __name__ == "__main__":
    main()
