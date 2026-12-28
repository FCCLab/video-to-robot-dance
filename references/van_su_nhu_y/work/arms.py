"""Dancer's arms in robot metres from the middle of the shoulders: [forward, outward, up]; forward from the bone lengths (sign: forward).
python arms.py t0 t1 step  -> table; saves arms.npz"""

from lib import *
from robot import run

z = np.load(E / "world0.npz")
W = z["WS"].copy()
K = 1.155
W = gaussian_filter1d(W, 0.7, axis=0)
mid = W[:, [5, 6]].mean(1)
t = np.arange(N) / 30
L1, L2, LH = 0.235, 0.245, 0.092  # units: upper arm, forearm (to the root of the hand), palm (root to middle knuckle)
R = {}
for s, (sh, el, wr, mc, tip, ix, pk) in {"left": (5, 7, 91, 100, 103, 96, 108), "right": (6, 8, 112, 121, 124, 117, 129)}.items():
    sg = 1 if s == "left" else -1
    a = W[:, el, :2] - W[:, sh, :2]
    b = W[:, wr, :2] - W[:, el, :2]
    h = W[:, tip, :2] - W[:, wr, :2]
    hp = W[:, mc, :2] - W[:, wr, :2]
    da = np.linalg.norm(a, axis=1)
    db = np.linalg.norm(b, axis=1)
    dh = np.linalg.norm(h, axis=1)
    fa = np.sqrt(np.maximum(L1**2 - da**2, 0))
    fb = np.sqrt(np.maximum(L2**2 - db**2, 0))
    o = lambda p: np.stack([sg * (p[:, 0] - mid[:, 0]), p[:, 1] - mid[:, 1]], 1) / K
    pal = W[:, pk, :2] - W[:, ix, :2]  # index knuckle -> little knuckle
    R[s] = dict(
        wr=o(W[:, wr]),
        el=o(W[:, el]),
        sh=o(W[:, sh]),
        fa=fa / K,
        fb=fb / K,
        fing=np.stack([sg * h[:, 0], h[:, 1]], 1) / np.maximum(dh, 1e-6)[:, None],
        hand=dh / 0.175,
        across=np.stack([sg * pal[:, 0], pal[:, 1]], 1) / K,
    )
np.savez(E / "arms.npz", t=t, **{f"{s}_{k}": v for s in R for k, v in R[s].items()})


def robot_arms(name):
    q, P, M, com, B = run(name)
    m = (P[:, B["left_shoulder_pitch_link"]] + P[:, B["right_shoulder_pitch_link"]]) / 2
    out = {}
    for s, sg in (("left", 1), ("right", -1)):
        for k, b in (("wr", "wrist_yaw"), ("el", "elbow")):
            out[s, k] = (P[:, B[f"{s}_{b}_link"]] - m) * [1, sg, 1]
        out[s, "fing"] = M[:, B[f"{s}_wrist_yaw_link"], :, 0] * [1, sg, 1]
        out[s, "palm"] = -sg * M[:, B[f"{s}_wrist_yaw_link"], :, 1] * [1, sg, 1]
    return out


if __name__ == "__main__":
    a, b, st = [float(v) for v in sys.argv[1:4]]
    name = sys.argv[4] if len(sys.argv) > 4 else BASE
    V = robot_arms(name)
    print(
        "t beat | side: wrist out up | elbow out up | depth upper fore | fingers out up (len) || robot wrist f o u | elbow f o u | fingers | palm"
    )
    for x in np.arange(a, b + 1e-6, st):
        i = int(round(x * 30))
        j = min(int(round(i * 2)), len(V["left", "wr"]) - 1)
        for s in ("right", "left"):
            r = R[s]
            f = lambda v: " ".join(f"{c:5.2f}" for c in v)
            print(
                f"{i / 30:5.2f} {(i / 30 - 0.09) / 0.48:5.2f} {s[0].upper()} | {f(r['wr'][i])} | {f(r['el'][i])} | {r['fa'][i]:.2f} {r['fb'][i]:.2f} | {f(r['fing'][i])} ({r['hand'][i]:.2f}) || {f(V[s, 'wr'][j])} | {f(V[s, 'el'][j])} | {f(V[s, 'fing'][j])} | {f(V[s, 'palm'][j])}"
            )
