"""How much later the repeated part (steps 10-12) really comes: best time shift between both passes, per curve."""

from bodykeys import height
from score import A, B_, K, O, gaussian_filter1d, np

F = np.arange(999) / 30
curves = {"height": height, "lean": O["lean"], "hip line": O["hip_line"], "hips side": B_["hip"][:, 0] / K}
for s in ("right", "left"):
    for j, axis in enumerate(("out", "up")):
        curves[f"{s} wrist {axis}"] = A[f"{s}_wr"][:, j]
        curves[f"{s} fingers {axis}"] = A[f"{s}_fing"][:, j]
for name, c in curves.items():
    c = gaussian_filter1d(np.asarray(c, float), 1.0)
    out = []
    for a, b in ((17.0, 19.0), (19.0, 21.0), (21.0, 22.9)):
        t = np.arange(a, b, 1 / 120)
        x = np.interp(t, F, c)
        shifts = np.arange(7.50, 7.86, 0.005)
        err = [np.std(x - np.interp(t + s, F, c)) for s in shifts]
        out.append(shifts[int(np.argmin(err))])
    print(f"{name:20s}", " ".join(f"{x:.3f}" for x in out))
