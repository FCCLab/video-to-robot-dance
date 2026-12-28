"""Real dance motion -> smooth and collision-free: the whole dance is optimised at once.

  python polish.py huongly_g1_tay [--sound dance.mp4] [--beside skeleton.mp4]

Keeps the dancer's hand path and palm direction (from retarget_gmr.py) as close as possible while every arm part stays
a safe distance from the body and from the other arm, and no joint jerks. Legs, hips and waist are only smoothed.
Writes out/skeleton/<name>_polished.npz / _60hz.csv / .mp4.
"""

import argparse
from pathlib import Path

import choreograph as ch
import mujoco
import numpy as np
from scipy import sparse
from scipy.interpolate import make_interp_spline
from scipy.ndimage import gaussian_filter1d
from scipy.sparse.linalg import spsolve
from scipy.spatial.transform import Rotation

ARM = 22  # first arm joint in qpos
DOF = ARM - 1  # and in qvel
N = 14


def resample(saved, blur):
    """30 Hz -> 60 Hz, lightly smoothed (blur in seconds)."""
    q, fps = saved["qpos"].copy(), int(saved["fps"])
    flips = np.cumprod(np.r_[1, np.where((q[1:, 3:7] * q[:-1, 3:7]).sum(1) < 0, -1, 1)])
    q[:, 3:7] *= flips[:, None]
    q = gaussian_filter1d(q, blur * fps, axis=0)
    at = np.arange(round(len(q) * ch.FPS / fps)) / ch.FPS
    q = make_interp_spline(np.arange(len(q)) / fps, q, k=3)(np.minimum(at, (len(q) - 1) / fps))
    q[:, 3:7] /= np.linalg.norm(q[:, 3:7], axis=1, keepdims=True)
    return q


def pair_list(model, gap):
    """(geom, geom, gap) for everything an arm can hit."""
    trunk = ch.collision_geoms(model, ("torso", "pelvis", "hip"))
    fore, hand, upper = {}, {}, {}
    for s in ("left", "right"):
        fore[s] = ch.collision_geoms(model, (f"{s}_elbow", f"{s}_wrist"))
        hand[s] = ch.collision_geoms(model, (f"{s}_wrist_pitch", f"{s}_wrist_yaw"))
        upper[s] = ch.collision_geoms(model, (f"{s}_shoulder_yaw",))
    pairs = [(a, b, gap) for s in fore for a in fore[s] for b in trunk]
    pairs += [(a, b, gap) for a in fore["left"] for b in fore["right"]]
    pairs += [(a, b, gap) for a in fore["left"] for b in upper["right"]]
    pairs += [(a, b, gap) for a in fore["right"] for b in upper["left"]]
    pairs += [(a, b, gap / 2) for s in hand for a in hand[s] for b in upper[s]]
    return pairs


class Bodies:
    def __init__(self, model, gap):
        self.model, self.data = model, mujoco.MjData(model)
        self.wrists = [model.body(f"{s}_wrist_yaw_link").id for s in ("left", "right")]
        self.elbows = [model.body(f"{s}_elbow_link").id for s in ("left", "right")]
        pairs = pair_list(model, gap)
        self.a, self.b = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])
        self.gap = np.array([p[2] for p in pairs])
        self.reach = model.geom_rbound[self.a] + model.geom_rbound[self.b]

    def pose(self, q):
        self.data.qpos[:] = q
        mujoco.mj_kinematics(self.model, self.data)
        mujoco.mj_comPos(self.model, self.data)

    def hands(self):
        return [(self.data.xpos[w].copy(), self.data.xmat[w].reshape(3, 3).copy()) for w in self.wrists]

    def jacobian(self, body, point=None):
        move, turn = np.zeros((3, self.model.nv)), np.zeros((3, self.model.nv))
        mujoco.mj_jac(self.model, self.data, move, turn, self.data.xpos[body] if point is None else point, body)
        return move[:, DOF:], turn[:, DOF:]

    def close(self, extra=0.02):
        """Pairs nearer than their gap (+ extra): distance and how each arm joint changes it."""
        apart = np.linalg.norm(self.data.geom_xpos[self.a] - self.data.geom_xpos[self.b], axis=1)
        ends = np.zeros(6)
        for k in np.flatnonzero(apart - self.reach < self.gap + extra):
            a, b = int(self.a[k]), int(self.b[k])
            far = self.gap[k] + extra
            distance = mujoco.mj_geomDistance(self.model, self.data, a, b, far, ends)
            if distance >= far or abs(distance) < 1e-6:
                continue
            way = (ends[3:] - ends[:3]) / distance
            body_a, body_b = self.model.geom_bodyid[a], self.model.geom_bodyid[b]
            slope = way @ (self.jacobian(body_b, ends[3:])[0] - self.jacobian(body_a, ends[:3])[0])
            yield k, distance, slope


