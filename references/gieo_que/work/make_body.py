"""Body plan than.yaml from the measured curves of the dancer (her_curves.npz, world.npz), the hand-made foot plan and
the hand-made tables of turns, gaze and still moments below.

python make_body.py feet_plan.yaml than.yaml
"""

import sys

import choreograph as ch
import mujoco
import numpy as np
import yaml
from balance import AIR, SIDES, foot_tracks
from lib import E, N
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, median_filter, percentile_filter
from scipy.spatial.transform import Rotation

PER, FIRST, SIZE = 0.4687, 0.325, 0.84
END, SECONDS = 56.25, 58.4  # the last foot is down; end of the motion
GRID = PER / 8
MIDDLE = 0.355  # m, middle of the dancer's feet at the start

# time: [pelvis turn, chest turn] in deg, + = to the robot's left. The robot has no neck: the chest also shows the gaze.
TURNS = {
    0.0: [0, 0], 5.25: [0, 0], 5.62: [-6, -14], 6.15: [-6, -14], 6.60: [-3, -10], 6.95: [-4, -8],
    7.30: [-9, -17], 7.60: [-8, -15], 8.05: [8, 12], 8.40: [9, 16], 8.70: [2, 2],
    9.02: [-8, -26], 9.38: [-8, -26], 9.68: [0, -2], 9.98: [8, 22], 10.20: [8, 22], 10.55: [2, 4],
    10.90: [4, 4], 11.15: [12, 8], 11.55: [12, 8], 12.00: [-4, 0], 12.62: [-4, 0],
    12.88: [-8, -26], 13.15: [-8, -26], 13.42: [0, -2], 13.75: [8, 22], 13.95: [8, 22], 14.30: [2, 2],
    14.72: [-9, -17], 15.18: [-8, -15], 15.68: [8, 14], 16.02: [9, 16], 16.32: [0, 0],
    16.68: [-11, -33], 16.94: [-11, -31], 17.36: [0, 0], 17.62: [6, 12], 17.84: [6, 14], 18.20: [2, 2],
    18.45: [4, 4], 18.75: [12, 8], 19.10: [12, 8], 19.52: [-4, 0], 20.00: [-4, 0],
    20.38: [-11, -33], 20.64: [-11, -31], 21.08: [0, 0], 21.36: [6, 12], 21.62: [6, 14], 21.95: [0, 0],
    22.42: [-12, -6], 22.88: [10, 2], 23.38: [-10, -4], 23.88: [-10, -8], 24.32: [6, 0], 24.85: [0, 0], 25.50: [0, 0],
    25.75: [-6, -14], 26.10: [-10, -28], 26.36: [-10, -28], 26.72: [0, 0], 27.08: [9, 22], 27.36: [9, 22], 27.62: [0, 2],
    27.85: [-3, -6], 28.15: [0, 0], 29.45: [0, 0],
    29.90: [-12, -6], 30.40: [10, 2], 30.84: [-10, -4], 31.30: [-10, -8], 31.80: [4, 0], 32.36: [0, 0], 32.95: [0, 0],
    33.25: [-6, -14], 33.60: [-10, -28], 33.88: [-10, -28], 34.24: [0, 0], 34.58: [9, 22], 34.86: [9, 22], 35.12: [0, 2],
    35.42: [-3, -6], 35.70: [0, 0], 36.95: [0, 0],
    37.20: [-6, -20], 37.42: [-9, -28], 37.60: [-9, -26], 37.86: [-4, -12], 38.12: [-7, -24], 38.40: [-9, -30], 38.66: [-5, -14],
    38.95: [0, 0], 40.70: [0, 0],
    40.95: [8, 14], 41.22: [11, 20], 41.55: [4, 5], 41.88: [8, 14], 42.15: [11, 20], 42.50: [2, 2], 42.80: [0, 0], 44.42: [0, 0],
    44.66: [-7, -22], 44.92: [-9, -28], 45.24: [-4, -12], 45.60: [-7, -24], 45.90: [-9, -30], 46.18: [-4, -10], 46.45: [0, 0], 48.22: [0, 0],
    48.46: [8, 14], 48.74: [11, 20], 49.06: [4, 5], 49.40: [8, 14], 49.70: [11, 20], 50.05: [4, 2],
    50.50: [6, -8], 50.70: [14, -4], 51.02: [27, 22], 51.24: [27, 28], 51.55: [14, 14], 51.92: [-4, 0], 52.20: [-4, -2],
    52.55: [-4, -6], 52.95: [-2, 4], 53.30: [-4, -6], 53.62: [-4, -4],
    53.92: [-14, -8], 54.10: [-14, -8], 54.40: [-4, -10], 54.80: [2, 4], 55.30: [4, -4], 55.45: [6, 4],
    55.72: [30, 35], 55.90: [29, 34], 56.20: [6, 9], 56.60: [0, 0], 58.4: [0, 0],
}
# still moments of the dancer: the body stands still too
STILL = [(5.76, 6.08), (11.22, 11.50), (18.84, 19.06), (28.20, 28.42), (28.88, 29.36), (35.76, 36.02), (36.48, 36.94)]
# extra forward bend (+) or lean back (-) of the chest, deg
BEND = {
    0.0: 0, 8.75: 0, 8.95: 3, 9.15: 0, 10.65: 0, 10.80: 5, 11.05: -4, 11.45: -4, 11.75: 0, 14.40: 0, 14.72: 8, 15.0: 3, 15.3: 0,
    17.15: 0, 17.35: -3, 18.05: -3, 18.20: 0, 18.34: 4, 18.60: -4, 19.05: -4, 19.35: 0, 21.85: 0, 22.15: 9, 22.85: 9, 23.25: 0,
    28.45: 0, 28.66: 5, 28.90: 0, 29.45: 0, 29.7: 5, 30.0: 3, 30.6: 4, 30.95: 0, 36.0: 0, 36.18: 5, 36.42: 0, 37.1: 0, 37.45: 5,
    37.8: 4, 38.0: 7, 38.3: 2, 38.5: 0, 41.2: 0, 41.4: -3, 41.6: -2, 41.73: 2, 42.0: -3, 42.5: -3, 42.7: 0, 45.25: 0, 45.42: 4, 45.7: 0,
    46.4: 0, 46.8: 3, 47.1: 0, 49.0: 0, 49.18: 4, 49.45: 0, 50.1: 0, 50.4: 4, 50.9: 5, 51.35: 5, 51.7: 0,
    52.4: -2, 52.93: 3, 53.35: -2, 54.45: -2, 54.88: 3, 55.3: -2, 55.72: 5, 56.2: 0, 58.4: 0,
}
# the crossing step of the walk is long for the legs of the robot: the hips stay a little lower there, m
LOWER = {51.22: 0, 51.36: 0.014, 51.52: 0.014, 51.68: 0}
GAIN = dict(drop=1.2, pelvis=1.0, lean=0.78, shoulders=0.33, head=0.8)
HEAD_LIMIT = 4.0  # deg, how far the chest may leave the measured tilt to bring the head to the dancer's side


