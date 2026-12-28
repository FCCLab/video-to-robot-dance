"""Turn of chest, hips and face of the dancer from apparent widths (true scale) and face points."""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from lib import *
w = np.load(E / "world.npz"); P = w["W"].astype(float); H = np.load(E / "her_curves.npz")
G = lambda v, s=1.5: gaussian_filter1d(v, s, axis=0)
sw = G(np.linalg.norm(P[:, 5] - P[:, 6], axis=1)); hw = G(np.linalg.norm(P[:, 11] - P[:, 12], axis=1))
F = P[:, 23:91]                                    # 68 face points; 0..16 jaw (picture left to right), 30 nose tip, 27 nose root
jaw = (F[:, 0:3].mean(1) + F[:, 14:17].mean(1)) / 2; wide = np.abs(F[:, 14:17, 0].mean(1) - F[:, 0:3, 0].mean(1))
face = np.degrees(np.arcsin(np.clip(1.25 * G(F[:, 30, 0] - jaw[:, 0]) / (G(wide) / 2 + 1e-6), -1, 1)))
nod = G(F[:, 30, 1] - (F[:, 36:48, 1].mean(1)))     # nose tip below the eyes: more = looks down
s0, h0 = np.percentile(sw, 90), np.percentile(hw, 90)
print("shoulder width 90%", s0, "hip width 90%", h0)
cy = np.degrees(np.arccos(np.clip(sw / s0, 0, 1))); hy = np.degrees(np.arccos(np.clip(hw / h0, 0, 1)))
np.savez(E / "yaw.npz", chest=cy, hip=hy, face=face, nod=nod)
for t in np.arange(0, 57.2, 0.2):
    i = min(int(round(t * 30)), N - 1)
    print(f"{t:5.1f} shoulders {sw[i]*100:4.0f} cm -> {cy[i]:3.0f}  hips {hw[i]*100:4.0f} -> {hy[i]:3.0f}  face {face[i]:4.0f}  nose below eyes {nod[i]*100:4.1f}  3D chest {H['chest_yaw'][i]:4.0f} pelvis {H['pelvis_yaw'][i]:4.0f}", end="   |  " if round(t * 5) % 2 == 0 else "\n")
