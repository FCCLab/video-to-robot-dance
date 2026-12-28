"""Any dance video -> G1: the robot copies arm directions, palms, chest and steps, with its own proportions.

  python follow_dance.py van_su_nhu_y [--notes van_su_nhu_y.yaml]

Needs out/skeleton/<name>.npz (extract_skeleton.py) and <name>_3d.npz (skeleton_3d.py), a 30 fps clip. Unlike
retarget_gmr.py it bounds the lean of the chest, plants the feet between steps and keeps the arms off the body while
solving. Writes out/skeleton/<name>_g1_follow.npz (30 fps); then run polish.py <name>_g1_follow.
"""

import argparse
from pathlib import Path

import choreograph as ch
import mink
import mujoco
import numpy as np
import retarget_gmr as rg
import yaml
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

FPS = 30
SCALE = ch.SHOULDER_HEIGHT / rg.SHOULDER_TO_ANKLE
SIDES = ("left", "right")
ANKLE = 0.036  # m, ankle link above the floor
WIDTH = 0.10  # m, smallest distance of a foot from the middle line between the feet


def smooth(values, seconds):
    return gaussian_filter1d(values, seconds * FPS, axis=0)


def chest_path(p):
    """Turn, bend and lean of the chest in degrees; the depth is only an estimate, so turn and bend are bounded."""
    across = smooth(p[:, 5] - p[:, 6], 0.1)
    spine = smooth(p[:, rg.SHO].mean(1) - p[:, rg.HIP].mean(1), 0.08)
    turn = np.degrees(np.arctan2(-across[:, 0], np.maximum(across[:, 1], 0.05)))
    lean = np.degrees(np.arctan2(-spine[:, 1], spine[:, 2]))
    bend = np.degrees(np.arctan2(spine[:, 0], spine[:, 2]))
    turn, bend = 45 * np.tanh(turn / 45), 8 * np.tanh(bend / 25)
    return np.stack([smooth(turn, 0.08), bend, 20 * np.tanh(lean / 20)], axis=1)


def foot_paths(p):
    """Planted feet stand still; between two places the foot is lifted. (frames, side, xyz), and how far it is up."""
    ankles = p[:, rg.ANK] * SCALE
    ankles[..., 2] -= smooth(ankles[..., 2].min(1), 0.1)[:, None]
    path, high = np.empty_like(ankles), np.empty(ankles.shape[:2])
    for s in range(2):
        up = np.maximum(smooth(ankles[:, s, 2], 0.04), 0)
        side = smooth(ankles[:, s, 1], 0.08)
        moves = (np.abs(np.gradient(side)) * FPS > 0.18) | (up > 0.045)
        edges = np.flatnonzero(np.diff(np.r_[0, ~moves, 0].astype(int)))
        stands = [(a, b) for a, b in edges.reshape(-1, 2) if b - a >= 4] or [(0, len(p))]
        place = np.full(len(p), np.nan)
        for a, b in stands:
            place[a:b] = np.median(side[a:b])
        lift = np.zeros(len(p))
        for (_, a), (b, _) in zip(stands, stands[1:]):  # from the end of one stand to the start of the next
            u = np.linspace(0, 1, b - a + 2)[1:-1]
            free = np.where(up[a:b] > 0.045, side[a:b], place[a - 1] + rg.ease(u) * (place[b] - place[a - 1]))
            place[a:b] = free
            lift[a:b] = np.maximum(up[a:b], 0.03 * np.sin(np.pi * u) * (abs(place[b] - place[a - 1]) > 0.01))
        place = smooth(np.interp(np.arange(len(p)), np.flatnonzero(~np.isnan(place)), place[~np.isnan(place)]), 0.05)
        high[:, s] = np.minimum(smooth(lift, 0.04), 0.22)
        back = np.clip(smooth(ankles[:, s, 0], 0.06), -0.25, 0.15) * rg.ease(high[:, s] / 0.06)
        path[:, s] = np.stack([back, place, high[:, s] + ANKLE], axis=1)
    middle = path[..., 1].mean(1)
    half = np.maximum((path[:, 0, 1] - path[:, 1, 1]) / 2, WIDTH)
    path[:, 0, 1], path[:, 1, 1] = middle + half, middle - half
    return path, high


