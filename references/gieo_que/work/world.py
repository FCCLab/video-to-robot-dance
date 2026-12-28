"""Dancer in metres: camera roll and perspective removed. X = to the picture's right (= her left), Y = height, Z = towards the camera (+ = forward).
W[frame, point] = (X, Y) in the upright plane through her standing foot; G[frame, foot point] = (X, Z) on the ground."""
from lib import *
from scipy.spatial.transform import Rotation as R
raw,sm,sc,bx=skel(); c=np.load(E/'cam.npz'); f,pi,ro=float(c['f']),float(c['pitch']),float(c['roll'])
Rm=R.from_euler('zx',[ro,pi]).as_matrix()          # world (x right, y down, z away) -> camera
def rays(p): return np.stack([(p[...,0]-540)/f,(p[...,1]-960)/f,np.ones(p.shape[:-1])],-1)@Rm   # in the world frame
def on_level(p,h):                                  # meets the horizontal plane h below the camera (y down)
    d=rays(p); k=h/d[...,1]; return d*k[...,None]
def upright(p,z):                                   # meets the vertical plane at distance z
    d=rays(p); k=z/d[...,2]; return d*k[...,None]
# camera height 1; ankle height a (unknown scale) is solved together with the body size
def build(P,scale,ankle=0.09):
    h=scale-ankle                                    # camera height above the ankle
    A=on_level(P[:,[15,16]],h)                       # both ankles as if on the ground
    zz=A[...,2]                                      # a lifted ankle looks further away
    low=np.argmin(zz,1); z=gaussian_filter1d(zz.min(1),3)
    B=upright(P,z[:,None]); W=np.stack([B[...,0],scale-B[...,1]],-1)
    F=on_level(P[:,[17,18,19,20,21,22]],scale-0.02)
    return W,z,F,A
best=[]
for s in np.arange(0.70,1.10,0.01):
    W,z,F,A=build(sm,s); up=(np.abs(W[:,15,1]-W[:,16,1])<0.02)&(np.abs(W[:,[5,6],0].mean(1)-W[:,[15,16],0].mean(1))<0.05)
    L=(W[:,[5,6],1].mean(1)-W[:,[15,16],1].mean(1))[up]; best.append((abs(np.percentile(L,75)-1.25),s,np.percentile(L,75),L.std()))
best.sort(); print(best[:3]); s=best[0][1]
W,z,F,A=build(sm,s); WR,_,FR_,AR=build(raw,s)
z0=np.median(z[:60]); 
np.savez(E/'world.npz',W=W,raw=WR,z=z0-z,feet=np.stack([F[...,0],z0-F[...,2]],-1),ank=np.stack([A[...,0],z0-A[...,2]],-1),scale=s,dist=z0)
print('camera height m',s,'distance m',z0)
sh=W[:,[5,6]].mean(1); hp=W[:,[11,12]].mean(1); an=W[:,[15,16]].mean(1); hd=W[:,23:91].mean(1)
line=lambda n,v,k=100: print('%-22s'%n,' '.join(f'{i//30}:{v[i]*k:.0f}' for i in range(0,N,30)))
line('hip x cm',hp[:,0]); line('forward cm',z0-z); line('head height',hd[:,1]); line('shoulder height',sh[:,1]); line('hip height',hp[:,1]); line('ankle L h',W[:,15,1]); line('ankle R h',W[:,16,1])
line('ankle L x',W[:,15,0]); line('ankle R x',W[:,16,0]); line('lean deg',np.degrees(np.arctan2(sh[:,0]-hp[:,0],sh[:,1]-hp[:,1])),1)
print('median lean deg',np.median(np.degrees(np.arctan2(sh[:,0]-hp[:,0],sh[:,1]-hp[:,1]))).round(2),'median shoulder width',np.median(W[:,5,0]-W[:,6,0]).round(3),'hip width',np.median(W[:,11,0]-W[:,12,0]).round(3))
