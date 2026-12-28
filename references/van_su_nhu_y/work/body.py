"""Curves of the dancer's body in world coordinates (units; x = to her LEFT = right in the picture, from XC) + v8."""

from lib import *
from cvplot import *
from robot import run
from sheet import XC, K

z = np.load(E / "world0.npz")
W = z["W"]
WS = z["WS"]
F = z["F"]
t = np.arange(N) / 30
sl = np.load(E / "silh.npz")
g = lambda v, s=1.0: gaussian_filter1d(v, s, axis=0)
face = [0, 1, 2, 3, 4]


def fill(v):
    ok = ~np.isnan(v)
    return np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok])


head = W[:, face].mean(1)[:, :2]
sh = W[:, [5, 6]].mean(1)[:, :2]
hip = W[:, [11, 12]].mean(1)[:, :2]
kn = W[:, [13, 14]].mean(1)[:, :2]
for v in (head, sh, hip, kn):
    v[:, 0] -= XC
feet = F[..., 0] - XC
sil = np.stack([fill(sl["mid"][:, j]) for j in (2, 3, 4)], 1).mean(1)
hem = fill(sl["hem"])
np.savez(E / "dancer_body.npz", t=t, head=head, sh=sh, hip=hip, knee=kn, feet=feet, sil=sil, hem=hem)
if __name__ == "__main__":
    q, P, M, com, B = run(sys.argv[1] if len(sys.argv) > 1 else BASE)
    tt = np.arange(len(q)) / 60
    p = P[:, B["pelvis"]] * K
    s = (P[:, B["left_shoulder_roll_link"]] + P[:, B["right_shoulder_roll_link"]]) / 2 * K
    h = (P[:, B["torso_link"]] + np.einsum("iab,b->ia", M[:, B["torso_link"]], [0, 0, 0.40])) * K
    rf = np.stack([P[:, B["left_ankle_roll_link"], 1], P[:, B["right_ankle_roll_link"], 1]], 1) * K
    base = lambda v, tm: 100 * (v - np.median(v[(tm >= 0.05) & (tm < 0.5)]))
    for part, (a, b) in enumerate(((0, 11.2), (11, 22.2), (22, 33.3))):
        kw = dict(beats=beats, strong=strong)
        XL = (a, b)
        X0 = 2000
        A = Panel(X0, 330, XL, (-40, 45), "SIDE x (1/100 units, + = her left): feet thin", yt=10, **kw)
        A.line(t, 100 * g(feet[:, 0]), (200, 200, 120), 1).line(t, 100 * g(feet[:, 1]), (120, 200, 200), 1)
        A.line(t, 100 * g(head[:, 0]), BLACK, 2, "head").line(t, 100 * g(sh[:, 0]), RED, 2, "shoulders").line(
            t, 100 * g(hip[:, 0]), BLUE, 2, "hip kp"
        ).line(t, 100 * g(sil), GREEN, 2, "dress at hip")
        Bp = (
            Panel(X0, 240, XL, (-40, 45), "ROBOT side x same scale", yt=10, **kw)
            .line(tt, 100 * rf[:, 0], (200, 200, 120), 1)
            .line(tt, 100 * rf[:, 1], (120, 200, 200), 1)
            .line(tt, 100 * h[:, 1], BLACK, 2, "head")
            .line(tt, 100 * s[:, 1], RED, 2, "shoulders")
            .line(tt, 100 * p[:, 1], BLUE, 2, "pelvis")
        )
        C = Panel(X0, 330, XL, (-20, 14), "HEIGHT change (1/100 units) from standing still", yt=5, **kw)
        C.line(t, base(g(head[:, 1]), t), BLACK, 2, "head").line(t, base(g(sh[:, 1]), t), RED, 2, "shoulders").line(
            t, base(g(hip[:, 1]), t), BLUE, 2, "hip kp"
        ).line(t, base(g(hem), t), GREEN, 1, "hem")
        D_ = (
            Panel(X0, 200, XL, (-20, 14), "ROBOT height", yt=5, **kw)
            .line(tt, base(h[:, 2], tt), BLACK, 2, "head")
            .line(tt, base(s[:, 2], tt), RED, 2, "shoulders")
            .line(tt, base(p[:, 2], tt), BLUE, 2, "pelvis")
        )
        ln = np.degrees(np.arctan2(g(sh[:, 0]) - g(hip[:, 0]), g(sh[:, 1]) - g(hip[:, 1])))
        hr = np.degrees(
            np.arctan2(g(W[:, [1, 2], 0].mean(1) - XC - 0 * W[:, 0, 0]) - g(sh[:, 0]), g(W[:, [1, 2], 1].mean(1)) - g(sh[:, 1]))
        )
        eye = np.degrees(np.arctan2(g(W[:, 1, 1] - W[:, 2, 1]), g(W[:, 1, 0] - W[:, 2, 0])))
        shl = np.degrees(np.arctan2(g(W[:, 5, 1] - W[:, 6, 1]), g(W[:, 5, 0] - W[:, 6, 0])))
        rl = np.degrees(np.arctan2(s[:, 1] - p[:, 1], s[:, 2] - p[:, 2]))
        E_ = (
            Panel(X0, 260, XL, (-32, 32), "LEAN deg (+ = to her left)", yt=8, **kw)
            .line(t, ln, RED, 2, "trunk hip->shoulders")
            .line(t, -eye, BLACK, 2, "head roll (eyes)")
            .line(tt, rl, BLUE, 2, "robot trunk")
        )
        F_ = Panel(X0, 200, XL, (-32, 32), "shoulder line deg (+ = her left shoulder higher)", yt=8, **kw).line(
            t, shl, RED, 2, "dancer"
        )
        cv2.imwrite(str(E / f"body{part}.png"), np.vstack([x.im for x in (A, Bp, C, D_, E_, F_)]))
