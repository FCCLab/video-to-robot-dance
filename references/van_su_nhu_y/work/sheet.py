"""python sheet.py out.jpg t0 t1 step [--robots name ...] [--view body|upper|head|feet|hips] [--cols 6] [--at t t t] [--line]"""

from lib import *
import argparse, mujoco
from world import A, rot, foc, C0

Z = np.load(E / "world0.npz")
zs = Z["zs"]
XC = -0.312  # middle of her feet while she stands still
B0, PER = 0.09, 0.48
# x from her middle, height (units), pixels per unit
VIEWS = {
    "body": (-0.70, 0.70, -0.08, 1.86, 250),
    "upper": (-0.66, 0.66, 0.72, 1.90, 300),
    "head": (-0.45, 0.45, 0.95, 1.80, 440),
    "feet": (-0.60, 0.60, -0.10, 0.62, 330),
    "hips": (-0.50, 0.50, -0.08, 1.10, 360),
    "torso": (-0.50, 0.50, 0.35, 1.60, 360),
    "wide": (-0.80, 0.80, -0.08, 2.0, 300),
}
K = 1.155  # units per robot metre (shoulders at the same height)


def dancer(t, view, follow=0.0, im=None, scale=1.0):
    i = int(np.clip(round(t * 30), 0, N - 1))
    x0, x1, y0, y1, ppm = VIEWS[view]
    ppm = ppm * scale
    w, h = int((x1 - x0) * ppm), int((y1 - y0) * ppm)
    pts = np.array([[x0, y1], [x1, y1], [x1, y0], [x0, y0]])
    X = np.c_[pts[:, 0] + XC + follow, pts[:, 1], np.full(4, zs[i])]
    v = A[i]
    c = (X - v[4:7]) @ rot(v)
    u = -c[:, 2]
    f = foc(v)
    px = np.c_[C0[0] + f * c[:, 0] / u, C0[1] - f * c[:, 1] / u]
    H = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(px))
    return cv2.warpPerspective(frame(i) if im is None else im, H, (w, h), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)


class Robot:
    def __init__(s, name, view, azimuth=180, scale=1.0):
        import choreograph as ch

        s.view = view
        s.q = np.load(OUT / f"{name}.npz" if "/" not in name else name)["qpos"]
        s.model = ch.robot_model()
        s.data = mujoco.MjData(s.model)
        x0, x1, y0, y1, ppm = VIEWS[view]
        ppm *= scale
        s.ppm = ppm
        s.w, s.h = int((x1 - x0) * ppm), int((y1 - y0) * ppm)
        s.model.vis.global_.fovy = 12
        s.model.vis.global_.offwidth = max(720, s.w)
        s.model.vis.global_.offheight = max(1280, s.h)
        s.r = mujoco.Renderer(s.model, s.h, s.w)
        s.cam = mujoco.MjvCamera()
        s.cam.azimuth, s.cam.elevation = azimuth, -2
        s.cam.distance = (y1 - y0) / K / 2 / np.tan(np.radians(6))
        s.look = [0, (x0 + x1) / 2 / K, (y0 + y1) / 2 / K]
        s.cam.lookat[:] = s.look
        s.floor = [g for g in range(s.model.ngeom) if s.model.geom_bodyid[g] == 0]

    def read(s, t, follow=0.0):
        s.data.qpos[:] = s.q[min(int(round(t * 60)), len(s.q) - 1)]
        mujoco.mj_forward(s.model, s.data)
        s.cam.lookat[1] = s.look[1] + follow
        s.r.update_scene(s.data, s.cam)
        im = s.r.render()[:, :, ::-1].copy()
        s.r.enable_segmentation_rendering()
        s.r.update_scene(s.data, s.cam)
        seg = s.r.render()[:, :, 0]
        s.r.disable_segmentation_rendering()
        im[(seg < 0) | np.isin(seg, s.floor)] = (222, 226, 230)
        y0, y1 = VIEWS[s.view][2:4]
        gy = int(y1 * s.ppm)
        if 0 < gy < s.h:
            cv2.line(im, (0, gy), (s.w, gy), (170, 170, 170), 1)
        return im


