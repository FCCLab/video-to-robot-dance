"""Writes than.yaml: the body plan. Numbers: the dancer's own turning points (camera motion removed), scaled to the robot.

Hand-made here: steps of the feet, chest turn, bend, forward walk. Read from the curves: height, lean, hip line, hip side.
The repeated part (steps 10-12 = steps 7-9, 7.66 s later) is the mean of both passes, so both passes get the same keys."""

from bodykeys import *
from yawkeys import YAW

SHIFT = 7.66
F = np.arange(N) / 30


def shared(curve, a=16.95, b=23.0, edge=0.2):
    """mean of the two passes inside [a,b] and [a+SHIFT,b+SHIFT]"""
    c = curve.copy()
    at = lambda t: np.interp(t, F, curve)
    mean = lambda t: 0.5 * (at(t) + at(t + SHIFT))
    for off in (0.0, SHIFT):
        w = np.clip(np.minimum(F - off - a, b - F + off) / edge + 0.5, 0, 1)
        w = w * w * (3 - 2 * w)
        c = c + w * (mean(F - off) - c)
    return c


if __name__ == "__main__":
    for n, c in (("height", height), ("lean", lean), ("hip line", O["hip_line"]), ("side", side)):
        i = np.arange(int(17.0 * 30), int(23.0 * 30))
        d = c[i] - np.interp(F[i] + SHIFT, F, c)
        print(
            "%-9s two passes: difference rms %.1f, mean %.1f, corr %.2f"
            % (n, np.sqrt((d**2).mean()), d.mean(), np.corrcoef(c[i], np.interp(F[i] + SHIFT, F, c))[0, 1])
        )
    A = np.load(E / "arms.npz")
    for s in ("right", "left"):
        for k in ("wr", "el"):
            c = A[f"{s}_{k}"]
            i = np.arange(int(17.0 * 30), int(23.0 * 30))
            d = c[i] - np.stack([np.interp(F[i] + SHIFT, F, c[:, j]) for j in (0, 1)], 1)
            e = 100 * np.linalg.norm(d, axis=1)
            print(
                s,
                k,
                "two passes differ by cm: mean %.1f, 90%% %.1f, max %.1f at %.2f"
                % (e.mean(), np.percentile(e, 90), e.max(), F[i][e.argmax()]),
            )


# ---------------------------------------------------------------- height
def robot_height(h):
    """dancer cm above/below standing -> pelvis height (m). The dancer's own size; the top is flattened (leg length)."""
    z = np.where(h > 4.4, 4.4 + 0.55 * (h - 4.4), h)
    return 0.717 + z / 100


TRACK = {}
z = robot_height(shared(height))
a, v = keys(100 * z, 0.6, 0.7)
TRACK["drop"] = {round(float(x), 2): round(0.765 - float(y) / 100, 3) for x, y in zip(a, v)}
a, v = keys(shared(lean), 1.2, 1.5)
TRACK["lean"] = {round(float(x), 2): round(float(y), 1) for x, y in zip(a, v)}
hl = np.clip(1.1 * shared(gaussian_filter1d(O["hip_line"], 1.5)), -11, 11)
a, v = keys(hl, 1.4, 1.5)
TRACK["hip_line"] = {round(float(x), 2): round(float(y), 1) for x, y in zip(a, v)}
a, v = keys(shared(side), 0.8, 1.0)
TRACK["side"] = {round(float(x), 2): round(float(y) / 100, 3) for x, y in zip(a, v)}
# ---------------------------------------------------------------- chest turn, one pass written once
FIRST = {
    16.7: -43,
    16.9: -40,
    17.1: -12,
    17.3: 22,
    17.5: 40,
    17.7: 40,
    17.9: 32,
    18.1: 8,
    18.2: -17,
    18.4: -46,
    18.65: -51,
    18.85: -45,
    19.0: -28,
    19.15: -4,
    19.3: 18,
    19.42: 16,
    19.65: 4,
    19.8: 0,
    20.2: 6,
    20.7: 6,
    21.0: -2,
    21.3: -13,
    21.7: -14,
    21.97: -5,
    22.25: -12,
    22.5: -20,
    22.9: -27,
}
yaw = {k: v for k, v in YAW.items() if k < 16.6 or 23.05 < k < 24.3 or k > 30.65}
for k, v in FIRST.items():
    yaw[k] = v
    yaw[round(k + SHIFT, 2)] = v
