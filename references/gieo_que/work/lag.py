"""Is the robot's arm early or late?  python lag.py motion.npz -> per step and arm the time shift (s, + = robot late) that fits best,
with the miss (cm, mean over wrist, elbow, tip) at shift 0 and at the best shift."""
import sys, yaml
import numpy as np
from arms_miss import *
D='../../../scripts'
H = her(); R = robot(sys.argv[1])
steps = yaml.safe_load(open(f'{D}/gieo_que_ao_den_ten_buoc.yaml'))
marks = sorted((float(k), v[0]) for k, v in steps.items()); ends = [m[0] for m in marks[1:]] + [56.1]
n = min(len(R['wri']), N); t = np.arange(n) / 30
part = float(sys.argv[2]) if len(sys.argv) > 2 else 0
for (a, name), b in zip(marks, ends):
    cuts = np.arange(a, b, part) if part else [a]
    for c in cuts:
        d = min(c + part, b) if part else b
        if d - c < 0.4: continue
        row = f'{c:6.2f}-{d:6.2f} {name[:26]:26s}'
        for s, nm in ((1, 'R'), (0, 'L')):
            h = np.concatenate([H[k][:n, s] for k in ('wri', 'elb', 'tip')], 1); r = np.concatenate([R[k][:n, s, 1:] for k in ('wri', 'elb', 'tip')], 1)
            at = np.arange(c, d, 1 / 60); best = []
            hh = np.array([np.interp(at, t, h[:, j]) for j in range(6)]); 
            for tau in np.arange(-0.2, 0.201, 0.01):
                rr = np.array([np.interp(at + tau, t, r[:, j]) for j in range(6)]); e = rr - hh; e = e - e.mean(1, keepdims=True)
                best.append((np.sqrt((e ** 2).mean()) * 100, tau))
            zero = min(best, key=lambda x: abs(x[1]))[0]; e, tau = min(best)
            row += f'  {nm} {tau:+.2f} ({zero:4.1f} -> {e:4.1f})'
        print(row)
