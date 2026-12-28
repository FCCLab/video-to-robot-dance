"""Knee bend and leg look: python knees.py a.npz ...  -> knee angle (deg) per part, sideways place of the knee off the hip-ankle line (cm, + = outward)"""
import sys
from lib import *
import choreograph as ch, mujoco
m=ch.robot_model(); d=mujoco.MjData(m)
for name in sys.argv[1:]:
    q=np.load(name if '/' in name else OUT/f'{name}.npz')['qpos'][::3]; T=np.arange(len(q))/20; K=np.degrees(q[:,[7+3,13+3]]); off=[]
    for x in q:
        d.qpos[:]=x; mujoco.mj_kinematics(m,d); row=[]
        for s,g in (('left',1),('right',-1)):
            h,k,a=[d.body(f'{s}_{b}').xpos.copy() for b in ('hip_roll_link','knee_link','ankle_roll_link')]
            u=(k[2]-a[2])/(h[2]-a[2]); row.append((k[1]-(a[1]+u*(h[1]-a[1])))*g*100)
        off.append(row)
    off=np.array(off); print(name,'pelvis height',np.percentile(q[:,2],[1,50,99]).round(3))
    for a,b in ((0,5.2),(5.2,7),(7,10.7),(10.7,12.9),(12.9,16.4),(16.4,20),(20,24),(24,28.5),(28.5,31.5),(31.5,37),(37,42.5),(42.5,50.3),(50.3,53.7),(53.7,58)):
        o=(T>=a)&(T<b); print(f'  {a:5.1f}-{b:5.1f} knee L {np.percentile(K[o,0],[5,50,95]).round()} R {np.percentile(K[o,1],[5,50,95]).round()}  off L {np.median(off[o,0]):.1f} R {np.median(off[o,1]):.1f}')