TRACK["yaw"] = {k: round(0.88 * yaw[k], 1) for k in sorted(yaw)}
# ---------------------------------------------------------------- bend: chest opens when she rises, folds when she sinks
FIRST = {
    16.75: 7,
    17.0: 11,
    17.2: 4,
    17.47: 8,
    17.7: 6,
    17.93: 11,
    18.2: 3,
    18.43: 9,
    18.7: 7,
    18.9: 12,
    19.13: 1,
    19.35: 6,
    19.5: 3,
    19.83: 10,
    20.17: -3,
    20.37: 3,
    20.55: -3,
    20.8: 3,
    21.03: -3,
    21.3: 3,
    21.5: -3,
    21.75: 3,
    22.05: -4,
    22.27: 1,
    22.6: -2,
    22.95: -2,
}
bend = {
    0: 2,
    0.6: 4,
    0.88: -3,
    1.13: 6,
    1.45: -2,
    1.65: 3,
    1.88: -3,
    2.12: 6,
    2.5: 0,
    2.8: -1,
    3.1: 4,
    3.3: 1,
    3.57: 4,
    3.8: 1,
    4.0: 4,
    4.27: 1,
    4.5: 5,
    4.8: 0,
    5.0: 3,
    5.3: 1,
    5.6: 4,
    5.85: 2,
    6.0: 4,
    6.35: 2,
    6.75: -2,
    7.0: 2,
    7.3: 4,
    7.6: 6,
    7.75: 4,
    8.0: 9,
    8.2: 4,
    8.47: 11,
    8.72: -3,
    8.95: -5,
    9.17: -4,
    9.42: 6,
    9.67: 0,
    9.92: 6,
    10.17: 0,
    10.35: 12,
    10.67: -3,
    10.9: -5,
    11.12: -4,
    11.4: 6,
    11.6: 0,
    11.8: 6,
    12.12: 0,
    12.3: 5,
    12.47: 2,
    12.65: 8,
    12.9: -5,
    13.25: -4,
    13.6: 2,
    14.1: 7,
    14.4: -3,
    14.6: 6,
    14.87: 13,
    15.2: 7,
    15.7: 2,
    16.07: 7,
    16.3: -3,
    16.55: 9,
    23.2: 6,
    23.42: 18,
    23.7: 18,
    23.97: 0,
    24.2: 8,
    24.4: 5,
    30.6: -2,
    30.8: 3,
    31.05: 16,
    31.3: 25,
    31.5: 20,
    31.73: 3,
    31.88: 7,
    32.07: 3,
    32.3: 7,
    32.5: 0,
    32.8: 7,
    33.05: 3,
    33.3: 5,
}
for k, v in FIRST.items():
    bend[k] = v
    bend[round(k + SHIFT, 2)] = v
TRACK["bend"] = {k: bend[k] for k in sorted(bend)}
TRACK["forward"] = {
    0: 0,
    8.1: 0,
    8.4: 0.045,
    8.6: 0.09,
    8.73: 0.135,
    8.86: 0.185,
    9.0: 0.225,
    9.2: 0.25,
    9.4: 0.25,
    9.55: 0.225,
    9.7: 0.17,
    9.85: 0.105,
    10.0: 0.055,
    10.18: 0.03,
    10.35: 0.04,
    10.5: 0.07,
    10.65: 0.12,
    10.8: 0.18,
    11.0: 0.23,
    11.15: 0.25,
    11.32: 0.25,
    11.47: 0.225,
    11.62: 0.17,
    11.77: 0.105,
    11.92: 0.055,
    12.1: 0.03,
    12.35: 0.035,
    12.6: 0.045,
    13.0: 0.045,
    13.5: 0.055,
    14.0: 0.05,
    14.3: 0.03,
    14.7: 0,
    33.3: 0,
}
S = lambda up, down, to, height, **k: dict(up=up, down=down, to=to, height=height, **k)
FEET = {
    "home": 0.10,
    "right": [S(0.67, 1.03, [0, 0.295], 0.08, toe=8, turn=20), S(1.29, 1.54, [0, 0.10], 0.05, toe=22, peel=0.10)]
    + [
        S(a, b, [0, 0.10], h, toe=25, back=0.05)
        for a, b, h in ((6.52, 6.82, 0.075), (7.02, 7.30, 0.065), (7.50, 7.77, 0.065), (8.00, 8.25, 0.07))
    ]
    + [
        S(8.43, 8.73, [0.24, 0.065], 0.06, toe=5),
        S(9.40, 9.70, [0, 0.10], 0.045, toe=10),
        S(10.37, 10.65, [0.24, 0.065], 0.06, toe=5),
        S(11.32, 11.62, [0, 0.10], 0.045, toe=10),
        S(12.36, 12.60, [0.12, 0.14], 0.05, toe=14, stand=12),
        S(14.26, 14.49, [0, 0.10], 0.04, toe=16),
    ],
    "left": [S(1.70, 2.00, [0, 0.305], 0.07, toe=8, turn=20), S(2.23, 2.55, [0, 0.10], 0.085, toe=32, back=0.07, peel=0.10)]
    + [
        S(a, b, [0, 0.10], h, toe=25, back=0.05)
        for a, b, h in ((4.62, 4.92, 0.08), (5.10, 5.38, 0.065), (5.60, 5.88, 0.065), (6.07, 6.35, 0.08))
    ]
    + [
        S(8.86, 9.20, [0.25, 0.12], 0.07, toe=28),
        S(9.92, 10.18, [0, 0.10], 0.045, toe=10),
        S(10.78, 11.13, [0.25, 0.12], 0.07, toe=28),
        S(11.85, 12.10, [0, 0.10], 0.045, toe=10),
    ],
}
NOTE = {
    "side": "m, hips from the middle of the resting feet, + = the robot's LEFT (right in the picture). Moved a little more by the balance step",
    "forward": 'm, hips forward (towards the audience): the walk of step 4 "Tung hoa"',
    "drop": "m, hips below 0.765. One low point on every beat (0.05-0.12 s after it), one high point between two beats",
    "hip_line": "deg, + = LEFT hip higher (the hip that is pushed out is the higher one)",
    "lean": "deg, whole trunk in the picture, + = shoulders to the robot's LEFT of the hips",
    "yaw": "deg, chest turn, + = to its left. The hips take hip_share of it, the waist the rest",
    "bend": "deg, trunk forward (looks down), - = chest open, chin up. The hips take hip_bend of it",
}


