import numpy as np, scipy.io.wavfile as wf
from scipy.signal import stft, find_peaks
from scipy.ndimage import gaussian_filter1d

E = "./"
sr, x = wf.read(E + "audio.wav")
x = x.astype(float) / 32768
print(sr, len(x) / sr)
hop = 220
n = 1024
f, t, Z = stft(x, sr, nperseg=n, noverlap=n - hop, boundary=None, padded=False)
S = np.abs(Z)
L = np.log1p(1000 * S)


def flux(lo, hi):
    b = (f >= lo) & (f < hi)
    d = np.maximum(np.diff(L[b], axis=1), 0).sum(0)
    return np.r_[0, d] / b.sum()


bands = {"low 40-150": flux(40, 150), "mid 200-2000": flux(200, 2000), "high 4k-10k": flux(4000, 10000), "all": flux(30, 11000)}
fr = sr / hop
print("frame rate", fr)
for k, v in bands.items():
    y = v - gaussian_filter1d(v, fr * 0.5)
    ac = np.correlate(y, y, "full")[len(y) - 1 :]
    lags = np.arange(len(ac)) / fr
    m = (lags > 0.2) & (lags < 2.1)
    pk, _ = find_peaks(ac[m])
    idx = np.where(m)[0][pk]
    order = np.argsort(-ac[idx])[:8]
    print(k, [(round(lags[idx[o]], 4), round(ac[idx[o]] / ac[0], 3)) for o in order])
v = bands["low 40-150"] + bands["all"]
y = np.maximum(v - gaussian_filter1d(v, fr * 0.4), 0)
y = gaussian_filter1d(y, 1.2)
best = []
for P in np.arange(0.44, 0.52, 0.0002):
    for ph in np.arange(0, P, 0.005):
        ts = np.arange(ph, 33.2, P)
        s = np.interp(ts, t, y).mean()
        best.append((s, P, ph))
best.sort(reverse=True)
print("best period/phase", [(round(a, 3), round(b, 4), round(c, 3)) for a, b, c in best[:12]])
np.savez(E + "onset.npz", t=t, **{k.split()[0]: v for k, v in bands.items()})
P, ph = best[0][1:]
# phase drift: local best phase in windows of 8 beats
for a in np.arange(0, 33, 4.0):
    m = [
        (np.interp(np.arange(ph + d + np.ceil((a - ph - d) / P) * P, min(a + 4, 33.2), P), t, y).mean(), d)
        for d in np.arange(-P / 2, P / 2, 0.005)
    ]
    print("window %.0f: best offset %+.3f (%.2f)" % (a, max(m)[1], max(m)[0]))
# strength per beat
low = np.maximum(bands["low 40-150"] - gaussian_filter1d(bands["low 40-150"], fr * 0.4), 0)
al = np.maximum(bands["all"] - gaussian_filter1d(bands["all"], fr * 0.4), 0)
mi = np.maximum(bands["mid 200-2000"] - gaussian_filter1d(bands["mid 200-2000"], fr * 0.4), 0)
hi = np.maximum(bands["high 4k-10k"] - gaussian_filter1d(bands["high 4k-10k"], fr * 0.4), 0)
rms = np.sqrt(np.convolve(x**2, np.ones(2205) / 2205, "same"))
k = 0
print("beat time | low mid high all rms")
for b in np.arange(ph, 33.2, P):
    g = lambda v: v[(t > b - 0.05) & (t < b + 0.05)].max() / np.percentile(v, 99)
    print(
        "%2d %6.3f  low %.2f mid %.2f high %.2f all %.2f rms %.3f"
        % (k, b, g(low), g(mi), g(hi), g(al), rms[int((b + 0.03) * sr)])
        + (
            "   half: low %.2f all %.2f"
            % (tuple(v[(t > b + P / 2 - 0.05) & (t < b + P / 2 + 0.05)].max() / np.percentile(v, 99) for v in (low, al)))
            if b + P / 2 < 33
            else ""
        )
    )
    k += 1
