"""How far the head goes sideways from the hips: dancer x 0.84 against robots.  python head_side.py motion [motion ...]"""
import sys
import mujoco
import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.signal import find_peaks
from lib import *
import choreograph as ch

P = np.load(E / "world.npz")["W"].astype(float); t = np.arange(N) / 30
soft = lambda v: gaussian_filter1d(median_filter(v, 5), 1.0)
her = (soft(P[:, [3, 4], 0].mean(1)) - soft(P[:, [11, 12], 0].mean(1))) * 84
her_up = (soft(P[:, [3, 4], 1].mean(1)) - soft(P[:, [11, 12], 1].mean(1))) * 84
m = ch.robot_model(); d = mujoco.MjData(m)
head = [g for g in range(m.ngeom) if m.geom_dataid[g] >= 0 and "head" in m.mesh(m.geom_dataid[g]).name]
print("head geoms", [m.mesh(m.geom_dataid[g]).name for g in head])
use = (t > 0.2) & (t < 56.1)
print("dancer: head", her[use].min().round(1), "...", her[use].max().round(1), "cm; mean", her[use].mean().round(1), "std", her[use].std().round(1))
for name in sys.argv[1:]:
    q = np.load(name if "/" in name else OUT / f"{name}.npz")["qpos"]
    rob = []
    for x in q[::2][:N]:
        d.qpos[:] = x; mujoco.mj_kinematics(m, d)
        hips = (d.body("left_hip_roll_link").xpos + d.body("right_hip_roll_link").xpos) / 2
        rob.append((d.geom_xpos[head[0]] - hips)[1] * 100)
    rob = np.array(rob); n = min(len(rob), N); a, b = her[:n][use[:n]], soft(rob)[:n][use[:n]]
    c = np.corrcoef(a, b)[0, 1]
    print(name, "std", b.std().round(1), "mean", b.mean().round(1), "correlation", c.round(2), "slope", (c * b.std() / a.std()).round(2), "median |diff| cm", np.median(np.abs(a - b)).round(1))
    r = soft(rob); rows = []
    for sign in (1, -1):
        peaks, _ = find_peaks(sign * her, prominence=4)
        rows += [(t[i], her[i], r[i]) for i in peaks if i < n and t[i] < 56.2]
    print("  ".join(f"{x:.2f}:{y:.0f}/{z:.0f}" for x, y, z in sorted(rows)))
