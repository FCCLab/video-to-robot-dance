"""When does each foot of the dancer stand still, and where?  Ground positions from world.npz (metres, X + = her left, Z + = towards the camera)."""
import numpy as np
from scipy.signal import savgol_filter
from lib import *

w = np.load(E / "world.npz")
F = w["feet"].astype(float)          # frame, 6 points, (X, Z)
print(F.shape, w.files)
fps = 30.0
T = np.arange(len(F)) / fps
S = savgol_filter(F, 5, 1, axis=0)
V = np.gradient(S, axis=0) * fps     # m/s
names = {"L": (0, 1, 2), "R": (3, 4, 5)}
out = {}
for side, (bt, st, he) in names.items():
    toe = (S[:, bt] + S[:, st]) / 2
    heel = S[:, he]
    vt = np.abs(np.gradient(toe, axis=0) * fps)
    vh = np.abs(np.gradient(heel, axis=0) * fps)
    still = (vh[:, 0] < 0.12) & (vt[:, 0] < 0.14) & (vh[:, 1] < 0.7) & (vt[:, 1] < 0.7)
    # close gaps of 1 frame, drop runs shorter than 3
    runs = []
    for i, s in enumerate(still):
        if not s:
            continue
        if runs and i - runs[-1][1] <= 2:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    runs = [r for r in runs if r[1] - r[0] >= 2]
    out[side] = runs
    print(side)
    for a, b in runs:
        h = np.median(heel[a : b + 1], 0)
        t = np.median(toe[a : b + 1], 0)
        print(f"  {T[a]:6.2f}-{T[b]:6.2f}  heel X {h[0]*100:6.1f} Z {h[1]*100:6.1f}   toe X {t[0]*100:6.1f} Z {t[1]*100:6.1f}   turned out {np.degrees(np.arctan2((t[0]-h[0]), max(t[1]-h[1],1e-3))):5.0f}")
np.savez(E / "still.npz", L=np.array(out["L"]), R=np.array(out["R"]))
