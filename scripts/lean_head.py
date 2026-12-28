"""Lean the robot's head the way of the DANCER'S HEAD: the waist of a finished dance changes, the hands stay around the head.

  python lean_head.py huongly_g1_v29b hai_doa_hoa_mua_xuan_v30_dau.yaml --name huongly_g1_v30

The G1 has no neck, so its head goes where the trunk goes. Where the dancer's trunk and head lean to opposite sides the
viewer reads her head, and there the trunk of the robot has to follow her head.

Plan (yaml):
  start: 13.45        # s; before "start" and after "end" every joint keeps every digit of the dance
  end: 16.60
  head:               # time s: [lean, turn, nod] in deg; every key is a turning point or a hold (speed 0 there)
    14.02: [-15, 0, 0]
    14.90: [-15, 0, 0]
  upright:            # time s: 0..1, how much the two hands stay upright while the trunk leans under them
    13.45: 0          # 0 = the arms keep their joints and go with the trunk, 1 = the hands keep their directions in the room
    13.95: 0.75
    14.90: 0.75
    15.60: 0
lean = of the head in the picture, - = to the left of the picture (the robot's right side), + = to the right.
turn, nod = added to waist yaw and waist pitch of the dance (turn - = face to the left of the picture, nod - = chin up).
Hips and legs are not touched. The hands turn back around the middle of the shoulders, so they stay a cup around the head.
"""

import argparse
from pathlib import Path

import choreograph as ch
import numpy as np
import polish as po
import yaml
from scipy.interpolate import BPoly
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

YAW, ROLL, PITCH = po.ARM - 3, po.ARM - 2, po.ARM - 1  # waist joints in qpos
ROOM = np.radians(6)  # kept to the end of every arm joint that has to move
UPPER_ARM_GAP = 0.005  # m, between an upper arm and the chest
SOFT = 0.04  # s, blur of the change of the arm joints


def trunk(q):
    """Direction of the trunk (and of the head) for every frame."""
    hips = Rotation.from_quat(q[:, 3:7], scalar_first=True)
    return hips * Rotation.from_euler("ZXY", q[:, [YAW, ROLL, PITCH]])


def lean_of(q):
    """Lean of the head in the picture (rad), + = to the right of the picture = the robot's left (y)."""
    up = trunk(q).as_matrix()[:, :, 2]
    return np.arctan2(up[:, 1], up[:, 2])


def soft_curve(times, values, first=(0.0, 0.0), last=(0.0, 0.0)):
    """Through the keys with speed and acceleration 0 at each of them; first, last = (speed, acceleration) at the seams."""
    ends = [first] + [(0.0, 0.0)] * (len(times) - 2) + [last]
    return BPoly.from_derivatives(times, [[value, *end] for value, end in zip(values, ends)])


def slopes(track, i):
    """Speed and acceleration of a track at frame i."""
    speed = (track[i + 1] - track[i - 1]) / 2 * ch.FPS
    return speed, (track[i + 1] - 2 * track[i] + track[i - 1]) * ch.FPS**2


def lean_trunk(dance, plan, a, b):
    """Only the waist: the wanted lean of the head from the keys, joined softly to the dance at the frames a and b."""
    q = dance.copy()
    part = slice(a + 1, b)
    t = np.arange(len(q)) / ch.FPS
    keys = sorted(plan["head"].items())
    times = [t[a], *[time for time, _ in keys], t[b]]
    rows = np.radians([row for _, row in keys])
    for joint, column in ((YAW, 1), (PITCH, 2)):
        q[part, joint] += soft_curve(times, [0, *rows[:, column], 0])(t[part])
    old = lean_of(dance)
    wanted = soft_curve(times, [old[a], *rows[:, 0], old[b]], slopes(old, a), slopes(old, b))(t[part])
    for _ in range(12):  # waist roll + = the trunk goes to the left of the picture
        q[part, ROLL] += lean_of(q)[part] - wanted
    return q


class Bodies(po.Bodies):
    """polish.py keeps the forearms off the body; when the trunk leans, an upper arm can touch the chest too."""

    def __init__(self, model):
        super().__init__(model, 0.03)
        chest = ch.collision_geoms(model, ("torso", "pelvis"))
        pairs = [(a, b) for a in ch.collision_geoms(model, ("shoulder_yaw", "shoulder_roll")) for b in chest]
        self.a, self.b = np.r_[self.a, [p[0] for p in pairs]], np.r_[self.b, [p[1] for p in pairs]]
        self.gap = np.r_[self.gap, np.full(len(pairs), UPPER_ARM_GAP)]
        self.reach = model.geom_rbound[self.a] + model.geom_rbound[self.b]


def reach(bodies, q, natural, goals, gaps, rounds=40):
    """Arm joints that bring both wrists to their goals (place, direction), as near as possible to the natural ones.

    gaps: distance (m) to keep for every pair of body parts. Near the end of a joint the hand gives way softly; a joint
    that the dance itself leads there may stay there."""
    q = q.copy()
    low, high = bodies.model.jnt_range[po.DOF - 5 :].T
    low, high = np.minimum(low + ROOM, natural), np.maximum(high - ROOM, natural)
    for _ in range(rounds):
        bodies.pose(q)
        arms = q[po.ARM :]
        rows, miss = [np.eye(po.N) / 3.0], [(arms - natural) / 3.0]
        for (place, turn), (to, facing), wrist in zip(bodies.hands(), goals, bodies.wrists):
            move, spin = bodies.jacobian(wrist)
            rows += [move / 0.01, spin / np.radians(3)]
            miss += [(place - to) / 0.01, Rotation.from_matrix(turn @ facing.T).as_rotvec() / np.radians(3)]
        for limit, sign in ((low, -1), (high, 1)):
            over = np.maximum(sign * (arms - limit), 0)
            rows.append(np.diag((over > 0) / np.radians(0.2)))
            miss.append(sign * over / np.radians(0.2))
        for k, distance, slope in bodies.close():
            if distance < gaps[k]:
                rows.append(slope[None] / 0.0005)
                miss.append([(distance - gaps[k]) / 0.0005])
        step = np.linalg.lstsq(np.vstack(rows), -np.concatenate(miss), rcond=None)[0]
        q[po.ARM :] += np.clip(step, -0.2, 0.2)
        if np.abs(step).max() < 1e-7:
            break
    return q


