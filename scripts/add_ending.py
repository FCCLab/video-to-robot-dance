"""Give a finished dance an ending: from the last pose the arms open, sink, and the robot stands at rest.

  python add_ending.py huongly_g1_ban4_polished --name huongly_g1_ban4_full [--sound dance.mp4]

--open-at: second of the dance whose arm shape is used on the way down (arms low and open).
The dance itself is not changed. Writes out/skeleton/<name>.npz / _60hz.csv / .mp4.
"""

import argparse
from pathlib import Path

import choreograph as ch
import mujoco
import numpy as np
import polish as po
from essence import chest_angles
from scipy.interpolate import make_interp_spline
from scipy.spatial.transform import Rotation


def glide(values, stops, seconds, stand):
    """From the end of values through stops (time, value) to stand still; starts with the speed it already has."""
    speed = (values[-1] - values[-4]) / 3 * ch.FPS
    times = [0.0] + [t for t, _ in stops]
    points = np.array([values[-1]] + [v for _, v in stops])
    zero = np.zeros_like(speed)
    curve = make_interp_spline(times, points, k=5 if len(times) > 5 else 3, bc_type=([(1, speed)], [(1, zero)]))
    at = np.arange(1, round((seconds + stand) * ch.FPS) + 1) / ch.FPS
    return curve(np.minimum(at, seconds))


def go_back(q, args):
    """The clip was cut in the middle of a move: play the end backwards to a finished pose and hold it. Also the time
    of the source for every frame, so the dancer's video can be shown the same way."""
    turn, slow, dt = 0.35, 0.5, 1 / ch.FPS  # s: from forward to backward, from backward to still
    speeds = [np.cos(np.pi * np.arange(0, 1, dt / turn))]  # 1 ... -1, no way made in total
    back = args.cut - args.back_to - slow / 2
    speeds.append(-np.ones(round(back / dt)))
    speeds.append(-(1 + np.cos(np.pi * np.arange(0, 1, dt / slow))) / 2)
    speeds.append(np.zeros(round(args.hold / dt)))
    first = round(args.cut * ch.FPS) - 1
    times = np.r_[np.arange(first + 1) * dt, first * dt + np.cumsum(np.concatenate(speeds)) * dt]
    at = np.clip(times * ch.FPS, 0, len(q) - 1)
    q = np.array([np.interp(at, np.arange(len(q)), column) for column in q.T]).T
    q[:, 3:7] /= np.linalg.norm(q[:, 3:7], axis=1, keepdims=True)
    return q, times


