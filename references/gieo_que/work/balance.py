"""Foot steps, balance and legs for a dance that walks.

foot_tracks   steps of the plan -> place, turn, tilt and state of both feet at every frame
plan_weight   path of the centre of mass: near the wanted hips, and the point where the floor pushes (ZMP) stays
              inside the soles that carry weight (least squares with limits over the whole dance)
stand         exact inverse kinematics: standing feet do not move at all, the hips sink where a leg would be too short
true_zmp      the same point from the full robot model (all links, arm swings included)
"""

import sys
from multiprocessing import Pool

sys.path.insert(0, "../../../scripts")  # choreograph.py and the other dance tools

import choreograph as ch
import mujoco
import numpy as np
from scipy import sparse
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator, make_interp_spline
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.sparse.linalg import spsolve
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

SIDES = ("left", "right")
LEGS = {"left": slice(7, 13), "right": slice(13, 19)}  # in qpos; one less in qvel
WAIST = slice(19, 22)
SOLE = 0.036  # m, ankle over the floor when the foot is flat
HEEL, BALL = np.array([-0.05, 0, -0.03]), np.array([0.12, 0, -0.03])  # contact points in the ankle frame
AIR, FLAT, ON_HEEL, ON_BALL = 0, 1, 2, 3
TOES_UP = 32.0  # deg, foot on its heel
G = 9.81


def smooth_step(u):
    u = np.clip(u, 0, 1)
    return u**3 * (10 - 15 * u + 6 * u**2)


def foot_tracks(plan, times):
    """Per foot: ref (n x 2, place of the flat foot), yaw deg, pitch deg (+ toes down), lift m, state."""
    tracks = {}
    for side in SIDES:
        x, y, turn = plan["start"][side]
        n = len(times)
        ref, yaw = np.tile([x, y], (n, 1)).astype(float), np.full(n, float(turn))
        pitch, lift, state = np.zeros(n), np.zeros(n), np.full(n, FLAT)
        now = (np.array([x, y], float), float(turn), 0.0)
        for step in [s for s in plan["steps"] if s["foot"] == side]:
            if "heel_up" in step:  # the heel leaves the floor, the ball of the foot stays
                a, b, c, d = step["heel_up"]
                u = smooth_step((times - a) / (b - a)) * smooth_step((d - times) / (d - c))
                pitch += step.get("tilt", 25) * u
                yaw += step.get("turn", 0) * u
                state[(times > a) & (times < d)] = ON_BALL
                continue
            a, b = step["lift"], step["land"]
            to, new_turn = np.array(step["to"], float), float(step.get("turn", now[1]))
            touch = step.get("touch", "flat")
            end_pitch = -float(step.get("tilt", TOES_UP)) if touch == "heel" else 0.0
            air, after = (times > a) & (times < b), times >= b
            u = (times[air] - a) / (b - a)
            go = smooth_step((u - 0.04) / 0.92)
            ref[air] = now[0] + go[:, None] * (to - now[0])
            if "over" in step:  # the foot swings by this place while it is up
                ref[air] += (np.array(step["over"], float) - (now[0] + to) / 2) * (np.sin(np.pi * go) ** 2)[:, None]
            yaw[air] = now[1] + go * (new_turn - now[1])
            hang = step.get("hang", 12.0 if now[2] == 0 else 0.0)  # toes hang down while the foot leaves
            bent = 0.4 if now[2] == 0 else 0.72  # a foot that stood on its heel lays its toes down slowly
            share, angle = [0, bent, 0.92, 1], [now[2], hang, end_pitch, end_pitch]
            slope = PchipInterpolator(share, angle).derivative()(share)
            slope[0] = 0  # the foot begins to tilt softly
            pitch[air] = CubicHermiteSpline(share, angle, slope)(u)
            hold = step.get("hold", 0.0)  # share of the time at full height
            rise = np.clip(np.minimum(u, 1 - u) / (0.5 - hold / 2), 0, 1)
            lift[air] = step.get("high", 0.04) * (np.sin(np.pi / 2 * rise) ** 2)
            if "via" in step:  # way of the foot in the air: [s, forward, left, height, toes down deg, turn deg]
                points = [[a, *now[0], 0.0, now[2], now[1]], *step["via"], [b, *to, 0.0, end_pitch, new_turn]]
                points = np.array(points, float)
                still = [(1, np.zeros(3)), (2, np.zeros(3))]  # it leaves and lands without a jerk
                late = np.r_[0.03, np.zeros(len(points) - 2), -0.03]  # straight up first, straight down last
                clock = points[:, 0] + late
                way = make_interp_spline(clock, points[:, [1, 2, 5]], k=5, bc_type=(still, still))
                way = way(np.clip(times[air], clock[0], clock[-1]))
                still = [(1, np.zeros(2)), (2, np.zeros(2))]
                rise = make_interp_spline(points[:, 0], points[:, 3:5], k=5, bc_type=(still, still))(times[air])
                ref[air], yaw[air] = way[:, :2], way[:, 2]
                lift[air], pitch[air] = np.maximum(rise[:, 0], 0), rise[:, 1]
            state[air] = AIR
            ref[after], yaw[after], pitch[after] = to, new_turn, end_pitch
            state[after] = ON_HEEL if touch == "heel" else FLAT
            if touch == "heel" and "flat" in step:  # the sole comes down later, the heel stays
                f = step["flat"]
                pitch[after] = end_pitch * (1 - smooth_step((times[after] - f + 0.09) / 0.09))
                state[times >= f] = FLAT
                end_pitch = 0.0
            now = (to, new_turn, end_pitch)
        tracks[side] = dict(ref=ref, yaw=yaw, pitch=pitch, lift=lift, state=state)
    return tracks