def fit(times, curve, close, start=0.0, stop=END):
    """Few keys on the 1/8 beat grid whose smooth curve stays close to the measured one."""
    grid = np.arange(np.ceil((start - FIRST) / GRID), np.floor((stop - FIRST) / GRID) + 1) * GRID + FIRST
    values = np.interp(grid, times, curve)
    d = np.sign(np.diff(values))
    keys = {0, len(grid) - 1} | {i for i in range(1, len(grid) - 1) if d[i - 1] != d[i]}
    keys = sorted(keys)
    changed = True
    while changed:  # drop turning points that are only noise
        changed = False
        for a, b in zip(keys[1:-2], keys[2:-1]):
            if abs(values[a] - values[b]) < 0.8 * close:
                keys.remove(a), keys.remove(b)
                changed = True
                break
    for _ in range(400):
        off = np.abs(PchipInterpolator(grid[keys], values[keys])(grid) - values)
        for i in np.argsort(-off):
            if off[i] < close:
                return grid[keys], values[keys]
            if min(abs(i - k) for k in keys) >= 2:
                keys = sorted(keys + [int(i)])
                break
        else:
            break
    return grid[keys], values[keys]


def dancer_head():
    """How far the dancer's head is to the robot's left of the hips, m, size of the robot."""
    points = np.load(E / "world.npz")["W"].astype(float)[:, :, 0]
    soft = lambda ids: gaussian_filter1d(median_filter(points[:, ids].mean(1), 5), 1.0)  # noqa: E731
    return SIZE * (soft([3, 4]) - soft([11, 12]))


