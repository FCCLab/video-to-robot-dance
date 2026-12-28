"""Beats of the music: onset strength in bands, best period and phase, strong beats, how steady the tempo is."""
import numpy as np, scipy.io.wavfile as wf
from scipy.signal import stft, find_peaks
from scipy.ndimage import gaussian_filter1d
sr,x=wf.read('audio.wav'); x=x.astype(float)/32768
print(sr,len(x)/sr)
hop=220; n=1024
f,t,Z=stft(x,sr,nperseg=n,noverlap=n-hop,boundary=None,padded=False)
S=np.abs(Z); L=np.log1p(1000*S)
def flux(lo,hi):
    b=(f>=lo)&(f<hi); d=np.maximum(np.diff(L[b],axis=1),0).sum(0); return np.r_[0,d]/b.sum()
bands={'low 40-150':flux(40,150),'mid 200-2000':flux(200,2000),'high 4k-10k':flux(4000,10000),'all':flux(30,11000)}
fr=sr/hop; print('frame rate',fr)
for k,v in bands.items():
    y=v-gaussian_filter1d(v,fr*0.5); ac=np.correlate(y,y,'full')[len(y)-1:]; lags=np.arange(len(ac))/fr
    m=(lags>0.25)&(lags<2.2); pk,_=find_peaks(ac[m]); idx=np.where(m)[0][pk]; order=np.argsort(-ac[idx])[:7]
    print(k,[(round(lags[idx[o]],4),round(ac[idx[o]]/ac[0],3)) for o in order])
v=bands['low 40-150']+bands['all']
y=np.maximum(v-gaussian_filter1d(v,fr*0.4),0); y=gaussian_filter1d(y,1.2)
best=[]
for P in np.arange(0.44,0.50,0.0002):
    for ph in np.arange(0,P,0.005):
        ts=np.arange(ph,57,P); best.append((np.interp(ts,t,y).mean(),P,ph))
best.sort(reverse=True)
print('best period/phase',[(round(a,3),round(b,4),round(c,3)) for a,b,c in best[:8]])
P,ph=best[0][1:]
# steady? best phase in windows of 8 s with this period
for a in range(0,56,7):
    w=[]
    for p2 in np.arange(-P/2,P/2,0.004):
        ts=np.arange(ph+p2,57,P); ts=ts[(ts>=a)&(ts<a+8)]; w.append((np.interp(ts,t,y).mean(),p2))
    print('window',a,'phase shift',round(max(w)[1],3),'score',round(max(w)[0],3),'at 0:',round(min(w,key=lambda q:abs(q[1]))[0],3))
np.savez('onset.npz',t=t,period=P,phase=ph,**{k.split()[0]:v for k,v in bands.items()})
B=np.arange(ph,57,P); low=bands['low 40-150']; yl=gaussian_filter1d(low,1.2)
s=np.array([max(yl[(t>b-.05)&(t<b+.06)],default=0) for b in B]); h=np.array([max(gaussian_filter1d(bands['high 4k-10k'],1.2)[(t>b-.05)&(t<b+.06)],default=0) for b in B]); a_=np.array([max(y[(t>b-.05)&(t<b+.06)],default=0) for b in B])
print('beats: number time low high all'); print(' '.join(f'{i}:{b:.2f}({p:.2f},{q:.2f},{r:.2f})' for i,(b,p,q,r) in enumerate(zip(B,s,h,a_))))
for m in (2,4,8): print('mean strength by beat mod',m,'low',[round(float(s[k::m].mean()),3) for k in range(m)],'high',[round(float(h[k::m].mean()),3) for k in range(m)],'all',[round(float(a_[k::m].mean()),3) for k in range(m)])
# loudness course per bar
rms=np.sqrt(gaussian_filter1d((x**2),0.1*sr)); print('loudness per second',' '.join(f'{i}:{rms[int((i+.5)*sr)]:.2f}' for i in range(0,57)))
