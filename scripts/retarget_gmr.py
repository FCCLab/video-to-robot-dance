"""Dancer's joints -> Unitree G1 joints with GMR (General Motion Retargeting), then a video next to the skeleton.

  python retarget_gmr.py huongly [--sound dance.mp4]
  python retarget_gmr.py van_su_nhu_y --notes van_su_nhu_y.yaml

GMR expects SMPL-X body frames (x left, y up, z forward in the T-pose). They are built here from joint positions, so
no SMPL-X model is needed. World: x forward (to the camera), y the dancer's left, z up. What is not measured well in
the video is simplified: ankle depth follows the hips, and the feet stay flat on the floor.
"""

import argparse
import os
import subprocess
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco
import numpy as np
import yaml
from general_motion_retargeting import ROBOT_XML_DICT, GeneralMotionRetargeting
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

OUT = Path(__file__).parent / "out/skeleton"
G1_XML = ROBOT_XML_DICT["unitree_g1"]
HEIGHT = 1.60  # m, assumed
SHOULDER_TO_ANKLE = 0.78 * HEIGHT
SHO, ELB, WRI, HIP, KNE, ANK = (5, 6), (7, 8), (9, 10), (11, 12), (13, 14), (15, 16)
HAND = (91, 112)  # first hand point; +5 index knuckle, +9 middle, +17 little finger
UP = np.array([0.0, 0.0, 1.0])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def frames_from(x, y):
    """Rotations with this x axis and a y axis as near as possible to y."""
    x = unit(x)
    z = unit(np.cross(x, y))
    return Rotation.from_matrix(np.stack([x, np.cross(z, x), z], axis=-1))


def frames_along_y(y, x):
    y = unit(y)
    z = unit(np.cross(x, y))
    return Rotation.from_matrix(np.stack([np.cross(y, z), y, z], axis=-1))


def fit_palms(p, depth, side, forearm):
    """Palm rotation (SMPL-X wrist frame) from the picture: a stiff palm turned until its points match the video.

    One picture fits two mirrored rotations. The depth model, the wrist's range and the neighbouring frames choose."""
    hand, sign = HAND[side], 1 if side == 0 else -1
    keys = [hand + k for k in (5, 9, 13, 17)]
    flat = gaussian_filter1d(p[:, keys][..., 1:] - p[:, [hand]][..., 1:], 1, axis=0)
    deep = gaussian_filter1d(depth[:, keys] - depth[:, [hand]], 2, axis=0)
    long = np.percentile(np.linalg.norm(flat[:, 1], axis=1), 97)
    wide = np.percentile(np.linalg.norm(flat[:, 0] - flat[:, 3], axis=1), 97)
    # palm points in the wrist frame: x along the arm (left +, right -), y back of the hand, z thumb side
    plate = np.array([[0.96, 0, 0.5], [1.0, 0, 0.17], [0.94, 0, -0.17], [0.85, 0, -0.5]]) * [sign * long, 1, wide]
    starts = Rotation.random(24, random_state=0)
    count = len(p)
    options = []
    for i in range(count):

        def misfit(v):
            seen = Rotation.from_rotvec(v).apply(plate)
            return np.concatenate([(seen[:, 1:] - flat[i]).ravel(), 0.12 * (seen[:, 0] - deep[i])]) / long

        found = []
        for start in starts:
            answer = least_squares(misfit, start.as_rotvec(), max_nfev=25)
            turn = Rotation.from_rotvec(answer.x)
            if all((turn.inv() * other).magnitude() > 0.15 for _, other in found):
                found.append((2 * answer.cost, turn))
        found.sort(key=lambda f: f[0])
        options.append(found[:4])
    best, back = [], []
    for i, found in enumerate(options):
        cost = np.empty(len(found))
        origin = np.zeros(len(found), int)
        for k, (fit, turn) in enumerate(found):
            twist, bend = split_wrist(forearm[i].inv() * turn)
            beyond = max(0, abs(twist) - np.radians(100)) + max(0, np.linalg.norm(bend) - np.radians(75))
            cost[k] = fit + 0.5 * beyond**2
            if i:
                steps = best[-1] + [0.25 * (old.inv() * turn).magnitude() ** 2 for _, old in options[i - 1]]
                origin[k] = int(np.argmin(steps))
                cost[k] += steps[origin[k]]
        best.append(cost)
        back.append(origin)
    k = int(np.argmin(best[-1]))
    path = [k]
    for i in range(count - 1, 0, -1):
        k = back[i][k]
        path.append(k)
    q = np.array([options[i][k][1].as_quat() for i, k in enumerate(path[::-1])])
    for i in range(1, count):
        q[i] *= np.sign(q[i] @ q[i - 1]) or 1
    return Rotation.from_quat(gaussian_filter1d(q, 1.5, axis=0))


