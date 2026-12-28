"""Enlarged hands of the dancer.  python hands.py out.jpg t0 t1 step [--size 0.34] [--px 250] [--cols 12]
Upper row her right hand, lower row her left hand (as in the picture: her right is on the left)."""
import argparse
from sheet import *
a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("t0", type=float); a.add_argument("t1", type=float); a.add_argument("step", type=float)
a.add_argument("--size", type=float, default=0.34); a.add_argument("--px", type=int, default=250); a.add_argument("--cols", type=int, default=12)
a = a.parse_args()
P = w["W"].astype(float); tiles = []
def crop(i, c, size, px):
    z = DIST - ZF[i]; h = size / 2
    pts = np.array([[c[0] - h, c[1] + h], [c[0] + h, c[1] + h], [c[0] + h, c[1] - h], [c[0] - h, c[1] - h]])
    X = np.c_[pts[:, 0], SC - pts[:, 1], np.full(4, z)] @ Rm.T; p = X[:, :2] / X[:, 2:] * F_ + [540, 960]
    H = cv2.getPerspectiveTransform(np.float32([[0, 0], [px, 0], [px, px], [0, px]]), np.float32(p))
    return cv2.warpPerspective(frame(i), H, (px, px), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
for t in np.arange(a.t0, a.t1 + 1e-6, a.step):
    i = min(int(round(t * 30)), N - 1); col = []
    for nm, root in (("R", 112), ("L", 91)):
        c = P[i, root : root + 21].mean(0); im = crop(i, c, a.size, a.px)
        im = cv2.convertScaleAbs(im, alpha=1.15, beta=8)
        col.append(label(im, f"{nm} {i/30:.2f}", 20, 0.5))
    tiles.append(np.vstack(col))
im = grid(tiles, a.cols); cv2.imwrite(a.out, im, [cv2.IMWRITE_JPEG_QUALITY, 88]); print(a.out, im.shape)
