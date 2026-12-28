"""Difference to the dancer for each step of the dance, robots side by side.  python per_step.py motion [motion ...]

arm   wrist, from the directions of upper arm and forearm (robot lengths), cm, median / 90 %
hand  direction of the hand in the picture, deg, median (only where the dancer's hand lies in the picture plane)
hips  to the side, around the slow mean, cm, median; lean = chest to the side, deg, median
up    how much the hips rise and sink (standard deviation, cm): dancer first, then each robot
"""

import sys

import numpy as np
import yaml
from scipy.ndimage import gaussian_filter1d

import arms_miss
import body_table
from curves import robot as body_of
from lib import D, E, N

LAST = 56.1
steps = yaml.safe_load((D / "gieo_que_ao_den_ten_buoc.yaml").read_text())
starts = sorted(steps)
names = sys.argv[1:]
her, curves = arms_miss.her(), np.load(E / "her_curves.npz")
t = np.arange(N) / 30
soft = lambda v: gaussian_filter1d(v, 1.0)  # noqa: E731


def arms(X, scale=(1.0, 1.0)):
    pick = slice(1, 3) if X["wri"].shape[-1] == 3 else slice(0, 2)
    return (X["elb"] - X["sho"])[..., pick] * scale[0] + (X["wri"] - X["elb"])[..., pick] * scale[1]


def hand(X):
    pick = slice(1, 3) if X["wri"].shape[-1] == 3 else slice(0, 2)
    return (X["tip"] - X["wri"])[..., pick]


want, her_hand = arms(her, (0.185 / 0.2275, 0.184 / 0.2285)), hand(her)
big = np.linalg.norm(her_hand, axis=-1) > 0.55 * np.percentile(np.linalg.norm(her_hand, axis=-1), 95)
table = {}
for name in names:
    R, B = arms_miss.robot(name), body_of(name)
    n = min(N, len(R["wri"]))
    miss = np.linalg.norm(want[:n] - arms(R)[:n], axis=-1) * 100
    a, b = her_hand[:n], hand(R)[:n]
    angle = np.degrees(np.abs((np.arctan2(a[..., 1], a[..., 0]) - np.arctan2(b[..., 1], b[..., 0]) + np.pi) % (2 * np.pi) - np.pi))
    angle[~big[:n]] = np.nan
    on = lambda key: np.interp(t, B["t"], soft(B[key]))  # noqa: B023, E731
    side = body_table.quick(on("hipx") * 100) - body_table.quick(soft(curves["hipx"]) * 100)
    table[name] = (miss, angle, np.abs(side), np.abs(on("lean") - soft(curves["lean"])), body_table.quick(on("z") * 100))
her_up = body_table.quick(soft(curves["z"]) * 100)
print("step".ljust(42) + "".join(f"| {n.split('/')[-1][-12:]:>12s}: arm 50/90 hand hips lean " for n in names) + "| up: dancer, robots")
for k, a in enumerate(starts):
    b = starts[k + 1] if k + 1 < len(starts) else LAST
    inside = (t >= a) & (t < min(b, LAST))
    line = f"{a:5.2f} {steps[a][0]:36s}"
    for name in names:
        miss, angle, side, lean, _ = table[name]
        use = inside[: len(miss)]
        line += f"|      {np.median(miss[use]):4.1f}/{np.percentile(miss[use], 90):4.1f}  {np.nanmedian(angle[use]):4.0f}  {np.median(side[inside]):4.1f}  {np.median(lean[inside]):4.1f}   "
    line += f"| {her_up[inside].std():4.1f} " + " ".join(f"{table[n][4][inside].std():4.1f}" for n in names)
    print(line)
