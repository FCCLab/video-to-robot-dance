
from lib import *
raw,sm,sc,bx=skel()
print('boxes', bx[:2], bx.mean(0))
print('nose', sm[:,0].min(0), sm[:,0].max(0)); print('ankles', sm[:,15].min(0), sm[:,15].max(0), sm[:,16].min(0), sm[:,16].max(0))
T=np.arange(0,57.2,1.0); tiles=[]
for t in T:
    i=round(t*30); im=cv2.resize(frame(i),(216,384),interpolation=cv2.INTER_AREA); tiles.append(label(im,f'{t:.0f}s',22,0.6))
save('over1.jpg',grid(tiles[:30],10)); save('over2.jpg',grid(tiles[30:],10))
