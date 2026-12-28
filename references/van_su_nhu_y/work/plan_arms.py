"""Writes tay.yaml: the arm plan of "Van su nhu y, be gai" (places from the middle of the shoulders, world axes).

Places: the dancer's measured wrists and elbows (camera motion removed), fitted to the robot's arm. Hand-made where the
hands cross, rest on the hip, hug, touch the chin or hang behind the hip (arms_hand.py).
Hand directions: read by eye from enlarged pictures (arms_hand.py)."""

import sys

import numpy as np
from lib import E, N
from robot import run
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

BODY = "van_su_nhu_y_be_gai_g1_v9_than"  # body plan already on the robot: where its shoulders are
SHIFT = 7.66  # s, the repeated part comes this much later (measured on 12 curves; 16 beats would be 7.68)
OPENING = [(19.42, 19.70, 0.025), (27.08, 27.36, 0.025)]  # both hands open after the hug
LOWER = {
    "right": [(5.42, 5.80, 0.035)] + OPENING,
    "left": OPENING,
}  # s, s, m: hands standing in front of the small robot face go down more
STRAIGHT = {"right": [(2.58, 4.44)], "left": []}  # s, the dancer's arm is straight here: the depth fills the robot's reach
F = np.arange(N) / 30
UPPER, FORE = 0.185, 0.184  # m, robot arm
REACH = 0.362  # m, longest shoulder - wrist distance used (0.369 = straight, there the joints would race)
REACH_STRAIGHT = 0.3675  # m, the same where the arm stays straight for a while (elbow less than 2 cm off the line)
R, L = "right", "left"
A = np.load(E / "arms.npz")


def shared(curve, start=16.95, stop=23.0, edge=0.2):
    """Both passes of the repeated part become their mean, so both get the same keys."""
    curve = np.asarray(curve, float)
    flat = curve.ndim == 1
    curve = curve[:, None] if flat else curve
    out = curve.copy()

    def at(times):
        return np.stack([np.interp(times, F, column) for column in curve.T], 1)

    for off in (0.0, SHIFT):
        u = np.clip(np.minimum(F - off - start, stop - F + off) / edge + 0.5, 0, 1)
        weight = (u * u * (3 - 2 * u))[:, None]
        out = out + weight * (0.5 * (at(F - off) + at(F - off + SHIFT)) - curve)
    return out[:, 0] if flat else out


def soft_limit(x, start, stop):
    """x below start, then bends smoothly towards stop."""
    return np.where(x > start, start + (stop - start) * np.tanh((x - start) / (stop - start)), x)


def fit(place, root, reach):
    """Bring a wrist into the robot's reach. The audience sees outward and up: these stay, the depth gives way first."""
    gap = place - root
    seen = np.linalg.norm(gap[:, 1:], axis=1)
    # in front of the trunk and of the face the hand must keep a distance from the body
    middle = np.clip((0.17 - np.abs(place[:, 1])) / 0.05, 0, 1)
    height = np.clip((0.28 - place[:, 2]) / 0.05, 0, 1) * np.clip((place[:, 2] + 0.46) / 0.05, 0, 1)
    least = middle * height * 0.155 + (1 - middle * height) * -0.3 - root[:, 0]  # smallest depth from the shoulder
    room = np.sqrt(np.maximum(reach**2 - np.maximum(least, 0) ** 2, 0.01))
    short = soft_limit(seen, room - 0.03, room - 0.002)
    deepest = np.sqrt(np.maximum(reach**2 - short**2, 1e-6))
    depth = gap[:, 0] / (1 + (np.abs(gap[:, 0]) / deepest) ** 4) ** 0.25
    depth = np.maximum(depth, least)
    return root + np.c_[depth, gap[:, 1:] * (short / np.maximum(seen, 1e-6))[:, None]]


def to_robot_head(wrist, elbow):
    """The robot's face is 4 cm lower than the dancer's (chin 3 cm above the shoulders, not 8; eyes 14, not 19).
    Hands near the head go down with it, so they stay at the same part of the face. The elbows go half the way."""
    out, up = np.abs(wrist[:, 1]), wrist[:, 2]
    near = np.clip((0.27 - out) / 0.09, 0, 1) * np.clip((up + 0.02) / 0.09, 0, 1) * np.clip((0.40 - up) / 0.10, 0, 1)
    near = gaussian_filter1d(near, 1.5)
    return wrist - np.c_[0 * near, 0 * near, 0.038 * near], elbow - np.c_[0 * near, 0 * near, 0.015 * near]


