"""How the body rises and sinks inside a beat (dancer x0.84 and v9)."""
import numpy as np
from scipy.ndimage import gaussian_filter1d, percentile_filter
from scipy.signal import find_peaks
from lib import *
from curves import robot, PER, FIRST
H = np.load(E / "her_curves.npz")
t = H["t"]
def detr(z, fps, win=1.6):
    k = int(win * fps) | 1
    return z - gaussian_filter1d(percentile_filter(z, 50, size=k), win * fps / 3)
import sys
rows = [("dancer hips", t, H["z"], 30), ("dancer shoulders", t, H["sz"], 30)]
for name in sys.argv[1:] or ["gieo_que_ao_den_g1_v9"]:
    R = robot(name)
    rows += [(f"{name} hips", R["t"], R["z"], 60), (f"{name} shoulders", R["t"], R["sz"], 60)]
for nm, tt, z, fps in rows:
    d = detr(z, fps) * 100
    print(nm)
    for a, b in ((7.3, 21.4), (21.9, 29.5), (29.5, 37.0), (37.0, 50.3), (50.3, 56.2)):
        s = (tt >= a) & (tt < b); ph = ((tt[s] - FIRST) / PER) % 1
        m = [d[s][(ph >= k / 8) & (ph < (k + 1) / 8)].mean() for k in range(8)]
        ph2 = ((tt[s] - FIRST) / PER) % 2
        c = np.abs(np.mean(d[s] * np.exp(-2j * np.pi * ph))) * 2; c2 = np.abs(np.mean(d[s] * np.exp(-1j * np.pi * ph2))) * 2
        print(f"  {a:5.1f}-{b:5.1f}  std {d[s].std():.1f} cm; by eighth of the beat", np.round(m, 1), f" once a beat {c:.1f} cm, once in two beats {c2:.1f} cm")
z = gaussian_filter1d(H["z"], 1.0) * 100
lo, _ = find_peaks(-z, prominence=0.8); hi, _ = find_peaks(z, prominence=0.8)
f = lambda i: (t[i] - FIRST) / PER
print("hip lowest at (s / beat):", " ".join(f"{t[i]:.2f}/{f(i):.1f}" for i in lo))
print("hip highest at:", " ".join(f"{t[i]:.2f}/{f(i):.1f}" for i in hi))