def ankle_pose(track, i):
    """Place and rotation of the ankle link; a tilted foot turns about its heel or its ball."""
    flat = np.r_[track["ref"][i], SOLE]
    turn = Rotation.from_euler("z", track["yaw"][i], degrees=True)
    pitch = track["pitch"][i]
    tilted = turn * Rotation.from_euler("y", pitch, degrees=True)
    on_ball, on_heel = (flat + turn.apply(point) - tilted.apply(point) for point in (BALL, HEEL))
    place = on_ball if pitch > 0 else on_heel
    if track["state"][i] == AIR:  # in the air the change from ball to heel is soft: the ankle does not jerk
        high, low = on_ball[2], on_heel[2]
        soft = min(0.3 * track["lift"][i], 0.012)
        place = np.r_[place[:2], (high + low) / 2 + np.hypot((high - low) / 2, soft)]
    return place + [0, 0, track["lift"][i]], tilted


def sole_points(track, i, spread=True):
    """Corners of the part of the sole that carries weight."""
    if track["state"][i] == FLAT:
        corners = np.array([[-0.05, 0.025], [-0.05, -0.025], [0.12, 0.03], [0.12, -0.03]])
    elif track["state"][i] == ON_BALL:
        corners = np.array([[0.105, 0.03], [0.105, -0.03], [0.125, 0.03], [0.125, -0.03]])
    else:
        return np.empty((0, 2))
    c, s = np.cos(np.radians(track["yaw"][i])), np.sin(np.radians(track["yaw"][i]))
    return track["ref"][i] + corners @ np.array([[c, s], [-s, c]])


def carrying(tracks, wait=0.035):
    """States where a foot carries weight only a moment after it lands and until a moment before it lifts."""
    out = {}
    wide = round(wait * ch.FPS)
    for side, track in tracks.items():
        state = track["state"].copy()
        air = np.isin(state, (AIR, ON_HEEL))
        near = maximum_filter1d(air.astype(int), 2 * wide + 1).astype(bool)
        state[near] = AIR
        out[side] = dict(track, state=state)
    return out


def edges_of(points):
    hull = ConvexHull(points)
    return hull.equations[:, :2], -hull.equations[:, 2]


def support_middle(tracks):
    """Middle of the soles that carry, softly led from one foot to the other (n x 2)."""
    weight = np.array([gaussian_filter1d((t["state"] != AIR).astype(float), 5) for t in carrying(tracks).values()]) + 1e-3
    middle = np.array([t["ref"] + 0.035 * np.c_[np.cos(np.radians(t["yaw"])), np.sin(np.radians(t["yaw"]))] for t in tracks.values()])
    return (weight[:, :, None] * middle).sum(0) / weight.sum(0)[:, None]


