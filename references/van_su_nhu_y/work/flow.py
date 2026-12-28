"""Is the robot as fluid as the dancer, and in time?  python flow.py name ...
Wrist and elbow paths in the picture, from the middle of the shoulders (m): speed, acceleration, jerk (below 7 Hz for both) and lag."""

from scipy.signal import butter, filtfilt
from score import A, B_, K, MASK, N, OUT, T, fingertip, np, sys, walk


def low(x, hz=7.0):
    b, a = butter(3, hz / 15)
    return filtfilt(b, a, x, axis=0)


def rates(path):
    v = np.gradient(low(path), axis=0) * 30
    a = np.gradient(v, axis=0) * 30
    j = np.gradient(a, axis=0) * 30
    return [np.sqrt((x[MASK] ** 2).sum(-1).mean()) for x in (v, a, j)]


def lag(robot, dancer, most=9):
    """ms, + = the robot comes later (speeds compared, 10x finer than the frames)."""
    fine = np.arange(0.6, 33.0, 1 / 300)
    dr = np.stack([np.interp(fine, T, x) for x in np.gradient(low(robot), axis=0).T], 1)
    best = []
    for k in range(-most * 5, most * 5 + 1):
        dd = np.stack([np.interp(fine - k / 300, T, x) for x in np.gradient(low(dancer), axis=0).T], 1)
        best.append((dr * dd).sum() / np.sqrt((dr**2).sum() * (dd**2).sum()))
    k = int(np.argmax(best))
    return (k - most * 5) / 0.3, best[k]


print(
    "dancer                          ",
    {f"{s[0]} {k}": [round(float(x), 1) for x in rates(A[f"{s}_{k}"])] for s in ("right", "left") for k in ("wr", "el")},
)
for name in sys.argv[1:]:
    q = np.load(OUT / f"{name}.npz")["qpos"]
    w = walk(q)
    P, M, B = w["P"], w["M"], w["B"]
    at = np.clip(np.round(T * 60).astype(int), 0, len(q) - 1)
    middle = (P[at][:, B["left_shoulder_pitch_link"]] + P[at][:, B["right_shoulder_pitch_link"]]) / 2
    out, late = {}, {}
    for s, sg in (("right", -1), ("left", 1)):
        for k, link in (("wr", "wrist_yaw"), ("el", "elbow")):
            path = ((P[at][:, B[f"{s}_{link}_link"]] - middle) * [1, sg, 1])[:, 1:]
            out[f"{s[0]} {k}"] = [round(float(x), 1) for x in rates(path)]
            late[f"{s[0]} {k}"] = tuple(np.round(lag(path, A[f"{s}_{k}"]), 2))
        tip = (fingertip(M[at][:, B[f"{s}_wrist_yaw_link"]], sg) * [1, sg, 1])[:, 1:]
        late[f"{s[0]} fingers"] = tuple(np.round(lag(tip, A[f"{s}_fing"] * np.clip(A[f"{s}_hand"], 0, 1)[:, None]), 2))
    late["height"] = tuple(np.round(lag(middle[:, 2:], B_["sh"][:, 1:2] / K), 2))
    late["shoulders side"] = tuple(np.round(lag(middle[:, 1:2], B_["sh"][:, :1] / K), 2))
    print(f"{name:32s}", out)
    print(" lag ms, likeness:", {k: (float(a), float(b)) for k, (a, b) in late.items()})
