"""Enlarged hands of the dancer with the robot's hand under each.
python hands_pair.py out.jpg motion.npz t [t ...] [--size 0.36] [--px 240] [--side right|left|both]"""
import argparse
from sheet import *
import mujoco
import choreograph as ch

a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("motion"); a.add_argument("times", type=float, nargs="+")
a.add_argument("--size", type=float, default=0.36); a.add_argument("--px", type=int, default=240); a.add_argument("--side", default="both"); a.add_argument("--cols", type=int, default=0)
a = a.parse_args()
P = w["W"].astype(float)


def crop(i, c, size, px):
    z = DIST - ZF[i]; h = size / 2
    pts = np.array([[c[0] - h, c[1] + h], [c[0] + h, c[1] + h], [c[0] + h, c[1] - h], [c[0] - h, c[1] - h]])
    X = np.c_[pts[:, 0], SC - pts[:, 1], np.full(4, z)] @ Rm.T; p = X[:, :2] / X[:, 2:] * F_ + [540, 960]
    H = cv2.getPerspectiveTransform(np.float32([[0, 0], [px, 0], [px, px], [0, px]]), np.float32(p))
    return cv2.warpPerspective(frame(i), H, (px, px), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)


m = ch.robot_model(); d = mujoco.MjData(m); q = np.load(a.motion if "/" in a.motion else OUT / f"{a.motion}.npz")["qpos"]
m.vis.global_.offwidth = max(a.px * 2, m.vis.global_.offwidth); m.vis.global_.offheight = max(a.px * 2, m.vis.global_.offheight)
far = 6.0; m.vis.global_.fovy = 2 * np.degrees(np.arctan(a.size / K / 2 / far)); r = mujoco.Renderer(m, a.px * 2, a.px * 2)
cam = mujoco.MjvCamera(); cam.azimuth, cam.elevation, cam.distance = 180, -2, far
sides = dict(right=(("R", 112, "right"),), left=(("L", 91, "left"),), both=(("R", 112, "right"), ("L", 91, "left")))[a.side]
tiles = []
for t in a.times:
    i = min(int(round(t * 30)), N - 1); col = []
    d.qpos[:] = q[min(round(t * 60), len(q) - 1)]; mujoco.mj_forward(m, d)
    for nm, root, side in sides:
        im = cv2.convertScaleAbs(crop(i, P[i, root : root + 21].mean(0), a.size, a.px), alpha=1.15, beta=8)
        col.append(label(im, f"{nm} {i / 30:.2f}", 20, 0.5))
        b = d.body(f"{side}_wrist_yaw_link"); cam.lookat[:] = b.xpos + b.xmat.reshape(3, 3) @ [0.09, 0, 0]
        r.update_scene(d, cam); im = cv2.resize(r.render()[:, :, ::-1], (a.px, a.px), interpolation=cv2.INTER_AREA)
        col.append(label(im, "robot", 16, 0.42, (255, 255, 255)))
    tiles.append(np.vstack(col))
im = grid(tiles, a.cols or len(tiles)); cv2.imwrite(a.out, im, [cv2.IMWRITE_JPEG_QUALITY, 88]); print(a.out, im.shape)
