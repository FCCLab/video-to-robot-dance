"""Close-ups of the upper body, dancer above robot, both cut around the middle of the shoulders, same size.
python pair.py out.jpg --at t t t ... | t0 t1 step  [--box out0 out1 up0 up1 (m)] [--ppm 420] [--cols 6] [--robots name ...]"""

from lib import *
import argparse, mujoco
import sheet as S
from sheet import K, XC

B_ = np.load(E / "dancer_body.npz")
if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("out")
    a.add_argument("span", type=float, nargs="*")
    a.add_argument("--at", type=float, nargs="*")
    a.add_argument("--box", type=float, nargs=4, default=[-0.5, 0.5, -0.42, 0.52])
    a.add_argument("--ppm", type=float, default=420)
    a.add_argument("--cols", type=int, default=6)
    a.add_argument("--robots", nargs="*", default=[])
    a.add_argument("--azimuth", type=float, default=180)
    a = a.parse_args()
    ts = a.at if a.at else list(np.arange(a.span[0], a.span[1] + 1e-6, a.span[2]))
    x0, x1, y0, y1 = a.box
    w, h = int((x1 - x0) * a.ppm), int((y1 - y0) * a.ppm)
    sh = gaussian_filter1d(B_["sh"], 1.0, axis=0)
    tiles = []
    rob = []
    for n in a.robots:
        S.VIEWS["pair"] = (x0 * K, x1 * K, y0 * K, y1 * K, a.ppm / K)
        r = S.Robot(n, "pair", azimuth=a.azimuth)
        rob.append(r)
    for t in ts:
        i = int(np.clip(round(t * 30), 0, N - 1))
        t = i / 30
        X, Y = sh[i]
        S.VIEWS["d"] = (X + x0 * K, X + x1 * K, Y + y0 * K, Y + y1 * K, a.ppm / K)
        im = S.dancer(t, "d")[:h, :w]
        g = cv2.GaussianBlur(im, (0, 0), 2)
        im = cv2.addWeighted(im, 1.5, g, -0.5, 0)
        im = cv2.resize(im, (w, h))
        col = [label(im, f"{t:.2f}  beat {(t - 0.09) / 0.48:.2f}", 26, 0.62)]
        for n, r in zip(a.robots, rob):
            r.data.qpos[:] = r.q[min(int(round(t * 60)), len(r.q) - 1)]
            mujoco.mj_kinematics(r.model, r.data)
            m = (r.data.body("left_shoulder_pitch_link").xpos + r.data.body("right_shoulder_pitch_link").xpos) / 2
            r.look = [m[0], m[1] + (x0 + x1) / 2, m[2] + (y0 + y1) / 2]
            r.cam.lookat[:] = r.look
            S.VIEWS["pair"] = (-9, 9, 0, 0, 1)
            mujoco.mj_forward(r.model, r.data)
            r.r.update_scene(r.data, r.cam)
            q = r.r.render()[:, :, ::-1].copy()
            r.r.enable_segmentation_rendering()
            r.r.update_scene(r.data, r.cam)
            seg = r.r.render()[:, :, 0]
            r.r.disable_segmentation_rendering()
            q[(seg < 0) | np.isin(seg, r.floor)] = (222, 226, 230)
            col.append(
                label(cv2.resize(q, (w, h)), n.split("/")[-1].replace("van_su_nhu_y_be_gai_g1_", ""), 16, 0.42, (255, 255, 255))
            )
        tiles.append(np.vstack(col))
    while len(tiles) % a.cols:
        tiles.append(np.zeros_like(tiles[0]))
    im = np.vstack([np.hstack(tiles[k : k + a.cols]) for k in range(0, len(tiles), a.cols)])
    cv2.imwrite(a.out, im, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(a.out, im.shape)
