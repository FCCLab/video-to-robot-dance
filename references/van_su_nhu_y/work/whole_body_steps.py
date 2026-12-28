"""Dance with the whole body and real steps. A copy of whole_body.py that adds what the dance "Van su nhu y be gai" needs:

  * feet that step (plan `feet`), the legs follow exactly
  * one line of keys per part of the body (height, lean, hips, chest turn ...), each at the dancer's own turning points
  * the hips move a little where the estimated support point would leave the soles
  * arm places are absolute (from the middle of the shoulders), not a correction of the old dance
  * the upper arms are kept off the chest too

  python whole_body_steps.py van_su_nhu_y_be_gai_g1_v8 --body than.yaml --arms tay.yaml \
      --name van_su_nhu_y_be_gai_g1_v9 [--sound music.wav] [--only body] [--from 8.2 --to 12.5]
"""

import argparse
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
DANCE = Path("../../../scripts")
sys.path[:0] = [str(HERE), str(DANCE)]

import choreograph as ch  # noqa: E402
import legs as lg  # noqa: E402
import numpy as np  # noqa: E402
import polish as po  # noqa: E402
import yaml  # noqa: E402
from scipy import sparse  # noqa: E402
from scipy.interpolate import PchipInterpolator  # noqa: E402
from scipy.ndimage import gaussian_filter1d, maximum_filter1d  # noqa: E402
from scipy.sparse.linalg import spsolve  # noqa: E402
from scipy.spatial.transform import Rotation, Slerp  # noqa: E402

WAIST = slice(po.ARM - 3, po.ARM)
WAIST_LIMIT = np.radians([88, 29, 29])
WORKERS = 20
CHANNELS = ("side", "forward", "drop", "hip_line", "lean", "yaw", "bend")


# ---------------------------------------------------------------- body


def body_tracks(plan, times):
    """One smooth curve per channel of the body plan."""
    tracks = {}
    for name in CHANNELS:
        keys = plan[name]
        at = np.array(sorted(keys), float)
        curve = PchipInterpolator(at, [keys[k] for k in sorted(keys)])(np.clip(times, at[0], at[-1]))
        tracks[name] = gaussian_filter1d(curve, plan.get("blur", 0.03) * ch.FPS, mode="nearest")
    return tracks


def turns(tracks, plan):
    """World rotation of the hips and of the chest. Lean and bend are measured in the picture (world), not in the chest."""
    share, tip = plan.get("hip_share", 0.3), plan.get("hip_bend", 0.25)
    yaw, bend = tracks["yaw"], tracks["bend"]
    hips = Rotation.from_euler("ZYX", np.c_[share * yaw, tip * bend, tracks["hip_line"]], degrees=True)
    up = np.c_[np.tan(np.radians(bend)), np.tan(np.radians(tracks["lean"])), np.ones(len(yaw))]
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    axis = np.cross([0.0, 0.0, 1.0], up)
    length = np.linalg.norm(axis, axis=1, keepdims=True)
    tilt = Rotation.from_rotvec(axis / np.maximum(length, 1e-9) * np.arcsin(np.clip(length, 0, 1)))
    chest = tilt * Rotation.from_euler("z", yaw, degrees=True)
    waist = (hips.inv() * chest).as_euler("ZXY")  # order of the waist joints
    over = np.abs(waist) > WAIST_LIMIT
    if over.any():
        print("waist limit reached at", sorted({round(i / ch.FPS, 1) for i in np.flatnonzero(over.any(1))}))
    return hips, np.clip(waist, -WAIST_LIMIT, WAIST_LIMIT)


def set_legs(model, dance, tracks, hips, waist, paths, shift, extra):
    """Whole poses: hips and waist of the plan, exact leg angles. Returns poses, centre of mass, miss of the feet (m)."""
    solver, poses, com, missed = lg.Legs(model), [], [], []
    pose = ch.Solver(model).natural.copy()
    rest = pose.copy()
    for i in range(len(dance)):
        bend = tracks["bend"][i]
        pose[:3] = [0.01 + tracks["forward"][i] - 0.002 * bend + shift[i, 0], tracks["side"][i] + shift[i, 1], 0]
        pose[2] = ch.STAND - tracks["drop"][i] - extra[i]
        pose[3:7] = hips[i].as_quat(scalar_first=True)
        pose[WAIST], pose[po.ARM :] = waist[i], dance[i, po.ARM :]
        goals = [(paths[s]["place"][i], paths[s]["turn"][i].as_matrix(), paths[s]["rests"][i]) for s, _ in lg.SIDES]
        start = pose.copy()
        pose, miss = solver.solve(start, goals)
        centre = solver.com
        if miss > 0.001 or pose[[10, 16]].min() < 0.05:  # stuck with a straight or backward knee: again from bent legs
            start[lg.LEG] = rest[lg.LEG]
            start[[10, 16]] = 0.8
            again, less = solver.solve(start, goals, rounds=60)
            if less < miss or pose[[10, 16]].min() < 0.05 <= again[[10, 16]].min():
                pose, miss, centre = again, less, solver.com
        poses.append(pose.copy())
        com.append(centre)
        missed.append(miss)
    return np.array(poses), np.array(com), np.array(missed)