def split_wrist(relative):
    """(twist about the forearm in rad, the remaining bend as a rotation vector)"""
    q = relative.as_quat()
    twist = 2 * np.arctan2(q[0], q[3])
    twist = (twist + np.pi) % (2 * np.pi) - np.pi
    return twist, (relative * Rotation.from_rotvec([-twist, 0, 0])).as_rotvec()


def points_file(name):
    """Key points of extract_skeleton.py; the first dance has its song in the file name."""
    old = OUT / f"nu_cuoi_xuan_{name}.npz"
    return old if old.exists() else OUT / f"{name}.npz"


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def bridge(flat, depth, notes, fps=30):
    """Blend the key points across turns and cuts, where the picture cannot be used. The turn itself: spin()."""
    flat, depth = flat.copy(), depth.copy()
    for part in notes.get("turns", []) + notes.get("cuts", []):
        a, b = round(part["from"] * fps), round(part["to"] * fps)
        w = ease(np.linspace(0, 1, b - a + 1))
        height = np.linalg.norm(flat[a, SHO].mean(0) - flat[a, ANK].mean(0))
        first, last = flat[a].copy(), flat[b].copy()
        move = last[list(ANK)].mean(0) - first[list(ANK)].mean(0)
        flat[a : b + 1] = first + w[:, None, None] * (last - move - first)
        flat[b + 1 :] -= move  # the dancer goes on from where the turn or cut began
        depth[a : b + 1] = depth[a] + w[:, None] * (depth[b] - depth[a])
        if "lift" in part:
            free = 0 if part["pivot"] == "right" else 1
            up = part["lift"] * height / SHOULDER_TO_ANKLE * np.sin(np.pi * np.linspace(0, 1, b - a + 1)) ** 2
            foot = [ANK[free], *range(17 + 3 * free, 20 + 3 * free)]
            flat[a : b + 1, foot, 1] -= up[:, None]
            flat[a : b + 1, KNE[free], 1] -= 0.5 * up
    return flat, depth


def spin(model, q, notes, fps=30):
    """Turn the robot about its standing foot."""
    data = mujoco.MjData(model)
    for part in notes.get("turns", []):
        a, b = part["from"] * fps, part["to"] * fps
        angles = np.radians(part["degrees"]) * ease((np.arange(len(q)) - a) / (b - a))
        data.qpos[:] = q[round((a + b) / 2)]
        mujoco.mj_kinematics(model, data)
        centre = data.body(f"{part['pivot']}_ankle_roll_link").xpos[:2].copy()
        for i in range(round(a), len(q)):
            turn = Rotation.from_euler("z", angles[i])
            q[i, :2] = centre + turn.apply([*(q[i, :2] - centre), 0])[:2]
            q[i, 3:7] = (turn * Rotation.from_quat(q[i, 3:7], scalar_first=True)).as_quat(scalar_first=True)
    return q


def joints_3d(name, notes):
    """Joint positions in metres, (frames, 133, 3), before the depth of the limbs is fixed."""
    flat = np.load(points_file(name))["smooth"]
    depth = np.load(OUT / f"{name}_3d.npz")["z"]
    flat, depth = bridge(flat, depth, notes)
    shoulders, ankles = flat[:, SHO].mean(1), flat[:, ANK].mean(1)
    scale = SHOULDER_TO_ANKLE / gaussian_filter1d(np.linalg.norm(shoulders - ankles, axis=1), 20)
    p = np.empty(flat.shape[:2] + (3,))
    p[..., 0] = -gaussian_filter1d(depth, 2.5, axis=0)
    p[..., 1] = flat[..., 0] * scale[:, None]
    p[..., 2] = -flat[..., 1] * scale[:, None]
    return p