def robot_head(model, turn, roll, yaw, side, forward):
    """The same for the robot with these angles (deg) of pelvis and waist, by the model of the robot."""
    data, out = mujoco.MjData(model), []
    head = next(g for g in range(model.ngeom) if model.geom_dataid[g] >= 0 and "head" in model.mesh(model.geom_dataid[g]).name)
    for row in np.radians(np.c_[turn, roll, yaw, side, forward]):
        data.qpos[:] = 0
        data.qpos[3:7] = np.roll(Rotation.from_euler("ZX", row[:2]).as_quat(), 1)
        data.qpos[19:22] = row[2:]
        mujoco.mj_kinematics(model, data)
        hips = (data.body("left_hip_roll_link").xpos + data.body("right_hip_roll_link").xpos) / 2
        out.append((data.geom_xpos[head] - hips)[1])
    return np.array(out)


def head_to_side(times, tilt, pelvis, drop):
    """Tilt of the chest that also brings the head to the side where the dancer has it (the robot has no neck)."""
    model, wanted = ch.robot_model(), dancer_head()
    turns = PchipInterpolator(sorted(TURNS), np.array([TURNS[k] for k in sorted(TURNS)], float))(times)
    bend = PchipInterpolator(sorted(BEND), [BEND[k] for k in sorted(BEND)])(times) + forward_of(drop)
    place = lambda angle: robot_head(model, turns[:, 0], pelvis, turns[:, 1] - turns[:, 0], angle - pelvis, bend)  # noqa: E731
    more = np.zeros_like(tilt)
    for _ in range(2):
        now = place(tilt + more)
        slope = place(tilt + more + 1.0) - now  # m per degree, negative: a tilt to the right brings the head to the right
        more = np.clip(more + GAIN["head"] * gaussian_filter1d((wanted - now) / slope, 1.5), -HEAD_LIMIT, HEAD_LIMIT)
    print("head to the side, dancer - robot, median |cm|: before", np.median(np.abs(wanted - place(tilt)) * 100).round(2),
          "after", np.median(np.abs(wanted - place(tilt + more)) * 100).round(2), "; tilt changed by", np.percentile(more, [2, 50, 98]).round(1))
    return tilt + more


def forward_of(drop):
    """Forward bend of the waist that goes with sinking hips, deg."""
    return 1.5 + 110 * (np.clip(drop, 0, 0.06) - 0.01)


def still(times, curve):
    curve = curve.copy()
    for a, b in STILL:
        inside = (times >= a - 0.02) & (times <= b + 0.02)
        curve[inside] = np.median(curve[inside])
    return curve


