"""Turn of chest and hips: dancer (3D skeleton; size from the shoulder width; face) beside a robot motion, at given times.
python yaw_cmp.py motion.npz t t ..."""
import sys
import mujoco
from lib import *
import choreograph as ch
H = np.load(E / "her_curves.npz"); Y = np.load(E / "yaw.npz")
q = np.load(sys.argv[1] if '/' in sys.argv[1] else OUT / f"{sys.argv[1]}.npz")["qpos"]
m = ch.robot_model(); d = mujoco.MjData(m); c = m.body("torso_link").id; p = m.body("pelvis").id
T = [float(x) for x in sys.argv[2:]]
for t in T:
    i = min(int(round(t * 30)), N - 1); d.qpos[:] = q[min(round(t * 60), len(q) - 1)]; mujoco.mj_kinematics(m, d)
    turn = lambda b: np.degrees(np.arctan2(d.xmat[b][3], d.xmat[b][0]))
    print(f"{t:6.2f}  chest 3D {H['chest_yaw'][i]:4.0f}  by width {Y['chest'][i]:3.0f}  robot {turn(c):4.0f} | hips 3D {H['pelvis_yaw'][i]:4.0f} by width {Y['hip'][i]:3.0f} robot {turn(p):4.0f} | face {Y['face'][i]:4.0f} | nod {Y['nod'][i]*100:4.1f}")
