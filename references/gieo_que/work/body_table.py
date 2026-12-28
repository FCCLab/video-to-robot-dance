"""How much of the dancer's body movement a robot motion keeps: correlation, slope (1 = same size) and median difference.
python body_table.py motion [motion ...]"""
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d, percentile_filter
from lib import *
from curves import robot

H = np.load(E / "her_curves.npz"); Y = np.load(E / "yaw.npz")
t = H["t"]; use = (t >= 0.2) & (t <= 56.1)

def quick(v, fps=30, win=1.6):
    """Movement around the slow mean (body rise and hip side also carry the walk through the room)."""
    n = int(win * fps) | 1
    return v - gaussian_filter1d(percentile_filter(v, 50, size=n), win * fps / 3)

soft = lambda v: gaussian_filter1d(v, 1.0)
rows = [("hips rise and sink (cm)", "z", 100, True), ("shoulders rise and sink (cm)", "sz", 100, True), ("hips to the side (cm)", "hipx", 100, True),
        ("chest leans to the side (deg)", "lean", 1, False), ("shoulder line (deg)", "chest_roll", 1, False), ("hip line (deg)", "pelvis_roll", 1, False)]
for name in sys.argv[1:]:
    R = robot(name)
    print(name)
    for label, key, unit, relative in rows:
        her = soft(H[key]) * unit
        rob = np.interp(t, R["t"], soft(R[key])) * unit
        if relative:
            her, rob = quick(her), quick(rob)
        a, b = her[use], rob[use]
        c = np.corrcoef(a, b)[0, 1]
        slope = c * b.std() / a.std()
        print(f"  {label:32s} dancer std {a.std():4.1f}  robot std {b.std():4.1f}  correlation {c:5.2f}  slope {slope:5.2f}  mean robot - dancer {np.mean(b - a):5.1f}  median |diff| {np.median(np.abs(b - a)):4.1f}")
