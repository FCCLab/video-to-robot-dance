"""Small corrections on a finished dance: hand places and directions at a few times (yaml), then smooth + no contact.

  python touch_up.py huongly_g1_ban4b_k6h touch_up.yaml --name huongly_g1_dep

Writes out/skeleton/<name>.npz / _60hz.csv / .mp4.
"""

import argparse
from pathlib import Path

import choreograph as ch
import numpy as np
import polish as po
import yaml
from essence import chest_angles
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation, Slerp


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--sound", type=Path)
    parser.add_argument("--groove", help="take hips and legs from this dance, so the bounce is the same on every beat")
    parser.add_argument("--accel", type=float, default=380.0)
    parser.add_argument("--jerk", type=float, default=14000.0)
    parser.add_argument("--calm", action="store_true", help="loosen the hand path where an arm jumps to another solution")
    parser.add_argument("--steps", type=int, default=120)
    parser.add_argument("--route", action="store_true", help="choose the joint solutions of the whole dance at once (route.py)")
    parser.add_argument("--flow", type=float, default=0.0, help="s, blur of the wanted hand path, so no key is a stop")
    args = parser.parse_args()
    plan = yaml.safe_load(args.plan.read_text())
    keys = plan["keys"]
    times = np.array(sorted(keys), float)
    model = ch.robot_model()
    q = np.load(ch.OUT / f"{args.dance}.npz")["qpos"]
    if args.groove:
        q[:, :19] = np.load(ch.OUT / f"{args.groove}.npz")["qpos"][: len(q), :19]  # free joint + 12 leg joints
    t = np.arange(len(q)) / ch.FPS
    for a, b, good in plan.get("mirror", []):  # even steps: the other arm copies the good one, mirrored
        src, dst = (22, 29) if good == "left" else (29, 22)
        part = np.clip(np.minimum(t - a, b - t) / 0.2 + 1, 0, 1)[:, None]
        q[:, dst : dst + 7] += part * (q[:, src : src + 7] * [1, -1, -1, 1, -1, 1, -1] - q[:, dst : dst + 7])
    if "waist" in plan:  # deg added to turn, lean, bend of the waist
        at = np.array(sorted(plan["waist"]), float)
        extra = np.radians([plan["waist"][k] for k in sorted(plan["waist"])])
        q[:, 19:22] += PchipInterpolator(at, extra)(np.clip(t, at[0], at[-1]))
    turn = Rotation.from_euler("z", 0.5 * gaussian_filter1d(chest_angles(model, q)[:, 0], 6), degrees=True)

    bodies, goals, middle = po.Bodies(model, 0.03), [], []
    for pose in q:
        bodies.pose(pose)
        goals.append(bodies.hands())
        d = bodies.data
        middle.append((d.body("left_shoulder_pitch_link").xpos + d.body("right_shoulder_pitch_link").xpos) / 2)

    inside = np.clip(t, times[0], times[-1])
    elbows = [[], []]
    for s, side in enumerate(("left", "right")):
        shift, spin, bend = [], [], []
        for k in sorted(keys):
            i = round(k * ch.FPS)
            place, frame = goals[i][s]
            row = [None] * 4 if keys[k] == "keep" else keys[k].get("both") or keys[k][side]
            elbow = row[3] if len(row) > 3 else None  # fourth entry: place of the elbow
            bend.append([*elbow, 1.0] if elbow else [np.nan] * 3 + [0.0])
            step = np.zeros(3)
            if row[0]:
                out = row[0][1] if side == "left" else -row[0][1]
                step = middle[i] + np.array([row[0][0], out, row[0][2]]) - place
            to = Rotation.from_matrix(frame)
            if row[1]:
                to = turn[i] * ch.hand_rotation({"fingers": row[1], "palm": row[2]}, side)
            shift.append(step)
            spin.append(to * Rotation.from_matrix(frame).inv())
        shift = PchipInterpolator(times, np.array(shift))(inside)
        bend = np.array(bend)
        led = bend[:, 3] > 0
        for i in range(len(q)):
            if led.sum() < 2:
                elbows[s].append((np.zeros(3), 0.0))
                continue
            at = np.clip(inside[i], times[led][0], times[led][-1])
            place = PchipInterpolator(times[led], bend[led, :3])(at) * [1, 1 if side == "left" else -1, 1]
            elbows[s].append((middle[i] + place, float(np.interp(inside[i], times, bend[:, 3]))))
        part = np.clip(np.searchsorted(times, inside, side="right") - 1, 0, len(times) - 2)
        width = times[part + 1] - times[part]
        u = (inside - times[part]) / width
        spin = Slerp(times, Rotation.concatenate(spin))(times[part] + width * u * u * (3 - 2 * u))
        for i in range(len(q)):
            place, frame = goals[i][s]
            goals[i][s] = (place + shift[i], spin[i].as_matrix() @ frame)

    if args.flow:  # only between the first and the last key
        width = args.flow * ch.FPS
        part = np.clip(np.minimum(t - times[0], times[-1] - t) / 0.1, 0, 1)
        for s in range(2):
            place = np.array([g[s][0] for g in goals])
            place += part[:, None] * (gaussian_filter1d(place, width, axis=0) - place)
            frames = gaussian_filter1d(np.array([g[s][1] for g in goals]), width, axis=0)
            u, _, v = np.linalg.svd(frames)
            u[:, :, 2] *= np.linalg.det(u @ v)[:, None]
            bends = gaussian_filter1d(np.array([e[0] for e in elbows[s]]), width, axis=0)
            weights = gaussian_filter1d(np.array([e[1] for e in elbows[s]]), width)
            for i in np.flatnonzero(part):
                goals[i][s] = (place[i], u[i] @ v[i])
                if weights[i] > 0.01 and elbows[s][i][1] > 0:
                    elbows[s][i] = (bends[i], weights[i])
    settings = argparse.Namespace(
        gap=0.03, accel=args.accel, jerk=args.jerk, damping=60.0, steps=args.steps, place=0.05, loose=1.5
    )
    settings.elbows = list(zip(*elbows))
    if args.route:
        from route import route

        q = route(q, goals, settings.elbows)
    new, goals = (po.polish_calm if args.calm else po.polish)(model, q, settings, goals)
    po.check(model, new, goals, settings.gap)
    ch.report(model, new)
    target = ch.OUT / args.name
    np.savez(f"{target}.npz", qpos=new, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([new[:, :3], new[:, [4, 5, 6, 3]], new[:, 7:]]), delimiter=",", fmt="%.6f")
    ch.video(model, new, Path(f"{target}.mp4"), args.sound, None)


if __name__ == "__main__":
    main()
