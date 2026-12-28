"""The dancer's own arm directions, used between the keys of the arm plan.

A key says what a pose means (palm, depth, contact); on the way from key to key the arm takes the way of the dancer.
Every part of the dancer's arm (upper arm, forearm, hand) is measured in the picture plane and divided by its own length,
so the shorter arms of the robot get the same directions. How far it points to the front follows from its length; if to
the front or to the back is taken from the plan.

  python follow.py     writes her_arms.npz (needs world.npz of world.py, made from the skeleton of the video)
"""

import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
LENGTH = dict(upper=0.2275 / 0.84, fore=0.2285 / 0.84, hand=0.133 / 0.84)  # m, dancer
UPPER, FORE = 0.185, 0.184  # m, robot
FPS = 30


def smooth_step(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def measure():
    """her_arms.npz: n x 2 (left, right) x 2 (to the robot's left, up), 1 = the part lies in the picture plane."""
    points = np.load(HERE / "world.npz")["raw"].astype(float)
    soft = lambda ids, s: gaussian_filter1d(points[:, ids], s, axis=0)  # noqa: E731
    shoulder, elbow, wrist = soft([5, 6], 1.2), soft([7, 8], 0.9), soft([91, 112], 0.9)
    tip, root = soft([103, 124], 1.6), soft([91, 112], 1.6)
    parts = dict(upper=(elbow - shoulder) / LENGTH["upper"], fore=(wrist - elbow) / LENGTH["fore"], hand=(tip - root) / LENGTH["hand"])
    for name, v in parts.items():
        size = np.linalg.norm(v, axis=-1, keepdims=True)
        print(f"{name:6s} length in the picture / true length: 50 / 95 / 99 % {np.percentile(size, [50, 95, 99]).round(2)}")
        parts[name] = v / np.maximum(size, 1)
    np.savez(HERE / "her_arms.npz", **parts)


def dancer(times, holds=()):
    """upper, fore, hand at these times (n x 2 x 2). In a real hold they stand still at their middle value."""
    data = np.load(HERE / "her_arms.npz")
    out = {}
    clock = np.arange(len(data["upper"])) / FPS
    for name in ("upper", "fore", "hand"):
        v = data[name].copy()
        for a, b in holds:
            inside = (clock >= a - 0.01) & (clock <= b + 0.01)
            if inside.sum() < 2:
                continue
            level = np.median(v[inside], axis=0)
            near = smooth_step(1 - np.maximum(np.maximum(a - clock, clock - b), 0) / 0.07)[:, None, None]
            v = v + near * (level - v)
        out[name] = np.stack([[np.interp(times, clock, v[:, s, k]) for k in range(2)] for s in range(2)]).transpose(2, 0, 1)
    return out


def turned(plan, seen, weight):
    """plan: n x 3 unit directions; seen: n x 2 (left, up) of the dancer. Returns unit directions nearer to the dancer."""
    flat = plan[:, 1:] + weight[:, None] * (seen - plan[:, 1:])
    size = np.linalg.norm(flat, axis=1, keepdims=True)
    flat = flat / np.maximum(size / 0.995, 1)
    depth = np.sqrt(1 - (flat**2).sum(1))
    way = np.tanh(plan[:, 0] / 0.12 + 0.8)  # to the front unless the plan says to the back
    new = np.c_[depth * way, flat]
    new /= np.linalg.norm(new, axis=1, keepdims=True)
    mixed = plan + np.minimum(weight * 4, 1)[:, None] * (new - plan)  # weight 0: the plan as it is
    return mixed / np.linalg.norm(mixed, axis=1, keepdims=True)


def follow_arm(side, shoulder, joint, place, turn, seen, weight, hand_weight):
    """Elbow, wrist (n x 3) and hand (n x 3 x 3) of the plan, bent towards the dancer's directions."""
    unit = lambda v: v / np.linalg.norm(v, axis=1, keepdims=True)  # noqa: E731
    upper, fore = unit(joint - shoulder), unit(place - joint)
    new_upper = turned(upper, seen["upper"][:, side], weight)
    new_fore = turned(fore, seen["fore"][:, side], weight)
    step = UPPER * (new_upper - upper)
    joint, place = joint + step, place + step + FORE * (new_fore - fore)
    size = np.linalg.norm(seen["hand"][:, side], axis=1)
    share = hand_weight * smooth_step((size - 0.35) / 0.35)  # a fist or a hand towards the camera says little
    fingers = turn[:, :, 0]
    aim = turned(fingers, seen["hand"][:, side], share)
    axis = np.cross(fingers, aim)
    sine = np.linalg.norm(axis, axis=1)
    angle = np.minimum(np.arctan2(sine, (fingers * aim).sum(1)), np.radians(40))
    spin = Rotation.from_rotvec(axis / np.maximum(sine, 1e-9)[:, None] * angle[:, None]).as_matrix()
    return joint, place, spin @ turn


if __name__ == "__main__":
    measure()
    sys.exit()
