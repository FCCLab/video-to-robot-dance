"""Moments where a robot elbow or wrist speeds up clearly more than the dancer's around that time (could look like a twitch).
python twitch.py name"""

from score import A, K, OUT, T, gaussian_filter1d, np, sys, walk

name = sys.argv[1]
q = np.load(OUT / f"{name}.npz")["qpos"]
w = walk(q)
at = np.clip(np.round(T * 60).astype(int), 0, len(q) - 1)
get = lambda link: w["P"][at][:, w["B"][link]]  # noqa: E731
middle = (get("left_shoulder_pitch_link") + get("right_shoulder_pitch_link")) / 2


def acc(c):
    c = gaussian_filter1d(c, 1.0, axis=0)
    return np.linalg.norm(np.gradient(np.gradient(c, 1 / 30, axis=0), 1 / 30, axis=0), axis=1)


for s, sg in (("right", -1), ("left", 1)):
    for part, link, key in (("elbow", f"{s}_elbow_link", "el"), ("wrist", f"{s}_wrist_yaw_link", "wr")):
        mine = acc((get(link) - middle)[:, 1:])
        hers = acc(A[f"{s}_{key}"])
        near = np.array([hers[max(0, i - 4) : i + 5].max() for i in range(len(hers))])
        k = np.flatnonzero((mine > 1.5 * near) & (mine > 8))
        groups = [g for g in np.split(k, np.flatnonzero(np.diff(k) > 3) + 1) if len(g)]
        print(
            f"{s} {part}: 99% {np.percentile(mine, 99):.0f} (dancer {np.percentile(hers, 99):.0f}) m/s2; more than the dancer at:",
            "; ".join(
                f"{T[g[mine[g].argmax()]]:.2f} ({mine[g].max():.0f} against {near[g[mine[g].argmax()]]:.0f})" for g in groups
            ),
        )