def move_body(model, dance, plan, rounds=4, balance=True):
    """The dance with feet, hips, legs and waist of the plan. The arms are only carried along."""
    times = np.arange(len(dance)) / ch.FPS
    tracks = body_tracks(plan, times)
    hips, waist = turns(tracks, plan)
    paths = lg.foot_paths(plan["feet"], times)
    margin = plan.get("margin", 0.01)
    areas = [lg.hull(lg.ground_points(paths, i), margin) for i in range(len(times))]
    shift, extra = np.zeros((len(times), 2)), np.zeros(len(times))
    for k in range(rounds):
        poses, com, missed = set_legs(model, dance, tracks, hips, waist, paths, shift, extra)
        knees = poses[:, [10, 16]].min(1)
        need = np.where((missed > 0.0015) | (knees < 0.16), 0.004 + np.minimum(3 * missed, 0.03), 0)
        if k < rounds - 1:
            extra = extra + lg.low_enough(need)
            if balance:
                shift = lg.balance_shift(com, areas, shift)
    point, _ = lg.support_point(com)
    out = np.array([max(0.0, (a @ p - b).max() - margin) for p, (a, b) in zip(point, areas)])
    print(
        f"feet missed: largest {1000 * missed.max():.1f} mm at {missed.argmax() / ch.FPS:.2f} s; least knee bend {np.degrees(knees.min()):.0f} deg"
    )
    print(f"hips lowered for leg length: up to {1000 * extra.max():.0f} mm at {extra.argmax() / ch.FPS:.2f} s")
    print(
        f"hips moved for balance: up to {100 * np.abs(shift).max(0).round(3)} cm (forward, side) at {np.abs(shift).argmax(0) / ch.FPS} s"
    )
    print(
        f"support point outside the soles: {100 * (out > 0.001).mean():.1f}% of the time, up to {100 * out.max():.1f} cm at {out.argmax() / ch.FPS:.2f} s"
    )
    return poses


# ---------------------------------------------------------------- arms


HAND_TO_BODY = 0.010  # visible hand against head, chest, hips and its own upper arm


def rubber_hand(model, side):
    """The hand one sees. In the collision model only a capsule stands for it: thumb and fingers stick out of that."""
    return [g for g in range(model.ngeom) if model.body(model.geom_bodyid[g]).name == f"{side}_rubber_hand"]


def pair_list(model, gap):
    """polish.pair_list, and what it does not know: the upper arms against the chest, and the visible hands (convex hulls)
    against the other hand and forearm (gap) and against the body."""
    pairs = plain_pairs(model, gap)
    trunk = ch.collision_geoms(model, ("torso", "pelvis"))
    whole = ch.collision_geoms(model, ("torso", "pelvis", "hip"))
    hands = {side: rubber_hand(model, side) for side, _ in lg.SIDES}
    pairs += [(a, b, gap) for a in hands["left"] for b in hands["right"]]
    for side, other in (("left", "right"), ("right", "left")):
        upper = ch.collision_geoms(model, (f"{side}_shoulder_yaw", f"{side}_shoulder_roll"))
        pairs += [(a, b, 0.003) for a in upper for b in trunk]
        fore = ch.collision_geoms(model, (f"{other}_elbow", f"{other}_wrist"))
        pairs += [(a, b, gap) for a in hands[side] for b in fore]
        pairs += [(a, b, HAND_TO_BODY) for a in hands[side] for b in whole]
        pairs += [(a, b, HAND_TO_BODY) for a in hands[side] for b in ch.collision_geoms(model, (f"{side}_shoulder_yaw",))]
    return pairs


plain_pairs, po.pair_list = po.pair_list, pair_list


def rows_of(keys, side, entry):
    """Times and values of one entry (0 place, 1 fingers + palm, 3 elbow) of one arm, without the empty ones."""
    times, values = [], []
    for k in sorted(keys):
        row = keys[k].get(side) or keys[k].get("both")
        if not row or len(row) <= entry or row[entry] is None:
            continue
        times.append(float(k))
        values.append((row[1], row[2]) if entry == 1 else row[entry])
    return np.array(times), values


