"""Dancer in world coordinates (camera motion and zoom removed)."""

from lib import *
from pose import rot, foc, F0, C0
import sys

raw, sm, sc, bx = skel()
z = np.load(E / "poses.npz")
A = z["V"].copy()
# camera path: median + light smoothing (hand held, 30 fps); zoom kept sharp
from scipy.ndimage import median_filter

for k in range(7):
    A[:, k] = median_filter(A[:, k], 5, mode="nearest")
A[:, 4:7] = gaussian_filter1d(A[:, 4:7], 4, axis=0)
A[:, 1:4] = gaussian_filter1d(A[:, 1:4], 0.8, axis=0)
A[:, 0] = gaussian_filter1d(A[:, 0], 0.8)


def rays(v, p):
    f = foc(v)
    return np.c_[(p[:, 0] - C0[0]) / f, -(p[:, 1] - C0[1]) / f, -np.ones(len(p))] @ rot(v).T


def on_floor(v, p, y=0.0):
    d = rays(v, p)
    s = (y - v[5]) / d[:, 1]
    return v[4:7] + d * s[:, None]


def on_plane(v, p, zd):
    d = rays(v, p)
    s = (zd - v[6]) / d[:, 2]
    return v[4:7] + d * np.reshape(s, (-1, 1))


if __name__ == "__main__":
    # keep the re-projection in order: how much does smoothing the camera move the LED line and letters?
    from pose import led_miss

    e = np.array([led_miss(A[i], i) for i in range(N)])
    print("led line miss after smoothing px: median %.2f, 95%% %.2f" % (np.median(np.abs(e)), np.percentile(np.abs(e), 95)))
    S = 0.03  # sole height in units (later metres)
    F = np.zeros((N, 2, 3))
    for i in range(N):
        for s, ks in enumerate(((17, 18, 19), (20, 21, 22))):
            F[i, s] = on_floor(A[i], raw[i, ks], 0.02).mean(0)
    good = np.stack([sc[:, ks].min(1) > 2.0 for ks in ((17, 18, 19), (20, 21, 22))], 1)
    print("feet trusted", good.mean(0))
    zf = np.median(F[..., 2])
    print(
        "depth of the feet from the wall: median %.3f, 5..95%% %.3f..%.3f" % (zf, *np.percentile(F[..., 2], [5, 95])),
        " x",
        np.percentile(F[..., 0], [5, 50, 95]).round(3),
    )
    # body plane depth: the nearer-to-ground foot, smoothed
    low = np.argmin(F[..., 2] * 0 + np.stack([raw[:, [17, 18, 19], 1].mean(1), raw[:, [20, 21, 22], 1].mean(1)], 1) * -1, axis=1)
    zd = np.minimum(F[:, 0, 2], F[:, 1, 2])
    zd = np.maximum(F[:, 0, 2], F[:, 1, 2])  # the planted foot is the lower one in the picture = larger Z
    zs = gaussian_filter1d(median_filter(zd, 9), 12)
    W = np.zeros((N, 133, 3))
    WS = np.zeros((N, 133, 3))
    for i in range(N):
        W[i] = on_plane(A[i], raw[i], zs[i])
        WS[i] = on_plane(A[i], sm[i], zs[i])
    st = slice(2, 16)
    print(
        "height of nose %.3f, shoulders %.3f, hips %.3f, knees %.3f, ankles %.3f (units), at rest"
        % tuple(np.median(W[st][:, k, 1]) for k in ([0], [5, 6], [11, 12], [13, 14], [15, 16]))
    )
    np.savez(E / "world0.npz", W=W, WS=WS, F=F, zs=zs, A=A, zd=zd)
    g = lambda v, s=1: gaussian_filter1d(v, s, axis=0)
    print(" t   | depth  | left foot x z | right foot x z | ankle heights | hip x y | sh x y")
    for i in range(0, N, 6):
        print(
            "%5.2f | %.3f | %.3f %.3f | %.3f %.3f | %.3f %.3f | %.3f %.3f | %.3f %.3f"
            % (
                i / 30,
                zs[i],
                F[i, 0, 0],
                F[i, 0, 2],
                F[i, 1, 0],
                F[i, 1, 2],
                WS[i, 15, 1],
                WS[i, 16, 1],
                *WS[i, [11, 12], :2].mean(0),
                *WS[i, [5, 6], :2].mean(0),
            )
        )
