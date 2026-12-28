"""Dancer (camera roll removed, true scale) above robots. python sheet.py out.jpg t0 t1 step [--robots a b] [--view body|upper|feet] [--cols 8] [--at t t t] [--line] [--fix]"""
from lib import *
import argparse
from scipy.spatial.transform import Rotation as Ro
PER,FIRST=0.4687,0.325
c=np.load(E/'cam.npz'); F_,PI,RO=float(c['f']),float(c['pitch']),float(c['roll']); Rm=Ro.from_euler('zx',[RO,PI]).as_matrix()
w=np.load(E/'world.npz'); Wd,ZF,SC,DIST=w['W'],w['z'],float(w['scale']),float(w['dist'])
HX=gaussian_filter1d(Wd[:,[11,12],0].mean(1),12)
VIEWS={'body':(-0.70,0.70,-0.10,1.98,250),'tall':(-0.62,0.62,-0.10,1.98,300),'upper':(-0.62,0.62,0.72,1.98,330),'feet':(-0.60,0.60,-0.10,0.95,330),'chest':(-0.45,0.45,0.85,1.70,520),'wide':(-0.95,0.95,-0.10,1.98,210)}
K=1.26/1.06                    # dancer size / robot size
def dancer(i,view,cx,im=None):
    i=int(np.clip(i,0,N-1)); x0,x1,y0,y1,ppm=VIEWS[view]; ww,hh=int((x1-x0)*ppm),int((y1-y0)*ppm)
    pts=np.array([[x0,y1],[x1,y1],[x1,y0],[x0,y0]]); z=DIST-ZF[i]
    X=np.c_[pts[:,0]+cx,SC-pts[:,1],np.full(4,z)]@Rm.T; px=X[:,:2]/X[:,2:]*F_+[540,960]
    H=cv2.getPerspectiveTransform(np.float32([[0,0],[ww,0],[ww,hh],[0,hh]]),np.float32(px))
    return cv2.warpPerspective(frame(i) if im is None else im,H,(ww,hh),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP)
class Robot:
    def __init__(s,name,view,azimuth=180,elev=-2):
        import mujoco, choreograph as ch
        s.mj=mujoco; s.v=VIEWS[view]; s.q=np.load(name if '/' in str(name) else OUT/f'{name}.npz')['qpos'] if not isinstance(name,np.ndarray) else name
        s.model=ch.robot_model(); s.data=mujoco.MjData(s.model); x0,x1,y0,y1,ppm=s.v; s.w,s.h=int((x1-x0)*ppm),int((y1-y0)*ppm)
        s.model.vis.global_.offwidth=max(s.w,s.model.vis.global_.offwidth); s.model.vis.global_.offheight=max(s.h,s.model.vis.global_.offheight)
        s.model.vis.global_.fovy=12; s.r=mujoco.Renderer(s.model,s.h,s.w); s.cam=mujoco.MjvCamera(); s.cam.azimuth,s.cam.elevation=azimuth,elev
        s.cam.distance=(y1-y0)/K/2/np.tan(np.radians(6)); s.px=gaussian_filter1d(s.q[:,1],24); s.fx=gaussian_filter1d(s.q[:,0],24)
        s.floor=[g for g in range(s.model.ngeom) if s.model.geom_bodyid[g]==0]
    def read(s,t,cx=None):
        i=min(round(t*60),len(s.q)-1); s.data.qpos[:]=s.q[i]; s.mj.mj_forward(s.model,s.data); x0,x1,y0,y1,ppm=s.v
        cx=s.px[i] if cx is None else cx
        s.cam.lookat[:]=[s.fx[i],cx,(y0+y1)/2/K]
        s.r.update_scene(s.data,s.cam); im=s.r.render()[:,:,::-1].copy()
        s.r.enable_segmentation_rendering(); s.r.update_scene(s.data,s.cam); seg=s.r.render()[:,:,0]; s.r.disable_segmentation_rendering()
        im[(seg<0)|np.isin(seg,s.floor)]=(222,226,230); g=int(y1*ppm)
        if 0<g<s.h: cv2.line(im,(0,g),(s.w,g),(170,170,170),1)
        return im
