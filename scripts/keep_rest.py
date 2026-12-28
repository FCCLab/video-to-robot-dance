"""Keep only one part of a corrected dance: outside START-END the joints of the approved dance come back.

  python keep_rest.py APPROVED CORRECTED START END [--fade 0.35]

Names in out/skeleton. Both dances must have the same length and nearly the same joints at the two seams.
Writes CORRECTED.npz / _60hz.csv / .mp4 again.
"""

import argparse
from pathlib import Path

import choreograph as ch
import numpy as np


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("approved")
    parser.add_argument("corrected")
    parser.add_argument("start", type=float)
    parser.add_argument("end", type=float)
    parser.add_argument("--fade", type=float, default=0.35, help="s, on the outer side of both seams")
    args = parser.parse_args()
    old, new = (np.load(ch.OUT / f"{name}.npz")["qpos"] for name in (args.approved, args.corrected))
    t = np.arange(len(old)) / ch.FPS
    share = np.clip(np.minimum(t - args.start, args.end - t) / args.fade + 1, 0, 1)
    share = (share * share * (3 - 2 * share))[:, None]
    seams = (share[:, 0] > 0) & (share[:, 0] < 1)
    print(f"largest joint difference in the seams: {np.degrees(np.abs(new - old)[seams, 7:].max()):.1f} deg")
    q = old + share * (new - old)
    q[:, 3:7] /= np.linalg.norm(q[:, 3:7], axis=1, keepdims=True)
    model = ch.robot_model()
    ch.report(model, q)
    target = ch.OUT / args.corrected
    np.savez(f"{target}.npz", qpos=q, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
    ch.video(model, q, Path(f"{target}.mp4"), None, None)


if __name__ == "__main__":
    main()