def text():
    out = [
        '# Whole body of "Van su nhu y, be gai" for the G1. Apply with whole_body_steps.py (not with whole_body.py: that one has fixed feet).',
        "# Each part of the body has its own keys (time s: value), at the turning points of the dancer. Between the keys: PCHIP, then a blur.",
        "# Beats: 0.09 + 0.48 n s (125 a minute). Steps 10-12 (24.1-30.8 s) use the same keys as steps 7-9 (16.4-23.1 s), 7.66 s later (measured; 16 beats would be 7.68).",
        "# Written by plan_body.py.",
        "blur: 0.03       # s",
        "margin: 0.01     # m, the support point keeps this distance from the edge of the soles",
        "hip_share: 0.3",
        "hip_bend: 0.25",
        "",
    ]
    for n in ("drop", "lean", "hip_line", "side", "forward", "yaw", "bend"):
        out.append(f"{n}:  # {NOTE[n]}")
        row = []
        items = sorted(TRACK[n].items())
        line = "  "
        for k, v in items:
            out.append(f"  {k:g}: {v:g}")
        out.append("")
    out.append(
        "feet:  # up/down s = leaves / touches the floor, to = [forward, outward] m, height m, toe deg down in the air, stand = heel up after landing, turn = toes outward"
    )
    out.append(f"  home: {FEET['home']}")
    for s in ("right", "left"):
        out.append(f"  {s}:")
        for st in FEET[s]:
            out.append("    - {" + ", ".join(f"{k}: {v}" for k, v in st.items()) + "}")
    return "\n".join(out) + "\n"


(E / "than.yaml").write_text(text())
if __name__ == "__main__":
    print({k: len(v) for k, v in TRACK.items()})
    tt = np.arange(0, 33.3, 1 / 60)
    k = np.array(sorted(TRACK["drop"]))
    zz = gaussian_filter1d(0.765 - PchipInterpolator(k, [TRACK["drop"][x] for x in k])(tt), 1.8)
    acc = np.gradient(np.gradient(zz)) * 3600 / 9.81
    print(
        "pelvis height %.3f..%.3f; vertical acceleration g: %.2f at %.2f .. %.2f at %.2f; p-p per beat median %.1f cm"
        % (
            zz.min(),
            zz.max(),
            acc.min(),
            tt[acc.argmin()],
            acc.max(),
            tt[acc.argmax()],
            100 * np.median([np.ptp(zz[int((0.09 + 0.48 * b) * 60) : int((0.57 + 0.48 * b) * 60)]) for b in range(2, 65)]),
        )
    )
    lo = np.flatnonzero(acc < -0.6)
    print("below -0.6 g at", np.unique((lo / 60).round(1)))
