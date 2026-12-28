"""Silhouette of the blue dress in the stabilised picture: middle and width at several heights, hem, and the pink neck collar."""

from lib import *
import sheet as S
from multiprocessing import Pool

H = [0.45, 0.55, 0.62, 0.70, 0.78, 0.86, 0.94, 1.02, 1.10]
S.VIEWS["silh"] = (-0.75, 0.75, 0.0, 1.8, 320)
x0, x1, y0, y1, ppm = S.VIEWS["silh"]


def mask(im):
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    m = ((h > 88) & (h < 112) & (s > 28) & (s < 150) & (v > 125)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, l, st, c = cv2.connectedComponentsWithStats(m)
    if n < 2:
        return m * 0
    k = 1 + np.argmax(st[1:, 4])
    return (l == k).astype(np.uint8)


def job(i):
    cv2.setNumThreads(1)
    im = S.dancer(i / 30, "silh")
    m = mask(im)
    row = []
    for y in H:
        v = int((y1 - y) * ppm)
        r = m[v - 3 : v + 4].mean(0) > 0.5
        xs = np.flatnonzero(r)
        # keep the run that contains the body middle (arms may add other runs)
        if len(xs) < 10:
            row += [np.nan, np.nan]
            continue
        runs = np.split(xs, np.flatnonzero(np.diff(xs) > 6) + 1)
        runs = max(runs, key=len)
        row += [runs[0] / ppm + x0, runs[-1] / ppm + x0]
    ys = np.flatnonzero(m.sum(1) > 25)
    hem = y1 - ys[-1] / ppm if len(ys) else np.nan
    return row + [hem]


if __name__ == "__main__":
    with Pool(10) as p:
        R = np.array(p.map(job, range(N), chunksize=16))
    L = R[:, 0:-1:2]
    Rr = R[:, 1:-1:2]
    hem = R[:, -1]
    np.savez(E / "silh.npz", L=L, R=Rr, mid=(L + Rr) / 2, wid=Rr - L, hem=hem, H=H)
    W = np.load(E / "world0.npz")["WS"]
    hip = W[:, [11, 12], 0].mean(1) - S.XC
    mid = (L + Rr) / 2
    f = lambda v: gaussian_filter1d(np.nan_to_num(v, nan=np.nanmedian(v)), 1.0)
    for j, y in enumerate(H):
        print(
            "height %.2f: mid 5..95%% %.3f..%.3f, width median %.3f, corr with hip keypoints %.2f, missing %d"
            % (
                y,
                np.nanpercentile(mid[:, j], 5),
                np.nanpercentile(mid[:, j], 95),
                np.nanmedian((Rr - L)[:, j]),
                np.corrcoef(f(mid[:, j])[420:], f(hip)[420:])[0, 1],
                np.isnan(mid[:, j]).sum(),
            )
        )