def differences(count, order):
    d = sparse.identity(count, format="csr")
    for _ in range(order):
        d = d[1:] - d[:-1]
    return sparse.kron(d, sparse.identity(N), format="csr")


def flips(model, q, limit=9.0):
    """Per frame and arm: True where the joints race although the hand does not (the arm jumps to another solution)."""
    bodies, hands = Bodies(model, 0.03), []
    for pose in q:
        bodies.pose(pose)
        hands.append(bodies.hands())
    found = np.zeros((len(q), 2), bool)
    for s in range(2):
        joints = np.linalg.norm(np.diff(q[:, ARM + 7 * s : ARM + 7 * s + 7], axis=0), axis=1) * ch.FPS
        move = np.linalg.norm(np.diff([h[s][0] for h in hands], axis=0), axis=1) * ch.FPS
        turn = np.array([Rotation.from_matrix(b[s][1] @ a[s][1].T).magnitude() for a, b in zip(hands, hands[1:])]) * ch.FPS
        found[1:, s] = ((joints > limit) & (joints > 1.3 * (1 + move / 0.25 + turn))) | (joints > 2.2 * limit)
    return found


def bridge(q, found, reach=0.15):
    """Lead the joints calmly over the flips. Returns the new q and how much the hand goals count there (0.05..1)."""
    q, trust = q.copy(), np.ones((len(q), 2))
    wide = round(reach * ch.FPS)
    for s in range(2):
        mask = np.convolve(found[:, s], np.ones(2 * wide + 1), "same") > 0.5
        edges = np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0])).reshape(-1, 2)
        for a, b in edges:
            a, b = max(a - 1, 0), min(b, len(q) - 1)
            u = np.linspace(0, 1, b - a + 1)[:, None]
            arm = slice(ARM + 7 * s, ARM + 7 * s + 7)
            q[a : b + 1, arm] = q[a, arm] + (q[b, arm] - q[a, arm]) * (3 * u**2 - 2 * u**3)
            print(f"{('left', 'right')[s]} arm: solution jump bridged at {a / ch.FPS:.2f}-{b / ch.FPS:.2f} s")
        trust[:, s] = np.clip(gaussian_filter1d(1 - 0.95 * mask, 0.04 * ch.FPS), 0.05, 1)
    return q, trust


def polish_calm(model, q, args, goals=None, rounds=3):
    """polish(), and wherever an arm still jumps to another solution the hand may leave its path for a moment."""
    if goals is None:
        bodies, goals = Bodies(model, args.gap), []
        for pose in q:
            bodies.pose(pose)
            goals.append(bodies.hands())
    found = flips(model, q)
    for k in range(rounds):
        start, args.trust = bridge(q, found)
        new, _ = polish(model, start, args, goals)
        more = flips(model, new)
        print(f"round {k + 1}: {int(more.sum())} frames with a jump left")
        if not more.any():
            break
        found |= more
    return new, goals


