"""Where the robot's arms are away from the dancer's (robot size), at the keys of the arm plan or at given times.
python miss_at.py motion.npz [t t ...]    numbers: dancer minus robot, (outward, up) in cm; angle of forearm and hand in the picture"""
import sys, yaml
import numpy as np
from arms_miss import *
H = her(); name = sys.argv[1]; R = robot(name)
T = [float(x) for x in sys.argv[2:]] or sorted(float(k) for k in yaml.safe_load(open('tay.yaml'))['keys'])
ang = lambda a, b: np.degrees(np.arccos(np.clip((a @ b) / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-6), -1, 1)))
for t in T:
    i = int(round(t * 30))
    if i >= min(N, len(R['wri'])): break
    row = f'{t:6.2f} '
    for s, nm, sign in ((1, 'R', -1), (0, 'L', 1)):
        f = lambda k: np.array([(H[k][i, s, 0] - R[k][i, s, 1]) * sign, H[k][i, s, 1] - R[k][i, s, 2]]) * 100
        w_, e, tip = f('wri'), f('elb'), f('tip')
        fa = ang(H['wri'][i, s] - H['elb'][i, s], (R['wri'] - R['elb'])[i, s, 1:]); ha = ang(H['tip'][i, s] - H['wri'][i, s], (R['tip'] - R['wri'])[i, s, 1:])
        short = np.linalg.norm(H['tip'][i, s] - H['wri'][i, s]) < 0.05
        far = '*' if np.linalg.norm(w_) > 6 or np.linalg.norm(e) > 6 else ' '
        row += f" {nm}{far} wrist {w_[0]:4.0f} {w_[1]:4.0f}  elbow {e[0]:4.0f} {e[1]:4.0f}  tip {tip[0]:4.0f} {tip[1]:4.0f}  fore {fa:3.0f} hand {ha:3.0f}{'s' if short else ' '} |"
    print(row)
