"""Camera model: focal length, pitch, roll from the vertical edges of the building and the horizon found from the dancer's size."""
from lib import *
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
segs=[]
for i in (0,300,900,1300,1700):
    g=cv2.cvtColor(frame(i),cv2.COLOR_BGR2GRAY); L=cv2.createLineSegmentDetector().detect(g)[0].reshape(-1,4)
    for x0,y0,x1,y1 in L:
        l=np.hypot(x1-x0,y1-y0); a=np.degrees(np.arctan2(x1-x0,-(y1-y0))); a=(a+90)%180-90
        if l>95 and 0.5<a<6 and max(y0,y1)<1360: segs.append((x0,y0,x1,y1,l,a))
S=np.array(segs); mx,my=(S[:,0]+S[:,2])/2,(S[:,1]+S[:,3])/2
print(len(S))
def vp(f,pitch,roll):
    v=R.from_euler('zx',[roll,pitch]).apply([0,-1,0]); return np.array([540+f*v[0]/v[2],960+f*v[1]/v[2]]),v
def horizon_y(f,pitch,roll,x):   # points of the horizon: directions with d.v=0
    _,v=vp(f,pitch,roll); return 960-(v[0]*(x-540)+v[2]*f)/v[1]
# free: vanishing point position through f,pitch,roll with horizon at x=560 known
def miss(p,yh):
    f,pi,ro=p[0]*1000,p[1],p[2]; V,_=vp(f,pi,ro); a=np.degrees(np.arctan2(V[0]-mx,-(V[1]-my))); a=(a+90)%180-90
    return np.r_[np.sqrt(S[:,4]/100)*(a-S[:,5])/0.3, (horizon_y(f,pi,ro,560)-yh)/6]
for yh in (1235,1250,1265):
    best=None
    for f0 in (1.5,2.5,3.5):
        o=least_squares(miss,[f0,0.1,0.05],args=(yh,),loss='soft_l1'); 
        if best is None or o.cost<best.cost: best=o
    f,pi,ro=best.x; V,v=vp(f*1000,pi,ro)
    a=np.degrees(np.arctan2(V[0]-mx,-(V[1]-my))); a=(a+90)%180-90
    print('horizon',yh,'f %.0f pitch %.2f roll %.2f'%(f*1000,np.degrees(pi),np.degrees(ro)),'cost',round(best.cost,1),'median residual deg',np.median(np.abs(a-S[:,5])).round(2),'horizon y at x=100,560,1000',[round(horizon_y(f*1000,pi,ro,x)) for x in (100,560,1000)],'VP',V.round())
    if yh==1250: np.savez(E/'cam.npz',f=f*1000,pitch=pi,roll=ro)