def plan_weight(wanted, height, tracks, shift, margin=0.012, near=(0.05, 0.025), calm=60.0, tight=None):
    """Centre of mass path (n x 2): near wanted, low jerk, ZMP inside the carrying soles minus the margin.

    shift: ZMP of the full model minus ZMP of a point mass, from the round before."""
    n, fps = len(wanted), ch.FPS
    rise = gaussian_filter1d(np.gradient(np.gradient(height)), 2) * fps**2
    lag = height / (G + rise)
    second = sparse.diags([1, -2, 1], [-1, 0, 1], shape=(n, n), format="lil")
    second[0, :], second[-1, :] = 0, 0
    second = second.tocsr() * fps**2
    zmp = sparse.identity(n, format="csr") - sparse.diags(lag) @ second
    third = sparse.diags([-1, 3, -3, 1], [0, 1, 2, 3], shape=(n - 3, n), format="csr") * fps**3 / calm
    rows, cols, values, bound = [], [], [], []
    count, cache = 0, {}
    loads = carrying(tracks)
    for i in range(n):
        key = tuple(np.round(np.r_[t["ref"][i], t["yaw"][i], t["state"][i]], 4).tobytes() for t in loads.values())
        if key not in cache:
            points = np.vstack([sole_points(t, i) for t in loads.values()])
            if len(points) < 3:  # both feet are changing: let the soles just used carry on
                points = np.vstack([sole_points(dict(t, state=np.where(t["state"] == AIR, FLAT, t["state"])), i) for t in loads.values()])
            cache[key] = edges_of(points)
        normal, reach = cache[key]
        for a, b in zip(normal, reach):
            rows.append(count), cols.append(i), values.append(a)
            bound.append(b - margin - a @ shift[i])
            count += 1
    rows, cols, values, bound = np.array(rows), np.array(cols), np.array(values), np.array(bound)
    pick_x = sparse.csr_matrix((values[:, 0], (rows, cols)), shape=(count, n))
    pick_y = sparse.csr_matrix((values[:, 1], (rows, cols)), shape=(count, n))
    order = np.arange(2 * n).reshape(2, n).T.ravel()  # x and y of one frame side by side: a narrow band
    inside = sparse.hstack([pick_x @ zmp, pick_y @ zmp]).tocsc()[:, order].tocsr()
    middle = support_middle(tracks)
    centre = zmp.T @ zmp / 0.12**2  # the pressure likes the middle of the sole a little
    firm = np.ones(n) if tight is None else tight
    blocks, pull = [], []
    for k in range(2):
        stay = sparse.diags(firm / near[k] ** 2)
        blocks.append(stay + centre + third.T @ third)
        pull.append(stay @ wanted[:, k] + zmp.T @ (middle[:, k] - shift[:, k]) / 0.12**2)
    cost, pull = sparse.block_diag(blocks).tocsc()[:, order].tocsr()[order].tocsc(), np.concatenate(pull)[order]
    x = spsolve(cost, pull)
    for strength in (1e4, 1e5, 1e6, 1e7):  # what is outside is pushed in, harder and harder (Newton steps)
        pushed = None
        for _ in range(30):
            now = inside @ x > bound
            if pushed is not None and (now == pushed).all():
                break
            pushed = now
            part = inside[pushed]
            x = spsolve((cost + strength * (part.T @ part)).tocsc(), pull + strength * (part.T @ bound[pushed]))
    path = np.empty((n, 2))
    path.reshape(-1)[:] = x
    slack = np.zeros(n)
    np.maximum.at(slack, cols, np.maximum(inside @ x - bound, 0))
    return path, np.c_[zmp @ path[:, 0], zmp @ path[:, 1]] + shift, slack


def true_zmp(model, q, blur=1.0):
    """Point where the floor has to push, from the whole model, and the upward force over the weight."""
    fps, n = ch.FPS, len(q)
    data = mujoco.MjData(model)
    old = model.opt.disableflags
    model.opt.disableflags |= int(mujoco.mjtDisableBit.mjDSBL_CONTACT) | int(mujoco.mjtDisableBit.mjDSBL_LIMIT)
    speed = np.zeros((n, model.nv))
    for i in range(n):
        a, b = max(i - 1, 0), min(i + 1, n - 1)
        mujoco.mj_differentiatePos(model, speed[i], (b - a) / fps, q[a], q[b])
    speed = gaussian_filter1d(speed, blur, axis=0)
    push = gaussian_filter1d(np.gradient(speed, axis=0) * fps, blur, axis=0)
    zmp, up, torque = np.zeros((n, 2)), np.zeros(n), np.zeros((n, model.nv - 6))
    total = model.body_subtreemass[0] * G
    for i in range(n):
        data.qpos[:], data.qvel[:], data.qacc[:] = q[i], speed[i], push[i]
        mujoco.mj_inverse(model, data)
        force = data.qfrc_inverse[:3]
        moment = data.xmat[model.body("pelvis").id].reshape(3, 3) @ data.qfrc_inverse[3:6]
        r = q[i, :3]
        zmp[i] = r[0] - (moment[1] + r[2] * force[0]) / force[2], r[1] + (moment[0] - r[2] * force[1]) / force[2]
        up[i], torque[i] = force[2] / total, data.qfrc_inverse[6:]
    model.opt.disableflags = old
    return zmp, up, torque


