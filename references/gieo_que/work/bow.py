"""How far the dancer bows the head and the chest: three guesses from the picture (deg, + = forward and down)."""
from lib import *

w = np.load(E / "world.npz")
P = w["W"]
g = lambda v, s=2.0: gaussian_filter1d(v, s, axis=0)
sh, hp, nose = g(P[:, [5, 6]]).mean(1), g(P[:, [11, 12]]).mean(1), g(P[:, 0])
eyes, ears = g(P[:, [1, 2]]).mean(1), g(P[:, [3, 4]]).mean(1)
F = P[:, 23:91]
brow, chin, noseroot, nosetip, mouth = g(F[:, 17:27].mean(1)), g(F[:, 8]), g(F[:, 27]), g(F[:, 33]), g(F[:, 48:60].mean(1))
trunk = np.linalg.norm(sh - hp, axis=1)
face = (nose - sh)[:, 1]
h_ear = ears[:, 1] - eyes[:, 1]
base = np.percentile(h_ear, 40)
ear_deg = np.degrees(np.arcsin(np.clip((h_ear - base) / 0.10, -1, 1)))
# nose above the shoulders: 0.155 m up and 0.12 m forward in the neutral head (true size)
up, fw = np.percentile(face, 60), 0.12
theta = np.radians(np.linspace(-30, 60, 181))
model = up * np.cos(theta) - fw * np.sin(theta)
face_deg = np.degrees(np.interp(-face, -model[30:], theta[30:]))
ratio = (noseroot[:, 1] - nosetip[:, 1]) / (nosetip[:, 1] - chin[:, 1])
print("neutral: nose above shoulders %.3f m, ears above eyes %.3f m, nose ratio %.2f" % (up, base, np.median(ratio)))
import sys
step = float(sys.argv[1]) if len(sys.argv) > 1 else 0.25
print("  time  trunk cm  nose-shoulder cm  bow by height  bow by ears  nose/chin ratio")
for t in np.arange(0, 56.2, step):
    i = min(int(round(t * 30)), N - 1)
    print("%6.2f %6.1f %6.1f %6.0f %6.0f %6.2f" % (t, 100 * trunk[i], 100 * face[i], face_deg[i], ear_deg[i], ratio[i]))
np.savez(E / "bow.npz", t=np.arange(len(face)) / 30, face=face_deg, ear=ear_deg, ratio=ratio, trunk=trunk)
