"""Where the robot's elbows or wrists are far from the dancer's in the picture.  python elbows.py name [limit cm]"""

from score import A, OUT, T, fingertip, np, sys, walk

name = sys.argv[1]
limit = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
q = np.load(OUT / f"{name}.npz")["qpos"]
w = walk(q)
at = np.clip(np.round(T * 60).astype(int), 0, len(q) - 1)
get = lambda link: w["P"][at][:, w["B"][link]]  # noqa: E731
middle = (get("left_shoulder_pitch_link") + get("right_shoulder_pitch_link")) / 2
for s, sg in (("right", -1), ("left", 1)):
    for part, link, key in (("elbow", f"{s}_elbow_link", "el"), ("wrist", f"{s}_wrist_yaw_link", "wr")):
        d = 100 * (((get(link) - middle) * [1, sg, 1])[:, 1:] - A[f"{s}_{key}"])
        e = np.linalg.norm(d, axis=1)
        k = np.flatnonzero(e > limit)
        groups = [g for g in np.split(k, np.flatnonzero(np.diff(k) > 3) + 1) if len(g) > 1]
        print(
            f"{s} {part}: mean {e.mean():.1f}, over {limit:g} cm:",
            "; ".join(f"{T[g[0]]:.2f}-{T[g[-1]]:.2f} out {d[g, 0].mean():+.0f} up {d[g, 1].mean():+.0f}" for g in groups),
        )