def room(tracks, points):
    """For every frame: distance of a point (n x 2) to the edge of the carrying soles, + = inside."""
    loads, out, cache = {s: t for s, t in tracks.items()}, np.zeros(len(points)), {}
    for i, p in enumerate(points):
        key = tuple(np.round(np.r_[t["ref"][i], t["yaw"][i], t["state"][i]], 4).tobytes() for t in loads.values())
        if key not in cache:
            corners = np.vstack([sole_points(t, i) for t in loads.values()])
            cache[key] = edges_of(corners) if len(corners) >= 3 else None
        if cache[key] is None:
            out[i] = np.nan
            continue
        normal, reach = cache[key]
        out[i] = (reach - normal @ p).min()
    return out


class Legs:
    """Exact leg angles for given hips and feet."""

    def __init__(self, model, straight=0.19):
        self.model, self.data = model, mujoco.MjData(model)
        self.feet = {s: model.body(f"{s}_ankle_roll_link").id for s in SIDES}
        self.low, self.high = model.jnt_range[1:13].T.copy()
        self.low[[3, 9]] = straight  # knees never quite straight: no sudden speed
        self.low, self.high = self.low + 0.01, self.high - 0.01
        self.low[[3, 9]] -= 0.01

    def look(self, pose, side, place, goal, weight):
        """Weighted miss of one foot, and its plain size in m and rad."""
        self.data.qpos[:] = pose
        mujoco.mj_kinematics(self.model, self.data)
        foot = self.feet[side]
        off = place - self.data.xpos[foot]
        twist = Rotation.from_matrix(goal @ self.data.xmat[foot].reshape(3, 3).T).as_rotvec() @ goal  # roll, pitch, turn
        return np.r_[off, twist] * weight, np.linalg.norm(off), np.linalg.norm(twist)

    def solve(self, pose, feet, firm, steps=40):
        """pose: full qpos (changed in place); feet: {side: (place, Rotation)}; firm: {side: True if it stands}."""
        left_over = {}
        for k, side in enumerate(SIDES):
            place, turn = feet[side]
            part = LEGS[side]
            dofs = slice(part.start - 1, part.stop - 1)
            low, high = self.low[6 * k : 6 * k + 6], self.high[6 * k : 6 * k + 6]
            weight = 1 / np.r_[np.full(3, 0.0002), np.radians([0.1] * 3 if firm[side] else [10.0, 5.0, 1.5])]
            pose[part] = np.clip(pose[part], low, high)
            goal, soft = turn.as_matrix(), 1e-7
            miss, off, twist = self.look(pose, side, place, goal, weight)
            for _ in range(steps):
                if off < 2e-5 and twist < 2e-4:
                    break
                mujoco.mj_comPos(self.model, self.data)
                move, spin = np.zeros((3, self.model.nv)), np.zeros((3, self.model.nv))
                mujoco.mj_jacBody(self.model, self.data, move, spin, self.feet[side])
                slope = np.vstack([move[:, dofs], goal.T @ spin[:, dofs]]) * weight[:, None]
                now, way = pose[part].copy(), slope.T @ miss
                free = ~(((now <= low + 1e-9) & (way < 0)) | ((now >= high - 1e-9) & (way > 0)))
                if not free.any():
                    break
                square = slope[:, free].T @ slope[:, free]
                better = False
                for _ in range(12):
                    change = np.zeros(6)
                    change[free] = np.linalg.solve(square + soft * np.diag(np.diag(square)) + 1e-3 * np.eye(free.sum()), way[free])
                    pose[part] = np.clip(now + np.clip(change, -0.5, 0.5), low, high)
                    new = self.look(pose, side, place, goal, weight)
                    if new[0] @ new[0] < miss @ miss:
                        better = True
                        break
                    soft = max(soft * 8, 1e-6)
                if not better:
                    pose[part] = now
                    miss, off, twist = self.look(pose, side, place, goal, weight)
                    break
                gain = miss @ miss - new[0] @ new[0]
                miss, off, twist = new
                soft = max(soft / 10, 1e-9)
                if gain < 1e-7 * (miss @ miss) + 1e-9:
                    break
            missed = np.degrees(np.abs((miss / weight)[3:]))
            tilt = max(missed[1:].max(), missed[0] - 4)  # pitch or turn missed; a little roll is allowed
            left_over[side] = (off, np.degrees(twist), tilt)
        return left_over


