"""How still are the real holds, how fast the quick parts?  python holds.py a.npz b.npz ...
Speeds in the picture plane at robot size (cm/s), dancer from the skeleton (30 fps, its noise is about 3-6 cm/s)."""
import sys
from arms_miss import *
from scipy.ndimage import gaussian_filter1d
HOLDS = [(5.80, 6.08, 'thrown open'), (11.24, 11.48, 'V'), (12.2, 12.5, 'hips'), (18.80, 19.02, 'V 2'), (22.1, 22.35, 'hips 2'), (28.14, 28.32, 'what can I say'), (28.90, 29.36, 'heart'), (30.0, 31.0, 'hips 3'), (35.76, 35.95, 'what can I say 2'), (36.50, 36.92, 'heart 2'), (39.38, 39.55, 'temples'), (43.05, 43.2, 'temples 2'), (56.9, 57.13, 'end')]
H = her(); names = sys.argv[1:]; Rs = [robot(n) for n in names]
def speed(p):
    v = np.gradient(gaussian_filter1d(p, 1.0, axis=0), axis=0) * 30 * 100
    return np.linalg.norm(v, axis=-1)
print(f"{'hold':18s} time          | dancer wrist R L " + ''.join(f"| {n.split('/')[-1][-14:]:14s} R L " for n in names))
for a, b, nm in HOLDS:
    i, j = int(round(a * 30)), int(round(b * 30)) + 1; j = min(j, N)
    row = f"{nm:18s} {a:5.2f}-{b:5.2f}  | " + ' '.join(f"{np.median(speed(H['wri'][:, s])[i:j]):5.0f}" for s in (1, 0))
    for R in Rs: row += '      | ' + ' '.join(f"{np.median(speed(R['wri'][:, s, 1:])[i:j]):8.0f}" for s in (1, 0))
    print(row)
print('fast parts: speed of the wrist, 50 / 90 / 99 % and how well its rise and fall follows the dancer (correlation)')
n = min(N, *[len(R['wri']) for R in Rs], int(56.1 * 30))
for s, nm in ((1, 'right'), (0, 'left')):
    h = speed(H['wri'][:, s])[:n]; print(f"  {nm:6s} dancer {np.percentile(h, [50, 90, 99]).round()}", end='')
    for nme, R in zip(names, Rs):
        r = speed(R['wri'][:, s, 1:])[:n]; print(f"   {nme.split('/')[-1][-14:]} {np.percentile(r, [50, 90, 99]).round()} corr {np.corrcoef(h, r)[0, 1]:.2f}", end='')
    print()