def hips_path(p, feet, high):
    hips = smooth(p[:, rg.HIP].mean(1) * SCALE, 0.07)
    between = feet[..., 1].mean(1)
    side = between + np.clip(hips[:, 1] - (p[:, rg.ANK, 1] * SCALE).mean(1), -0.09, 0.09)
    one = rg.ease((high - high[:, ::-1]) / 0.08)  # a lifted foot: the hips go over the other one
    for s in range(2):
        side += 0.8 * one[:, s] * (feet[:, 1 - s, 1] * 0.8 + between * 0.2 - side)
    dip = np.clip(0.7 * (np.percentile(hips[:, 2], 90) - hips[:, 2]), 0, 0.11)
    return np.stack([np.full(len(p), 0.02), smooth(side, 0.08), ch.STAND - smooth(dip, 0.05)], axis=1)


def arm_goals(body, side, lengths, shoulder, chest):
    """Elbow and wrist places for the robot's arm lengths; hands before the chest stay in front of it."""
    word = SIDES[side]
    a, b, c = (smooth(body[f"{word}_{part}"][0], 0.03) for part in ("shoulder", "elbow", "wrist"))
    upper, fore = rg.unit(b - a), rg.unit(c - b)
    elbow = shoulder + lengths[0] * upper
    wrist = elbow + lengths[1] * fore
    middle = smooth((body["left_shoulder"][0] + body["right_shoulder"][0]) / 2, 0.03)
    seen = (c - middle) * SCALE  # where the hand is in the picture, seen from the shoulders
    centre = chest.apply(ch.SHOULDERS)
    near = np.clip(1.3 - np.linalg.norm(seen[:, 1:], axis=1) / 0.3, 0, 1)[:, None]  # near the body the place counts
    local = chest.inv().apply(wrist - shoulder * 0 - centre)
    wanted = chest.inv().apply(np.c_[wrist[:, 0] - centre[:, 0], seen[:, 1:]])
    local += near * (wanted - local)
    inside = rg.ease((0.24 - np.abs(local[:, 1])) / 0.08) * rg.ease((0.12 - local[:, 2]) / 0.08)
    local[:, 0] += inside * (np.maximum(local[:, 0], 0.17) - local[:, 0])
    local[:, 0] = np.maximum(local[:, 0], -0.12)
    out = local[:, 1] * (1 if side == 0 else -1)  # a hand at its own shoulder: in front of it, not in it
    at_shoulder = rg.ease((0.16 - np.hypot(out - 0.12, local[:, 2])) / 0.08)
    local[:, 0] += at_shoulder * (np.maximum(local[:, 0], 0.20) - local[:, 0])
    return smooth(elbow, 0.03), smooth(centre + chest.apply(local), 0.03)


