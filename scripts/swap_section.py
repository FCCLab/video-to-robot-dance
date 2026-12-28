"""Replace one section of a dance by the same seconds of another one, with soft joins.

  python swap_section.py huongly_g1_ban4_full huongly_g1_true 5.15 7.15 --name huongly_g1_ban4_k4

Both feet stay planted: hips and chest are blended and the legs are solved again. polish.py then keeps the arms off the
body. Writes out/skeleton/<name>.npz / _60hz.csv / .mp4.
"""

import argparse
from pathlib import Path

import choreograph as ch
import numpy as np
import polish as po
from essence import chest_angles
from scipy.spatial.transform import Rotation


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance")
    parser.add_argument("other")
    parser.add_argument("start", type=float)
    parser.add_argument("stop", type=float)
    parser.add_argument("--name", required=True)
    parser.add_argument("--join", type=float, default=0.4, help="s, length of each blend, centred on start and stop")
    parser.add_argument("--sound", type=Path)
    args = parser.parse_args()
    model = ch.robot_model()
    dance, other = (np.load(ch.OUT / f"{n}.npz")["qpos"] for n in (args.dance, args.other))
    count = min(len(dance), len(other))
    t = np.arange(count) / ch.FPS
    share = np.clip(np.minimum(t - args.start, args.stop - t) / args.join + 0.5, 0, 1)
    share = (share**3 * (10 - 15 * share + 6 * share**2))[:, None]

    def body(q):
        hips = Rotation.from_quat(q[:, 3:7], scalar_first=True).as_euler("ZYX")
        return np.hstack([q[:, :3], hips, np.radians(chest_angles(model, q))])

    rows = body(dance[:count]) * (1 - share) + body(other[:count]) * share
    arms = dance[:count, po.ARM :] * (1 - share) + other[:count, po.ARM :] * share
    q, solver = dance.copy(), ch.Solver(model)
    solver.setup.update(dance[0])
    for i in np.flatnonzero(share[:, 0] > 0):
        solver.aim(rows[i, :3], Rotation.from_euler("ZYX", rows[i, 3:6]), Rotation.from_euler("ZYX", rows[i, 6:]), {})
        pose = q[i - 1].copy()
        pose[po.ARM :] = arms[i]
        solver.setup.update(pose)
        solver.loose.set_target(np.r_[solver.natural[: po.ARM], arms[i]])
        q[i, : po.ARM] = solver.run(solver.loose, 12, arms=False)[: po.ARM]
        q[i, po.ARM :] = arms[i]
    settings = argparse.Namespace(gap=0.03, accel=300.0, jerk=12000.0, damping=60.0, steps=60)
    q, goals = po.polish(model, q, settings)
    po.check(model, q, goals, settings.gap)
    ch.report(model, q)
    step = np.degrees(np.abs(np.diff(q[:, 7:], axis=0)).max(1))
    a, b = (round(x * ch.FPS) for x in (args.start - args.join, args.stop + args.join))
    outside = np.r_[0:a, b : len(q)]
    print(f"outside the section the dance changed by at most {np.degrees(np.abs(q - dance)[outside, 7:].max()):.1f} deg; largest step in the section {step[a:b].max():.1f} deg per frame")
    target = ch.OUT / args.name
    np.savez(f"{target}.npz", qpos=q, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
    ch.video(model, q, Path(f"{target}.mp4"), args.sound, None)


if __name__ == "__main__":
    main()