def bone_depth(p, a, b, hint):
    """Depth of joint b from a: its size from the bone's length, its sign from the 3D model (hint).

    hint None: always forward. An elbow only bends one way, and the dancer faces the camera."""
    across = np.linalg.norm(p[:, b, 1:] - p[:, a, 1:], axis=1)
    length = np.percentile(across, 97)
    size = np.sqrt(np.maximum((0.97 * length) ** 2 - gaussian_filter1d(across, 1.5) ** 2, 0.03**2))
    sign = 1.0 if hint is None else np.tanh(gaussian_filter1d(hint, 5) / 0.05)
    return gaussian_filter1d(size * sign, 2), length


def accent(p, sway, bounce):
    """Stronger hips: more side sway (the chest follows half of it) and deeper knee bends on the same beats."""
    ankles = p[:, ANK].mean(1)
    hips = p[:, HIP].mean(1)
    side = hips[:, 1] - ankles[:, 1]
    side = (sway - 1) * (gaussian_filter1d(side, 1) - gaussian_filter1d(side, 25))
    up = (bounce - 1) * (gaussian_filter1d(hips[:, 2], 1) - gaussian_filter1d(hips[:, 2], 12))
    up = np.minimum(up, 0.01) - 0.015 * (bounce > 1)
    legs = set(KNE) | set(range(15, 23))
    for k in range(p.shape[1]):
        if k in legs:
            continue
        p[:, k, 1] += side if k in HIP else 0.5 * side
        p[:, k, 2] += up
    for h, k, a in zip(HIP, KNE, ANK):  # the knee goes forward as far as the leg's length asks
        leg = p[:, h] - p[:, a]
        reach = np.linalg.norm(leg, axis=1)
        length = 1.005 * np.percentile(reach, 97)
        p[:, k] = p[:, a] + 0.5 * leg
        p[:, k, 0] += np.sqrt(np.maximum((length / 2) ** 2 - (reach / 2) ** 2, 0))


def slow_down(q, limit=11.0, reach=4):
    """Replace the few frames where a joint flips faster than a person would by a smooth passage."""
    fixed = {}
    for j in range(7, q.shape[1]):
        fast = np.abs(np.gradient(q[:, j])) * 30 > limit
        if not fast.any():
            continue
        wide = np.convolve(fast, np.ones(2 * reach + 1), "same") > 0
        wide[[0, -1]] = False
        t = np.arange(len(q))
        q[wide, j] = PchipInterpolator(t[~wide], q[~wide, j])(t[wide])
        fixed[j - 7] = int(wide.sum())
    return fixed