def solve(model, name, notes, args):
    body = rg.human_frames(name, notes=notes)
    p = np.zeros((len(body["pelvis"][0]), 133, 3))
    raw = rg.joints_3d(name, notes)
    for s, word in enumerate(SIDES):
        for keys, part in ((rg.SHO, "shoulder"), (rg.HIP, "hip"), (rg.KNE, "knee")):
            p[:, keys[s]] = body[f"{word}_{part}"][0]
        flat = body[f"{word}_foot"]
        p[:, rg.ANK[s]] = flat[0] - flat[1].apply([0, -0.06, 0.11])
    p[:, rg.SHO, 0] = smooth(raw[:, rg.SHO, 0] - raw[:, rg.HIP, 0].mean(1, keepdims=True), 0.1)
    p[:, rg.SHO, 0] -= np.median(p[:20, rg.SHO, 0])
    angles = chest_path(p)
    chest = Rotation.from_euler("ZYX", angles, degrees=True)
    feet, high = foot_paths(p)
    hips = hips_path(p, feet, high)
    print("chest turn / bend / lean (deg):", [f"{lo:.0f}..{hi:.0f}" for lo, hi in zip(angles.min(0), angles.max(0))])
    print("pelvis side", np.ptp(hips[:, 1]).round(2), "height", hips[:, 2].min().round(2), "foot up to", high.max(0).round(2))

    solver = ch.Solver(model)
    data = mujoco.MjData(model)
    data.qpos[:] = model.qpos0
    mujoco.mj_kinematics(model, data)
    arms = []
    for s, word in enumerate(SIDES):
        at = [data.body(f"{word}_{part}_link").xpos for part in ("shoulder_roll", "elbow", "wrist_yaw")]
        lengths = [np.linalg.norm(at[1] - at[0]), np.linalg.norm(at[2] - at[1])]
        root = at[0] - data.body("torso_link").xpos
        elbow, wrist = arm_goals(body, s, lengths, chest.apply(root), chest)
        turned = body[f"{word}_wrist"][1].as_quat()
        palm = Rotation.from_quat(smooth(turned, 0.08)).as_matrix()  # fit_palms keeps the signs continuous
        if s:
            palm = palm * [-1, -1, 1]
        arms.append((elbow, wrist, palm))
    print("arm lengths", np.round(lengths, 3))
    elbows = {w: mink.FrameTask(f"{w}_elbow_link", "body", position_cost=10, orientation_cost=0, lm_damping=0.5) for w in SIDES}
    for w in SIDES:
        solver.wrists[w].set_orientation_cost(args.palms)

    def pose_of(place, turn):
        return mink.SE3.from_rotation_and_translation(mink.SO3(turn.as_quat(scalar_first=True)), place)

    poses, miss = [], []
    solver.setup.update(solver.natural)
    for i in range(len(p)):
        hip_turn = Rotation.from_euler("ZX", [0.4 * angles[i, 0], 0.25 * angles[i, 2]], degrees=True)
        solver.aim(hips[i], hip_turn, chest[i], {})
        origin = hips[i] + hip_turn.apply(ch.TORSO)
        for s, w in enumerate(SIDES):
            elbow, wrist, palm = (part[i] for part in arms[s])
            elbows[w].set_target(pose_of(origin + elbow, Rotation.identity()))
            solver.wrists[w].set_target(pose_of(origin + wrist, Rotation.from_matrix(palm)))
            toes = Rotation.from_euler("y", 45 * rg.ease(high[i, s] / 0.15) * rg.ease(-feet[i, s, 0] / 0.12), degrees=True)
            solver.feet[w].set_target(pose_of(feet[i, s], toes))
        rest = solver.setup.q.copy()  # stay near the pose before, drawn a little to the natural one
        rest[22:] += 0.1 * (solver.natural[22:] - rest[22:])
        solver.loose.set_target(np.r_[solver.natural[:22], rest[22:]])
        tasks = [solver.pelvis, solver.torso, *solver.feet.values(), *solver.wrists.values(), *elbows.values(), solver.loose]
        for _ in range(80 if i == 0 else args.steps):
            speed = mink.solve_ik(solver.setup, tasks, 0.05, "daqp", 1e-3, limits=solver.limits)
            solver.setup.integrate_inplace(speed, 0.05)
        poses.append(solver.setup.q.copy())
        row = []
        for s, w in enumerate(SIDES):
            link = solver.setup.data.body(f"{w}_wrist_yaw_link")
            off = Rotation.from_matrix(link.xmat.reshape(3, 3).T @ arms[s][2][i]).magnitude()
            row += [np.linalg.norm(link.xpos - origin - arms[s][1][i]) * 100, np.degrees(off)]
        miss.append(row)
    miss = np.array(miss)
    for s, w in enumerate(SIDES):
        place, turn = miss[:, 2 * s], miss[:, 2 * s + 1]
        bad = np.flatnonzero(place > 10)
        starts = bad[np.r_[True, np.diff(bad) > 5]] if len(bad) else []
        print(f"{w} hand off: median {np.median(place):.1f} cm (95% {np.percentile(place, 95):.0f}), palm {np.median(turn):.0f} deg", end="")
        print(f" (95% {np.percentile(turn, 95):.0f}); > 10 cm from s", [round(float(k) / FPS, 1) for k in starts])
    return rg.spin(model, np.array(poses), notes)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--notes", type=Path, help="yaml with the turns and cuts of the clip")
    parser.add_argument("--palms", type=float, default=0.4, help="weight of the palm direction")
    parser.add_argument("--steps", type=int, default=15, help="solver steps per frame")
    args = parser.parse_args()
    notes = yaml.safe_load(args.notes.read_text()) if args.notes else {}
    model = ch.robot_model()
    q = solve(model, args.name, notes, args)
    ch.report(model, q)
    np.savez(ch.OUT / f"{args.name}_g1_follow.npz", qpos=q, fps=FPS)


if __name__ == "__main__":
    main()
