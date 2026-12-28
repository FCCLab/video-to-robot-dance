"""Steps, hips and balance for whole_body_steps.py: foot paths, exact leg angles, and a small shift of the hips that keeps
the estimated support point (ZMP) inside the soles on the floor."""

import choreograph as ch
import mujoco
import numpy as np
from scipy import sparse
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.sparse.linalg import spsolve
from scipy.spatial import ConvexHull, QhullError
from scipy.spatial.transform import Rotation

SIDES = (("left", 1), ("right", -1))
ANKLE = 0.0353  # m, ankle joint above the floor when the sole is flat
TOE, HEEL = np.array([0.12, 0.0, -0.035]), np.array([-0.05, 0.0, -0.035])  # contact points of the sole, from the ankle
SOLE = np.array([[-0.05, 0.025, -0.035], [-0.05, -0.025, -0.035], [0.12, 0.03, -0.035], [0.12, -0.03, -0.035]])
GRAVITY = 9.81
LEG = slice(7, 19)  # the 12 leg joints in qpos


def soft_step(u):
    """0..1 without speed or acceleration at both ends."""
    u = np.clip(u, 0, 1)
    return u**3 * (10 - 15 * u + 6 * u**2)


def foot_paths(plan, times):
    """Ankle place, rotation and lift of both feet.

    plan: {home: m, left: [step, ...], right: [step, ...]}, one step =
      up, down   s     the sole leaves the floor / is back on it
      to         m     [forward, outward] of the new place
      height     m     highest point of the sole in the air
      toe        deg   toe pointing down in the air (default 0)
      stand      deg   heel kept up after landing, only the toe on the floor (default 0)
      turn       deg   toes turned outward after landing (default 0)
      back       m     how far the foot swings back in the air (default 0)
      peel       s     the heel comes up this long before the toe leaves (default 0.08)"""
    paths = {}
    for side, sign in SIDES:
        ground = np.tile([0.0, sign * plan["home"]], (len(times), 1))
        lift, facing = np.zeros(len(times)), np.zeros(len(times))
        rests = np.ones(len(times), bool)  # flat on the floor, not about to leave
        tilts, tilt, turned = {times[0] - 1: 0.0}, 0.0, 0.0
        for step in plan.get(side, []):
            up, down = step["up"], step["down"]
            u = (times - up) / (down - up)
            goal = np.array([step["to"][0], sign * step["to"][1]])
            along = soft_step((u - 0.06) / 0.88)  # first up, then across; down on the spot: the toe does not scrape
            ground += along[:, None] * (goal - ground[np.searchsorted(times, up)])
            air = np.where((u > 0) & (u < 1), np.sin(np.pi * np.clip(u, 0, 1)) ** 2, 0)
            lift += step["height"] * air
            ground[:, 0] -= step.get("back", 0.0) * air
            facing += soft_step(u) * (sign * step.get("turn", 0.0) - turned)
            turned = sign * step.get("turn", 0.0)
            toe, stand = step.get("toe", 0.0), step.get("stand", 0.0)
            tilts[up - step.get("peel", 0.08)] = tilt
            rests &= (times < up - step.get("peel", 0.08)) | (times > down)
            tilts[up + 0.02] = tilt + 0.5 * (toe - tilt)
            tilts[up + 0.45 * (down - up)] = toe
            tilts[down] = stand
            tilt = stand
        tilts[times[-1] + 1] = tilt
        moments = np.array(sorted(tilts))
        pitch = PchipInterpolator(moments, [tilts[k] for k in moments])(times)
        turn = Rotation.from_euler("ZY", np.c_[facing, pitch], degrees=True)
        flat = Rotation.from_euler("z", facing, degrees=True)
        pivot = np.where((pitch > 0)[:, None], TOE, HEEL)  # the foot rolls over its toe (or heel), so it never slides
        ankle = np.c_[ground, ANKLE + lift] + flat.apply(pivot) - turn.apply(pivot)
        paths[side] = {"place": ankle, "turn": turn, "lift": lift, "rests": rests}
    return paths


def ground_points(paths, i, high=0.004):
    """Sole points on the floor in frame i (x, y)."""
    points = []
    for side, _ in SIDES:
        foot = paths[side]["place"][i] + paths[side]["turn"][i].apply(SOLE)
        points.append(foot[foot[:, 2] < high, :2])
    return np.vstack(points)


