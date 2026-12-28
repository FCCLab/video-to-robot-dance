"""Turn the hands of one section to directions written by hand (yaml), keep everything else of the dance.

  python refine_hands.py huongly_g1_ban4b_k46 hands_section6.yaml --name huongly_g1_ban4b_k6h

Wrist positions in the section follow the dancer in the picture. Writes out/skeleton/<name>.npz / _60hz.csv / .mp4.
"""

import argparse
from pathlib import Path

import choreograph as ch
import numpy as np
import polish as po
import yaml
from essence import chest_angles
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation, Slerp
from true_dance import measured_hands


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--sound", type=Path)
    args = parser.parse_args()
    plan = yaml.safe_load(args.plan.read_text())
    model = ch.robot_model()
    q = np.load(ch.OUT / f"{args.dance}.npz")["qpos"]
    t = np.arange(len(q)) / ch.FPS
    share = np.clip(np.minimum(t - plan["from"], plan["to"] - t) / plan["join"], 0, 1)
    share = share * share * (3 - 2 * share)
    times = np.array(sorted(plan["hands"]), float)
    turns = {}
    for s, side in enumerate(("left", "right")):
        first = 2 if side == "left" else 0
        rows = [plan["hands"][k] for k in sorted(plan["hands"])]
        keys = Rotation.concatenate([ch.hand_rotation({"fingers": r[first], "palm": r[first + 1]}, side) for r in rows])
        # quick between the directions, a little rest on each
        part = np.clip(np.searchsorted(times, t, side="right") - 1, 0, len(times) - 2)
        u = np.clip((t - times[part]) / (times[part + 1] - times[part]), 0, 1)
        turns[s] = Slerp(times, keys)(times[part] + (times[part + 1] - times[part]) * u * u * (3 - 2 * u))
    seen = measured_hands(len(q))
    turn = Rotation.from_euler("z", 0.5 * gaussian_filter1d(chest_angles(model, q)[:, 0], 6), degrees=True)

    bodies, goals = po.Bodies(model, 0.03), []
    for i, pose in enumerate(q):
        bodies.pose(pose)
        row = bodies.hands()
        if share[i] > 0:
            d = bodies.data
            middle = (d.body("left_shoulder_pitch_link").xpos + d.body("right_shoulder_pitch_link").xpos) / 2
            for s in range(2):
                place, frame = row[s]
                to = middle + np.array([plan["depth"], *seen[i, s]])
                pair = Rotation.concatenate([Rotation.from_matrix(frame), turn[i] * turns[s][i]])
                row[s] = (place + share[i] * (to - place), Slerp([0, 1], pair)(share[i]).as_matrix())
        goals.append(row)
    settings = argparse.Namespace(gap=0.03, accel=260.0, jerk=9000.0, damping=60.0, steps=110, place=0.05, loose=1.5)
    new, goals = po.polish(model, q, settings, goals)
    inside = share > 0
    po.check(model, new[inside], [g for g, k in zip(goals, inside) if k], settings.gap)
    ch.report(model, new)
    far = (t < plan["from"] - 0.3) | (t > plan["to"] + 0.3)
    speed = np.abs(np.gradient(new[:, 7:], axis=0)).max(1) * ch.FPS
    print(f"outside the section changed by at most {np.degrees(np.abs(new - q)[far, 7:].max()):.1f} deg; fastest in the section {speed[inside].max():.1f} rad/s")
    target = ch.OUT / args.name
    np.savez(f"{target}.npz", qpos=new, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([new[:, :3], new[:, [4, 5, 6, 3]], new[:, 7:]]), delimiter=",", fmt="%.6f")
    ch.video(model, new, Path(f"{target}.mp4"), args.sound, None)


if __name__ == "__main__":
    main()
