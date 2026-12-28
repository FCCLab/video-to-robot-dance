"""Where a sole that touches the floor moves sideways.  python slip.py name"""

from score import *

q = np.load(OUT / f"{sys.argv[1]}.npz")["qpos"]
w = walk(q)
n = len(q)
for s in SOLE:
    z = w["sole"][s][..., 2]
    pts = w["sole"][s][..., :2]
    sp = np.zeros(n)
    # speed of the points that are really on the floor (lower than 3 mm in this and the last frame)
    for i in range(1, n):
        on = (z[i] < 0.003) & (z[i - 1] < 0.003)
        if on.any():
            sp[i] = np.linalg.norm(pts[i][on] - pts[i - 1][on], axis=1).max() * 60
    print(
        s,
        "points on the floor: slide >3 cm/s in %.1f%% of the frames" % (100 * (sp > 0.03).mean()),
        [(a, b, c) for a, b, c in runs(sp > 0.03, 100 * sp)],
    )
    tot = [(a, b, round(float(sp[int(a * 60) : int(b * 60) + 1].sum() / 60 * 1000), 1)) for a, b, _ in runs(sp > 0.005, 100 * sp)]
    print("   way slid mm:", [x for x in tot if x[2] > 1.5])
