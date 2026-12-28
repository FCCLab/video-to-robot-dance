"""Does the camera move? Match the background of every 10th frame with frame 0."""
from lib import *
raw,sm,sc,bx=skel()
sift=cv2.SIFT_create(3000)
def feats(i):
    g=cv2.cvtColor(frame(i),cv2.COLOR_BGR2GRAY); m=np.full(g.shape,255,np.uint8); m[930:1720]=0; return sift.detectAndCompute(g,m)
k0,d0=feats(0); p0=np.float32([k.pt for k in k0]); out=[]
for i in list(range(0,N,20))+[N-1]:
    k,d=feats(i); mt=cv2.BFMatcher().knnMatch(d,d0,k=2); g=[a for a,b in mt if a.distance<.7*b.distance]
    a=np.float32([k[x.queryIdx].pt for x in g]); b=np.float32([p0[x.trainIdx] for x in g])
    M,mask=cv2.estimateAffinePartial2D(a,b,method=cv2.RANSAC,ransacReprojThreshold=2.0)
    s=np.hypot(M[0,0],M[0,1]); r=np.degrees(np.arctan2(M[1,0],M[0,0])); c=M@np.array([540,1300,1.])-[540,1300]
    out.append((i,s,r,*c,int(mask.sum())))
out=np.array(out); np.save(E/'camera.npy',out)
print('scale %.5f..%.5f, turn deg %.4f..%.4f, shift at the dancer px x %.2f..%.2f y %.2f..%.2f, inliers min %d'%(out[:,1].min(),out[:,1].max(),out[:,2].min(),out[:,2].max(),out[:,3].min(),out[:,3].max(),out[:,4].min(),out[:,4].max(),out[:,5].min()))
for r in out[::6]: print('%.1f s scale %.5f turn %.4f shift %.2f %.2f'%(r[0]/30,*r[1:5]))