def polish(model, q, args, goals=None):
    """goals: per frame the wanted (position, rotation) of both wrists; default = where they are in q."""
    trust = getattr(args, "trust", None)  # per frame and side: how much the hand goal counts
    bodies, count = Bodies(model, args.gap), len(q)
    if goals is None:
        goals = []
        for pose in q:
            bodies.pose(pose)
            goals.append(bodies.hands())
    elbows = getattr(args, "elbows", None)  # per frame and side: (position, weight 0..1)
    reach, loose = getattr(args, "place", 0.04), getattr(args, "loose", 0.6)
    low, high = model.jnt_range[DOF - 5 :].T
    start = q[:, ARM:].copy()
    accel = differences(count, 2) * (ch.FPS**2 / args.accel)
    jerk = differences(count, 3) * (ch.FPS**3 / args.jerk)
    calm = (accel.T @ accel + jerk.T @ jerk).tocsr()
    q = q.copy()
    for step in range(args.steps):
        push = min(1.0, (step + 1) / (0.6 * args.steps))  # contacts are pushed apart step by step
        blocks, side, nearest = [], np.zeros((count, N)), np.inf
        for i in range(count):
            bodies.pose(q[i])
            rows, miss = [np.eye(N) / loose], [(q[i, ARM:] - start[i]) / loose]
            for s, ((place, turn), (to, facing), wrist) in enumerate(zip(bodies.hands(), goals[i], bodies.wrists)):
                move, spin = bodies.jacobian(wrist)
                part = 1.0 if trust is None else trust[i, s]
                rows += [part * move / reach, part * spin / np.radians(7)]
                miss += [part * (place - to) / reach]
                miss += [part * Rotation.from_matrix(turn @ facing.T).as_rotvec() / np.radians(7)]
            for s, (to, weight) in enumerate(elbows[i] if elbows else ()):  # where the elbow should be
                weight = weight if trust is None else weight * trust[i, s]
                if weight > 0:
                    body = bodies.elbows[s]
                    rows.append(bodies.jacobian(body)[0] * weight / reach)
                    miss.append((bodies.data.xpos[body] - to) * weight / reach)
            for k, distance, slope in bodies.close():
                nearest = min(nearest, distance - bodies.gap[k])
                if distance < bodies.gap[k] + 0.002:
                    weight = push / 0.0015
                    rows.append(slope[None] * weight)
                    miss.append([(distance - bodies.gap[k] - 0.002) * weight])
            for limit, sign in ((low + 0.05, -1), (high - 0.05, 1)):
                over = np.maximum(sign * (q[i, ARM:] - limit), 0)
                rows.append(np.diag((over > 0) / 0.02))
                miss.append(sign * over / 0.02)
            rows, miss = np.vstack(rows), np.concatenate(miss)
            blocks.append(rows.T @ rows + args.damping * np.eye(N))
            side[i] = rows.T @ miss
        arms = q[:, ARM:].ravel()
        change = -spsolve((sparse.block_diag(blocks) + calm).tocsc(), side.ravel() + calm @ arms)
        change = np.clip(change, -0.1, 0.1).reshape(count, N)
        q[:, ARM:] = np.clip(q[:, ARM:] + change, low + 0.01, high - 0.01)
        if step % 5 == 4 or step == args.steps - 1:
            print(f"step {step + 1}: largest change {np.abs(change).max():.3f} rad, gap missed by {max(0, -nearest) * 1000:.0f} mm")
    return q, goals


def check(model, q, goals, gap):
    bodies = Bodies(model, gap)
    place, turn, near = [], [], []
    for i, pose in enumerate(q):
        bodies.pose(pose)
        for (p, r), (to, facing) in zip(bodies.hands(), goals[i]):
            place.append(np.linalg.norm(p - to) * 100)
            turn.append(np.degrees(Rotation.from_matrix(r @ facing.T).magnitude()))
        found = min(((d, k) for k, d, _ in bodies.close()), default=(9, 0))
        near.append(found)
    names = [model.body(b).name.replace("_link", "") for b in model.geom_bodyid]
    print(f"hand path changed: median {np.median(place):.1f} cm, 95% {np.percentile(place, 95):.1f} cm; palm turned: median {np.median(turn):.0f} deg, 95% {np.percentile(turn, 95):.0f} deg")
    i = int(np.argmin([d for d, _ in near]))
    d, k = near[i]
    print(f"smallest distance {d * 1000:.0f} mm at {i / ch.FPS:.1f} s ({names[bodies.a[k]]} - {names[bodies.b[k]]})")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--sound", type=Path)
    parser.add_argument("--beside", type=Path)
    parser.add_argument("--blur", type=float, default=0.025, help="s, smoothing of the input")
    parser.add_argument("--gap", type=float, default=0.03, help="m, kept between arms and body")
    parser.add_argument("--accel", type=float, default=120.0, help="rad/s2, smaller = calmer")
    parser.add_argument("--jerk", type=float, default=3000.0, help="rad/s3, smaller = softer")
    parser.add_argument("--steps", type=int, default=60)
    parser.add_argument("--damping", type=float, default=60.0, help="larger = smaller, steadier steps")
    parser.add_argument("--calm", action="store_true", help="loosen the hand path where an arm jumps to another solution")
    parser.add_argument("--name", dest="target", help="default <name>_polished")
    args = parser.parse_args()
    model = ch.robot_model()
    q = resample(np.load(ch.OUT / f"{args.name}.npz"), args.blur)
    q, goals = (polish_calm if args.calm else polish)(model, q, args)
    check(model, q, goals, args.gap)
    ch.report(model, q)
    target = ch.OUT / (args.target or f"{args.name}_polished")
    np.savez(f"{target}.npz", qpos=q, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
    ch.video(model, q, Path(f"{target}.mp4"), args.sound, args.beside)


if __name__ == "__main__":
    main()