def possible_elbow(root, wrist, elbow, upper=0.185, fore=0.184):
    """The wanted elbow, moved to the nearest place that both arm lengths allow (a circle around the line shoulder - wrist),
    and how much it counts (little when the arm is nearly straight)."""
    line = wrist - root
    length = np.linalg.norm(line, axis=1, keepdims=True)
    axis = line / length
    length = np.minimum(length, upper + fore - 0.0005)
    along = (upper**2 - fore**2 + length**2) / (2 * length)
    centre = root + along * axis
    away = np.sqrt(np.maximum(upper**2 - along**2, 0))  # radius of the circle: 0 = straight arm
    side = elbow - centre
    side -= (side * axis).sum(1, keepdims=True) * axis
    # a nearly straight arm says little about where its elbow points: there the neighbours decide, so it does not spin
    side = gaussian_filter1d(side * away, 4.0, axis=0, mode="nearest")
    side -= (side * axis).sum(1, keepdims=True) * axis
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-6)
    return centre + away * side, np.clip(away[:, 0] / 0.06, 0.3, 1.0)


def arm_goals(model, poses, plan):
    """Per frame: wanted place and rotation of both wrists, and place and weight of both elbows."""
    times = np.arange(len(poses)) / ch.FPS
    bodies, middle, roots = po.Bodies(model, 0.03), [], []
    for pose in poses:
        bodies.pose(pose)
        ends = [bodies.data.body(f"{s}_shoulder_pitch_link").xpos for s, _ in lg.SIDES]
        middle.append((ends[0] + ends[1]) / 2)
        roots.append([bodies.data.body(f"{s}_shoulder_roll_link").xpos.copy() for s, _ in lg.SIDES])
    middle, roots = np.array(middle), np.array(roots)
    wide, soft = plan.get("flow", 0.03) * ch.FPS, plan.get("flow_turn", 0.025) * ch.FPS
    wrists, elbows = [], []
    for k, (side, sign) in enumerate(lg.SIDES):
        flip = np.array([1, sign, 1])
        tracks = []
        for entry in (0, 3):
            at, values = rows_of(plan["keys"], side, entry)
            path = PchipInterpolator(at, np.array(values, float) * flip)(np.clip(times, at[0], at[-1]))
            tracks.append(gaussian_filter1d(path, wide, axis=0, mode="nearest") + middle)
        tracks[1], counts = possible_elbow(roots[:, k], tracks[0], tracks[1])
        at, values = rows_of(plan["keys"], side, 1)
        at = at - plan.get("lead_turn", 0.0)
        spins = Rotation.concatenate([ch.hand_rotation({"fingers": f, "palm": p}, side) for f, p in values])
        spins = spins * Rotation.from_euler("z", sign * plan.get("curl", 0.0), degrees=True)  # bent rubber fingers
        inside = np.clip(times, at[0], at[-1])
        part = np.clip(np.searchsorted(at, inside, side="right") - 1, 0, len(at) - 2)
        width = at[part + 1] - at[part]
        u = (inside - at[part]) / width
        frames = Slerp(at, spins)(at[part] + width * u * u * (3 - 2 * u)).as_matrix()
        frames = gaussian_filter1d(frames, soft, axis=0, mode="nearest")
        left, _, right = np.linalg.svd(frames)
        left[:, :, 2] *= np.linalg.det(left @ right)[:, None]
        wrists.append(list(zip(tracks[0], left @ right)))
        elbows.append([(place, plan.get("elbow_weight", 0.5) * count) for place, count in zip(tracks[1], counts)])
    return list(zip(*wrists)), list(zip(*elbows))


def turn_room(goals, fast=15.0):
    """How loosely the direction of a hand counts, per frame and arm (1 = exactly): in a quick flip only both ends matter."""
    room = np.ones((len(goals), 2))
    for s in range(2):
        turns = Rotation.from_matrix(np.array([g[s][1] for g in goals]))
        rate = (turns[1:] * turns[:-1].inv()).magnitude() * ch.FPS
        room[:, s] = 1 + 2.5 * (gaussian_filter1d(np.r_[rate[:1], rate], 1.0) / fast) ** 2
    return np.minimum(room, 6.0)


