"""All numbers of a robot motion against the dancer and against the safety limits.  python score.py name|path ... [--long]"""

from lib import *
import mujoco, choreograph as ch, polish as po
from scipy.spatial.transform import Rotation as Ro
from scipy.signal import butter, filtfilt
from yawkeys import chest_yaw

K = 1.155
XC = -0.312
B_ = np.load(E / "dancer_body.npz")
O = np.load(E / "orient.npz")
A = np.load(E / "arms.npz")
T = np.arange(N) / 30
MASK = (T >= 0.5) & (T <= 33.2)
m = ch.robot_model()
nm = lambda b: m.body(b).name
SOLE = {
    s: [
        g
        for g in range(m.ngeom)
        if m.geom_bodyid[g] == m.body(f"{s}_ankle_roll_link").id and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_SPHERE
    ]
    for s in ("left", "right")
}


def fingertip(rot, sg, bend=12.0):
    """direction wrist -> fingertip as one sees it: the rubber fingers are bent towards the palm (left palm = -y, right = +y)"""
    return rot @ np.array([np.cos(np.radians(bend)), -sg * np.sin(np.radians(bend)), 0])


def band(v, lo=0.7, hi=4.0, fs=30):
    b, a = butter(2, [lo / (fs / 2), hi / (fs / 2)], "band")
    return filtfilt(b, a, v)


def walk(q):
    d = mujoco.MjData(m)
    n = len(q)
    names = [nm(b) for b in range(m.nbody)]
    P = np.empty((n, m.nbody, 3))
    M = np.empty((n, m.nbody, 3, 3))
    com = np.empty((n, 3))
    sole = {s: np.empty((n, len(SOLE[s]), 3)) for s in SOLE}
    contacts = {}
    press = {}
    arms = [
        g
        for g in range(m.ngeom)
        if (m.geom_contype[g] or m.geom_conaffinity[g]) and any(x in nm(m.geom_bodyid[g]) for x in ("shoulder_yaw", "elbow"))
    ]
    body = [
        g
        for g in range(m.ngeom)
        if (m.geom_contype[g] or m.geom_conaffinity[g]) and nm(m.geom_bodyid[g]) in ("torso_link", "pelvis")
    ]
    hands = {s: ch.collision_geoms(m, (f"{s}_wrist",)) for s in ("left", "right")}
    gap = np.full(n, 9.0)
    bodygap = np.full(n, 9.0)
    bod = po.Bodies(m, 0.03)
    for i, x in enumerate(q):
        d.qpos[:] = x
        mujoco.mj_forward(m, d)
        P[i] = d.xpos
        M[i] = d.xmat.reshape(-1, 3, 3)
        com[i] = d.subtree_com[0]
        for s in SOLE:
            sole[s][i] = d.geom_xpos[SOLE[s]] - [0, 0, m.geom_size[SOLE[s][0]][0]]
        for c in d.contact[: d.ncon]:
            a, b = m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]
            if a and b and c.dist < 0:
                contacts.setdefault((nm(a), nm(b)), []).append((i / 60, c.dist))
        for a in arms:
            for b in body:
                s = mujoco.mj_geomDistance(m, d, a, b, 0.02, None)
                if s < -0.0005:
                    press.setdefault((nm(m.geom_bodyid[a]), nm(m.geom_bodyid[b])), {})[i] = min(
                        press.get((nm(m.geom_bodyid[a]), nm(m.geom_bodyid[b])), {}).get(i, 0), s
                    )
        gap[i] = min(mujoco.mj_geomDistance(m, d, a, b, 0.5, None) for a in hands["left"] for b in hands["right"])
    return dict(P=P, M=M, com=com, sole=sole, contacts=contacts, press=press, gap=gap, B={k: j for j, k in enumerate(names)})


def polygon(sole, k, high=0.012):
    pts = [sole[s][k][sole[s][k][:, 2] < high] for s in sole]
    pts = [p for p in pts if len(p)]
    return np.vstack(pts)[:, :2] if pts else None


def outside(p, pts):
    """distance of p outside the convex hull of the points (0 inside)"""
    if pts is None or len(pts) < 3:
        return 0.3
    from scipy.spatial import ConvexHull

    try:
        h = ConvexHull(pts)
    except Exception:
        return float(np.min(np.linalg.norm(pts - p, axis=1)))
    if (h.equations[:, :2] @ p + h.equations[:, 2]).max() <= 0:
        return 0.0
    v = pts[h.vertices]
    best = 9
    for a, b in zip(v, np.roll(v, -1, axis=0)):
        u = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        best = min(best, np.linalg.norm(p - a - u * (b - a)))
    return best


