"""route.py of the dance tools, but every process keeps its robot model (faster) and uses fewer processes.

Choose the arm's joint solutions for the whole dance at once, so it never has to switch from one to another.

The same hand pose can be reached with many joint angles. Every step (0.1 s) many of them are found from random
starts; then the chain with the least joint travel through the whole dance is taken (Viterbi) and led smoothly.
The elbow counts more than in route.py: the dancer's elbows are part of the picture.
"""

from multiprocessing import Pool

import choreograph as ch
import numpy as np
import polish as po
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

_model = None
PLACE, TURN, ELBOW = 0.03, np.radians(25), 0.10  # misses that cost 1


def solve(job):
    """Joint solutions of one arm at one time: (count x 7 angles, costs)."""
    pose, side, (place, facing), elbow, tries, seed, extra, middle = job
    global _model
    if _model is None:
        _model = ch.robot_model()
    model = _model
    bodies = po.Bodies(model, 0.025)
    arm = slice(po.ARM + 7 * side, po.ARM + 7 * side + 7)
    low, high = (model.jnt_range[po.DOF - 5 :] + [0.06, -0.06])[7 * side : 7 * side + 7].T
    pose = pose.copy()

    def miss(x, scale=1.0, near=None):
        pose[arm] = x
        bodies.pose(pose)
        at, turn = bodies.hands()[side]
        turned = Rotation.from_matrix(turn @ facing.T).as_rotvec() / TURN
        off = np.r_[(at - place) / PLACE, turned, (bodies.data.xpos[bodies.elbows[side]] - elbow) / ELBOW] * scale
        return np.r_[off, 0.08 * x if near is None else (x - near) / 0.35]

    random = np.random.default_rng(seed)
    starts = [np.clip(pose[arm], low + 0.01, high - 0.01)] + list(random.uniform(low + 0.01, high - 0.01, (tries, 7)))
    starts += [np.clip(x, low + 0.01, high - 0.01) for x in extra]
    trials = [(start, {}) for start in starts]
    if middle is not None:  # half way between the neighbours; the hand may miss a little, or much
        centre = np.clip(middle, low + 0.01, high - 0.01)
        trials += [(centre, {"scale": s, "near": centre}) for s in (1.0, 0.4, 0.15)]
    found, costs = [], []
    for start, how in trials:
        best = least_squares(miss, start, bounds=(low, high), max_nfev=25, diff_step=1e-4, kwargs=how)
        best.cost = 0.5 * (miss(best.x) ** 2).sum()
        if best.cost > (12 if not how else 60) or any(np.abs(best.x - x).max() < 0.1 for x in found):
            continue
        inside = sum(max(0.0, bodies.gap[k] - d) for k, d, _ in bodies.close(0.0) if bodies.model.geom_bodyid[bodies.b[k]] < 16)
        found.append(best.x)
        costs.append(best.cost + 60 * inside)
    if not found:
        found, costs = [starts[0]], [12.0]
    return np.array(found), np.array(costs)


def best_chain(chain, calm):
    total, back = chain[0][1], []
    for (before, _), (now, cost) in zip(chain, chain[1:]):
        square = ((now[:, None] - before[None]) ** 2).sum(2)
        travel = calm * (square + square**2)  # one big step is worse than many small ones
        back.append(np.argmin(total + travel, axis=1))
        total = cost + np.min(total + travel, axis=1)
    pick = [int(np.argmin(total))]
    for b in reversed(back):
        pick.append(int(b[pick[-1]]))
    return np.array([c[0][k] for c, k in zip(chain, reversed(pick))])


def route(q, goals, wanted=None, step=0.1, tries=48, calm=1.0, workers=14, rounds=5):
    """New q whose arms reach the goals with the least joint travel."""
    model, q = ch.robot_model(), q.copy()
    bodies = po.Bodies(model, 0.025)
    knots = np.unique(np.r_[np.arange(0, len(q) - 1, round(step * ch.FPS)), len(q) - 1])
    n = len(knots)
    elbows = []
    for i in knots:
        bodies.pose(q[i])
        now = [bodies.data.xpos[e].copy() for e in bodies.elbows]
        for side, (to, weight) in enumerate(wanted[i] if wanted else ()):  # (place, weight 0..1) of the plan
            now[side] += weight * (np.asarray(to) - now[side])
        elbows.append(now)
    options = [[(np.empty((0, 7)), np.empty(0))] * n for _ in range(2)]
    angles = [None, None]
    with Pool(workers) as pool:
        for turn in range(rounds):
            jobs = []
            for side in range(2):
                for k, i in enumerate(knots):
                    extra, middle = [], None
                    if turn:  # carry the neighbours' solutions over, so continuous tracks appear
                        for j in (k - 1, k + 1):
                            if 0 <= j < n:
                                found, cost = options[side][j]
                                extra += [angles[side][j], *found[np.argsort(cost)[:6]]]
                        middle = angles[side][[max(k - 1, 0), min(k + 1, n - 1)]].mean(0)
                    jobs.append((q[i], side, goals[i][side], elbows[k][side], 0 if turn else tries, int(i), extra, middle))
            results = pool.map(solve, jobs, chunksize=2)
            for side in range(2):
                for k in range(n):
                    old, new = options[side][k], results[side * n + k]
                    options[side][k] = (np.vstack([old[0], new[0]]), np.r_[old[1], new[1]])
                angles[side] = best_chain(options[side], calm)
    for side in range(2):
        jump = np.abs(np.diff(angles[side], axis=0)).max(1)
        print(f"{('left', 'right')[side]} arm: largest joint step {jump.max():.2f} rad at {knots[jump.argmax()] / ch.FPS:.1f} s")
        q[:, po.ARM + 7 * side : po.ARM + 7 * side + 7] = PchipInterpolator(knots, angles[side])(np.arange(len(q)))
    return q
