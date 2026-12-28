"""All checks of a motion, same rules for every file.  python check_all.py a.npz b.npz ...

contacts (arms and hands against the body, hands against each other, upper arm against the chest), jumps, speeds,
joint limits, feet (sliding, both in the air, below the floor), centre of mass and pushing point (ZMP) in the soles.
A name without "/" is a motion of the project (out/skeleton/NAME.npz)."""

import sys

import balance as ba
import choreograph as ch
import mujoco
import numpy as np
import polish as po
from lib import OUT
from scipy.spatial import ConvexHull

FPS = 60
SIDES = ("left", "right")
SOLE = [(-0.05, 0.025), (-0.05, -0.025), (0.12, 0.03), (0.12, -0.03)]  # contact balls in the ankle frame
BALL_SIZE = 0.005  # m
PAIRS = [
    "left forearm/hand-body",
    "right forearm/hand-body",
    "left upper arm-body",
    "right upper arm-body",
    "hand-hand",
    "forearm-forearm",
    "left arm-legs",
    "right arm-legs",
    "leg-leg",
]

model = ch.robot_model()
data = mujoco.MjData(model)
JOINTS = [model.joint(j + 1).name.replace("_joint", "") for j in range(29)]


def shapes(*names):
    return ch.collision_geoms(model, names)


TRUNK = shapes("torso", "pelvis", "head", "waist")
LEGS = shapes("hip", "knee")
UPPER = {s: shapes(f"{s}_shoulder_yaw", f"{s}_elbow") for s in SIDES}
FORE = {s: shapes(f"{s}_elbow", f"{s}_wrist") for s in SIDES}
HAND = {s: shapes(f"{s}_wrist") for s in SIDES}
LEG = {s: shapes(f"{s}_hip_yaw", f"{s}_knee", f"{s}_ankle") for s in SIDES}


def near(ones, others, far=0.3):
    """Smallest distance (m) between two groups of shapes; below 0 = they press into each other."""
    best = far
    for a in ones:
        for b in others:
            best = min(best, mujoco.mj_geomDistance(model, data, int(a), int(b), far, None))
    return best


def distances():
    left, right = SIDES
    return [
        near(FORE[left], TRUNK),
        near(FORE[right], TRUNK),
        near(UPPER[left], TRUNK),
        near(UPPER[right], TRUNK),
        near(HAND[left], HAND[right]),
        near(FORE[left], FORE[right]),
        near(FORE[left], LEGS),
        near(FORE[right], LEGS),
        near(LEG[left], LEG[right], 0.08),
    ]


def soles():
    """Four contact points of each foot: 2 x 4 x 3."""
    points = []
    for side in SIDES:
        foot = data.body(f"{side}_ankle_roll_link")
        turn = foot.xmat.reshape(3, 3)
        points.append(np.array([foot.xpos + turn @ [x, y, -0.03] for x, y in SOLE]))
    return points


def margin(points, p):
    """How far the point p lies inside the outline of the points (m); no foot down = -1."""
    if len(points) < 3:
        return -1.0
    hull = ConvexHull(points)
    return -(hull.equations[:, :2] @ p + hull.equations[:, 2]).max()


def runs(mask):
    return np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0])).reshape(-1, 2)


def walk_through(q):
    rows, feet, weight = [], [], []
    for i, pose in enumerate(q):
        data.qpos[:] = pose
        mujoco.mj_kinematics(model, data)
        mujoco.mj_comPos(model, data)
        feet.append(soles())
        weight.append(data.subtree_com[0].copy())
        if i % 2 == 0:
            rows.append(distances())
    return np.array(rows) * 1000, np.array(feet), np.array(weight)


def report_contacts(rows):
    times = np.arange(len(rows)) * 2 / FPS
    parts = [f"{name} {rows[:, k].min():.0f} at {times[rows[:, k].argmin()]:.2f}" for k, name in enumerate(PAIRS)]
    print("  smallest distances (mm): " + "; ".join(parts))
    touch = {name: int((rows[:, k] < 0).sum() * 2) for k, name in enumerate(PAIRS) if (rows[:, k] < 0).any()}
    print("  frames with contact (<0 mm):", touch, "; hands closer than 30 mm:", int((rows[:, 4] < 29).sum() * 2))


