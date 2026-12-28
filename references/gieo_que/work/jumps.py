"""Where and why an arm races: joint speeds, hand speed and turn, angle of the upper arm to the shoulder's own axis.
python jumps.py out/x_stages.npz stage t0 t1 side"""
import sys
from lib import *
import choreograph as ch, polish as po
from arms_stage import look
s=np.load(sys.argv[1]); q=s[sys.argv[2]]; m=ch.robot_model()
if len(sys.argv)<5:
    f=po.flips(m,q)
    for k,name in enumerate(('left','right')):
        d=np.flatnonzero(np.diff(np.r_[0,f[:,k].astype(int),0])).reshape(-1,2)
        v=np.abs(np.diff(q[:,22+7*k:29+7*k],axis=0))*60
        print(name,[(round(a/60,2),round(b/60,2),v[max(a-1,0):b].max(0).round(0).astype(int).tolist()) for a,b in d])
    sys.exit()
a,b=int(float(sys.argv[3])*60),int(float(sys.argv[4])*60); k=0 if sys.argv[5]=='left' else 1
r=look(m,q[a:b+1]); sg=1 if k==0 else -1
print('   t   pitch  roll   yaw  elbow | w-roll w-pitch w-yaw   | upper arm (fwd,out,up)  angle to the pitch axis | wrist')
for i in range(a,b+1,2):
    x=r[i-a]; u=(x[3][k]-x[2][k]); u=u/np.linalg.norm(u)*[1,sg,1]; w=(x[4][k][0]-x[0])*[1,sg,1]
    loc=x[1].T@((x[3][k]-x[2][k])/np.linalg.norm(x[3][k]-x[2][k]))*[1,sg,1]
    print(f'{i/60:6.2f} '+' '.join(f'{v:6.0f}' for v in np.degrees(q[i,22+7*k:29+7*k]))+f' | {u.round(2)} {np.degrees(np.arccos(np.clip(loc@[0,.961,.276],-1,1))):4.0f} | {(w*100).round(0)}')