def measured():
    """Wanted wrist and elbow of both arms for every frame of the video: {side: (place, elbow)}, [forward, outward, up] m."""
    q, bodies, _, _, index = run(BODY)
    ends = [bodies[:, index[f"{s}_shoulder_pitch_link"]] for s in (L, R)]
    middle, times = (ends[0] + ends[1]) / 2, np.arange(len(q)) / 60
    result = {}
    for side, sign in ((R, -1), (L, 1)):
        shoulder, elbow, wrist = (gaussian_filter1d(shared(A[f"{side}_{k}"]), 1.0, axis=0) for k in ("sh", "el", "wr"))
        deep_upper, deep_fore = (gaussian_filter1d(shared(A[f"{side}_{k}"]), 2.5) for k in ("fa", "fb"))
        joint = bodies[:, index[f"{side}_shoulder_roll_link"]] - middle
        root = np.stack([np.interp(F, times, joint[:, j]) for j in range(3)], 1) * [1, sign, 1]
        upper = np.c_[deep_upper, elbow - shoulder]
        upper /= np.linalg.norm(upper, axis=1, keepdims=True)
        fore = np.c_[deep_fore, wrist - elbow]
        fore /= np.linalg.norm(fore, axis=1, keepdims=True)
        bend = root + UPPER * upper
        place, bend = to_robot_head(np.c_[bend[:, 0] + FORE * fore[:, 0], wrist], bend)
        for start, stop, down in LOWER[side]:
            u = np.clip(np.minimum(F - start, stop - F) / 0.12, 0, 1)
            place[:, 2] -= down * u * u * (3 - 2 * u)
            bend[:, 2] -= 0.4 * down * u * u * (3 - 2 * u)
        straight = np.zeros(N)
        for start, stop in STRAIGHT[side]:
            u = np.clip(np.minimum(F - start, stop - F) / 0.15, 0, 1)
            straight = np.maximum(straight, u * u * (3 - 2 * u))
        reach = REACH + straight * (REACH_STRAIGHT - REACH)
        seen = np.linalg.norm((place - root)[:, 1:], axis=1)
        deep = root[:, 0] + np.sqrt(np.maximum(REACH_STRAIGHT**2 - seen**2, 0))
        place = fit(place, root, reach)
        place[:, 0] += straight * (np.maximum(deep, place[:, 0]) - place[:, 0])
        # beside the thighs: keep the hands off the legs
        low = np.clip((-0.24 - place[:, 2]) / 0.08, 0, 1) * np.clip((0.12 - place[:, 0]) / 0.05, 0, 1)
        out = place[:, 1]
        place[:, 1] = np.where(out > 0.10, out + low * np.maximum(0.225 - out, 0), out)
        result[side] = (gaussian_filter1d(place, 0.6, axis=0), bend)
    return result


AUTO = measured()
HAND, FREE = {R: {}, L: {}}, {R: [], L: []}  # hand-made places {time: (place, elbow)} and the spans they replace
TURN = {R: {}, L: {}}  # hand directions {time: (fingers, palm)}
STEP, HEAD = {}, ""  # filled by arms_hand.py


def make(side, start, stop, rows):
    """rows replace the measured path between start and stop."""
    FREE[side].append((start, stop))
    HAND[side].update(rows)


def make_twice(side, start, stop, rows):
    make(side, start, stop, rows)
    make(side, start + SHIFT, stop + SHIFT, {round(k + SHIFT, 3): v for k, v in rows.items()})


def turn(side, rows):
    TURN[side].update(rows)


def turn_both(rows):
    turn(R, rows)
    turn(L, rows)


def turn_twice(side, rows):
    turn(side, rows)
    turn(side, {round(k + SHIFT, 3): v for k, v in rows.items()})


exec((E / "arms_hand.py").read_text())


def pick(side, near=0.009, near_elbow=0.018):
    """Few keys on the measured path: add one where the curve through the keys is furthest off, until it fits."""
    path, bend = AUTO[side]
    inside = np.ones(N, bool)
    for start, stop in FREE[side]:
        inside &= ~((F > start) & (F < stop))
    use = np.flatnonzero(inside)
    fixed = np.array(sorted(HAND[side]))
    fixed_place = np.array([HAND[side][k][0] for k in fixed]).reshape(-1, 3)
    fixed_bend = np.array([HAND[side][k][1] for k in fixed]).reshape(-1, 3)
    keys = {0, N - 1}
    for start, stop in FREE[side]:
        keys |= {int(np.floor(start * 30)), min(int(np.ceil(stop * 30)), N - 1)}
    keys = {k for k in keys if inside[k]}
    while True:
        chosen = np.array(sorted(keys))
        times = np.r_[F[chosen], fixed]
        order = np.argsort(times)

        def miss(curve, extra, limit):
            line = PchipInterpolator(times[order], np.vstack([curve[chosen], extra])[order])(F[use])
            return np.linalg.norm(line - curve[use], axis=1) / limit

        worst = np.maximum(miss(path, fixed_place, near), miss(bend, fixed_bend, near_elbow))
        worst[np.min(np.abs(use[:, None] - chosen[None]), axis=1) < 2] = 0
        if worst.max() < 1:
            break
        keys.add(int(use[worst.argmax()]))
    rows = {round(float(F[k]), 2): (path[k], bend[k]) for k in sorted(keys)}
    rows.update({float(k): (np.array(p), np.array(e)) for k, (p, e) in HAND[side].items()})
    return rows


def number(vector):
    if vector is None:
        return "null"
    return "[" + ", ".join(f"{float(x):.3f}".rstrip("0").rstrip(".") if abs(x) >= 5e-4 else "0" for x in vector) + "]"


def text():
    picked, rows = {side: pick(side) for side in (R, L)}, {}
    for side in (R, L):
        for t, (place, bend) in picked[side].items():
            row = rows.setdefault(round(t, 2), {}).setdefault(side, [None] * 4)
            row[0], row[3] = place, bend
        for t, (fingers, palm) in TURN[side].items():
            row = rows.setdefault(round(t, 2), {}).setdefault(side, [None] * 4)
            row[1], row[2] = fingers, palm
    out, names = [HEAD, "keys:"], sorted(STEP)
    for t in sorted(rows):
        while names and names[0] <= t + 1e-6:
            out.append(f"  # ---- {STEP[names.pop(0)]}")
        beat = (t - 0.09) / 0.48
        out.append(f"  {t:.2f}:" + (f"  # beat {round(beat)}" if abs(beat - round(beat)) < 0.055 else ""))
        for side in (R, L):
            if side in rows[t]:
                out.append(f"    {side + ':':6s} [" + ", ".join(number(v) for v in rows[t][side]) + "]")
    print("place keys", {s: len(picked[s]) for s in picked}, "direction keys", {s: len(TURN[s]) for s in TURN}, "rows", len(rows))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (E / "tay.yaml").write_text(text())