def flips(model, q, limit=9.0, far=0.06):
    """Where an arm jumps to another solution: its joints race, the hand does not ask for it, and the elbow is not where the plan
    wants it. (polish.flips also counts a forearm that swings down below a hand that keeps its direction: here that is real.)"""
    bodies, hands, elbows = po.Bodies(model, 0.03), [], []
    for pose in q:
        bodies.pose(pose)
        hands.append(bodies.hands())
        elbows.append([bodies.data.xpos[e].copy() for e in bodies.elbows])
    found = np.zeros((len(q), 2), bool)
    for s in range(2):
        off = [np.linalg.norm(now[s] - want[s][0]) for now, want in zip(elbows, WANTED)]
        off = maximum_filter1d(np.array(off), 7) > far if off else np.ones(len(q), bool)
        joints = np.linalg.norm(np.diff(q[:, po.ARM + 7 * s : po.ARM + 7 * s + 7], axis=0), axis=1) * ch.FPS
        move = np.linalg.norm(np.diff([h[s][0] for h in hands], axis=0), axis=1) * ch.FPS
        frames = Rotation.from_matrix(np.array([h[s][1] for h in hands]))
        turn = (frames[1:] * frames[:-1].inv()).magnitude() * ch.FPS
        found[1:, s] = (joints > limit) & (joints > 1.3 * (1 + move / 0.25 + turn)) & off[1:]
    return found


po.flips = flips


def part_rows(job):
    """Normal equations of some frames (runs in a worker; the big inputs come with the fork)."""
    first, arms, push = job
    model, base, start, goals, elbows, trust, args = SHARED
    bodies = SHARED_BODIES.setdefault("bodies", None) or SHARED_BODIES.__setitem__("bodies", po.Bodies(model, args.gap))
    bodies = SHARED_BODIES["bodies"]
    reach, loose = args.place, args.loose
    low, high = model.jnt_range[po.DOF - 5 :].T
    blocks, sides, nearest = [], [], np.inf
    for k, angles in enumerate(arms):
        i = first + k
        pose = base[i].copy()
        pose[po.ARM :] = angles
        bodies.pose(pose)
        rows, miss = [np.eye(po.N) / loose], [(angles - start[i]) / loose]
        for s, ((place, turn), (to, facing), wrist) in enumerate(zip(bodies.hands(), goals[i], bodies.wrists)):
            move, spin = bodies.jacobian(wrist)
            part = 1.0 if trust is None else trust[i, s]
            wrist_turn = np.radians(args.turn * args.room[i, s])
            rows += [part * move / reach, part * spin / wrist_turn]
            miss += [part * (place - to) / reach]
            miss += [part * Rotation.from_matrix(turn @ facing.T).as_rotvec() / wrist_turn]
        for s, (to, weight) in enumerate(elbows[i] if elbows else ()):
            weight = weight if trust is None else weight * trust[i, s]
            if weight > 0:
                body = bodies.elbows[s]
                rows.append(bodies.jacobian(body)[0] * weight / reach)
                miss.append((bodies.data.xpos[body] - to) * weight / reach)
        for pair, distance, slope in bodies.close():
            nearest = min(nearest, distance - bodies.gap[pair])
            if distance < bodies.gap[pair] + 0.002:
                weight = push / 0.0015
                rows.append(slope[None] * weight)
                miss.append([(distance - bodies.gap[pair] - 0.002) * weight])
        for limit, sign in ((low + 0.05, -1), (high - 0.05, 1)):
            over = np.maximum(sign * (angles - limit), 0)
            rows.append(np.diag((over > 0) / 0.02))
            miss.append(sign * over / 0.02)
        rows, miss = np.vstack(rows), np.concatenate(miss)
        blocks.append(rows.T @ rows + args.damping * np.eye(po.N))
        sides.append(rows.T @ miss)
    return np.array(blocks), np.array(sides), nearest


SHARED, SHARED_BODIES = None, {}
WANTED = []  # per frame the wanted elbows (place, weight), for flips()


