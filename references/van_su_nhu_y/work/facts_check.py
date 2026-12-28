"""Numbers quoted in analysis.md that no other helper prints.  python facts_check.py"""

import numpy as np
from bodykeys import height
from score import A, K, OUT, T, Ro, SOLE, gaussian_filter1d, walk

NAMES = {"v8": "van_su_nhu_y_be_gai_g1_v8", "v9": "van_su_nhu_y_be_gai_g1_v9"}
STEPS = [0.6, 2.4, 4.6, 8.25, 12.4, 14.1, 16.0, 18.95, 19.8, 23.2, 26.65, 27.5, 30.8, 33.3]


def lows(t, h):
    """Low points of the height (turning points at least 1 cm deep), in s."""
    h = gaussian_filter1d(h, 0.035 / (t[1] - t[0]))
    k = [i for i in range(2, len(h) - 2) if h[i] <= h[i - 1] and h[i] < h[i + 1]]
    deep = []
    for i in k:
        a, b = max(0, i - round(0.4 / (t[1] - t[0]))), i + round(0.4 / (t[1] - t[0]))
        if min(h[a : i + 1].max(), h[i : b + 1].max()) - h[i] > 1.0:
            deep.append(t[i])
    return np.array(deep)


low = lows(T, height)
print("dancer: low points at least 1 cm deep:", len(low))
for a, b in zip(STEPS, STEPS[1:]):
    part = low[(low >= a) & (low < b)]
    late = (part - 0.09 + 0.24) % 0.48 - 0.24
    print(
        f"  {a:5.2f}-{b:5.2f}: {len(part)} lows, after the beat (s): median {np.median(late) if len(part) else np.nan:+.2f}",
        late.round(2),
    )

both = np.stack(
    [np.linalg.norm(np.gradient(gaussian_filter1d(A[f"{s}_wr"], 1.2, axis=0), 1 / 30, axis=0), axis=1) for s in ("left", "right")]
)
still = np.flatnonzero(both.max(0) < 0.2)
print(
    "dancer: both wrists slower than 0.2 m/s:",
    [(round(g[0] / 30, 2), round(g[-1] / 30, 2)) for g in np.split(still, np.flatnonzero(np.diff(still) > 1) + 1) if len(g) > 5],
)

for label, name in NAMES.items():
    q = np.load(OUT / f"{name}.npz")["qpos"]
    w = walk(q)
    t = np.arange(len(q)) / 60
    lowest = np.stack([w["sole"][s][..., 2].min(1) for s in SOLE]).min(0) * 1000
    print(
        label,
        "lowest sole point above the floor (mm): median %.1f, 90%% %.1f; more than 5 mm in %.0f%% of the time, more than 10 mm in %.0f%%"
        % (np.median(lowest), np.percentile(lowest, 90), 100 * (lowest > 5).mean(), 100 * (lowest > 10).mean()),
        "windows > 5 mm:",
        [
            (round(g[0] / 60, 2), round(g[-1] / 60, 2), round(lowest[g].max()))
            for g in np.split(np.flatnonzero(lowest > 5), np.flatnonzero(np.diff(np.flatnonzero(lowest > 5)) > 6) + 1)
            if len(g) > 3
        ][:12],
    )
    turn = Ro.from_matrix(w["M"][:, w["B"]["torso_link"]]).as_euler("ZYX", degrees=True)
    print(
        label,
        "chest yaw: left at most %.0f at %.2f, right at most %.0f at %.2f"
        % (turn[:, 0].max(), t[turn[:, 0].argmax()], turn[:, 0].min(), t[turn[:, 0].argmin()]),
    )
    print(
        label,
        "chest pitch (forward +):",
        {x: round(float(turn[round(x * 60), 1])) for x in (0.3, 9.0, 16.8, 18.6, 23.6, 31.3, 32.2)},
    )
    feet = {s: w["P"][:, w["B"][f"{s}_ankle_roll_link"]] for s in SOLE}
    print(
        label,
        "forward place of the feet (cm) at",
        {
            x: (round(100 * float(feet["left"][round(x * 60), 0])), round(100 * float(feet["right"][round(x * 60), 0])))
            for x in (8.3, 9.0, 9.45, 10.0, 10.5, 11.4, 12.3, 13.3)
        },
        "sideways",
        {
            x: (round(100 * float(feet["left"][round(x * 60), 1])), round(100 * float(feet["right"][round(x * 60), 1])))
            for x in (0.3, 1.15, 1.6, 2.1, 2.7)
        },
    )
    lag = lows(
        t,
        100
        * (
            0.7 * (w["P"][:, w["B"]["left_shoulder_pitch_link"], 2] + w["P"][:, w["B"]["right_shoulder_pitch_link"], 2]) / 2
            + 0.3 * w["P"][:, w["B"]["pelvis"], 2]
        ),
    )
    print(label, "low points at least 1 cm deep:", len(lag))
