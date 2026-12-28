"""Camera of every frame from two planes: wall Z=0 and floor Y=0, with a zoom that changes (f per frame).
World: X right in the picture, Y up, Z from the wall to the camera. Unit: camera height of the first reference = 1 (metres later)."""

from lib import *
import pickle
from multiprocessing import Pool
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro

z = np.load(E / "camera.npz")
REFS = list(z["refs"])
n = z["n"]
PTS = pickle.load(open(E / "camera_pts.pkl", "rb"))
LED = np.load(E / "led.npy")
C0 = np.array([540.0, 960.0])
rng = np.random.default_rng(0)
F0 = 1600.0


def sub(p, q, m):
    if len(p) <= m:
        return p, q
    k = rng.permutation(len(p))[:m]
    return p[k], q[k]


# camera v = [log(f/F0), rx,ry,rz, X,Y,Z]; the rotation maps camera directions (x right, y up, z to the viewer) to the world
def rot(v):
    return Ro.from_euler("YXZ", [v[2], v[1], v[3]]).as_matrix()


def foc(v):
    return F0 * np.exp(v[0])


def back(v, p, k):
    f = foc(v)
    d = np.c_[(p[:, 0] - C0[0]) / f, -(p[:, 1] - C0[1]) / f, -np.ones(len(p))] @ rot(v).T
    c = v[4:7]
    s = (-c[1] / d[:, 1]) if k == 0 else (-c[2] / d[:, 2])
    return c + d * s[:, None]


def proj(v, X):
    c = (X - v[4:7]) @ rot(v)
    w = -c[:, 2]
    f = foc(v)
    return np.c_[C0[0] + f * c[:, 0] / w, C0[1] - f * c[:, 1] / w]


def led_miss(v, i):
    a, b, cnt, w = LED[i]
    if np.isnan(a):
        return np.zeros(6)
    xs = np.linspace(60, 1020, 6)
    p = np.c_[xs, a + b * (xs - 540) + 0.5 * w]
    X = back(v, p, 1)
    X[:, 1] = 0
    return proj(v, X)[:, 1] - p[:, 1]


def soft(e, c=1.5):  # soft-l1 as residual
    r = np.hypot(e[:, 0], e[:, 1]) / c
    w = np.sqrt(2 * (np.sqrt(1 + r * r) - 1)) / np.maximum(r, 1e-9)
    return (e * w[:, None]).ravel()


def refs_fit(lf0):
    R = len(REFS)
    pairs = []
    for a in range(R):
        for b in range(R):
            if a == b:
                continue
            for k in (0, 1):
                key = (REFS[a], b, k)
                if key in PTS and len(PTS[key][0]) >= 12:
                    p, q = sub(*PTS[key], 30)
                    pairs.append((a, b, k, p.astype(float), q.astype(float)))
    X0 = 0.0

    def unpack(x):
        V = x.reshape(R, 7).copy()
        V[0, 4] = 0
        V[0, 5] = 1.0
        return V

    def fun(x, full=False):
        V = unpack(x)
        out = []
        raw_ = []
        for a, b, k, p, q in pairs:
            e = np.nan_to_num(proj(V[a], back(V[b], q, k)) - p, nan=60).clip(-60, 60)
            out.append(soft(e) * (1.0 if k else 1.3))
            raw_.append((k, e))
        for a in range(R):
            out.append(led_miss(V[a], REFS[a]).clip(-80, 80) * 1.5)
        out.append(np.degrees(V[:, 3]) * 3)
        out.append(np.degrees(V[:, 2]) * 0.5)
        m = V.mean(0)
        out.append((V[:, 4:7] - m[4:7]).ravel() * 8)  # hand held: the camera hardly travels
        out.append([(V[:, 0].mean() - lf0) / 0.1 * 3])
        return (raw_, V) if full else np.concatenate(out)

    x0 = np.tile([lf0, -0.02, 0, 0, 0, 1.0, 4.5 * np.exp(lf0) * F0 / 1550], R)
    s = least_squares(fun, x0, x_scale="jac", max_nfev=60)
    raw_, V = fun(s.x, True)
    med = [np.median(np.concatenate([np.hypot(*e.T) for k, e in raw_ if k == kk])) for kk in (0, 1)]
    return s.cost, V, med


def frame_fit(i):
    data = []
    for b in range(len(REFS)):
        for k in (0, 1):
            key = (i, b, k)
            if key in PTS and len(PTS[key][0]) >= 12:
                p, q = sub(*PTS[key], 60 if k else 60)
                data.append((k, p.astype(float), back(VR[b], q.astype(float), k)))
    m = VR.mean(0)

    def fun(v, full=False):
        out = []
        r = []
        for k, p, X in data:
            e = np.nan_to_num(proj(v, X) - p, nan=60).clip(-60, 60)
            out.append(soft(e) * (1.0 if k else 1.3))
            r.append((k, np.hypot(*e.T)))
        out.append(led_miss(v, i).clip(-30, 30) * 1.5)
        out.append((v[4:7] - m[4:7]) * 8)
        return r if full else np.concatenate(out)

    best = None
    for v0 in (VR[np.argmin(np.abs(np.array(REFS) - i))], m):
        s = least_squares(fun, v0, x_scale="jac", max_nfev=40)
        if best is None or s.cost < best.cost:
            best = s
    r = fun(best.x, True)
    f = [np.median(np.concatenate([e for k, e in r if k == kk])) if any(k == kk for k, _ in r) else np.nan for kk in (0, 1)]
    c = [sum(len(e) for k, e in r if k == kk) for kk in (0, 1)]
    return np.r_[best.x, f, c]


if __name__ == "__main__":
    for lf0 in [0.0] if len(sys.argv) < 2 else map(float, sys.argv[1:]):
        cost, VR, med = refs_fit(lf0)
        print("prior f %.0f: cost %.0f, median error px floor %.2f wall %.2f" % (F0 * np.exp(lf0), cost, *med))
        print(np.round(np.c_[F0 * np.exp(VR[:, 0]), np.degrees(VR[:, 1:4]), VR[:, 4:]], 3))
    with Pool(12) as pool:
        A = np.array(pool.map(frame_fit, range(N), chunksize=8))
    np.savez(E / "poses.npz", V=A[:, :7], err=A[:, 7:9], cnt=A[:, 9:], VR=VR, refs=REFS)
    print(
        "frames: median error floor %.2f wall %.2f; 95%% %.2f %.2f"
        % (*np.nanmedian(A[:, 7:9], 0), *np.nanpercentile(A[:, 7:9], 95, axis=0)),
        " without floor points",
        int((A[:, 9] == 0).sum()),
    )
    for i in range(0, N, 30):
        print(
            i,
            "%.2f" % (i / 30),
            "f %.0f" % (F0 * np.exp(A[i, 0])),
            np.degrees(A[i, 1:4]).round(2),
            A[i, 4:7].round(3),
            A[i, 7:].round(1),
        )
    d = np.abs(np.diff(A[:, :7], axis=0))
    print("largest jumps between frames", d.max(0).round(4), "at", d.argmax(0))