def hip_turn_of(row):
    return Rotation.from_euler("ZX", [row[3], row[2]], degrees=True)


WORKERS = 10
_model = None


def _ready():
    global _model
    _model = ch.robot_model()


def in_parts(work, model, body, hips, tracks, arms):
    """The same work on pieces of the dance at once."""
    n = len(hips)
    cuts = np.linspace(0, n, WORKERS * 2 + 1).astype(int)
    jobs = []
    for a, b in zip(cuts, cuts[1:]):
        part = {s: {k: v[a:b] for k, v in tracks[s].items()} for s in SIDES}
        jobs.append((body[a:b], hips[a:b], part, arms[a:b]))
    global _pool
    if _pool is None:
        _pool = Pool(WORKERS, initializer=_ready)
    return _pool.starmap(work, jobs)


_pool = None


def close_pool():
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


def _stand(body, hips, tracks, arms):
    model = _model
    legs = Legs(model)
    pose = ch.Solver(model).natural.copy()
    q, misses, low = np.zeros((len(hips), model.nq)), np.zeros((len(hips), 2, 2)), np.zeros((len(hips), 2))
    corners = np.array([[-0.05, 0.025], [-0.05, -0.025], [0.12, 0.03], [0.12, -0.03]])
    corners = np.c_[corners, np.full(4, -0.03)]
    for i in range(len(hips)):
        pose[:3] = hips[i]
        pose[3:7] = hip_turn_of(body[i]).as_quat(scalar_first=True)
        pose[WAIST], pose[22:] = np.radians(body[i, 4:7]), arms[i]
        feet = {s: ankle_pose(tracks[s], i) for s in SIDES}
        firm = {s: tracks[s]["state"][i] in (FLAT, ON_BALL) for s in SIDES}
        miss = legs.solve(pose, feet, firm, 200 if i == 0 else 40)
        misses[i] = [miss[s][:2] for s in SIDES]
        for k, s in enumerate(SIDES):
            foot = legs.feet[s]
            low[i, k] = (legs.data.xpos[foot][2] + corners @ legs.data.xmat[foot].reshape(3, 3)[2]).min() - 0.005
        q[i] = pose
    return q, misses, low


def stand(model, body, hips, tracks, arms):
    """Whole poses: hips (n x 3) and body angles (n x 7, as in the plan) given, legs solved.

    Returns q, the misses (n x 2 x [m, deg]) and the height of the lowest point of each sole."""
    q, misses, low = (np.concatenate(x) for x in zip(*in_parts(_stand, model, body, hips, tracks, arms)))
    flip = np.cumprod(np.r_[1, np.where((q[1:, 3:7] * q[:-1, 3:7]).sum(1) < 0, -1, 1)])
    q[:, 3:7] *= flip[:, None]
    return q, misses, low


def _sink(body, hips, tracks, arms):
    model = _model
    legs = Legs(model, straight=0.26)  # a little more bend than in _stand: some reach is left after the smoothing
    pose, need = ch.Solver(model).natural.copy(), np.zeros(len(hips))
    for i in range(0, len(hips), 2):
        pose[:3], pose[3:7] = hips[i], hip_turn_of(body[i]).as_quat(scalar_first=True)
        pose[WAIST], pose[22:] = np.radians(body[i, 4:7]), arms[i]
        feet = {s: ankle_pose(tracks[s], i) for s in SIDES}
        extra = max(need[i - 2] - 0.012, 0) if i else 0.0
        reached = None  # the first height where both feet are in place
        while extra < 0.09:
            pose[2] = hips[i, 2] - extra
            miss = legs.solve(pose, feet, {s: False for s in SIDES}, 60 if i == 0 else 25)
            off, tilt = max(m[0] for m in miss.values()), max(m[2] for m in miss.values())
            if off < 0.0004:
                reached = extra if reached is None else reached
                if tilt < 4 or extra > reached + 0.03:  # the toes can point up as well, or never will
                    break
            extra += np.clip(0.8 * off, 0.002, 0.02)
        need[i : i + 2] = (extra if tilt < 4 else reached) if reached is not None else 0.09
    return need


def sink_where_short(model, body, hips, tracks, arms):
    """How much lower the hips must be (per frame, soft) so that both legs reach their feet."""
    need = np.concatenate(in_parts(_sink, model, body, hips, tracks, arms))
    return gaussian_filter1d(maximum_filter1d(need, 21), 3.5)  # wide enough to keep the full depth
