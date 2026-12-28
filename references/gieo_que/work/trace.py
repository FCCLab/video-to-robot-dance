"""Leg angles and speeds of a motion in a time window: python trace.py motion.npz side t0 t1 [step]"""
import sys
from lib import *
import balance as B
q = np.load(sys.argv[1] if '/' in sys.argv[1] else OUT / f"{sys.argv[1]}.npz")["qpos"]; side = sys.argv[2]; a, b = float(sys.argv[3]), float(sys.argv[4])
st = float(sys.argv[5]) if len(sys.argv) > 5 else 1 / 60
v = np.gradient(q, axis=0) * 60; part = B.LEGS[side]; info = np.load(sys.argv[1].replace('.npz', '_info.npz')) if '/' in sys.argv[1] else None
print("t      | hip pitch roll yaw  knee  ankle pitch roll (deg) | speeds rad/s | pelvis x y z | foot x y lift pitch yaw state")
for t in np.arange(a, b + 1e-6, st):
    i = int(round(t * 60)); row = f"{i/60:7.3f} |" + ''.join(f"{x:6.0f}" for x in np.degrees(q[i, part])) + " |" + ''.join(f"{x:6.1f}" for x in v[i, part]) + " |" + ''.join(f"{x:7.3f}" for x in q[i, :3])
    if info is not None:
        row += " |" + ''.join(f"{x:7.3f}" for x in info[f"{side}_ref"][i]) + f"{info[f'{side}_lift'][i]:7.3f}{info[f'{side}_pitch'][i]:6.0f}{info[f'{side}_yaw'][i]:6.0f}{info[f'{side}_state'][i]:3d}"
    print(row)
