"""Wanted against reached places.  python chk.py name side t0 t1 step"""

from plan_arms import *
from score import walk, A, OUT

name, side = sys.argv[1], sys.argv[2]
a, b, st = map(float, sys.argv[3:6])
sg = 1 if side == "left" else -1
import yaml
from scipy.interpolate import PchipInterpolator

q = np.load(OUT / f"{name}.npz")["qpos"]
w = walk(q)
P, B = w["P"], w["B"]
mid = (P[:, B["left_shoulder_pitch_link"]] + P[:, B["right_shoulder_pitch_link"]]) / 2
plan = yaml.safe_load((E / "tay.yaml").read_text())["keys"]


def track(k):
    t = [x for x in sorted(plan) if side in plan[x] and plan[x][side][k] is not None]
    return PchipInterpolator(t, [plan[x][side][k] for x in t])


pl, el = track(0), track(3)
f = lambda v: " ".join(f"{x:6.3f}" for x in v)
print("t      measured wrist(out up) | plan wrist | reached wrist || measured elbow | plan elbow | reached elbow")
for t in np.arange(a, b + 1e-6, st):
    i = int(round(t * 30))
    k = int(round(t * 60))
    g = lambda l: (P[k, B[l]] - mid[k]) * [1, sg, 1]
    print(
        f"{t:.2f}  {f(A[side + '_wr'][i])} | {f(pl(t))} | {f(g(side + '_wrist_yaw_link'))} || {f(A[side + '_el'][i])} | {f(el(t))} | {f(g(side + '_elbow_link'))}   shoulder {f(g(side + '_shoulder_roll_link'))}"
    )
