"""What the feet of a robot motion do: places, lifts, sliding while down. python feet_v9.py name"""
from robot import *
from scipy.spatial.transform import Rotation as R
n=sys.argv[1]; q,P,M,com,B=run(n); t=np.arange(len(q))/60
fb=[B[f'{s}_ankle_roll_link'] for s in ('left','right')]
# sole spheres
sp={b:[g for g in range(model.ngeom) if model.geom_bodyid[g]==b and model.geom_type[g]==mujoco.mjtGeom.mjGEOM_SPHERE] for b in fb}
print('sole spheres',{model.body(b).name:[model.geom_pos[g].round(3).tolist()+[round(model.geom_size[g][0],4)] for g in v] for b,v in sp.items()})
low=[]
for k,b in enumerate(fb):
    z=np.array([[ (P[i,b]+M[i,b]@model.geom_pos[g])[2]-model.geom_size[g][0] for g in sp[b]] for i in range(len(q))]); low.append(z)
for k,s in enumerate(('left','right')):
    z=low[k].min(1); x=P[:,fb[k]]; v=np.linalg.norm(np.gradient(x[:,:2],axis=0),axis=1)*60
    down=z<0.006
    print(s,'lowest sole point mm min %.0f max %.0f'%(1000*z.min(),1000*z.max()),'down %.0f%%'%(100*down.mean()),'slides while down: %.0f cm in total, faster than 5 cm/s %.0f%% of the down time'%(100*(v[down]).sum()/60,100*(v[down]>0.05).mean()))
    edges=np.flatnonzero(np.diff(np.r_[0,(z>0.01).astype(int),0])).reshape(-1,2)
    print('  lifts (start-end s, height cm, sideways cm):',' '.join('%.1f-%.1f(%.0f,%+.0f)'%(a/60,b_/60,100*z[a:b_].max(),100*(x[min(b_,len(x)-1),1]-x[a,1])) for a,b_ in edges if b_-a>2))
    print('  x of the foot cm every s',' '.join('%d:%.0f'%(i,100*x[i*60,1]) for i in range(0,int(t[-1])+1)))
both=(low[0].min(1)>0.01)&(low[1].min(1)>0.01); print('both feet in the air %.1f%%'%(100*both.mean()))
print('forward range of the feet cm',(100*P[:,fb,0]).min(0).round(1),(100*P[:,fb,0]).max(0).round(1))
print('pelvis y every s',' '.join('%d:%.0f'%(i,100*q[i*60,1]) for i in range(0,int(t[-1])+1))); print('pelvis z every s',' '.join('%d:%.1f'%(i,100*q[i*60,2]) for i in range(0,int(t[-1])+1)))
w=np.degrees(q[:,19:22]); print('waist yaw/roll/pitch 5-50-95%%',[np.percentile(w[:,k],[1,5,50,95,99]).round(1).tolist() for k in range(3)])
T=R.from_matrix(M[:,B['torso_link']]).as_euler('ZYX',degrees=True); print('chest yaw/pitch/roll 5-50-95',[np.percentile(T[:,k],[5,50,95]).round(1).tolist() for k in range(3)])
Q=R.from_matrix(M[:,B['pelvis']]).as_euler('ZYX',degrees=True); print('pelvis yaw/pitch/roll 5-50-95',[np.percentile(Q[:,k],[5,50,95]).round(1).tolist() for k in range(3)])
