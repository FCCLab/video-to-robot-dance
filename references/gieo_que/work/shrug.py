"""How far the dancer's shoulders rise with the arms: shoulder to hip along the trunk, and nose above the shoulders (cm, robot size)."""
from lib import *

w = np.load(E / "world.npz")
P = w["W"]
g = lambda v: gaussian_filter1d(v, 1.2, axis=0)
sh, hp, nose = g(P[:, [5, 6]]), g(P[:, [11, 12]].mean(1)), g(P[:, 23:91].mean(1))
el, wr = g(P[:, [7, 8]]), g(P[:, [9, 10]])
mid = sh.mean(1)
axis = mid - hp
long = np.linalg.norm(axis, axis=1)
axis /= long[:, None]
face = np.sum((nose - mid) * axis, 1)
each = np.sum((sh - hp[:, None]) * axis[:, None], 2)
lift = el[:, :, 1] - sh[:, :, 1]
print("trunk length median %.1f cm, face above the shoulders median %.1f cm" % (84 * np.median(long), 84 * np.median(face)))
for name, a, b in (("low arms", 40.3, 40.6), ("V", 11.2, 11.5), ("V2", 18.75, 19.0), ("temples", 39.33, 39.55), ("hands high", 39.13, 39.23), ("temples2", 43.05, 43.2), ("temples3", 46.85, 47.0), ("left sky", 26.2, 26.35), ("right sky", 27.15, 27.3), ("lasso", 52.5, 52.6), ("lasso2", 54.35, 54.45), ("hips", 22.2, 22.6), ("heart", 28.9, 29.3), ("wings", 24.2, 24.3), ("forehead", 19.33, 19.4), ("flat", 19.47, 19.53), ("thrown", 5.8, 6.1)):
    s = slice(int(a * 30), int(b * 30) + 1)
    print("%-11s trunk %5.1f  left shoulder %5.1f right %5.1f  face %5.1f   elbow above shoulder L %5.1f R %5.1f" % (name, 84 * np.median(long[s]), 84 * np.median(each[s, 0]), 84 * np.median(each[s, 1]), 84 * np.median(face[s]), 84 * np.median(lift[s, 0]), 84 * np.median(lift[s, 1])))
