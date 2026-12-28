"""Shape of the arms without the effect of the shorter robot arms: every arm part of the dancer is scaled to the robot's length.
python worst.py a.npz [b.npz ...] [--list 40]   miss of the wrist (cm) from the directions of upper arm + forearm, and where it is worst"""
import sys
from arms_miss import *
args = [a for a in sys.argv[1:] if not a.startswith('--')]; top = 0
if '--list' in sys.argv: top = int(sys.argv[sys.argv.index('--list') + 1]); args.remove(str(top))
H = her(); KU, KF = 0.185 / 0.2275, 0.184 / 0.2285
def parts(X, k=(1, 1), pick=slice(0, 2)):
    return (X['elb'] - X['sho'])[..., pick] * k[0], (X['wri'] - X['elb'])[..., pick] * k[1]
hu, hf = parts(H, (KU, KF))
for name in args:
    R = robot(name); n = min(N, len(R['wri']), int(56.1 * 30)); ru, rf = parts(R, pick=slice(1, 3)) if R['wri'].shape[-1] == 3 else parts(R)
    out = {}
    for s, nm in ((1, 'right'), (0, 'left')):
        du = np.linalg.norm(hu[:n, s] - ru[:n, s], axis=1) * 100; df = np.linalg.norm(hf[:n, s] - rf[:n, s], axis=1) * 100
        w = np.linalg.norm((hu + hf)[:n, s] - (ru + rf)[:n, s], axis=1) * 100; out[nm] = (du, df, w)
        print(f"{name.split('/')[-1]:32s} {nm:5s} upper arm {np.percentile(du, [50, 90]).round(1)}  forearm {np.percentile(df, [50, 90]).round(1)}  wrist by directions {np.percentile(w, [50, 90, 99]).round(1)} cm")
    if top:
        rows = []
        for nm, (du, df, w) in out.items():
            w = w.copy()
            for _ in range(top):
                i = int(np.argmax(w))
                if w[i] < 4: break
                a = b = i
                while a > 0 and w[a - 1] > 0.6 * w[i] and i - a < 8: a -= 1
                while b < n - 1 and w[b + 1] > 0.6 * w[i] and b - i < 8: b += 1
                s = 1 if nm == 'right' else 0; o = ((hu + hf)[i, s] - (ru + rf)[i, s]) * 100; o[0] *= -1 if s else 1
                rows.append((i / 30, nm, a / 30, b / 30, w[i], o, du[i], df[i])); w[max(a - 3, 0):b + 4] = 0
        rows = sorted(rows, key=lambda r: -r[4])[:top]
        for t, nm, a, b, v, o, du, df in sorted(rows, key=lambda r: r[0]):
            print(f"   {t:6.2f} {nm:5s} ({a:.2f}-{b:.2f})  {v:4.1f} cm: dancer is {o[0]:+4.0f} out {o[1]:+4.0f} up   upper {du:4.1f} fore {df:4.1f}")
