"""Homographies of the wall and of the floor of every frame to a reference frame."""

from lib import *
from multiprocessing import Pool

raw, sm, sc, bx = skel()
REFS = [480, 60, 150, 240, 300, 390, 570, 700, 800, 900]


def masks(i, H, W):
    p = sm[i]
    body = p[list(range(0, 23))]
    x0, x1 = body[:, 0].min() - 60, body[:, 0].max() + 60
    top = p[list(range(0, 5)) + list(range(23, 133)), 1].min() - 60
    feet = p[[15, 16, 17, 18, 19, 20, 21, 22]]
    hipw = p[[11, 12], 0]
    led = None
    wall = np.zeros((H, W), np.uint8)
    floor = np.zeros((H, W), np.uint8)
    # rough line between wall and floor: a bit above the ankles of the lead (found from the picture later); generous split
    foot_y = feet[:, 1].max()
    leg = foot_y - p[[11, 12], 1].mean()
    split = int(foot_y - 0.42 * leg)
    fsplit = int(foot_y - 0.10 * leg)
    wall[: max(0, split - 40), :] = 255
    floor[fsplit:, :] = 255
    wall[int(max(0, top)) :, int(max(0, x0)) : int(min(W, x1))] = 0
    fx0, fx1 = feet[:, 0].min() - 60, feet[:, 0].max() + 60
    floor[: int(foot_y + 15), int(max(0, fx0)) : int(min(W, fx1))] = 0
    return floor, wall


def job(i):
    cv2.setNumThreads(1)
    gray = cv2.cvtColor(frame(i), cv2.COLOR_BGR2GRAY)
    cl = cv2.createCLAHE(3.0, (12, 20)).apply(gray)
    out = []
    for g, s, m in zip(
        (cl, gray),
        (cv2.SIFT_create(4000, contrastThreshold=0.006, edgeThreshold=20), cv2.SIFT_create(3000, contrastThreshold=0.01)),
        masks(i, *gray.shape),
    ):
        k, d = s.detectAndCompute(g, m)
        out.append(
            (
                np.float32([a.pt for a in k]) if k else np.zeros((0, 2), np.float32),
                None if d is None else (d * 1.0).astype(np.uint8),
            )
        )
    return out


def match(a, b):
    (p1, d1), (p0, d0) = a, b
    if d1 is None or d0 is None or len(p1) < 8:
        return np.zeros((0, 2), np.float32), np.zeros((0, 2), np.float32)
    mt = cv2.BFMatcher().knnMatch(d1.astype(np.float32), d0.astype(np.float32), k=2)
    good = [x for x, y in mt if x.distance < 0.72 * y.distance]
    return np.float32([p1[g.queryIdx] for g in good]).reshape(-1, 2), np.float32([p0[g.trainIdx] for g in good]).reshape(-1, 2)


F = None


def pairjob(a):
    i, r, kind = a
    p, q = match(F[i][kind], F[r][kind])
    if len(p) < 10:
        return i, r, kind, None, 0, None, None
    M, mask = cv2.findHomography(p, q, cv2.RANSAC, 3.0)
    if M is None:
        return i, r, kind, None, 0, None, None
    m = mask[:, 0] > 0
    return i, r, kind, M, int(m.sum()), p[m], q[m]


if __name__ == "__main__":
    import pickle

    with Pool(10) as pool:
        F = pool.map(job, range(N), chunksize=8)
    print("features floor", np.median([len(f[0][0]) for f in F]), "wall", np.median([len(f[1][0]) for f in F]))
    jobs = [(i, r, k) for i in range(N) for r in REFS for k in (0, 1)]
    with Pool(10) as pool:
        R = pool.map(pairjob, jobs, chunksize=16)
    ng = np.zeros((N, len(REFS), 2), int)
    HH = np.zeros((N, len(REFS), 2, 3, 3))
    PTS = {}
    for i, r, k, M, n, p, q in R:
        if M is None:
            continue
        j = REFS.index(r)
        ng[i, j, k] = n
        HH[i, j, k] = M
        PTS[(i, j, k)] = (p, q)
    for k, nm in ((0, "floor"), (1, "wall")):
        for j, r in enumerate(REFS):
            print(
                nm,
                "ref",
                r,
                "inliers min %d, 5%% %d, median %d" % (ng[:, j, k].min(), np.percentile(ng[:, j, k], 5), np.median(ng[:, j, k])),
            )
    np.savez(E / "camera.npz", H=HH, n=ng, refs=REFS)
    pickle.dump(PTS, open(E / "camera_pts.pkl", "wb"))
