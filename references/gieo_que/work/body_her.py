"""Body angles of the dancer over time (her left = +).  Saved to body.npz.
side/height from the picture plane (camera roll removed), turn and forward bend from the 3D skeleton."""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from lib import *

w = np.load(E / "world.npz")
P = w["W"].astype(float)  # frame, 133, (X her left, Y up) metres
G = lambda v, s=1.2: gaussian_filter1d(v, s, axis=0)
k3 = np.load(OUT / "gieo_que_ao_den_3d.npz")
print({k: k3[k].shape for k in k3.files})
hipL, hipR = P[:, 11], P[:, 12]
shL, shR = P[:, 5], P[:, 6]
hip, sh = (hipL + hipR) / 2, (shL + shR) / 2
head = P[:, 23:91].mean(1)
print("hip width", np.median(np.linalg.norm(hipL - hipR, axis=1)), "shoulder width", np.median(np.linalg.norm(shL - shR, axis=1)))
ang = lambda a, b: np.degrees(np.arctan2(a[:, 1] - b[:, 1], a[:, 0] - b[:, 0]))
out = dict(
    hip=G(hip), sh=G(sh), head=G(head),
    pelvis_roll=G(ang(hipL, hipR)),      # + = her left hip higher
    chest_roll=G(ang(shL, shR)),         # + = her left shoulder higher
    lean=G(np.degrees(np.arctan2(sh[:, 0] - hip[:, 0], sh[:, 1] - hip[:, 1]))),   # + = chest to her left of the hip
    head_lean=G(np.degrees(np.arctan2(head[:, 0] - sh[:, 0], head[:, 1] - sh[:, 1]))),
)
np.savez(E / "body2d.npz", **out)
for k, v in out.items():
    if v.ndim == 1:
        print(f"{k:12s} median {np.median(v):6.1f}  5-95 {np.percentile(v,5):6.1f} {np.percentile(v,95):6.1f}")
