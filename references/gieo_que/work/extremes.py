"""Extremes of the dancer's body curves and what a robot motion does there.  python extremes.py motion key [prominence]"""
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from lib import *
from curves import robot

H = np.load(E / "her_curves.npz"); t = H["t"]
key = sys.argv[2]; prominence = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
soft = lambda v: gaussian_filter1d(v, 1.0)
R = robot(sys.argv[1]); her = soft(H[key]); rob = np.interp(t, R["t"], soft(R[key]))
rows = []
for sign in (1, -1):
    peaks, _ = find_peaks(sign * her, prominence=prominence)
    rows += [(t[i], her[i], rob[i], (sign * rob[max(i - 4, 0): i + 5]).max() * sign) for i in peaks if t[i] < 56.2]
rows.sort()
print("time dancer robot (best within 0.13 s)")
print("  ".join(f"{a:.2f}:{b:.0f}/{c:.0f}({d:.0f})" for a, b, c, d in rows))
r = np.array(rows)
print("median robot/dancer at extremes over 5:", np.median(r[np.abs(r[:, 1]) > 5, 2] / r[np.abs(r[:, 1]) > 5, 1]).round(2))
