"""Distance between the feet and their turn: dancer (x 0.84) against the robot.  python feet_compare.py robot.npz [step]"""
import sys
from lib import *
import choreograph as ch, mujoco
from scipy.ndimage import median_filter, gaussian_filter1d
w=np.load(E/'world.npz'); P=w['W'].astype(float); m=ch.robot_model(); d=mujoco.MjData(m)
q=np.load(sys.argv[1])['qpos']; step=float(sys.argv[2]) if len(sys.argv)>2 else 0.2
# coco whole body: 15 L ankle 16 R ankle, 17 L big toe 18 L small toe 19 L heel, 20 R big toe 21 R small toe 22 R heel, 11 12 hips, 13 14 knees
sm=lambda v:gaussian_filter1d(median_filter(v,5),1.0)
hx=sm(P[:,[11,12],0].mean(1)); la=sm(P[:,15,0]); ra=sm(P[:,16,0]); lk=sm(P[:,13,0]); rk=sm(P[:,14,0])
ltoe=sm((P[:,17,0]+P[:,18,0])/2-P[:,19,0]); rtoe=sm((P[:,20,0]+P[:,21,0])/2-P[:,22,0])
sgn=1
rows=[]
for t in np.arange(0,56.2,step):
    i=min(int(round(t*30)),N-1); k=int(round(t*60)); d.qpos[:]=q[k]; mujoco.mj_kinematics(m,d)
    b=lambda n:d.body(n).xpos[1]
    L,R=b('left_ankle_roll_link'),b('right_ankle_roll_link'); h=(b('left_hip_roll_link')+b('right_hip_roll_link'))/2
    yaw=lambda n:np.degrees(np.arctan2(d.body(n).xmat.reshape(3,3)[1,0],d.body(n).xmat.reshape(3,3)[0,0]))
    rows.append([t,(la[i]-ra[i])*84,(L-R)*100,(la[i]-hx[i])*84,(L-h)*100,(ra[i]-hx[i])*84,(R-h)*100,ltoe[i]*84,yaw('left_ankle_roll_link'),rtoe[i]*84,yaw('right_ankle_roll_link'),(lk[i]-(la[i]+hx[i])/2)*84,(b('left_knee_link')-(L+h)/2)*100,(rk[i]-(ra[i]+hx[i])/2)*84,(b('right_knee_link')-(R+h)/2)*100])
rows=np.array(rows); np.save(E/'feet_compare.npy',rows)
print('   t | feet apart her/robot | L foot from hip her/robot | R foot | L toe-heel cm / robot turn | R toe | L knee bow her/robot | R knee bow')
for r in rows: print(f'{r[0]:5.1f} | {r[1]:4.0f} {r[2]:4.0f} | {r[3]:4.0f} {r[4]:4.0f} | {r[5]:4.0f} {r[6]:4.0f} | {r[7]:4.0f} {r[8]:4.0f} | {r[9]:4.0f} {r[10]:4.0f} | {r[11]:4.0f} {r[12]:4.0f} | {r[13]:4.0f} {r[14]:4.0f}')
print('median feet apart: her',np.median(rows[:,1]).round(1),'robot',np.median(rows[:,2]).round(1))
