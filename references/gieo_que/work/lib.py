"""Shared things of this dance: the video frames (as jpg), the skeleton, labels."""

import os
import sys

os.environ.setdefault("MUJOCO_GL", "egl")

from pathlib import Path  # noqa: E402

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy.ndimage import gaussian_filter1d  # noqa: E402, F401

cv2.setNumThreads(2)
D = Path("../../../scripts")
E = Path(".")
OUT = D / "out/skeleton"
SRC = str(D / "out/source/gieo_que_ao_den.mp4")
NAME = "gieo_que_ao_den"
sys.path.insert(0, str(D))
FPS = 30
N = 1716
FR = E / "frames"


def frame(i):
    return cv2.imread(str(FR / f"{int(np.clip(i, 0, N - 1)):04d}.jpg"))


def skel():
    z = np.load(OUT / f"{NAME}.npz")
    return z["raw"], z["smooth"], z["scores"], z["boxes"]


def label(im, text, h=30, scale=0.7, col=(0, 255, 255), bg=(20, 20, 20)):
    bar = np.zeros((h, im.shape[1], 3), np.uint8)
    bar[:] = bg
    cv2.putText(bar, text, (6, int(h * 0.72)), 0, scale, col, 2, cv2.LINE_AA)
    return np.vstack([bar, im])


def save(name, im, q=90):
    cv2.imwrite(str(E / "img" / name), im, [cv2.IMWRITE_JPEG_QUALITY, q])
    print(name, im.shape)


def grid(tiles, cols):
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    return np.vstack([np.hstack(tiles[k : k + cols]) for k in range(0, len(tiles), cols)])
