"""Turn only the wrists of a finished dance, like a screwdriver: shoulders, elbows and forearms stay, the hand stays in line.

  python twist_wrists.py huongly_g1_v24 hai_doa_hoa_mua_xuan_v29_xoay.yaml --name huongly_g1_v29

Plan (yaml):
  start: 2.10            # until here, and from "end" on, the wrists of the dance itself
  end: 3.69
  keys: {time s: [right, left]}   # high = palm to the back as far as it goes, low = palm turned up as far as it goes
  extra: 20               # deg more for the hand that is not at its end (left at high, right at low): more turn, less equal
  nudge: {3.55: {right_shoulder_roll_joint: -2.5}}   # deg, short and soft, to free an upper arm from the chest
Both hands take the same palm direction at "high" and at "low"; the hand that reaches less far decides.
"""

import argparse
from pathlib import Path

import choreograph as ch
import mujoco
import numpy as np
import yaml
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

ROLL = {"right": 29 + 4, "left": 22 + 4}  # place of the wrist roll joint in qpos; pitch and yaw follow it
LIMIT = np.radians(108)  # the joint ends at 113 deg


def palm(model, data, pose, side, roll):
    pose = pose.copy()
    pose[ROLL[side] : ROLL[side] + 3] = roll, 0, 0
    data.qpos[:] = pose
    mujoco.mj_kinematics(model, data)
    return data.xmat[model.body(f"{side}_wrist_yaw_link").id].reshape(3, 3)[:, 1] * (1 if side == "right" else -1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    plan = yaml.safe_load(args.plan.read_text())
    model = ch.robot_model()
    data = mujoco.MjData(model)
    q = np.load(ch.OUT / f"{args.dance}.npz")["qpos"].copy()
    frame = lambda time: round(time * ch.FPS)
    rolls = np.linspace(-LIMIT, LIMIT, 217)
    # to the back: the right wrist is at its end; turned up: the left one is
    first = {"high": ("right", LIMIT), "low": ("left", -LIMIT)}
    keys = sorted(plan["keys"].items())
    wanted = {}
    off = lambda a, b: np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(b), -1, 1)))
    for place, (side, roll) in first.items():
        times = [t for t, row in keys if row[side == "left"] == place]
        wanted[place] = np.mean([palm(model, data, q[frame(t)], side, roll) for t in times], axis=0)
    t = np.arange(len(q)) / ch.FPS
    inside = (t >= plan["start"]) & (t <= plan["end"])
    for s, side in enumerate(("right", "left")):
        joints = slice(ROLL[side], ROLL[side] + 3)
        track = [(plan["start"], q[frame(plan["start"]), joints])]
        for time, row in keys:
            fits = [palm(model, data, q[frame(time)], side, roll) @ wanted[row[s]] for roll in rolls]
            roll = rolls[int(np.argmax(fits))]
            if first[row[s]][0] != side:
                roll += np.radians(plan.get("extra", 0)) * (1 if side == "left" else -1)
            print(f"{time:.2f} {side:5} {row[s]:4} roll {np.degrees(roll):4.0f} deg, palm {off(palm(model, data, q[frame(time)], side, roll), wanted[row[s]]):.0f} deg from the common one")
            track.append((time, np.array([roll, 0, 0])))
        track.append((plan["end"], q[frame(plan["end"]), joints]))
        q[inside, joints] = PchipInterpolator([a for a, _ in track], [b for _, b in track])(t[inside])
        blurred = gaussian_filter1d(q[:, joints], 1.5, axis=0)
        near = (t >= plan["start"] - 0.1) & (t <= plan["end"] + 0.1)
        q[near, joints] = blurred[near]
    for time, joints in plan.get("nudge", {}).items():
        for name, angle in joints.items():
            q[:, model.joint(name).qposadr[0]] += np.radians(angle) * np.exp(-0.5 * ((t - time) / 0.09) ** 2)
    ch.report(model, q)
    target = ch.OUT / args.name
    np.savez(f"{target}.npz", qpos=q, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
    ch.video(model, q, Path(f"{target}.mp4"), None, None)


if __name__ == "__main__":
    main()
