"""Dancer's arms at given times, robot size, from the middle of the shoulders: python arms_table.py t t t ...
direction = [forward (size only, from the shortening), outward, up]"""
import sys
import numpy as np
from arms_miss import *
H = her()
L = dict(up=0.225, fo=0.228, ha=0.140)
def way(v, l, side):
    v = v / l; r = min(np.linalg.norm(v), 1.0); v = v / max(np.linalg.norm(v), 1e-6) * r
    return f"[{np.sqrt(max(0, 1 - r * r)):4.1f} {v[0] * side:5.2f} {v[1]:5.2f}]"
for t in [float(x) for x in sys.argv[1:]]:
    i = min(int(round(t * 30)), N - 1); row = f"{t:6.2f} "
    for s, name, sign in ((1, "R", -1), (0, "L", 1)):
        e, w_, tip, sh = H["elb"][i, s], H["wri"][i, s], H["tip"][i, s], H["sho"][i, s]
        row += f" {name} wrist {w_[0]*sign*100:4.0f} {w_[1]*100:4.0f} elbow {e[0]*sign*100:4.0f} {e[1]*100:4.0f} up {way(e - sh, L['up'], sign)} fore {way(w_ - e, L['fo'], sign)} hand {way(tip - w_, L['ha'], sign)} |"
    print(row)
