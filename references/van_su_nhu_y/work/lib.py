import os, sys

os.environ.setdefault("MUJOCO_GL", "egl")
from pathlib import Path
import cv2, numpy as np
from scipy.ndimage import gaussian_filter1d

cv2.setNumThreads(2)
D = Path("../../../scripts")
E = Path(".")
OUT = D / "out/skeleton"
SRC = str(D / "out/source/van_su_nhu_y_be_gai.mp4")
NAME = "van_su_nhu_y_be_gai"
BASE = "van_su_nhu_y_be_gai_g1_v8"
sys.path.insert(0, str(D))
FPS = 30
N = 999
_J = E / "jpg"


def make_cache():
    _J.mkdir(exist_ok=True)
    cap = cv2.VideoCapture(SRC)
    i = 0
    while True:
        ok, im = cap.read()
        if not ok:
            break
        cv2.imwrite(str(_J / f"{i:04d}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 95])
        i += 1
    print("frames", i)


def frame(i):
    return cv2.imread(str(_J / f"{int(np.clip(i, 0, N - 1)):04d}.jpg"))


def skel():
    z = np.load(OUT / f"{NAME}.npz")
    return z["raw"], z["smooth"], z["scores"], z["boxes"]


def label(im, text, h=30, scale=0.7, col=(0, 255, 255), bg=(20, 20, 20)):
    bar = np.zeros((h, im.shape[1], 3), np.uint8)
    bar[:] = bg
    cv2.putText(bar, text, (6, int(h * 0.72)), 0, scale, col, 2, cv2.LINE_AA)
    return np.vstack([bar, im])


if __name__ == "__main__":
    make_cache()
