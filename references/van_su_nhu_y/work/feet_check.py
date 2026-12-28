"""What each foot does in v8 and v9 against the dancer: place and height at the dancer's landings.  python feet_check.py"""

import numpy as np
from score import B_, K, OUT, SOLE, T, walk

LAND = [
    ("1 phải sang phải", "right", 1.05, 1.27),
    ("1 trái sang trái", "left", 2.0, 2.3),
    ("3 trái chấm 1", "left", 4.93, 5.03),
    ("3 trái chấm 2", "left", 5.40, 5.5),
    ("3 trái chấm 3", "left", 5.90, 6.0),
    ("3 trái chấm 4", "left", 6.37, 6.47),
    ("3 phải chấm 1", "right", 6.83, 6.93),
    ("3 phải chấm 2", "right", 7.30, 7.4),
    ("3 phải chấm 3", "right", 7.77, 7.87),
    ("3 phải chấm 4", "right", 8.25, 8.35),
    ("4 phải tới", "right", 8.73, 9.4),
    ("4 trái tới", "left", 9.20, 9.5),
    ("5 phải mũi chân", "right", 12.65, 14.2),
]
feet = B_["feet"] / K * 100
spread = feet[:, 0] - feet[:, 1]
print(
    "dancer: feet apart sideways (cm) at",
    {t: round(float(abs(spread[round(t * 30)]))) for t in (0.3, 1.15, 1.6, 2.1, 2.7, 5.0, 7.0, 16.5, 32.0)},
)
for label, name in (("v8", "van_su_nhu_y_be_gai_g1_v8"), ("v9", "van_su_nhu_y_be_gai_g1_v9")):
    w = walk(np.load(OUT / f"{name}.npz")["qpos"])
    foot = {s: w["P"][:, w["B"][f"{s}_ankle_roll_link"]] for s in SOLE}
    low = {s: 1000 * w["sole"][s][..., 2].min(1) for s in SOLE}
    print(
        label,
        "feet apart sideways (cm) at",
        {
            t: round(100 * float(foot["left"][round(t * 60), 1] - foot["right"][round(t * 60), 1]))
            for t in (0.3, 1.15, 1.6, 2.1, 2.7, 5.0, 7.0, 16.5, 32.0)
        },
    )
    for text, side, a, b in LAND:
        i, j = round(a * 60), round(b * 60)
        before = low[side][round((a - 0.35) * 60) : i].max()
        print(
            f"   {label} {text:18s} {a:5.2f}-{b:5.2f}: lowest point of that foot over the floor {low[side][i:j].min():5.1f}..{low[side][i:j].max():5.1f} mm; lifted before it {before:5.1f} mm"
        )
    slip = {}
    for s in SOLE:
        c = w["sole"][s].mean(1)[:, :2]
        speed = np.r_[0, np.linalg.norm(np.diff(c, axis=0), axis=1)] * 60
        on = w["sole"][s][..., 2].max(1) < 0.008
        slip[s] = np.where(on, speed, 0)
    both = np.maximum(slip["left"], slip["right"])
    k = np.flatnonzero(both > 0.03)
    print(
        "  ",
        label,
        "flat foot slides > 3 cm/s:",
        [
            (round(g[0] / 60, 2), round(g[-1] / 60, 2), f"{100 * both[g].sum() / 60:.1f} cm")
            for g in np.split(k, np.flatnonzero(np.diff(k) > 6) + 1)
            if len(k) and 100 * both[g].sum() / 60 > 1
        ][:20],
    )