def keep_hands_upright(model, dance, q, plan, a, b):
    """The trunk has turned and the hands with it: turn them back around the middle of the shoulders."""
    q = q.copy()
    t = np.arange(len(q)) / ch.FPS
    keys = sorted(plan["upright"].items())
    upright = soft_curve([time for time, _ in keys], [share for _, share in keys])
    turned = trunk(q) * trunk(dance).inv()
    bodies = Bodies(model)
    chest = model.body("torso_link").id
    more, wanted = np.zeros(po.N), {}
    for i in range(a + 1, b):
        share = float(upright(np.clip(t[i], keys[0][0], keys[-1][0])))
        if share <= 0:
            continue
        natural = dance[i, po.ARM :]
        middles = []
        for pose in (q[i], dance[i]):
            bodies.pose(pose)
            middles.append(bodies.data.xpos[chest] + bodies.data.xmat[chest].reshape(3, 3) @ ch.SHOULDERS)
        gaps = bodies.gap.copy()
        for k, distance, _ in bodies.close():  # what is nearer in the dance itself may stay as near as it is
            gaps[k] = min(gaps[k], distance)
        follow = Rotation.from_rotvec((1 - share) * turned[i].as_rotvec())
        goals = [(middles[0] + follow.apply(p - middles[1]), follow.as_matrix() @ r) for p, r in bodies.hands()]
        start = q[i].copy()
        start[po.ARM :] = natural + more
        q[i] = reach(bodies, start, natural, goals, gaps)
        more = q[i, po.ARM :] - natural
        wanted[i] = [to for to, _ in goals]
    more = (q - dance)[:, po.ARM :]  # an arm that begins to give way to the chest would jerk: soften only the change
    soft = gaussian_filter1d(more, SOFT * ch.FPS, axis=0)
    part = more[a:b].any(axis=1)
    q[a:b, po.ARM :][part] = (dance[:, po.ARM :] + soft)[a:b][part]
    missed = []
    for i, places in wanted.items():
        bodies.pose(q[i])
        missed += [np.linalg.norm(p - to) for (p, _), to in zip(bodies.hands(), places)]
    moved = np.degrees(np.abs(q - dance)[:, po.ARM :]).max()
    print(
        f"hands miss their place by at most {1000 * max(missed):.1f} mm; arm joints changed by at most {moved:.0f} deg"
    )
    return q


def report(model, dance, q):
    """Every changed joint: when, how much, room to its end, and speed and acceleration before -> after."""
    names = [model.joint(j).name.removesuffix("_joint") for j in range(1, model.njnt)]
    changed = q != dance
    frames = np.flatnonzero(changed.any(1))
    print(f"changed frames {frames[0]}-{frames[-1]} = {frames[0] / ch.FPS:.2f}-{frames[-1] / ch.FPS:.2f} s")
    low, high = model.jnt_range[1:].T
    speed = [np.gradient(motion[:, 7:], axis=0) * ch.FPS for motion in (dance, q)]
    push = [np.gradient(v, axis=0) * ch.FPS for v in speed]
    print(f"{'joint':21} {'changed (s)':>13} {'most':>6} {'range (deg)':>15} {'room':>5} {'rad/s':>13} {'rad/s2':>11}")
    for joint in np.flatnonzero(changed.any(0)):
        k = joint - 7
        when = np.flatnonzero(changed[:, joint])
        part = slice(when[0] - 2, when[-1] + 3)
        track = np.degrees(q[part, joint])
        room = np.degrees(min((q[part, joint] - low[k]).min(), (high[k] - q[part, joint]).min()))
        fast = [np.abs(v[part, k]).max() for v in speed]
        hard = [np.abs(v[part, k]).max() for v in push]
        most = np.degrees(np.abs(q - dance)[:, joint].max())
        print(
            f"{names[k]:21} {when[0] / ch.FPS:6.2f}-{when[-1] / ch.FPS:.2f} {most:6.1f} "
            f"{track.min():7.1f}...{track.max():5.1f} {room:5.1f} {fast[0]:5.2f} -> {fast[1]:4.2f} "
            f"{hard[0]:4.0f} -> {hard[1]:3.0f}"
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--no-video", action="store_true", help="only numbers and joints, for a first try")
    args = parser.parse_args()
    plan = yaml.safe_load(args.plan.read_text())
    model = ch.robot_model()
    dance = np.load(ch.OUT / f"{args.dance}.npz")["qpos"]
    a, b = round(plan["start"] * ch.FPS), round(plan["end"] * ch.FPS)
    q = lean_trunk(dance, plan, a, b)
    if plan.get("upright"):
        q = keep_hands_upright(model, dance, q, plan, a, b)
    report(model, dance, q)
    ch.report(model, q)
    target = ch.OUT / args.name
    np.savez(f"{target}.npz", qpos=q, fps=ch.FPS)
    columns = np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]])
    np.savetxt(f"{target}_60hz.csv", columns, delimiter=",", fmt="%.6f")
    if not args.no_video:
        ch.video(model, q, Path(f"{target}.mp4"), None, None)


if __name__ == "__main__":
    main()