class Legs:
    """Leg angles for given hips and feet (6 joints per leg, exact where the leg is long enough)."""

    def __init__(self, model):
        self.model, self.data = model, mujoco.MjData(model)
        self.feet = [model.body(f"{side}_ankle_roll_link").id for side, _ in SIDES]
        self.low, self.high = model.jnt_range[1:13].T
        self.com = np.zeros(3)

    def solve(self, pose, goals, rounds=25):
        """goals: (place, 3x3 rotation, flat on the floor?) of the left and right ankle. Returns the pose and the largest miss (m).

        In the air and while the heel peels off the place counts, the angle of the sole may give way (the ankle only rolls 15 deg)."""
        pose, data = pose.copy(), self.data
        move, turn = np.zeros((3, self.model.nv)), np.zeros((3, self.model.nv))
        for _ in range(rounds):
            data.qpos[:] = pose
            mujoco.mj_kinematics(self.model, data)
            mujoco.mj_comPos(self.model, data)
            worst = 0.0
            for k, (foot, (place, facing, stands)) in enumerate(zip(self.feet, goals)):
                mujoco.mj_jacBody(self.model, data, move, turn, foot)
                columns = slice(6 + 6 * k, 12 + 6 * k)
                miss = np.r_[place - data.xpos[foot], 0.0, 0.0, 0.0]
                miss[3:] = Rotation.from_matrix(facing @ data.xmat[foot].reshape(3, 3).T).as_rotvec()
                worst = max(worst, np.linalg.norm(miss[:3]), (0.1 if stands else 0.0) * np.linalg.norm(miss[3:]))
                jacobian = np.vstack([move[:, columns], turn[:, columns]])
                joints = slice(7 + 6 * k, 13 + 6 * k)
                pose[joints] += self.step(jacobian, miss, pose[joints], 6 * k, 0.15 if stands else 0.015)
            if worst < 1e-5:
                break
        self.com = data.subtree_com[0].copy()
        return pose, worst

    def step(self, jacobian, miss, now, first, angle):
        """One damped step; a joint that would leave its range is held at the limit and the others take over."""
        low, high = self.low[first : first + 6] + 0.005, self.high[first : first + 6] - 0.005
        weight = np.array([1, 1, 1, angle, angle, angle])  # the place counts more than the angle of the sole
        free = np.ones(6, bool)
        change = np.zeros(6)
        for _ in range(4):
            part = jacobian[:, free] * weight[:, None]
            rest = (miss - jacobian[:, ~free] @ change[~free]) * weight
            change[free] = np.linalg.solve(part.T @ part + 1e-6 * np.eye(free.sum()), part.T @ rest)
            change = np.clip(change, -0.3, 0.3)
            over = free & ((now + change < low) | (now + change > high))
            if not over.any():
                break
            change[over] = np.clip(now + change, low, high)[over] - now[over]
            free &= ~over
        return change


def hull(points, margin):
    """Half planes A p <= b of the support area, drawn in by margin."""
    try:
        planes = ConvexHull(points).equations
    except (QhullError, ValueError):  # only two toe points on the floor: a thin line
        middle = points.mean(0)
        return np.vstack([np.eye(2), -np.eye(2)]), np.r_[middle + 0.004, 0.004 - middle]
    return planes[:, :2], -planes[:, 2] - margin


def support_point(com, blur=2.0):
    """ZMP of a point mass at the centre of mass, and the factor (height over g) that ties it to the acceleration."""
    smooth = gaussian_filter1d(com, blur, axis=0)
    accel = np.gradient(np.gradient(smooth, axis=0), axis=0) * ch.FPS**2
    ratio = smooth[:, 2] / (GRAVITY + accel[:, 2])
    return smooth[:, :2] - accel[:, :2] * ratio[:, None], ratio


def balance_shift(com, areas, shift, stiff=(0.03, 1.0, 12.0), hard=0.004, share=0.93, rounds=30):
    """Smallest smooth shift of the hips (n x 2, m) that brings the support point into the areas.

    com already contains the present shift. stiff: metres, m/s2 and m/s3 of extra shift that cost 1."""
    count = len(com)
    point, ratio = support_point(com)
    line = sparse.identity(count, format="csr")
    orders = [line]
    for _ in range(3):
        orders.append((orders[-1][1:] - orders[-1][:-1]).tocsr())
    centre = sparse.lil_matrix((count, count))
    for i in range(1, count - 1):
        centre[i, i - 1 : i + 2] = [1, -2, 1]
    lead = share * (line - sparse.diags(ratio * ch.FPS**2) @ centre.tocsr())  # shift -> movement of the support point
    calm = line / stiff[0] ** 2
    calm = calm + orders[2].T @ orders[2] * (ch.FPS**2 / stiff[1]) ** 2 + orders[3].T @ orders[3] * (ch.FPS**3 / stiff[2]) ** 2
    calm = sparse.block_diag([calm, calm], format="csr")
    lead_two = sparse.block_diag([lead, lead], format="csr")
    fixed = point - np.c_[lead @ shift[:, 0], lead @ shift[:, 1]]  # support point without any shift
    total = shift.copy()
    for _ in range(rounds):
        now = fixed + np.c_[lead @ total[:, 0], lead @ total[:, 1]]
        rows, columns, values, goal = [], [], [], []
        for i, (normals, bounds) in enumerate(areas):
            for normal, bound in zip(normals, bounds):
                if normal @ now[i] > bound:
                    row = len(goal)
                    rows += [row, row]
                    columns += [i, count + i]
                    values += list(normal)
                    goal.append(bound - normal @ fixed[i])
        pick = sparse.csr_matrix((values, (rows, columns)), shape=(len(goal), 2 * count)) @ lead_two / hard
        new = spsolve((calm + pick.T @ pick).tocsc(), pick.T @ (np.array(goal) / hard))
        new = np.c_[new[:count], new[count:]]
        change = np.abs(new - total).max()
        total = new
        if change < 1e-4:
            break
    return total


def low_enough(need, reach=0.12):
    """Extra drop per frame, widened and smoothed so it never becomes a jerk."""
    if not need.any():
        return need
    wide = maximum_filter1d(need, 2 * round(reach * ch.FPS) + 1)
    return gaussian_filter1d(wide, 0.5 * reach * ch.FPS)
