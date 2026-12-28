"""Lower edge of the LED strip at the foot of the wall: line y = a + b*(x-540) in every frame."""

from lib import *
from multiprocessing import Pool

raw, sm, sc, bx = skel()


def job(i):
    cv2.setNumThreads(1)
    im = frame(i).astype(np.int32)
    p = sm[i]
    foot = p[[15, 16, 17, 18, 19, 20, 21, 22], 1].max()
    leg = foot - p[[11, 12], 1].mean()
    y0, y1 = int(foot - 0.62 * leg), int(foot - 0.02 * leg)
    v = im[y0:y1].min(axis=2)  # white core of the strip: all channels high
    pts = []
    for x in range(8, 1072, 8):
        c = v[:, x - 2 : x + 3].mean(1)
        k = int(np.argmax(c))
        if c[k] < 170:
            continue
        a = k
        while a > 0 and c[a - 1] > 0.6 * c[k]:
            a -= 1
        b = k
        while b < len(c) - 1 and c[b + 1] > 0.6 * c[k]:
            b += 1
        if b - a > 26:
            continue
        pts.append((x, y0 + (a + b) / 2, b - a + 1))
    pts = np.array(pts)
    if len(pts) < 12:
        return [np.nan] * 4
    # robust line
    best = None
    rng = np.random.default_rng(0)
    for _ in range(200):
        u, w = rng.choice(len(pts), 2, replace=False)
        if abs(pts[u, 0] - pts[w, 0]) < 60:
            continue
        b = (pts[u, 1] - pts[w, 1]) / (pts[u, 0] - pts[w, 0])
        a = pts[u, 1] - b * (pts[u, 0] - 540)
        if abs(b) > 0.08:
            continue
        r = np.abs(pts[:, 1] - a - b * (pts[:, 0] - 540)) < 3
        if best is None or r.sum() > best.sum():
            best = r
    if best is None or best.sum() < 10:
        return [np.nan] * 4
    b, a = np.polyfit(pts[best, 0] - 540, pts[best, 1], 1)
    return [a, b, best.sum(), np.median(pts[best, 2])]


if __name__ == "__main__":
    with Pool(8) as pool:
        L = np.array(pool.map(job, range(N), chunksize=16))
    print("missing", np.isnan(L[:, 0]).sum())
    np.save(E / "led.npy", L)
    for i in range(0, N, 40):
        print(i, L[i].round(3), "step", None)
    print("largest frame to frame change of a", np.nanmax(np.abs(np.diff(L[:, 0]))))