def human_frames(name, sway=1.0, bounce=1.0, notes=None):
    notes = notes or {}
    p = joints_3d(name, notes)
    raw = p.copy()
    lengths = {}
    middle = gaussian_filter1d(raw[:, HIP, 0].mean(1), 6)
    p[:, HIP, 0] = middle[:, None] + 1.0 * gaussian_filter1d(raw[:, HIP, 0] - raw[:, HIP, 0].mean(1, keepdims=True), 4, axis=0)
    chest = gaussian_filter1d(raw[:, SHO, 0].mean(1) - raw[:, HIP, 0].mean(1), 4)
    chest -= np.median(chest[:20])  # the clip starts standing upright
    p[:, SHO, 0] = (middle + chest)[:, None] + gaussian_filter1d(
        raw[:, SHO, 0] - raw[:, SHO, 0].mean(1, keepdims=True), 3, axis=0
    )
    for side in range(2):
        for a, b, label in ((SHO, ELB, "upper arm"), (ELB, WRI, "forearm")):
            hint = raw[:, b[side], 0] - raw[:, a[side], 0] if b is ELB else None
            step, length = bone_depth(p, a[side], b[side], hint)
            p[:, b[side], 0] = p[:, a[side], 0] + step
            lengths[label] = length
        hand = HAND[side]
        p[:, hand : hand + 21, 0] += (p[:, WRI[side], 0] - raw[:, hand, 0])[:, None]
        p[:, ANK[side], 0] = middle
        knee = gaussian_filter1d(raw[:, KNE[side], 0] - raw[:, HIP[side], 0], 5)
        p[:, KNE[side], 0] = middle + np.maximum(knee - np.median(knee[:20]), 0) + 0.02
        if notes.get("lifted_feet"):  # a lifted foot goes back as far as the length of the shin asks
            shin = np.linalg.norm(p[:, ANK[side], 1:] - p[:, KNE[side], 1:], axis=1)
            back = np.sqrt(np.maximum(np.percentile(shin, 95) ** 2 - shin**2, 0))
            lifted = ease((p[:, ANK[side], 2] - p[:, ANK[1 - side], 2] - 0.04) / 0.08)
            p[:, ANK[side], 0] += gaussian_filter1d(lifted * (p[:, KNE[side], 0] - back - middle), 2)

    # the camera moves a little: the point between the ankles stays where the lower foot puts it
    ankles = p[:, ANK]
    lower = 1 / (1 + np.exp(-(ankles[:, 1, 2] - ankles[:, 0, 2]) / 0.02))
    weight = np.stack([lower, 1 - lower], axis=1)[1:]
    moved = (np.diff(ankles[..., 1], axis=0) * weight).sum(1)
    p[..., 1] -= (ankles[0, :, 1].mean() + np.r_[0, np.cumsum(moved)])[:, None]
    p[..., 0] -= middle[:, None]
    p[..., 2] -= gaussian_filter1d(ankles[..., 2].min(1), 3)[:, None] - 0.08

    if sway != 1 or bounce != 1:
        accent(p, sway, bounce)

    left = p[:, HIP[0]] - p[:, HIP[1]]
    hips, chest_mid = p[:, HIP].mean(1), p[:, SHO].mean(1)
    spine = chest_mid - hips
    level = left * [1, 1, 1]
    pelvis = frames_along_y(0.5 * unit(spine) + 0.5 * UP, level)
    torso = frames_along_y(spine, p[:, SHO[0]] - p[:, SHO[1]])
    body = {"pelvis": (hips, pelvis), "spine3": (hips + 0.75 * spine, torso)}
    for side, word in enumerate(("left", "right")):
        sign = 1 if side == 0 else -1
        hip, knee, ankle = p[:, HIP[side]], p[:, KNE[side]], p[:, ANK[side]]
        across = pelvis.apply([1.0, 0, 0])
        body[f"{word}_hip"] = (hip, frames_along_y(hip - knee, across))
        body[f"{word}_knee"] = (knee, frames_along_y(knee - ankle, across))
        ahead = across.copy()
        ahead[:, 2] = 0
        flat = frames_along_y(np.tile(UP, (len(p), 1)), ahead)
        body[f"{word}_foot"] = (ankle + flat.apply([0, -0.06, 0.11]), flat)
        shoulder, elbow, wrist = p[:, SHO[side]], p[:, ELB[side]], p[:, WRI[side]]
        upper, fore = elbow - shoulder, wrist - elbow
        hinge = -sign * np.cross(upper, fore)  # grows with the elbow bend, so straight arms count little
        hinge = unit(gaussian_filter1d(hinge, 3, axis=0))
        body[f"{word}_shoulder"] = (shoulder, frames_from(sign * upper, hinge))
        body[f"{word}_elbow"] = (elbow, frames_from(sign * fore, hinge))
        body[f"{word}_wrist"] = (wrist, fit_palms(p, raw[..., 0], side, body[f"{word}_elbow"][1]))
    print("bone lengths (m):", {k: round(float(v), 3) for k, v in lengths.items()})
    return body


