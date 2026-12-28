"""polish.py of the dance tools, the same cost, but built on several processes at once and with more contact pairs:
the upper arms against chest and pelvis, and the forearms and hands against the knees (this dance lifts them)."""

from multiprocessing import Pool

import choreograph as ch
import numpy as np
import polish as po
from scipy import sparse
from scipy.ndimage import gaussian_filter1d
from scipy.sparse.linalg import spsolve
from scipy.spatial.transform import Rotation

WORKERS = 12
UPPER_GAP = 0.004  # m, upper arm to the chest: it hangs right beside it
SPEED = 10.5  # rad/s, joints faster than this are slowed down (1 rad/s more costs as much as a hand 5 cm off)
_old_pairs = po.pair_list
_bodies = None


def pair_list(model, gap):
    pairs = _old_pairs(model, gap)
    trunk = ch.collision_geoms(model, ("torso", "pelvis"))
    knees = ch.collision_geoms(model, ("knee",))
    for s in ("left", "right"):
        upper = ch.collision_geoms(model, (f"{s}_shoulder_yaw", f"{s}_shoulder_roll"))
        fore = ch.collision_geoms(model, (f"{s}_elbow", f"{s}_wrist"))
        pairs += [(a, b, UPPER_GAP) for a in ch.collision_geoms(model, (f"{s}_shoulder_yaw",)) for b in trunk]
        pairs += [(a, b, gap) for a in fore for b in knees]
        assert upper
    return pairs


po.pair_list = pair_list


def _ready(gap):
    global _bodies
    _bodies = po.Bodies(ch.robot_model(), gap)


def _build(job):
    """Least squares blocks of some frames (the loop of polish.polish)."""
    q, start, goals, elbows, trust, turns, push, settings = job
    bodies, model = _bodies, _bodies.model
    n, reach, loose = po.N, settings["place"], settings["loose"]
    low, high = model.jnt_range[po.DOF - 5 :].T
    blocks, side, nearest = np.zeros((len(q), n, n)), np.zeros((len(q), n)), np.inf
    for i in range(len(q)):
        bodies.pose(q[i])
        rows, miss = [np.eye(n) / loose], [(q[i, po.ARM :] - start[i]) / loose]
        for s, ((place, turn), (to, facing), wrist) in enumerate(zip(bodies.hands(), goals[i], bodies.wrists)):
            move, spin = bodies.jacobian(wrist)
            part, scale = trust[i, s], turns[i, s]
            rows += [part * move / reach, part * spin / scale]
            miss += [part * (place - to) / reach]
            miss += [part * Rotation.from_matrix(turn @ facing.T).as_rotvec() / scale]
        for s, (to, weight) in enumerate(elbows[i]):
            weight = weight * trust[i, s]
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
            over = np.maximum(sign * (q[i, po.ARM :] - limit), 0)
            rows.append(np.diag((over > 0) / 0.02))
            miss.append(sign * over / 0.02)
        rows, miss = np.vstack(rows), np.concatenate(miss)
        blocks[i] = rows.T @ rows + settings["damping"] * np.eye(n)
        side[i] = rows.T @ miss
    return blocks, side, nearest


def turn_slack(goals, normal, quick=9.0):
    """How far the palm may be off (rad) per frame and side: normal, more while it has to turn very fast (rad/s)."""
    out = np.zeros((len(goals), 2))
    for s in range(2):
        turn = Rotation.from_matrix([g[s][1] for g in goals])
        rate = np.r_[0, (turn[1:] * turn[:-1].inv()).magnitude()] * ch.FPS
        out[:, s] = normal * np.sqrt(1 + (gaussian_filter1d(rate, 1.5) / quick) ** 2)
    return out


def polish(model, q, args, goals, quiet=False):
    """Same as polish.polish; goals and args.elbows are needed for every frame."""
    count, n = len(q), po.N
    trust = getattr(args, "trust", None)
    trust = np.ones((count, 2)) if trust is None else trust
    low, high = model.jnt_range[po.DOF - 5 :].T
    start, q = q[:, po.ARM :].copy(), q.copy()
    accel = po.differences(count, 2) * (ch.FPS**2 / args.accel)
    jerk = po.differences(count, 3) * (ch.FPS**3 / args.jerk)
    calm = (accel.T @ accel + jerk.T @ jerk).tocsr()
    speed = po.differences(count, 1) * ch.FPS
    settings = dict(place=args.place, loose=args.loose, damping=args.damping)
    turns = turn_slack(goals, np.radians(getattr(args, "turn", 7.0)))
    cuts = np.linspace(0, count, WORKERS + 1).astype(int)
    with Pool(WORKERS, initializer=_ready, initargs=(args.gap,)) as pool:
        for step in range(args.steps):
            push = min(1.0, (step + 1) / (0.6 * args.steps))
            jobs = [(q[a:b], start[a:b], goals[a:b], args.elbows[a:b], trust[a:b], turns[a:b], push, settings) for a, b in zip(cuts, cuts[1:])]
            parts = pool.map(_build, jobs, chunksize=1)
            blocks, side = np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts])
            arms = q[:, po.ARM :].ravel()
            grid = sparse.bsr_matrix((blocks, np.arange(count), np.arange(count + 1)), shape=(count * n, count * n))
            over = speed @ arms
            over -= np.clip(over, -SPEED, SPEED)
            brake = sparse.diags((over != 0).astype(float)) @ speed
            pull = calm + brake.T @ brake
            change = -spsolve((grid + pull).tocsc(), side.ravel() + calm @ arms + speed.T @ over)
            change = np.clip(change, -0.1, 0.1).reshape(count, n)
            q[:, po.ARM :] = np.clip(q[:, po.ARM :] + change, low + 0.01, high - 0.01)
            if not quiet and (step % 20 == 19 or step == args.steps - 1):
                near = min(p[2] for p in parts)
                print(f"step {step + 1}: largest change {np.abs(change).max():.3f} rad, gap missed by {max(0, -near) * 1000:.0f} mm", flush=True)
            if step > 0.7 * args.steps and np.abs(change).max() < 0.0015:
                break
    return q


def racing(q, limit=14.0):
    """Frames (per arm) where a joint is still much too fast: the arm changes to another solution there."""
    found = np.zeros((len(q), 2), bool)
    for s in range(2):
        arm = q[:, po.ARM + 7 * s : po.ARM + 7 * s + 7]
        found[1:, s] = np.abs(np.diff(arm, axis=0)).max(1) * ch.FPS > limit
    return found


def polish_calm(model, q, args, goals, rounds=3, stages=None):
    """polish(); only where an arm still changes its solution the hand may leave its path for a moment."""
    new = polish(model, q, args, goals)
    found = racing(new)
    for k in range(rounds):
        if not found.any():
            break
        start, args.trust = po.bridge(q, found)
        new = polish(model, start, args, goals)
        more = racing(new)
        print(f"round {k + 2}: {int(more.sum())} frames with a jump left", flush=True)
        found |= more
        if not more.any():
            break
    speed = np.abs(np.diff(new[:, po.ARM :], axis=0)) * ch.FPS
    print("fastest arm joints", speed.max(0).round(1), "rad/s; quick frames by polish.flips:", int(po.flips(model, new).sum()), flush=True)
    return new