def ending(model, q, args):
    rest = (np.load(ch.OUT / f"{args.rest_from}.npz")["qpos"] if args.rest_from else args.shapes)[0, po.ARM :].copy()
    mirror = np.array([1, -1, -1, 1, -1, 1, -1])  # left arm joints -> right arm joints
    left = (rest[:7] + mirror * rest[7:]) / 2
    rest = np.r_[left, mirror * left]
    middle = args.shapes[round(args.open_at * ch.FPS), po.ARM :]
    half, end = 0.45 * args.seconds, args.seconds
    stops = [(half, middle), (end, rest)] if args.open_at > 0 else [(end, rest)]
    arms = glide(q[:, po.ARM :], stops, end, args.stand)

    chest = np.radians(chest_angles(model, q[-10:]))
    hips = Rotation.from_quat(q[-10:, 3:7], scalar_first=True).as_euler("ZYX")
    body = np.hstack([q[-10:, :3], hips, chest])
    data = mujoco.MjData(model)
    data.qpos[:] = q[-1]
    mujoco.mj_forward(model, data)
    feet = [data.body(f"{s}_ankle_roll_link").xpos[1] for s in ("left", "right")]
    still = np.r_[0.02, np.mean(feet), ch.STAND, np.zeros(6)]
    body = glide(body, [(0.75 * end, still), (end, still)], end, args.stand)

    solver = ch.Solver(model)
    solver.setup.update(q[-1])
    for s in ("left", "right"):  # the feet stay where the dance left them
        foot = data.body(f"{s}_ankle_roll_link")
        turn = Rotation.from_euler("z", np.arctan2(foot.xmat[3], foot.xmat[0]))
        place = np.r_[foot.xpos[:2], 0.036]
        solver.feet[s].set_target(ch.mink.SE3.from_rotation_and_translation(ch.mink.SO3(turn.as_quat(scalar_first=True)), place))
    poses = []
    for row, arm in zip(body, arms):
        solver.aim(row[:3], Rotation.from_euler("ZYX", row[3:6]), Rotation.from_euler("ZYX", row[6:]), {})
        pose = solver.setup.q.copy()
        pose[po.ARM :] = arm
        solver.setup.update(pose)
        solver.loose.set_target(np.r_[solver.natural[: po.ARM], arm])
        pose = solver.run(solver.loose, 12, arms=False)
        poses.append(np.r_[pose[: po.ARM], arm])
    poses = np.array(poses)
    # the solver sets the feet flat at once; let legs and waist come there from the last pose without a jump
    left_over = 0.5 + 0.5 * np.cos(np.pi * np.clip(np.arange(1, len(poses) + 1) / (0.8 * ch.FPS), 0, 1))
    poses[:, 7 : po.ARM] += left_over[:, None] * (q[-1] - poses[0])[7 : po.ARM]
    return poses


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance")
    parser.add_argument("--name", required=True)
    parser.add_argument("--sound", type=Path)
    parser.add_argument("--open-at", type=float, default=7.69, help="0 = arms go straight to rest")
    parser.add_argument("--seconds", type=float, default=2.6, help="from the last pose to rest")
    parser.add_argument("--stand", type=float, default=1.2, help="s, standing still at the end")
    parser.add_argument("--rest-from", help="dance that starts at rest, if this one does not: its first arm pose is the last one here")
    parser.add_argument("--back-to", type=float, help="s, the clip is cut in mid-move: play backwards to this finished pose")
    parser.add_argument("--cut", type=float, help="s, the dance ends here (with --back-to: the way back starts here)")
    parser.add_argument("--dancer-until", type=float, help="s, with --cut: the dancer's picture stands still from here")
    parser.add_argument("--hold", type=float, default=0.9, help="s, the finished pose is held")
    args = parser.parse_args()
    model = ch.robot_model()
    dance = np.load(ch.OUT / f"{args.dance}.npz")["qpos"]
    middle, times = dance, None
    if args.back_to:
        dance, times = go_back(dance, args)
    elif args.cut:  # the dance ends here; the dancer's picture stops when her last move is done
        dance = dance[: round(args.cut * ch.FPS)]
        times = np.minimum(np.arange(len(dance)) / ch.FPS, args.dancer_until or args.cut)
    q = np.vstack([dance, ending(model, dance, argparse.Namespace(**vars(args), shapes=middle))])
    settings = argparse.Namespace(gap=0.03, accel=400.0, jerk=20000.0, damping=60.0, steps=40)
    q, goals = po.polish(model, q, settings)
    po.check(model, q, goals, settings.gap)
    ch.report(model, q)
    n = len(dance)
    print(f"dance changed by at most {np.degrees(np.abs(q[:n - 30] - dance[:-30])[:, 7:].max()):.1f} deg before its last half second")
    speed = np.abs(np.diff(q[:, 7:], axis=0)).max(1) * ch.FPS
    print(f"at the join {speed[n - 3 : n + 3].round(2)} rad/s, in the ending at most {speed[n:].max():.1f}, last second {speed[-ch.FPS :].max():.3f}")
    target = ch.OUT / args.name
    np.savez(f"{target}.npz", qpos=q, fps=ch.FPS, source_time=np.arange(len(q)) / ch.FPS if times is None else np.r_[times, np.full(len(q) - n, times[-1])])
    np.savetxt(f"{target}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
    ch.video(model, q, Path(f"{target}.mp4"), args.sound, None)


if __name__ == "__main__":
    main()