def ticks(im, view, scale=1.0):
    x0, x1, y0, y1, ppm = VIEWS[view]
    ppm *= scale
    h, w = im.shape[:2]
    cx = int((0 - x0) * ppm)
    cv2.line(im, (cx, 0), (cx, 8), (0, 255, 255), 2)
    cv2.line(im, (cx, h - 9), (cx, h - 1), (0, 255, 255), 2)
    for y in np.arange(0, 2.0, 0.1):
        v = int((y1 - y) * ppm)
        if 0 <= v < h:
            L = 8 if abs(y * 10 % 5) < 0.01 or abs(y * 10 % 5 - 5) < 0.01 else 4
            cv2.line(im, (0, v), (L, v), (0, 255, 255), 1)
            cv2.line(im, (w - L, v), (w, v), (0, 255, 255), 1)
    return im


def spine(im, view, pts, col=(0, 0, 255), scale=1.0):
    x0, x1, y0, y1, ppm = VIEWS[view]
    ppm *= scale
    P = [(int((x - x0) * ppm), int((y1 - y) * ppm)) for x, y in pts]
    for a, b in zip(P, P[1:]):
        cv2.line(im, a, b, col, 2, cv2.LINE_AA)
    for a in P:
        cv2.circle(im, a, 4, (0, 255, 255), -1, cv2.LINE_AA)
    cv2.line(im, P[0], (P[0][0], P[-1][1]), (0, 200, 0), 1)
    return im


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("out")
    a.add_argument("t0", type=float)
    a.add_argument("t1", type=float)
    a.add_argument("step", type=float)
    a.add_argument("--robots", nargs="*", default=[BASE])
    a.add_argument("--view", default="body")
    a.add_argument("--cols", type=int, default=8)
    a.add_argument("--at", type=float, nargs="*")
    a.add_argument("--line", action="store_true")
    a.add_argument("--scale", type=float, default=1.0)
    a.add_argument("--follow", action="store_true")
    a = a.parse_args()
    rob = [Robot(n, a.view, scale=a.scale) for n in a.robots]
    ts = np.arange(a.t0, a.t1 + 1e-6, a.step) if not a.at else np.array(a.at)
    tiles = []
    W = Z["WS"]
    g = gaussian_filter1d(W, 1.0, axis=0)
    for t in ts:
        i = int(np.clip(round(t * 30), 0, N - 1))
        t = i / 30
        b = (t - B0) / PER
        fo = (g[i, [15, 16], 0].mean() - XC) if a.follow else 0.0
        im = ticks(dancer(t, a.view, fo, scale=a.scale), a.view, a.scale)
        if a.line:
            f = g[i, [15, 16], :2].mean(0)
            spine(
                im,
                a.view,
                [(f[0] - XC - fo, 0.0)] + [tuple(g[i, k, :2].mean(0) - [XC + fo, 0]) for k in ([11, 12], [5, 6], [0, 3, 4])],
                scale=a.scale,
            )
        col = [label(im, f"{t:.2f} b{b:.2f}", 22, 0.52)]
        for n, r in zip(a.robots, rob):
            r.data.qpos[:] = r.q[min(int(round(t * 60)), len(r.q) - 1)]
            mujoco.mj_kinematics(r.model, r.data)
            X = lambda b: r.data.body(b).xpos
            fr = (X("left_ankle_roll_link")[1] + X("right_ankle_roll_link")[1]) / 2 if a.follow else 0.0
            im = ticks(r.read(t, fr), a.view, a.scale)
            if a.line:
                tr = r.data.body("torso_link")
                hd = tr.xpos + tr.xmat.reshape(3, 3) @ [0, 0, 0.40]
                sm = (X("left_shoulder_roll_link") + X("right_shoulder_roll_link")) / 2
                fm = (X("left_ankle_roll_link") + X("right_ankle_roll_link")) / 2
                spine(
                    im,
                    a.view,
                    [(K * (fm[1] - fr), 0.0)] + [(K * (v[1] - fr), K * v[2]) for v in (X("pelvis"), sm, hd)],
                    scale=a.scale,
                )
            col.append(
                label(im, n.split("/")[-1].replace(".npz", "").replace("van_su_nhu_y_be_gai_g1_", ""), 16, 0.42, (255, 255, 255))
            )
        tiles.append(np.vstack(col))
    while len(tiles) % a.cols:
        tiles.append(np.zeros_like(tiles[0]))
    im = np.vstack([np.hstack(tiles[k : k + a.cols]) for k in range(0, len(tiles), a.cols)])
    cv2.imwrite(a.out, im, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(a.out, im.shape)
