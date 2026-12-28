"""Turning points of the dancer's body curves -> few keys (PCHIP through them stays within tol of the measured curve)."""

from lib import *
from scipy.interpolate import PchipInterpolator
from scipy.signal import find_peaks

K = 1.155
T = np.arange(N) / 30
B_ = np.load(E / "dancer_body.npz")
O = np.load(E / "orient.npz")
g = lambda v, s: gaussian_filter1d(v, s, axis=0)
base = lambda v: v - np.median(v[2:15])
sh = 100 * base(g(B_["sh"][:, 1], 1.0)) / K
hp = 100 * base(g(B_["hip"][:, 1], 1.0)) / K
lean = O["lean"]
shc = sh + 39 * (1 - np.cos(np.radians(lean)))  # cm, the lean taken out
height = 0.7 * shc + 0.3 * hp
side = 100 * g(0.5 * (B_["hip"][:, 0] + B_["sil"]), 2.0) / K  # cm from the middle of the resting feet


def keys(curve, tol, prom, t0=0.0, t1=33.3, most=400):
    i0, i1 = int(round(t0 * 30)), min(N - 1, int(round(t1 * 30)))
    c = curve
    k = {i0, i1}
    for s in (1, -1):
        p, _ = find_peaks(s * c[i0 : i1 + 1], prominence=prom)
        k |= set((p + i0).tolist())
    while len(k) < most:
        a = np.array(sorted(k))
        f = PchipInterpolator(a, c[a])(np.arange(i0, i1 + 1))
        e = np.abs(f - c[i0 : i1 + 1])
        j = int(e.argmax())
        if e[j] < tol:
            break
        k.add(i0 + j)
    a = np.array(sorted(k))
    return a / 30, c[a]


if __name__ == "__main__":
    for n, c, tol, prom in (
        ("height cm", height, 0.9, 0.8),
        ("lean deg", lean, 1.3, 1.5),
        ("hip line deg", O["hip_line"], 1.5, 1.5),
        ("hip side cm", side, 1.0, 1.0),
    ):
        a, v = keys(c, tol, prom)
        print(n, len(a))
        print("  " + "  ".join(f"{x:.2f}:{y:.1f}" for x, y in zip(a, v)))
    for x in (14.9, 23.5, 31.3, 7.9, 16.6, 17.9):
        i = int(x * 30)
        print(x, "shoulders", sh[i].round(1), "hips", hp[i].round(1), "lean", lean[i].round(1))
