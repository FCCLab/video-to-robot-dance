"""Body curves, dancer against robots.  python curves.py out.jpg t0 t1 name [name ...]"""
import sys
import numpy as np, mujoco
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Ro
from lib import *
import choreograph as ch, retarget_gmr as rg
from plot import chart

PER, FIRST, SIZE = 0.4687, 0.325, 0.84
G = lambda v, s=1.2: gaussian_filter1d(v, s, axis=0)


def her():
    b = np.load(E / "body2d.npz"); w = np.load(E / "world.npz")
    raw = rg.joints_3d("gieo_que_ao_den", {})
    acr = G(raw[:, 5] - raw[:, 6], 3); acp = G(raw[:, 11] - raw[:, 12], 3)
    yaw = lambda a: np.degrees(np.arctan2(-a[:, 0], np.maximum(a[:, 1], 0.03)))
    sp = G(raw[:, [5, 6]].mean(1) - raw[:, [11, 12]].mean(1), 2)
    bend = np.degrees(np.arctan2(sp[:, 0], sp[:, 2]))
    t = np.arange(N) / 30
    feet = w["feet"].astype(float); toes = G(np.stack([feet[:, 0:2, 0].mean(1), feet[:, 3:5, 0].mean(1)], 1), 1)
    return dict(t=t, hipx=b["hip"][:, 0] * SIZE, L=toes[:, 0] * SIZE, R=toes[:, 1] * SIZE, z=b["hip"][:, 1] * SIZE, sz=b["sh"][:, 1] * SIZE,
                lean=b["lean"], chest_roll=b["chest_roll"], pelvis_roll=b["pelvis_roll"], chest_yaw=yaw(acr), pelvis_yaw=yaw(acp), bend=bend, head=b["head_lean"])


def robot(name):
    q = np.load(name if "/" in name else OUT / f"{name}.npz")["qpos"]
    m = ch.robot_model(); d = mujoco.MjData(m); rows = []
    for x in q:
        d.qpos[:] = x; mujoco.mj_kinematics(m, d)
        X = lambda n: d.body(n).xpos.copy()
        hl, hr = X("left_hip_roll_link"), X("right_hip_roll_link"); hp = (hl + hr) / 2
        sl, sr = X("left_shoulder_roll_link"), X("right_shoulder_roll_link"); sh = (sl + sr) / 2
        fl, fr = X("left_ankle_roll_link"), X("right_ankle_roll_link")
        yw = lambda a: np.degrees(np.arctan2(-a[0], a[1])); rl = lambda a: np.degrees(np.arctan2(a[2], a[1]))
        rows.append([hp[1], fl[1], fr[1], hp[2], sh[2], np.degrees(np.arctan2(sh[1] - hp[1], sh[2] - hp[2])), rl(sl - sr), rl(hl - hr), yw(sl - sr), yw(hl - hr), np.degrees(np.arctan2(sh[0] - hp[0], sh[2] - hp[2]))])
    r = np.array(rows)
    k = "hipx L R z sz lean chest_roll pelvis_roll chest_yaw pelvis_yaw bend".split()
    return dict(t=np.arange(len(q)) / 60, **{a: r[:, i] for i, a in enumerate(k)})


if __name__ == "__main__":
    out, t0, t1, names = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4:]
    H = her(); R = [robot(n) for n in names]
    np.savez(E / "her_curves.npz", **H)
    rows = [("hip side -|middle of feet|(cm)", lambda c: (c["hipx"] - (c["L"] + c["R"]) / 2) * 100, (-20, 20)),
            ("hip place|(cm)", lambda c: (c["hipx"] - np.median(c["hipx"][:60])) * 100, None),
            ("chest leans|to her left|(deg)", lambda c: c["lean"], (-20, 20)),
            ("left shoulder|higher (deg)", lambda c: c["chest_roll"], (-20, 20)),
            ("left hip|higher (deg)", lambda c: c["pelvis_roll"], (-12, 12)),
            ("chest turned|to her left|(deg)", lambda c: c["chest_yaw"], (-60, 60)),
            ("pelvis turned|to her left|(deg)", lambda c: c["pelvis_yaw"], (-60, 60)),
            ("shoulder|height (cm)", lambda c: (c["sz"] - np.median(c["sz"])) * 100, (-12, 12))]
    cols = [(0, 0, 0), (0, 130, 255), (220, 90, 0)]
    beats = FIRST + PER * np.arange(130)
    pan = []
    for title, f, lim in rows:
        ls = [(c["t"], f(c), col, lw) for c, col, lw in zip([H] + R, cols, (3, 2, 2))]
        if lim is None:
            v = np.concatenate([np.asarray(y)[(np.asarray(t) >= t0) & (np.asarray(t) <= t1)] for t, y, _, _ in ls]); lim = (np.floor(v.min() / 5) * 5, np.ceil(v.max() / 5) * 5)
        pan.append((title, lim, ls))
    chart(pan, t0, t1, beats, out=out, title="black = dancer, orange = " + names[0] + (", blue = " + names[1] if len(names) > 1 else ""))
