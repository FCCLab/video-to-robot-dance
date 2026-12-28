"""Angles of the dancer's head, chest and hips (from the picture; yaw from the 3D estimate + shoulder width) and of robot motions."""

from lib import *
from cvplot import *
from robot import run
from scipy.spatial.transform import Rotation as Ro

z = np.load(E / "world0.npz")
W = z["WS"].copy()
d3 = np.load(OUT / f"{NAME}_3d.npz")
xy, zz = d3["xy"], d3["z"]
t = np.arange(N) / 30
n3 = min(N, len(xy))
print("3d frames", len(xy))
g = lambda v, s=1.2: gaussian_filter1d(v, s, axis=0)
F = W[:, 23:91]
eyeR, eyeL = F[:, 36:42].mean(1), F[:, 42:48].mean(1)
mouth = F[:, 48:68].mean(1)
brow = F[:, 17:27].mean(1)
chin = F[:, 8]
v = eyeL - eyeR
rollE = np.degrees(np.arctan2(v[:, 1], v[:, 0]))
u = brow - chin
rollA = np.degrees(np.arctan2(-u[:, 0], u[:, 1]))
head_roll = -g((rollE + rollA) / 2)  # + = top of the head to HER LEFT
left, right = F[:, 16], F[:, 0]
wid = np.linalg.norm((left - right)[:, :2], axis=1)
axis = (left - right) / wid[:, None]
nose = F[:, 30]
mid = (left + right) / 2
yaw = g(np.degrees(np.arcsin(np.clip(((nose - mid) * axis)[:, :2].sum(1) / (0.60 * wid), -1, 1))))
perp = np.c_[-axis[:, 1], axis[:, 0]]
eye = (eyeL + eyeR) / 2
h = ((eye - chin)[:, :2] * perp).sum(1)
pit = g(((nose - (eye + mouth) / 2)[:, :2] * perp).sum(1) / h)
sh, hp = W[:, [5, 6]], W[:, [11, 12]]
sp = sh.mean(1) - hp.mean(1)
lean = g(np.degrees(np.arctan2(sp[:, 0], sp[:, 1])))
sl = g(np.degrees(np.arctan2(sh[:, 0, 1] - sh[:, 1, 1], sh[:, 0, 0] - sh[:, 1, 0])))
hl = g(np.degrees(np.arctan2(hp[:, 0, 1] - hp[:, 1, 1], hp[:, 0, 0] - hp[:, 1, 0])))
sw = sh[:, 0, 0] - sh[:, 1, 0]
hw = hp[:, 0, 0] - hp[:, 1, 0]
rest = slice(3, 16)
print(
    "z sample",
    zz[10, [5, 6, 11, 12]],
    "xy",
    xy[10, 5],
    xy[10, 6],
    "rest shoulder width units",
    np.median(sw[rest]).round(3),
    "98%",
    np.percentile(sw, 98).round(3),
)
scale = np.median(np.linalg.norm(xy[:, 5] - xy[:, 6], axis=1)) / np.median(np.abs(sw))
import retarget_gmr as rg

J3 = rg.joints_3d(NAME, {})
print("J3", J3.shape, J3[10, [5, 6, 11, 12]].round(3).tolist())
as_ = J3[:, 5] - J3[:, 6]
ah_ = J3[:, 11] - J3[:, 12]
dzs, dxs = -as_[:, 0], as_[:, 1]
dzh, dxh = -ah_[:, 0], ah_[:, 1]
cy = g(np.degrees(np.arctan2(dzs, dxs)), 2)
py = g(np.degrees(np.arctan2(dzh, dxh)), 2)
b0 = np.median(cy[rest])
b1 = np.median(py[rest])
print("rest yaw chest %.1f hips %.1f" % (b0, b1))
cy = cy - b0
py = py - b1
if len(cy) < N:
    cy = np.r_[cy, np.full(N - len(cy), cy[-1])]
    py = np.r_[py, np.full(N - len(py), py[-1])]