def ticks(im,view,cx,k=1.0):
    x0,x1,y0,y1,ppm=VIEWS[view]; h,ww=im.shape[:2]
    for x in np.arange(np.ceil((x0+cx)*5)/5,(x1+cx),0.2):       # every 20 cm on the ground
        u=int((x-cx-x0)*ppm); cv2.line(im,(u,h-1),(u,h-(14 if abs(x*5%5)<.01 or abs(x*5%5-5)<.01 else 7)),(0,220,255),2)
    return im
def spine(im,view,pts,cx):
    x0,x1,y0,y1,ppm=VIEWS[view]; P=[(int((x-cx-x0)*ppm),int((y1-y)*ppm)) for x,y in pts]
    for a,b in zip(P,P[1:]): cv2.line(im,a,b,(0,0,255),2,cv2.LINE_AA)
    for a in P: cv2.circle(im,a,3,(0,255,255),-1,cv2.LINE_AA)
    return im
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('t0',type=float); a.add_argument('t1',type=float); a.add_argument('step',type=float); a.add_argument('--robots',nargs='*',default=[]); a.add_argument('--names',nargs='*',default=[])
    a.add_argument('--view',default='body'); a.add_argument('--cols',type=int,default=8); a.add_argument('--at',type=float,nargs='*'); a.add_argument('--line',action='store_true'); a.add_argument('--fix',action='store_true'); a.add_argument('--q',type=int,default=88)
    a=a.parse_args(); ts=np.arange(a.t0,a.t1+1e-6,a.step) if not a.at else np.array(a.at); rob=[Robot(n,a.view) for n in a.robots]; tiles=[]
    g=lambda v: gaussian_filter1d(v,1.0,axis=0); hd,sh,hp=g(Wd[:,23:91].mean(1)),g(Wd[:,[5,6]].mean(1)),g(Wd[:,[11,12]].mean(1)); an=g(Wd[:,[15,16]].mean(1))
    for t in ts:
        i=min(int(round(t*30)),N-1); t=i/30; b=(t-FIRST)/PER; cx=np.median(HX[int(ts[0]*30):int(ts[-1]*30)+1]) if a.fix else HX[i]
        im=ticks(dancer(i,a.view,cx),a.view,cx)
        if a.line: spine(im,a.view,[(an[i,0],0),tuple(hp[i]),tuple(sh[i]),tuple(hd[i])],cx)
        col=[label(im,f'{t:.2f} b{b:+.1f}',22,0.55)]
        for k,(n,r) in enumerate(zip(a.robots,rob)):
            rx=np.median(r.px[int(ts[0]*60):int(ts[-1]*60)+1]) if a.fix else None
            ri=r.read(t,rx)
            if a.line:
                X=lambda b_: r.data.body(b_).xpos; tr=r.data.body('torso_link'); h_=tr.xpos+tr.xmat.reshape(3,3)@[0,0,0.42]; sm_=(X('left_shoulder_roll_link')+X('right_shoulder_roll_link'))/2; ft=(X('left_ankle_roll_link')+X('right_ankle_roll_link'))/2
                spine(ri,a.view,[(K*ft[1],0),(K*X('pelvis')[1],K*X('pelvis')[2]),(K*sm_[1],K*sm_[2]),(K*h_[1],K*h_[2])],K*(rx if rx is not None else r.px[min(round(t*60),len(r.q)-1)]))
            col.append(label(ri,(a.names[k] if k<len(a.names) else str(n).split('/')[-1].replace('.npz','').replace('gieo_que_ao_den_g1_','')),18,0.45,(255,255,255)))
        tiles.append(np.vstack(col))
    im=grid(tiles,a.cols); cv2.imwrite(a.out,im,[cv2.IMWRITE_JPEG_QUALITY,a.q]); print(a.out,im.shape)
