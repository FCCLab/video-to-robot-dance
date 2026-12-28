"""Move the VISIBLE hands of a finished dance apart where they nearly touch; everything else stays as it is.

  python clear_hands.py huongly_g1_v29 --name huongly_g1_v29b [--gap 0.02]

polish.py knows only a capsule per hand; thumb and fingers stick out of it. Here the shapes of the rubber hands count
(against the other hand, the other forearm and the body).
"""

import argparse
from pathlib import Path

import choreograph as ch
import numpy as np
import polish as po


def rubber_hand(model, side):
    return [g for g in range(model.ngeom) if model.body(model.geom_bodyid[g]).name == f"{side}_rubber_hand"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance")
    parser.add_argument("--name", required=True)
    parser.add_argument("--gap", type=float, default=0.02, help="m, between the visible hands")
    parser.add_argument("--steps", type=int, default=70)
    args = parser.parse_args()
    plain = po.pair_list

    def pair_list(model, gap):
        pairs = plain(model, gap)
        trunk = ch.collision_geoms(model, ("torso", "pelvis", "hip"))
        hands = {side: rubber_hand(model, side) for side in ("left", "right")}
        pairs += [(a, b, args.gap) for a in hands["left"] for b in hands["right"]]
        for side, other in (("left", "right"), ("right", "left")):
            upper = ch.collision_geoms(model, (f"{side}_shoulder_yaw", f"{side}_shoulder_roll"))
            pairs += [(a, b, 0.003) for a in upper for b in ch.collision_geoms(model, ("torso", "pelvis"))]
            pairs += [(a, b, args.gap) for a in hands[side] for b in ch.collision_geoms(model, (f"{other}_elbow", f"{other}_wrist"))]
            pairs += [(a, b, 0.01) for a in hands[side] for b in trunk]
        return pairs

    po.pair_list = pair_list
    model = ch.robot_model()
    old = np.load(ch.OUT / f"{args.dance}.npz")["qpos"]
    settings = argparse.Namespace(gap=0.03, accel=380.0, jerk=14000.0, damping=60.0, steps=args.steps, place=0.05, loose=0.6)
    q, _ = po.polish(model, old, settings)
    moved = np.degrees(np.abs(q - old)[:, po.ARM :]).max(1)
    times = np.flatnonzero(moved > 3) / ch.FPS
    print(f"joints moved more than 3 deg in {len(times)} frames, most {moved.max():.1f} deg at {moved.argmax() / ch.FPS:.2f} s")
    ch.report(model, q)
    target = ch.OUT / args.name
    np.savez(f"{target}.npz", qpos=q, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
    ch.video(model, q, Path(f"{target}.mp4"), None, None)


if __name__ == "__main__":
    main()