def report_joints(q):
    speed = np.abs(np.diff(q[:, 7:], axis=0)) * FPS
    top = np.argsort(-speed.max(0))[:6]
    parts = [f"{JOINTS[j]} {speed[:, j].max():.1f} at {speed[:, j].argmax() / FPS:.2f}" for j in top]
    print("  fastest joints (rad/s): " + ", ".join(parts), "; frames over 12:", int((speed > 12).any(1).sum()))
    marked = po.flips(model, q)
    print(
        "  arm jumps (polish.flips):",
        int(marked.sum()),
        "frames",
        [f"{a / FPS:.2f}" for a, _ in runs(marked.any(1))],
    )
    accel = np.abs(np.diff(q[:, 22:], 2, axis=0)) * FPS**2
    jerk = np.abs(np.diff(q[:, 22:], 3, axis=0)) * FPS**3
    print(f"  arm acceleration 99% {np.quantile(accel, 0.99):.0f} rad/s2, jerk 99% {np.quantile(jerk, 0.99):.0f} rad/s3")
    low, high = model.jnt_range[1:].T
    room = np.minimum(q[:, 7:] - low, high - q[:, 7:])
    k = room.min(0).argmin()
    print(
        f"  joint limits: smallest room {np.degrees(room.min()):.1f} deg"
        f" ({JOINTS[k]} at {room[:, k].argmin() / FPS:.2f})"
    )


def report_feet(feet):
    height = feet[..., 2] - BALL_SIZE
    low = height.min(2)
    down = low < 0.006
    parts = []
    for s, side in enumerate(SIDES):
        middle = feet[:, s, :, :2].mean(1)
        step = np.linalg.norm(np.diff(middle, axis=0), axis=1)
        flat = down[:, s] & (height[:, s].max(1) < 0.012)
        both = flat[1:] & flat[:-1]
        fastest = step[both].max() * FPS * 100 if both.any() else 0
        parts.append(f"{side} {step[both].sum() * 100:.1f} cm (max {fastest:.0f} cm/s)")
    print(
        "  feet: slide while flat on the floor " + ", ".join(parts) + f"; both in the air {100 * (~down.any(1)).mean():.1f} %;"
        f" lowest sole {low.min() * 1000:.1f} mm; highest lift L {low[:, 0].max() * 100:.0f} R {low[:, 1].max() * 100:.0f} cm"
    )
    return down


def report_balance(q, feet, down, weight):
    zmp, force, torque = ba.true_zmp(model, q)  # from the full robot model, arm swings included
    weight_in, push_in = np.zeros(len(q)), np.zeros(len(q))
    for i in range(len(q)):
        carry = [feet[i, s][:, :2] for s in range(2) if down[i, s]]
        points = np.vstack(carry) if carry else []
        weight_in[i], push_in[i] = margin(points, weight[i, :2]) * 1000, margin(points, zmp[i]) * 1000
    print(
        f"  centre of mass inside the soles {100 * (weight_in > 0).mean():.1f} %; pushing point (full model) inside"
        f" {100 * (push_in > 0).mean():.1f} %, worst {push_in.min():.0f} mm, 1% {np.quantile(push_in, 0.01):.0f} mm,"
        f" 5% {np.quantile(push_in, 0.05):.0f} mm; upward force {force.min():.2f}..{force.max():.2f} of the weight"
    )
    outside = runs(push_in < -3)
    if len(outside) < 25:
        parts = [f"{a / FPS:.2f}-{(b - 1) / FPS:.2f} ({-push_in[a:b].min():.0f} mm)" for a, b in outside]
        print("  pushing point more than 3 mm outside: " + ", ".join(parts))
    big = np.abs(torque).max(0)
    print("  largest torques (Nm): " + ", ".join(f"{JOINTS[j]} {big[j]:.0f}" for j in np.argsort(-big)[:5]))


for name in sys.argv[1:]:
    q = np.load(name if "/" in name else OUT / f"{name}.npz")["qpos"]
    print(f"== {name}: {len(q)} frames, {len(q) / FPS:.1f} s")
    rows, feet, weight = walk_through(q)
    report_contacts(rows)
    report_joints(q)
    down = report_feet(feet)
    report_balance(q, feet, down, weight)