def polish(model, q, args, goals=None):
    """polish.polish, same sums, but the frames are shared out over many processes (and too fast joints are slowed)."""
    global SHARED
    count = len(q)
    if goals is None:
        bodies, goals = po.Bodies(model, args.gap), []
        for pose in q:
            bodies.pose(pose)
            goals.append(bodies.hands())
    low, high = model.jnt_range[po.DOF - 5 :].T
    accel = po.differences(count, 2) * (ch.FPS**2 / args.accel)
    jerk = po.differences(count, 3) * (ch.FPS**3 / args.jerk)
    speed = po.differences(count, 1) * ch.FPS
    calm = (accel.T @ accel + jerk.T @ jerk).tocsr()
    q = q.copy()
    SHARED = (model, q.copy(), q[:, po.ARM :].copy(), goals, getattr(args, "elbows", None), getattr(args, "trust", None), args)
    SHARED_BODIES.clear()
    edges = np.linspace(0, count, min(3 * WORKERS, count // 10 + 1) + 1).astype(int)
    slow = np.zeros((count - 1) * po.N)
    with Pool(WORKERS) as pool:
        for step in range(args.steps):
            push = min(1.0, (step + 1) / (0.6 * args.steps))
            jobs = [(a, q[a:b, po.ARM :], push) for a, b in zip(edges, edges[1:])]
            blocks, sides, nearest = zip(*pool.map(part_rows, jobs, chunksize=1))
            arms = q[:, po.ARM :].ravel()
            rates = speed @ arms
            slow = np.maximum(0.9 * slow, np.abs(rates) > args.fastest)  # joints that are too fast here
            wanted = np.clip(rates, -args.fastest, args.fastest)
            brake = speed.T @ sparse.diags(slow / 0.5**2)
            change = -spsolve(
                (sparse.block_diag(np.concatenate(blocks)) + calm + brake @ speed).tocsc(),
                np.concatenate(sides).ravel() + calm @ arms + brake @ (rates - wanted),
            )
            change = np.clip(change, -0.1, 0.1).reshape(count, po.N)
            q[:, po.ARM :] = np.clip(q[:, po.ARM :] + change, low + 0.01, high - 0.01)
            if step % 20 == 19 or step == args.steps - 1:
                left = max(0, -min(nearest)) * 1000
                print(f"step {step + 1}: largest change {np.abs(change).max():.3f} rad, gap missed by {left:.0f} mm", flush=True)
    return q, goals


po.polish = polish


def save(name, q):
    target = ch.OUT / name
    np.savez(f"{target}.npz", qpos=q, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
    return target


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance", help="only its length and its arm angles as a first guess are used")
    parser.add_argument("--body", type=Path, required=True)
    parser.add_argument("--arms", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--sound", type=Path)
    parser.add_argument("--only", choices=["body"], help="body = stop after hips, legs and waist")
    parser.add_argument("--from", dest="start", type=float, help="s, make only this part of the arms (for a quick look)")
    parser.add_argument("--to", dest="stop", type=float)
    parser.add_argument("--keep-route", action="store_true", help="start from the arm angles of the dance, no new search")
    parser.add_argument("--soft", type=float, default=0.02, help="s, last blur of the arm joints")
    parser.add_argument("--accel", type=float, default=450.0)
    parser.add_argument("--jerk", type=float, default=17000.0)
    parser.add_argument("--fastest", type=float, default=11.5, help="rad/s, arm joints are slowed above this")
    parser.add_argument("--no-video", action="store_true")
    args = parser.parse_args()
    model = ch.robot_model()
    dance = np.load(ch.OUT / f"{args.dance}.npz")["qpos"]
    plan = yaml.safe_load(args.body.read_text())
    poses = move_body(model, dance, plan)
    np.savez(ch.OUT / f"{args.name}_than.npz", qpos=poses, fps=ch.FPS)
    if args.only == "body":
        return

    arms = yaml.safe_load(args.arms.read_text())
    goals, elbows = arm_goals(model, poses, arms)
    part = slice(0, len(poses))
    if args.start is not None:
        part = slice(max(0, round((args.start - 0.3) * ch.FPS)), min(len(poses), round((args.stop + 0.3) * ch.FPS)))
    q, goals, elbows = poses[part], goals[part], elbows[part]
    settings = argparse.Namespace(gap=0.03, accel=args.accel, jerk=args.jerk, damping=60.0, steps=120)
    settings.place, settings.loose, settings.turn, settings.fastest = 0.03, 1.5, 7.0, args.fastest
    settings.elbows, settings.room = elbows, turn_room(goals)
    WANTED[:] = elbows
    if not args.keep_route:
        from route_steps import route

        q = route(q, goals, elbows, settings.room)
    q, _ = po.polish_calm(model, q, settings, goals)
    q[:, po.ARM :] = gaussian_filter1d(q[:, po.ARM :], args.soft * ch.FPS, axis=0, mode="nearest")
    settings.steps, settings.trust = 50, None
    q, _ = po.polish(model, q, settings, goals)
    po.check(model, q, goals, settings.gap)
    whole = poses.copy()
    whole[:, po.ARM :] = dance[:, po.ARM :]
    whole[part] = q
    if args.start is None:  # the real arms move the centre of mass a little: balance once more
        whole = move_body(model, whole, plan)
    target = save(args.name, whole)
    ch.report(model, whole)
    if not args.no_video:
        ch.video(model, whole, Path(f"{target}.mp4"), args.sound, None)


if __name__ == "__main__":
    main()
