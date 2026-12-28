"""Dancer's feet in detail, x 0.84: sideways place of both ankles from the standing foot, height of the ankles, knees.  python feet_her.py t0 t1 [t0 t1 ...]"""
import sys
from lib import *
from scipy.ndimage import median_filter, gaussian_filter1d
w=np.load(E/'world.npz'); P=w['W'].astype(float); sm=lambda v:gaussian_filter1d(median_filter(v,3),0.7)
X={k:sm(P[:,i,0])*84 for k,i in dict(la=15,ra=16,lk=13,rk=14,lh=11,rh=12,lt=17,rt=20,lhe=19,rhe=22).items()}; Y={k:sm(P[:,i,1])*84 for k,i in dict(la=15,ra=16,lk=13,rk=14,lh=11,rh=12,lt=17,rt=20,lhe=19,rhe=22).items()}
up=1 if np.median(Y['lh']-Y['la'])>0 else -1
a=[float(v) for v in sys.argv[1:]]
for t0,t1 in zip(a[::2],a[1::2]):
    print(f'-- {t0}-{t1}:  t | L-R ankle | hip: L ankle, L knee, R ankle, R knee | heights: L ankle knee toe, R ankle knee toe, hip')
    for i in range(round(t0*30),round(t1*30)+1,2):
        h=(X['lh'][i]+X['rh'][i])/2; f=min(Y['la'][i]*up,Y['ra'][i]*up); g=lambda k:Y[k][i]*up-f
        print(f"{i/30:6.2f} | {X['la'][i]-X['ra'][i]:4.0f} | {X['la'][i]-h:4.0f} {X['lk'][i]-h:4.0f} {X['ra'][i]-h:4.0f} {X['rk'][i]-h:4.0f} | {g('la'):4.0f} {g('lk'):4.0f} {g('lt'):4.0f}   {g('ra'):4.0f} {g('rk'):4.0f} {g('rt'):4.0f}  {(Y['lh'][i]+Y['rh'][i])/2*up-f:4.0f}")