def lowest_foot(model, data):
    low = np.inf
    for g in range(model.ngeom):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, model.geom_bodyid[g]) or ""
        if "ankle_roll" not in name:
            continue
        if model.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
            mesh = model.geom_dataid[g]
            start, count = model.mesh_vertadr[mesh], model.mesh_vertnum[mesh]
            points = model.mesh_vert[start : start + count] @ data.geom_xmat[g].reshape(3, 3).T + data.geom_xpos[g]
            low = min(low, points[:, 2].min())
        else:
            low = min(low, data.geom_xpos[g][2] - model.geom_size[g][0])
    return low


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--sound", type=Path)
    parser.add_argument("--sway", type=float, default=1.0, help="1 = as in the video")
    parser.add_argument("--bounce", type=float, default=1.0, help="1 = as in the video")
    parser.add_argument("--arms", type=float, default=0.8, help="arm scale of GMR (its default 0.8)")
    parser.add_argument("--suffix", default="gmr")
    parser.add_argument("--notes", type=Path, help="yaml with the turns and cuts of the clip")
    args = parser.parse_args()
    notes = yaml.safe_load(args.notes.read_text()) if args.notes else {}
    body = human_frames(args.name, args.sway, args.bounce, notes)
    count = len(body["pelvis"][0])
    gmr = GeneralMotionRetargeting("smplx", "unitree_g1", actual_human_height=HEIGHT, verbose=False)
    for part in gmr.human_scale_table:
        if any(word in part for word in ("shoulder", "elbow", "wrist")):
            gmr.human_scale_table[part] *= args.arms / 0.8
    quats = {k: r.as_quat(scalar_first=True) for k, (_, r) in body.items()}
    poses, errors = [], []
    for i in range(count):
        human = {k: (p[i], quats[k][i]) for k, (p, _) in body.items()}
        for _ in range(8 if i == 0 else 3):
            q = gmr.retarget({k: tuple(v) for k, v in human.items()})
        poses.append(q)
        errors.append([np.linalg.norm(gmr.configuration.data.body(f"{s}_wrist_yaw_link").xpos - gmr.scaled_human_data[f"{s}_wrist"][0]) for s in ("left", "right")])
    q = np.array(poses)
    fixed = slow_down(q)
    q[:, 7:] = gaussian_filter1d(q[:, 7:], 0.8, axis=0)
    model, data = gmr.model, mujoco.MjData(gmr.model)
    low = np.empty(count)
    for i in range(count):
        data.qpos[:] = q[i]
        mujoco.mj_forward(model, data)
        low[i] = lowest_foot(model, data)
    q[:, 2] -= gaussian_filter1d(low, 2)
    q = spin(model, q, notes)
    np.savez(OUT / f"{args.name}_g1_{args.suffix}.npz", qpos=q, fps=30)
    rows = np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]])
    np.savetxt(OUT / f"{args.name}_g1_{args.suffix}_30hz.csv", rows, delimiter=",", fmt="%.6f")
    speed = np.abs(np.diff(q[:, 7:], axis=0)) * 30
    limits = model.jnt_range[1:]
    near = ((q[:, 7:] < limits[:, 0] + 0.01) | (q[:, 7:] > limits[:, 1] - 0.01)).mean(0)
    names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, j) for j in range(1, model.njnt)]
    bad = np.flatnonzero(np.max(errors, axis=1) > 0.12)
    print("frames with a wrist off by > 12 cm:", [int(v) for v in bad[np.r_[True, np.diff(bad) > 1]]] if len(bad) else [], len(bad))
    print(f"{count} frames; wrist miss median {np.median(errors) * 100:.1f} cm, 95% {np.percentile(errors, 95) * 100:.1f} cm")
    fast = np.argsort(-speed.max(0))[:4]
    print("smoothed passages (frames):", {names[j]: v for j, v in fixed.items()})
    print("fastest joints (rad/s):", {names[j]: round(float(speed[:, j].max()), 1) for j in fast})
    print("at the joint limit:", {n: f"{v:.0%}" for n, v in zip(names, near) if v > 0.05})
    print("range of motion (deg):", {n: int(np.degrees(np.ptp(q[:, 7 + j]))) for j, n in enumerate(names)})

    model.vis.global_.offwidth, model.vis.global_.offheight = 720, 1280
    renderer = mujoco.Renderer(model, 1280, 720)
    camera = mujoco.MjvCamera()
    camera.azimuth, camera.elevation, camera.distance = 180, -6, 2.6
    target = OUT / f"{args.name}_g1_{args.suffix}.mp4"
    if not (OUT / f"{args.name}_khung_xuong.mp4").exists():
        return  # made by draw_skeleton.py; without it polish.py makes the video
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT / f"{args.name}_khung_xuong.mp4")]
    cmd += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "720x1280", "-r", "30", "-i", "-"]
    if args.sound:
        cmd += ["-i", str(args.sound), "-map", "2:a", "-c:a", "aac"]
    cmd += ["-filter_complex", "[0:v][1:v]hstack[v]", "-map", "[v]", "-c:v", "libx264"]
    cmd += ["-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)]
    encoder = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(count):
        data.qpos[:] = q[i]
        mujoco.mj_forward(model, data)
        camera.lookat[:] = [0, float(np.median(q[:, 1])), 0.72]
        renderer.update_scene(data, camera)
        encoder.stdin.write(renderer.render().tobytes())
    encoder.stdin.close()
    encoder.wait()
    print(target)


if __name__ == "__main__":
    main()