wy = np.degrees(np.arccos(np.clip(g(np.abs(sw), 1.5) / 0.315, -1, 1))) * np.sign(cy)
np.savez(
    E / "orient.npz",
    t=t,
    head_roll=head_roll,
    head_yaw=yaw,
    head_pitch=pit,
    lean=lean,
    sh_line=sl,
    hip_line=hl,
    chest_yaw=cy,
    hip_yaw=py,
    sw=sw,
    hw=hw,
    width_yaw=wy,
)
if __name__ == "__main__":
    n = sys.argv[1] if len(sys.argv) > 1 else BASE
    q, P, M, com, B = run(n)
    T = Ro.from_matrix(M[:, B["torso_link"]]).as_euler("ZYX", degrees=True)
    Pe = Ro.from_matrix(M[:, B["pelvis"]]).as_euler("ZYX", degrees=True)
    tt = np.arange(len(q)) / 60
    p = P[:, B["pelvis"]]
    s = (P[:, B["left_shoulder_roll_link"]] + P[:, B["right_shoulder_roll_link"]]) / 2
    rl = np.degrees(np.arctan2(s[:, 1] - p[:, 1], s[:, 2] - p[:, 2]))
    for part, (a, b) in enumerate(((0, 11.2), (11, 22.2), (22, 33.3))):
        kw = dict(beats=beats, strong=strong)
        XL = (a, b)
        X0, HH = 2000, 230
        A = (
            Panel(X0, HH, XL, (-24, 24), "trunk lean deg (+ = to HER LEFT)", yt=8, **kw)
            .line(t, lean, BLACK, 2, "dancer")
            .line(tt, rl, BLUE, 2, "robot")
        )
        Bb = (
            Panel(X0, HH, XL, (-32, 32), "head roll deg (+ = top to HER LEFT)", yt=8, **kw)
            .line(t, head_roll, BLACK, 2, "dancer")
            .line(tt, -T[:, 2], BLUE, 2, "robot chest roll")
        )
        C = (
            Panel(X0, HH, XL, (-60, 60), "chest yaw deg (+ = to HER LEFT)", yt=20, **kw)
            .line(t, cy, BLACK, 2, "dancer 3D")
            .line(t, wy, ORANGE, 1, "from shoulder width")
            .line(t, py, PURPLE, 1, "dancer hips 3D")
            .line(tt, T[:, 0], BLUE, 2, "robot chest")
            .line(tt, Pe[:, 0], GREEN, 1, "robot pelvis")
        )
        D_ = (
            Panel(X0, HH, XL, (-45, 45), "head yaw deg (+ = to HER LEFT)", yt=15, **kw)
            .line(t, yaw, BLACK, 2, "dancer")
            .line(tt, T[:, 0], BLUE, 2, "robot")
        )
        Ee = (
            Panel(X0, HH, XL, (-24, 24), "shoulder line deg (+ = her left shoulder higher)", yt=8, **kw)
            .line(t, sl, BLACK, 2, "dancer")
            .line(tt, T[:, 2], BLUE, 2, "robot")
        )
        Ff = (
            Panel(X0, HH, XL, (-24, 24), "hip line deg (+ = her left hip higher)", yt=8, **kw)
            .line(t, hl, BLACK, 2, "dancer")
            .line(tt, Pe[:, 2], BLUE, 2, "robot")
        )
        Gg = (
            Panel(X0, HH, XL, (-24, 24), "robot bend forward deg / head proxy x40", yt=8, **kw)
            .line(tt, T[:, 1], BLUE, 2, "robot chest")
            .line(t, 40 * (pit - np.median(pit)), BLACK, 2, "dancer face up/down proxy")
        )
        cv2.imwrite(str(E / f"orient{part}.png"), np.vstack([x.im for x in (A, Bb, C, D_, Ee, Ff, Gg)]))
    ri = np.clip(np.round(t * 60).astype(int), 0, len(T) - 1)
    m = (t > 0.5) & (t < 33)
    cc = lambda x, y: round(float(np.corrcoef(x[m], y[m])[0, 1]), 2)
    print(
        "corr trunk lean",
        cc(lean, rl[ri]),
        "chest yaw",
        cc(cy, T[ri, 0]),
        "shoulder line",
        cc(sl, T[ri, 2]),
        "hip line",
        cc(hl, Pe[ri, 2]),
        "head roll vs trunk of the dancer",
        cc(head_roll, lean),
    )