def main():
    feet_text = open(sys.argv[1]).read()
    feet = yaml.safe_load(feet_text)["feet"]
    her = np.load(E / "her_curves.npz")
    world = np.load(E / "world.npz")["feet"].astype(float)
    t = np.arange(N) / 30
    soft = lambda v, s=1.0: gaussian_filter1d(v, s, axis=0)

    tracks = foot_tracks(feet, t)
    load = np.array([soft((x["state"] != AIR).astype(float), 3.5) for x in tracks.values()]) + 1e-3
    for k, x in enumerate(tracks.values()):  # a foot that only touches with its heel carries nothing
        load[k] *= soft((x["state"] != 2).astype(float), 3.5) + 1e-3
    away = []
    for k, side in enumerate(SIDES):
        heel, toe = world[:, 3 * k + 2, 0], world[:, 3 * k : 3 * k + 2, 0].mean(1)
        away.append(tracks[side]["ref"][:, 1] - SIZE * (soft(heel + 0.25 * (toe - heel), 1.5) - MIDDLE))
    away = (load * np.array(away)).sum(0) / load.sum(0)
    side = soft(her["hipx"], 0.8) - SIZE * MIDDLE + away

    z = soft(her["z"], 0.8)
    top = soft(percentile_filter(z, 88, size=150), 40)
    drop = np.clip(GAIN["drop"] * (top - z), -0.018, 0.072) + np.interp(t, list(LOWER), list(LOWER.values()))

    pelvis = np.clip(GAIN["pelvis"] * soft(her["pelvis_roll"], 0.8), -11, 11)
    tilt = np.clip(-GAIN["lean"] * soft(her["lean"], 0.8) + GAIN["shoulders"] * soft(her["chest_roll"], 0.8), -16, 16)
    tilt = np.clip(head_to_side(t, tilt, pelvis, drop), -17, 17)
    print("side", side.min().round(3), side.max().round(3), "drop", np.percentile(drop, [5, 50, 95]).round(3), "pelvis", np.percentile(pelvis, [2, 98]).round(1), "tilt", np.percentile(tilt, [2, 50, 98]).round(1))

    rows = {}
    for column, curve, close in ((0, side, 0.009), (1, drop, 0.005), (2, pelvis, 1.8), (7, tilt, 2.2)):
        keys, values = fit(t, still(t, curve), close)
        for k, v in zip(keys, values):
            rows.setdefault(round(float(k), 3), [None] * 8)[column] = float(v)
    np.savez(E / "wanted_body.npz", t=t, side=side, drop=drop, pelvis=pelvis, tilt=tilt)
    last = max(rows)
    at = np.array(sorted(rows))
    column = lambda c: PchipInterpolator([k for k in sorted(rows) if rows[k][c] is not None], [rows[k][c] for k in sorted(rows) if rows[k][c] is not None])
    curves = {c: column(c) for c in (1, 2, 7)}
    turns = PchipInterpolator(sorted(TURNS), np.array([TURNS[k] for k in sorted(TURNS)], float))
    bend = PchipInterpolator(sorted(BEND), [BEND[k] for k in sorted(BEND)])
    for k in at:  # turns: a key of their own at every turning point of the table, waist = chest - pelvis
        if rows[k][2] is not None or rows[k][7] is not None:
            rows[k][2] = float(curves[2](k)) if rows[k][2] is None else rows[k][2]
            rows[k][5] = float(curves[7](k)) - rows[k][2]
    for k in sorted(TURNS):
        if k <= last:
            near = min(at, key=lambda x: abs(x - k))
            row = rows[near] if abs(near - k) < 0.02 else rows.setdefault(round(k, 3), [None] * 8)
            a, b = turns(k)
            row[3], row[4] = float(a), float(b - a)
    for k in sorted(set(BEND) | {k for k in at if rows[k][1] is not None}):
        if k <= last:
            near = min(at, key=lambda x: abs(x - k))
            row = rows[near] if abs(near - k) < 0.02 else rows.setdefault(round(k, 3), [None] * 8)
            row[6] = float(bend(k) + forward_of(curves[1](k)))
    feet_middle = np.mean([tracks[s]["ref"][-1, 1] for s in SIDES])
    rows[56.75] = [feet_middle, 0.004, 0, 0, 0, 0, 1.0, 0]  # stands
    rows[SECONDS] = [feet_middle, 0.0, 0, 0, 0, 0, 0.0, 0]
    form = ("{:.3f}", "{:.3f}", "{:.0f}", "{:.0f}", "{:.0f}", "{:.0f}", "{:.0f}")
    text = [feet_text.rstrip(), "", "# Body, one line per turning point of the dancer (time in s); null = this part does not turn here.",
            "# [hips to the left m, hips down m, left hip up, hips turned left, waist turned left, waist to the right, waist forward] (deg)",
            "# hips down is counted from the standing height; the tool lowers them more where a leg would be too short.",
            f"seconds: {SECONDS}", "blur: 0.03", "higher: 0.008   # m, added to the standing height: straighter knees", "keys:"]
    for k in sorted(rows):
        cells = [("null" if v is None else f.format(v).replace("-0.000", "0.000")) for f, v in zip(form, rows[k])]
        cells = ["0" if c == "-0" else c for c in cells]
        text.append(f"  {k:.3f}: [{', '.join(cells)}]")
    open(sys.argv[2], "w").write("\n".join(text) + "\n")
    print(sys.argv[2], len(rows), "rows;", "keys per column", [sum(r[c] is not None for r in rows.values()) for c in range(7)])


if __name__ == "__main__":
    main()
