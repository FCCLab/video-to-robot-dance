"""Distance between the hands (mm) and height of the wrists at given times: python gaps.py motion.npz t t ..."""
import sys
from lib import *
import choreograph as ch, mujoco, polish as po
q = np.load(sys.argv[1] if '/' in sys.argv[1] else OUT / f"{sys.argv[1]}.npz")['qpos']; m = ch.robot_model(); d = mujoco.MjData(m)
hand = {s: ch.collision_geoms(m, (f'{s}_wrist_pitch', f'{s}_wrist_yaw')) for s in ('left', 'right')}
fore = {s: ch.collision_geoms(m, (f'{s}_elbow', f'{s}_wrist')) for s in ('left', 'right')}
ends = np.zeros(6)
for t in [float(x) for x in sys.argv[2:]]:
    row = []
    for i in range(max(round(t * 60) - 6, 0), min(round(t * 60) + 7, len(q)), 3):
        d.qpos[:] = q[i]; mujoco.mj_kinematics(m, d)
        dist = min(mujoco.mj_geomDistance(m, d, int(a), int(b), 1.0, ends) for a in hand['left'] for b in hand['right'])
        row.append(dist * 1000)
    d.qpos[:] = q[round(t * 60)]; mujoco.mj_kinematics(m, d); mid = (d.body('left_shoulder_roll_link').xpos + d.body('right_shoulder_roll_link').xpos) / 2
    p = {s: d.body(f'{s}_wrist_yaw_link').xpos - mid for s in hand}; up = {s: d.body(f'{s}_wrist_yaw_link').xmat.reshape(3, 3) for s in hand}
    palm = {s: up[s][:, 1] * (1 if s == 'right' else -1) for s in hand}
    print(f"{t:6.2f} s  hand-hand mm " + ' '.join(f'{x:4.0f}' for x in row) + "  | left wrist " + str(p['left'].round(3)) + " right " + str(p['right'].round(3)) + f" | palm up L {palm['left'][2]:.2f} R {palm['right'][2]:.2f}")
