"""Poses of the arm plan that the robot's arm lengths cannot make: shoulder-elbow 0.185 m, elbow-wrist 0.184 m (chest not turned)."""
import yaml, numpy as np
p=yaml.safe_load(open('tay.yaml'))['poses']
for n,v in p.items():
    for s in ('left','right','both'):
        a=v.get(s)
        if isinstance(a,list) and len(a)>3 and a[3] is not None:
            w,e=np.array(a[0]),np.array(a[3]); sh=np.array([0,.139,-.005]); u,f=np.linalg.norm(e-sh),np.linalg.norm(w-e)
            fi,pa=[np.array(x)/np.linalg.norm(x) for x in a[1:3]]
            if abs(u-.185)>.03 or abs(f-.184)>.025 or abs(fi@pa)>.2: print(f'{n:18s} {s:5s} upper {u:.3f} fore {f:.3f} fingers.palm {fi@pa:.2f}')
        elif isinstance(a,dict):
            fi,pa=[np.array(a[k])/np.linalg.norm(a[k]) for k in ('fingers','palm')]
            if abs(fi@pa)>.2: print(f'{n:18s} {s:5s} fingers.palm {fi@pa:.2f}')