def runs(bad, val=None):
    k = np.flatnonzero(bad)
    if not len(k):
        return []
    return [
        (round(g[0] / 60, 2), round(g[-1] / 60, 2), None if val is None else round(float(np.max(val[g])), 1))
        for g in np.split(k, np.flatnonzero(np.diff(k) > 3) + 1)
    ]


def score(name, long=False):
    q = np.load(name if "/" in name else OUT / f"{name}.npz")["qpos"]
    w = walk(q)
    P, M, B = w["P"], w["M"], w["B"]
    n = len(q)
    tt = np.arange(n) / 60
    r = {}
    # ---- safety
    r["contacts"] = {k: (len(v), round(min(c for _, c in v) * 1000, 1), round(v[0][0], 2)) for k, v in w["contacts"].items()}
    r["press_mm"] = round(-1000 * min([min(v.values()) for v in w["press"].values()], default=0), 1)
    r["press_frames"] = len({i for v in w["press"].values() for i, s in v.items() if s < -0.002})
    r["hand_gap_mm"] = round(1000 * w["gap"].min(), 0)
    r["hand_gap_at"] = round(w["gap"].argmin() / 60, 2)
    v = np.gradient(q[:, 7:], axis=0) * 60
    a = np.gradient(v, axis=0) * 60
    j = np.gradient(a, axis=0) * 60
    jn = [m.joint(k).name.replace("_joint", "") for k in range(1, m.njnt)]
    top = np.argsort(-np.abs(v).max(0))[:5]
    r["fastest"] = {jn[k]: (round(float(np.abs(v[:, k]).max()), 1), round(np.abs(v[:, k]).argmax() / 60, 2)) for k in top}
    r["over12_%"] = round(100 * float((np.abs(v) > 12).any(1).mean()), 1)
    r["arm_acc_rms"] = round(float(np.sqrt((a[:, 15:] ** 2).mean())))
    r["arm_jerk_rms"] = round(float(np.sqrt((j[:, 15:] ** 2).mean())))
    fl = po.flips(m, q)
    r["solution_jumps"] = int(fl.sum())
    if fl.any():
        r["jumps_at"] = runs(fl.any(1))
    lim = m.jnt_range[1:]
    mar = np.degrees(np.minimum(q[:, 7:] - lim[:, 0], lim[:, 1] - q[:, 7:]))
    k = np.argsort(mar.min(0))[:3]
    r["limit_margin_deg"] = {jn[x]: round(float(mar[:, x].min()), 1) for x in k}
    low = {s: w["sole"][s][..., 2].min(1) for s in SOLE}
    lo = np.minimum(low["left"], low["right"])
    r["floor_mm"] = (round(1000 * lo.min(), 1), round(1000 * np.percentile(lo, 99), 1), round(1000 * lo.max(), 1))
    slip = []
    for s in SOLE:
        c = w["sole"][s].mean(1)[:, :2]
        sp = np.r_[0, np.linalg.norm(np.diff(c, axis=0), axis=1)] * 60
        on = w["sole"][s][..., 2].max(1) < 0.008
        slip.append(np.where(on, sp, 0))
    slip = np.array(slip).max(0)
    r["slip_max_cm_s"] = round(100 * slip.max(), 1)
    r["slip_>3cm/s_%"] = round(100 * float((slip > 0.03).mean()), 1)
    c = gaussian_filter1d(w["com"], 2.0, axis=0)
    ac = np.gradient(np.gradient(c, axis=0), axis=0) * 3600
    z = c[:, :2] - ac[:, :2] * (c[:, 2] / (9.81 + ac[:, 2]))[:, None]
    pol = [polygon(w["sole"], i) for i in range(n)]
    oc = np.array([outside(c[i, :2], pol[i]) for i in range(n)])
    oz = np.array([outside(z[i], pol[i]) for i in range(n)])
    r["com_out_%"] = round(100 * float((oc > 0.001).mean()), 1)
    r["com_out_max_cm"] = round(100 * oc.max(), 1)
    r["zmp_out_%"] = round(100 * float((oz > 0.001).mean()), 1)
    r["zmp_out_>3cm_%"] = round(100 * float((oz > 0.03).mean()), 1)
    r["zmp_out_max_cm"] = round(100 * oz.max(), 1)
    r["zmp_runs"] = runs(oz > 0.02, 100 * oz)
    r["least_load_g"] = round(float(1 + ac[:, 2].min() / 9.81), 2)
    # ---- likeness
    ri = np.clip(np.round(T * 60).astype(int), 0, n - 1)
    X = lambda b: P[ri][:, B[b]]
    sh = (X("left_shoulder_pitch_link") + X("right_shoulder_pitch_link")) / 2
    pe = X("pelvis")
    fe = np.stack([X("left_ankle_roll_link"), X("right_ankle_roll_link")], 1)
    dh = gaussian_filter1d(B_["sh"][:, 1], 1) / K
    rh = sh[:, 2]
    a_, b_ = band(dh)[MASK], band(rh)[MASK]
    r["bounce_corr"] = round(float(np.corrcoef(a_, b_)[0, 1]), 2)
    r["bounce_size"] = round(float(b_.std() / a_.std()), 2)
    dside = 100 * (gaussian_filter1d(0.5 * (B_["hip"][:, 0] + B_["sil"]), 1) - B_["feet"].mean(1)) / K
    dhip = 100 * gaussian_filter1d(0.5 * (B_["hip"][:, 0] + B_["sil"]), 1.5) / K
    r["hip_side_err_cm"] = round(float(np.abs(100 * pe[MASK, 1] - dhip[MASK]).mean()), 1)
    s_ = np.sign(dhip) * np.sign(100 * pe[:, 1])
    r["hip_wrong_side_%"] = round(100 * float(((s_ < 0) & (np.abs(dhip) > 2) & (np.abs(100 * pe[:, 1]) > 1))[MASK].mean()), 0)
    lean = np.degrees(np.arctan2(sh[:, 1] - pe[:, 1], sh[:, 2] - pe[:, 2]))
    r["lean_err_deg"] = round(float(np.abs(lean - O["lean"])[MASK].mean()), 1)
    Tr = Ro.from_matrix(M[ri][:, B["torso_link"]]).as_euler("ZYX", degrees=True)
    Pr = Ro.from_matrix(M[ri][:, B["pelvis"]]).as_euler("ZYX", degrees=True)
    cy = chest_yaw(T)
    r["chest_yaw_err_deg"] = round(float(np.abs(Tr[:, 0] - cy)[MASK].mean()), 1)
    r["hipline_err_deg"] = round(float(np.abs(Pr[:, 2] - O["hip_line"])[MASK].mean()), 1)
    we = []
    ee = []
    fg = []
    for s, sg in (("left", 1), ("right", -1)):
        wr = (X(f"{s}_wrist_yaw_link") - sh) * [1, sg, 1]
        el = (X(f"{s}_elbow_link") - sh) * [1, sg, 1]
        we.append(100 * np.linalg.norm(wr[:, 1:] - A[f"{s}_wr"], axis=1))
        ee.append(100 * np.linalg.norm(el[:, 1:] - A[f"{s}_el"], axis=1))
        f = fingertip(M[ri][:, B[f"{s}_wrist_yaw_link"]], sg) * [1, sg, 1]
        ang = np.degrees(
            np.arccos(np.clip((f[:, 1:] * A[f"{s}_fing"]).sum(1) / np.maximum(np.linalg.norm(f[:, 1:], axis=1), 1e-3), -1, 1))
        )
        fg.append(np.where((A[f"{s}_hand"] > 0.55), ang, np.nan))
    we, ee, fg = np.array(we)[:, MASK], np.array(ee)[:, MASK], np.array(fg)[:, MASK]
    r["wrist_err_cm"] = (round(float(we.mean()), 1), round(float(np.percentile(we, 90)), 1))
    r["elbow_err_cm"] = (round(float(ee.mean()), 1), round(float(np.percentile(ee, 90)), 1))
    r["finger_err_deg"] = (round(float(np.nanmean(fg)), 0), round(float(np.nanpercentile(fg, 90)), 0))
    fd = (B_["feet"] / K)[:]
    r["foot_side_err_cm"] = round(
        float(
            100
            * np.abs(
                (fe[:, 0, 1] - fe[:, 1, 1])
                - (fd[:, 0] - fd[:, 1])
                - np.median((fe[:, 0, 1] - fe[:, 1, 1]) - (fd[:, 0] - fd[:, 1]))
            )[MASK].mean()
        ),
        1,
    )
    r["height_range_cm"] = (round(100 * pe[:, 2].min(), 1), round(100 * pe[:, 2].max(), 1))
    r["_series"] = dict(oz=oz, oc=oc, we=we, ee=ee, fg=fg)
    return r


if __name__ == "__main__":
    ns = [x for x in sys.argv[1:] if not x.startswith("--")]
    R = [score(x) for x in ns]
    for k in R[0]:
        if k.startswith("_"):
            continue
        print(f"{k:20s}", " || ".join(str(x.get(k)) for x in R))
