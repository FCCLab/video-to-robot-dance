"""What the dancer's arms do at every key, gathered by pose of the arm plan (repeated steps share one pose).
python fit_poses.py motion.npz [pose ...]
arm given by directions: dancer's upper arm / forearm / hand as [forward (size only), outward, up]; arm given by places: wrist and elbow (outward, up) in m.
plan = value in tay.yaml, done = what the motion really does, her = dancer, one row per key."""
import sys, yaml
import numpy as np
from arms_miss import *
plan = yaml.safe_load(open('tay.yaml')); H = her(); R = robot(sys.argv[1]); only = sys.argv[2:]
L = dict(up=0.2275, fo=0.2285, ha=0.133); r2 = lambda v: '[' + ' '.join(f'{x:5.2f}' for x in v) + ']'
def full(v):
    r = np.linalg.norm(v); v = v / max(r, 1); return np.r_[np.sqrt(max(0, 1 - min(r, 1) ** 2)), v]
def arm(entry):
    if entry is None: return None
    if isinstance(entry, list): return dict(zip(('place', 'fingers', 'palm', 'elbow'), entry))
    return entry
rows = {}
for t, key in plan['keys'].items():
    if key == 'keep': continue
    key = {'use': key} if isinstance(key, str) else key
    names = key.get('use', []); names = [names] if isinstance(names, str) else names
    for name in names:
        pose = plan['poses'][name]
        for s, side in enumerate(('left', 'right')):
            if side in key or 'both' in key: continue
            src = side if not key.get('flip') else ('right', 'left')[s]
            a = arm(pose.get(src) or pose.get('both'))
            if a: rows.setdefault((name, src if pose.get(src) else 'both'), []).append((float(t), s, a))
for (name, src), items in rows.items():
    if only and name not in only: continue
    a = items[0][2]; print(f"{name} / {src}   " + (f"upper {r2(np.array(a['upper'])/np.linalg.norm(a['upper']))} fore {r2(np.array(a['fore'])/np.linalg.norm(a['fore']))}" if 'upper' in a else f"wrist {r2(a['place'][1:])} elbow {r2(a['elbow'][1:]) if 'elbow' in a else None} depth {a['place'][0]}") + f" fingers {r2(np.array(a['fingers'])/np.linalg.norm(a['fingers']))}")
    got = []
    for t, s, _ in items:
        i = min(int(round(t * 30)), N - 1); sign = np.array([1 if s == 0 else -1, 1]); h = lambda k: H[k][i, s] * sign; r = lambda k: R[k][i, s, 1:] * sign
        dirs = [full((h('elb') - h('sho')) / L['up']), full((h('wri') - h('elb')) / L['fo']), full((h('tip') - h('wri')) / L['ha'])]
        done = [(r('elb') - r('sho')) / 0.185, (r('wri') - r('elb')) / 0.180, (r('tip') - r('wri')) / 0.17]
        if 'upper' in a: print(f"   {t:6.2f} {'LR'[s]} her upper {r2(dirs[0])} fore {r2(dirs[1])} hand {r2(dirs[2])} | done {r2(done[0])} {r2(done[1])} {r2(done[2])}"); got.append(np.r_[dirs[0], dirs[1], dirs[2]])
        else: print(f"   {t:6.2f} {'LR'[s]} her wrist {r2(h('wri'))} elbow {r2(h('elb'))} hand {r2(dirs[2])} | done {r2(r('wri'))} {r2(r('elb'))} {r2(done[2])}"); got.append(np.r_[h('wri'), h('elb'), dirs[2]])
    got = np.array(got)
    if len(got) > 1: print('     mean ', r2(got.mean(0)), '  sd', r2(got.std(0)))
