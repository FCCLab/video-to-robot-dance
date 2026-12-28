"""Every window of the project's jump test, in numbers: is it a change of the arm solution or a quick real turn?

A change of solution: the elbow leaves its way or the joints make a detour although hand and elbow end where they would have ended anyway.
python windows.py name
"""

import sys

import numpy as np
from score import A, K, OUT, T, m, po, walk
from scipy.spatial.transform import Rotation

name = sys.argv[1]
q = np.load(OUT / f"{name}.npz")["qpos"]
w = walk(q)
P, M, B = w["P"], w["M"], w["B"]
found = po.flips(m, q)
JOINTS = ["sh pitch", "sh roll", "sh yaw", "elbow", "wr roll", "wr pitch", "wr yaw"]
WIDE = 9  # frames before and after
for s, side in enumerate(("left", "right")):
    sign = 1 if side == "left" else -1
    k = np.flatnonzero(found[:, s])
    if not len(k):
        continue
    middle = (P[:, B["left_shoulder_pitch_link"]] + P[:, B["right_shoulder_pitch_link"]]) / 2
    elbow = (P[:, B[f"{side}_elbow_link"]] - middle) * [1, sign, 1]
    wrist = (P[:, B[f"{side}_wrist_yaw_link"]] - middle) * [1, sign, 1]
    turn = M[:, B[f"{side}_wrist_yaw_link"]]
    for g in np.split(k, np.flatnonzero(np.diff(k) > 3) + 1):
        a, b = max(g[0] - WIDE, 0), min(g[-1] + WIDE, len(q) - 1)
        part = q[a : b + 1, 22 + 7 * s : 29 + 7 * s]
        change = np.degrees(part[-1] - part[0])
        way = np.degrees(np.abs(np.diff(part, axis=0)).sum(0))
        hand_turn = np.degrees(sum(Rotation.from_matrix(turn[i + 1] @ turn[i].T).magnitude() for i in range(a, b)))
        elbow_way = 100 * np.linalg.norm(np.diff(elbow[a : b + 1], axis=0), axis=1).sum()
        wrist_way = 100 * np.linalg.norm(np.diff(wrist[a : b + 1], axis=0), axis=1).sum()
        i, j = np.searchsorted(T, [a / 60, b / 60])
        dancer_elbow = 100 * np.linalg.norm(np.diff(A[f"{side}_el"][i : j + 1], axis=0), axis=1).sum()
        gap = (
            100
            * np.linalg.norm(
                elbow[g[0] : g[-1] + 1, 1:]
                - np.stack([np.interp(np.arange(g[0], g[-1] + 1) / 60, T, A[f"{side}_el"][:, c]) for c in (0, 1)], 1),
                axis=1,
            ).max()
        )
        speed = np.abs(np.diff(part, axis=0)).max(0) * 60
        print(
            f"{side:5s} {g[0] / 60:5.2f}-{g[-1] / 60:5.2f} s, over {(b - a) / 60:.2f} s: hand turns {hand_turn:4.0f} deg, wrist moves {wrist_way:4.1f} cm, elbow moves {elbow_way:4.1f} cm (dancer {dancer_elbow:4.1f}), elbow off the dancer {gap:3.1f} cm"
        )
        print(
            "       joint: net change / way (deg), top speed: "
            + ", ".join(f"{n} {c:+.0f}/{v:.0f} {t:.0f}" for n, c, v, t in zip(JOINTS, change, way, speed))
        )
