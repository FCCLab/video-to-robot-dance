"""Where the pulse of the dancer gets lost: measured, planned (curve), planned (keys), built.  python pulse_loss.py motion.npz"""
import sys
import numpy as np
import yaml
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, percentile_filter
from lib import *
from curves import robot, PER, FIRST

H = np.load(E / "her_curves.npz"); w = np.load(E / "wanted_body.npz")
plan = yaml.safe_load(open(E / "than.yaml"))
k = sorted(k for k in plan["keys"] if plan["keys"][k][1] is not None)
f = PchipInterpolator(k, [plan["keys"][x][1] for x in k])
R = robot(sys.argv[1])

def detr(z, fps, win=1.6):
    n = int(win * fps) | 1
    return z - gaussian_filter1d(percentile_filter(z, 50, size=n), win * fps / 3)

t60 = np.arange(0, 56.2, 1 / 60)
rows = {"dancer": (H["t"], H["z"], 30), "plan curve": (w["t"], -w["drop"], 30), "plan keys": (t60, -f(t60), 60), "robot": (R["t"], R["z"], 60)}
for a, b in ((0.3, 5.2), (5.2, 7.3), (7.3, 14.4), (14.4, 21.4), (21.9, 25.5), (25.5, 29.5), (29.5, 33.0), (33.0, 37.0), (37.0, 43.0), (43.0, 50.3), (50.3, 53.8), (53.8, 56.2)):
    line = f"{a:5.1f}-{b:5.1f} "
    for name, (t, z, fps) in rows.items():
        d = detr(z, fps) * 100
        s = (t >= a) & (t < b)
        ph = ((t[s] - FIRST) / PER) % 1
        c = 2 * abs(np.mean(d[s] * np.exp(-2j * np.pi * ph)))
        line += f"| {name} std {d[s].std():.2f} beat {c:.2f} p2p {np.percentile(d[s], 95) - np.percentile(d[s], 5):.1f} "
    print(line)
print("knee straightest (deg), 1 % / 10 % / median:", [np.percentile(np.degrees(R["q"][:, c]), [1, 10, 50]).round(0) for c in (10, 16)] if "q" in R else "")
