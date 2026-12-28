"""3D joints of the lead dancer (RTMW3D, 133 COCO-WholeBody points), on CPU.

  python skeleton_3d.py dance.mp4 --boxes out/skeleton/name.npz --out out/skeleton/name_3d.npz

xy: pixels of the video. z: metres from the hips along the camera axis, as the model gives it.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np

from extract_skeleton import limit_threads


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("--boxes", type=Path, required=True, help="npz of extract_skeleton.py: which person to follow")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--threads", type=int, default=48)
    args = parser.parse_args()
    limit_threads(args.threads)
    from rtmlib import RTMPose3d, Wholebody3d

    model = RTMPose3d(Wholebody3d.MODE["balanced"]["pose"], model_input_size=(288, 384), device="cpu")
    known = np.load(args.boxes)
    capture = cv2.VideoCapture(str(args.video))
    xy, z, scores = [], [], []
    for box in known["boxes"]:
        ok, frame = capture.read()
        if not ok:
            break
        points, score, _, flat = model(frame, bboxes=[box])
        xy.append(flat[0])
        z.append(points[0, :, 2])
        scores.append(score[0])
    np.savez(args.out, xy=np.array(xy), z=np.array(z), scores=np.array(scores), fps=known["fps"])
    print(args.out, len(xy), "frames")


if __name__ == "__main__":
    main()
