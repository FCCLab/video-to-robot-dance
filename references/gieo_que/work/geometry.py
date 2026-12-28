"""Perspective of the fixed camera from the dancer herself: horizon, camera height. Uses frames where she stands upright."""
from lib import *
raw,sm,sc,bx=skel()
g=lambda v,s=2.0: gaussian_filter1d(v,s,axis=0)
nose=g(sm[:,0]); sh=g(sm[:,[5,6]].mean(1)); hip=g(sm[:,[11,12]].mean(1)); an=g(sm[:,[15,16]]); heel=g(sm[:,[19,22]]); toe=g(sm[:,[17,20]])
low=an[:,:,1].max(1); foot=an[:,:,1].mean(1)
H=low-sh[:,1]
print('shoulder-ankle px over time (every 2 s):',' '.join(f'{i/30:.0f}:{H[i]:.0f}/{low[i]:.0f}' for i in range(0,N,60)))
# upright: both ankles close in height, shoulders over hips
up=(np.abs(an[:,0,1]-an[:,1,1])<12)&(np.abs(sh[:,0]-hip[:,0])<14)
print('upright frames',up.sum())
A=np.c_[low[up],np.ones(up.sum())]; k,res,_,_=np.linalg.lstsq(A,H[up],rcond=None); print('H = %.4f*y_ankle %+.1f -> zero at y=%.0f (horizon), camera height / shoulder-ankle length %.2f'%(k[0],k[1],-k[1]/k[0],1/k[0]))
# use the upper envelope per bin of y
b=np.arange(1560,1640,8); 
for a in b:
    m=(low>=a)&(low<a+8)
    if m.sum()>10: print(a,m.sum(),'H 90%%: %.0f  median %.0f'%(np.percentile(H[m],90),np.median(H[m])))
print('sole (heel,toe) minus ankle px', np.median(heel[:,:,1]-an[:,:,1]), np.median(toe[:,:,1]-an[:,:,1]))
