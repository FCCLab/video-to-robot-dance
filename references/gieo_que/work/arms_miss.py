"""Arms in the picture plane: robot against dancer (scaled 0.84), relative to the middle of the shoulders.
python arms_miss.py name [name ...]   -> table per robot, worst moments, chart data"""
import sys
import numpy as np, mujoco
from scipy.ndimage import gaussian_filter1d
from lib import *
import choreograph as ch
SIZE = 0.84
G = lambda v, s=0.8: gaussian_filter1d(v, s, axis=0)
w = np.load(E / "world.npz")["W"].astype(float)
SHO, ELB, WRI = [5, 6], [7, 8], [91, 112]            # left, right (wrist = root of the hand)
TIP = [103, 124]                                      # middle finger tip
KNU = [100, 121]                                      # root of the middle finger


def her():
    mid = G(w[:, SHO].mean(1))
    return {k: (G(w[:, idx]) - mid[:, None]) * SIZE for k, idx in dict(sho=SHO, elb=ELB, wri=WRI, tip=TIP, knu=KNU).items()}


def robot(name):
    q = (np.load(name if "/" in name else OUT / f"{name}.npz"))["qpos"] if isinstance(name, str) else name
    m = ch.robot_model(); d = mujoco.MjData(m); r = {k: [] for k in ("sho", "elb", "wri", "tip")}
    for x in q[::2]:
        d.qpos[:] = x; mujoco.mj_kinematics(m, d)
        P = lambda n: np.array([d.body(f"{s}_{n}").xpos for s in ("left", "right")])
        s = P("shoulder_roll_link"); mid = s.mean(0)
        wr = P("wrist_yaw_link"); X = np.array([d.body(f"{a}_wrist_yaw_link").xmat.reshape(3, 3)[:, 0] for a in ("left", "right")])
        for k, v in dict(sho=s, elb=P("elbow_link"), wri=wr, tip=wr + 0.17 * X).items():
            r[k].append(v - mid)
    return {k: np.array(v) for k, v in r.items()}


if __name__ == "__main__":
    H = her()
    n2 = lambda v: np.linalg.norm(v, axis=-1)
    print("dancer x0.84: upper arm 95%", np.percentile(n2(H["elb"] - H["sho"]), 95, axis=0).round(3), "forearm", np.percentile(n2(H["wri"] - H["elb"]), 95, axis=0).round(3), "hand", np.percentile(n2(H["tip"] - H["wri"]), 95, axis=0).round(3), "shoulder half", np.median(n2(H["sho"]), axis=0).round(3))
    for name in sys.argv[1:]:
        R = robot(name); n = min(len(R["wri"]), N)
        print(name, "robot: upper", n2(R["elb"] - R["sho"])[0].round(3), "fore", n2(R["wri"] - R["elb"])[0].round(3), "hand", 0.17, "shoulder half", n2(R["sho"])[0].round(3))
        for k in ("elb", "wri", "tip"):
            e = n2(R[k][:n, :, 1:] - H[k][:n]) * 100
            print(f"  {k}: median L {np.median(e[:,0]):.1f} R {np.median(e[:,1]):.1f} cm, 90% L {np.percentile(e[:,0],90):.1f} R {np.percentile(e[:,1],90):.1f}")
        for part, a, b in (("upper arm", "sho", "elb"), ("forearm", "elb", "wri"), ("hand", "wri", "tip")):
            va, vb = R[b][:n, :, 1:] - R[a][:n, :, 1:], H[b][:n] - H[a][:n]
            ang = np.degrees(np.arccos(np.clip((va * vb).sum(-1) / n2(va) / n2(vb), -1, 1)))
            ok = (n2(vb) > (0.10 if part != "hand" else 0.06))
            print(f"  direction of {part}: median L {np.median(ang[ok[:,0],0]):.0f} R {np.median(ang[ok[:,1],1]):.0f} deg, 90% L {np.percentile(ang[ok[:,0],0],90):.0f} R {np.percentile(ang[ok[:,1],1],90):.0f}")
        e = n2(R["wri"][:n, :, 1:] - H["wri"][:n]) * 100
        for s, nm in enumerate(("left", "right")):
            v = gaussian_filter1d(e[:, s], 2); runs = []
            for i in np.flatnonzero(v > 9):
                if runs and i - runs[-1][1] < 5: runs[-1][1] = i
                else: runs.append([i, i])
            print(f"  {nm} wrist > 9 cm:", ", ".join(f"{a/30:.1f}-{b/30:.1f} ({v[a:b+1].max():.0f})" for a, b in runs))
