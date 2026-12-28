"""Stop a dance at any moment (simulation only): does the robot stay on its feet, and how fast do the arms move?

  python stop_test.py out/hai_doa_hoa_mua_xuan/v22 hai_doa_hoa_mua_xuan [--every 0.5] [--seeds 3]

now    the standing policy takes over at once
soft   the same, but its arm and waist targets are led there from the last dance pose in 1 s
"""

import argparse
from pathlib import Path

import dance_sim as ds
import numpy as np


class SoftWalk(ds.WalkPolicy):
    """Standing policy; after a dance the upper body goes to its pose slowly."""

    last_pose, seconds = None, 1.0

    def step(self, s):
        target = super().step(s)
        if self.last_pose is not None:
            u = min(self.count * self.dt / self.seconds, 1.0)
            u = u * u * (3 - 2 * u)
            target[12:] = self.last_pose[12:] + u * (target[12:] - self.last_pose[12:])
            self.count += 1
        return target


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("name")
    parser.add_argument("--every", type=float, default=0.5)
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--push", type=float, default=0.0)
    args = parser.parse_args()
    folder = args.folder.resolve()
    cfg = {"policy_dir": folder / "policy", "motion_file": folder / f"{args.name}_60hz.csv", "fps": 60}
    dance = ds.DancePolicy(cfg["policy_dir"], cfg | {"time_start": 0.0, "time_end": 18.5})
    sim, stops = ds.Sim(), np.arange(1.0, 18.0, args.every)
    for kind in ("now", "soft"):
        falls, speeds, steps = [], [], []
        for stop in stops:
            for seed in range(args.seeds):
                walk = SoftWalk(ds.DEPLOY / "config/policy/velocity/v0")
                walk.count, dance.t1 = 0, float(stop)
                if kind == "soft":
                    reset = walk.reset

                    def start(walk=walk, reset=reset):
                        reset()
                        walk.last_pose = sim.d.qpos[7:].copy() if sim.d.time > 2.5 else None

                    walk.reset = start
                info, log = ds.run(sim, dance, walk, 2.0, 4.0, seed=seed, push=args.push)
                if info["fell"]:
                    falls.append((round(float(stop), 1), seed, info["fall_phase"]))
                    continue
                after = log["qpos"][log["phase"] == 2]
                speeds.append(np.abs(np.diff(after[:60, 22:], axis=0)).max() / walk.dt)
                steps.append(np.linalg.norm(after[-1, :2] - after[0, :2]))
        tries = len(stops) * args.seeds
        print(f"{kind}: {tries} stops, {len(falls)} falls {falls[:8]}; fastest arm joint after the stop: ", end="")
        print(f"median {np.median(speeds):.1f}, most {np.max(speeds):.1f} rad/s; moved {100 * np.median(steps):.0f} cm (most {100 * np.max(steps):.0f})")


if __name__ == "__main__":
    main()
