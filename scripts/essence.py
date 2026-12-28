"""Few signature shapes of the real dance -> a soft, flowing dance for the G1.

  python essence.py [--plan dance_tet_strong.yaml --name huongly_g1_strong] [--sound dance.mp4]

Shapes come from the polished retarget, timing and flow from dance_tet_essence.yaml, then polish.py keeps the arms
off the body. Writes out/skeleton/huongly_g1_essence.npz / _60hz.csv / .mp4.
"""

import argparse
from pathlib import Path

import choreograph as ch
import mujoco
import numpy as np
import polish as po
import yaml
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation


def chest_angles(model, q):
    """Turn, forward bend and lean of the chest (deg) for every frame."""
    data, turns = mujoco.MjData(model), []
    for pose in q:
        data.qpos[:] = pose
        mujoco.mj_kinematics(model, data)
        turns.append(data.body("torso_link").xmat.reshape(3, 3).copy())
    return Rotation.from_matrix(np.array(turns)).as_euler("ZYX", degrees=True)


def ribbon(model, q, drag):
    """The hand trails behind: the wrist bends against the direction in which the hand moves."""
    data, q = mujoco.MjData(model), q.copy()
    place, frame = np.empty((len(q), 2, 3)), np.empty((len(q), 2, 3, 3))
    for i, pose in enumerate(q):
        data.qpos[:] = pose
        mujoco.mj_kinematics(model, data)
        for s, side in enumerate(("left", "right")):
            body = data.body(f"{side}_wrist_yaw_link")
            place[i, s], frame[i, s] = body.xpos, body.xmat.reshape(3, 3)
    speed = gaussian_filter1d(np.gradient(place, axis=0) * ch.FPS, 3, axis=0)
    local = np.einsum("isab,isa->isb", frame, speed)  # x fingers, y back of the left hand, z thumb
    for s, first in enumerate((po.ARM, po.ARM + 7)):
        q[:, first + 5] += 0.5 * np.tanh(drag * local[:, s, 2] / 0.5)
        q[:, first + 6] -= 0.5 * np.tanh(drag * local[:, s, 1] / 0.5)
    return q


def linger(beats, keys, accent, strike):
    """Bend time between the shapes: hold a shape, then strike into the next one and arrive on its beat.

    accent 0 = even flow, 1 = full hold; strike = beats the move takes."""
    part = np.clip(np.searchsorted(keys, beats, side="right") - 1, 0, len(keys) - 2)
    length = keys[part + 1] - keys[part]
    u = np.clip((beats - keys[part]) / length, 0, 1)
    share = np.minimum(strike / length, 1)
    hit = np.clip((u - 1 + share) / share, 0, 1)
    hit = hit**3 * (10 - 15 * hit + 6 * hit**2)
    return keys[part] + length * ((1 - accent) * u + accent * hit)


def phrase(beats, keys, force):
    """Time bent like a dancer's: each shape is reached with its own force, then melts on instead of stopping.

    force 1 = a quick strike that lands on the beat, 0 = a slow soft arrival. One value per shape."""

    def rise(start, stop):
        u = np.clip((beats - start) / (stop - start), 0, 1)
        return u**3 * (10 - 15 * u + 6 * u**2)

    bent = np.full(len(beats), keys[0])
    for before, key, power in zip(keys, keys[1:], force[1:]):
        length = key - before
        melt = 0.45 - 0.2 * power  # part of the way that is left for after the beat
        start = key - length * (1.0 - 0.4 * power)
        bent += length * ((1 - melt) * rise(start, key + 0.15) + melt * rise(key - 0.6 * length, key + 0.75 * length))
    return bent


def dance(model, plan):
    style, beat = plan["style"], 60 / plan["bpm"]
    saved = np.load(ch.HERE / plan["source"])
    source, fps = saved["qpos"], int(saved["fps"])
    beats = (np.arange(round(plan["seconds"] * ch.FPS)) / ch.FPS - plan["first_beat"]) / beat
    keys, taken = np.array([row[:2] for row in plan["shapes"]], float).T
    if len(plan["shapes"][0]) > 2:
        force = [row[2] for row in plan["shapes"]]

        def bend(at):
            return phrase(at, keys, force)
    else:

        def bend(at):
            return linger(at, keys, style["accent"], style["strike"])

    frames = np.clip(np.round((plan["first_beat"] + taken * beat) * fps).astype(int), 0, len(source) - 1)
    calm = gaussian_filter1d(source, 0.06 * fps, axis=0)

    arms = np.empty((len(beats), po.N))
    order = np.array([0.5, 0.4, 0.25, 0.0, -0.2, -0.4, -0.5])  # shoulder first, hand last
    for j in range(po.N):
        arms[:, j] = ch.flow(
            keys, calm[frames, po.ARM + j], bend(beats + style["lead"] * order[j % 7]), style["exact"]
        )
    arms += ch.shake(plan, beats)

    chest = ch.flow(keys, chest_angles(model, calm[frames]), bend(beats + style["chest_lead"]), 1.0) * style["body"]
    grow = gaussian_filter1d(np.interp(beats, [-1, 4, 5], [0.35, 0.6, 1]), 0.5 * beat * ch.FPS)
    side = np.cos(np.pi * (beats - 1) / 2)  # to the dancer's left on beat 1, to the right on beat 3 ...
    sway = grow * style["sway"] * side
    dip = grow * (style["dip"] * side**2 + style["bounce"] * (0.5 + 0.5 * np.cos(2 * np.pi * beats)))
    late = np.cos(np.pi * (beats - 1.35) / 2)  # the chest follows the hips

    solver = ch.Solver(model)
    low, high = model.jnt_range[po.DOF - 5 :].T
    arms = np.clip(arms, low + 0.03, high - 0.03)
    poses = []
    for i in range(len(beats)):
        turn, bend, lean = chest[i]
        hips = Rotation.from_euler("ZX", [0.3 * turn, -60 * sway[i]], degrees=True)
        upper = Rotation.from_euler("ZYX", [turn, bend, lean + grow[i] * style["roll"] * late[i]], degrees=True)
        solver.aim(np.array([0.02, sway[i], ch.STAND - dip[i]]), hips, upper, {})
        q = solver.setup.q.copy()
        q[po.ARM :] = arms[i]
        solver.setup.update(q)
        solver.loose.set_target(np.r_[solver.natural[: po.ARM], arms[i]])
        q = solver.run(solver.loose, 60 if i == 0 else 12, arms=False)
        poses.append(np.r_[q[: po.ARM], arms[i]])
    return np.array(poses)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--sound", type=Path)
    parser.add_argument("--name", default="huongly_g1_essence")
    args = parser.parse_args()
    plan = yaml.safe_load(args.plan.read_text())
    model = ch.robot_model()
    q = ribbon(model, dance(model, plan), plan["style"]["drag"])
    settings = argparse.Namespace(gap=0.035, accel=plan["style"]["accel"], jerk=plan["style"]["jerk"], damping=60.0, steps=60)
    q, goals = po.polish(model, q, settings)
    po.check(model, q, goals, settings.gap)
    ch.report(model, q)
    target = ch.OUT / args.name
    np.savez(f"{target}.npz", qpos=q, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
    ch.video(model, q, Path(f"{target}.mp4"), args.sound, None)


if __name__ == "__main__":
    main()
