"""How much the feet move: the reference dance against what the trained model did in dance_sim.py.

  python foot_steps.py gieo_que [van_su_nhu_y ...]      (after dance_sim.py <dance>)
"""

import sys
from pathlib import Path

import dance_sim as ds
import mujoco
import numpy as np

OUT = Path(__file__).parent / "out"
FEET = ("left_ankle_roll_link", "right_ankle_roll_link")


def foot_paths(model, frames):
    data = mujoco.MjData(model)
    ids = [model.body(name).id for name in FEET]
    path = np.zeros((len(frames), 2, 3))
    for i, q in enumerate(frames):
        data.qpos[:] = q
        mujoco.mj_kinematics(model, data)
        path[i] = data.xpos[ids]
    return path


def describe(name, path, pelvis, fps):
    height = path[..., 2] - np.percentile(path[..., 2], 5, axis=0)
    up = height > 0.015
    lifts = [int((np.diff(up[:, k].astype(int)) == 1).sum()) for k in range(2)]
    speed = np.linalg.norm(np.diff(path[..., :2], axis=0), axis=-1) * fps
    steps = speed.sum(0) / fps
    print(
        f"  {name:9s} lifts L/R {lifts}, highest {100 * height.max(0).round(3)} cm, time in the air {100 * up.mean(0).round(3)} %,"
        f" way of the feet {steps.round(2)} m, pelvis area {np.ptp(pelvis[:, :2], axis=0).round(2)} m,"
        f" pelvis up-down sd {100 * np.std(pelvis[:, 2]):.1f} cm"
    )
    return height


def main():
    model = ds.Sim().m
    for dance in sys.argv[1:]:
        csv = np.loadtxt(OUT / dance / f"{dance}_60hz.csv", delimiter=",")
        wanted = np.c_[csv[:, :3], csv[:, 6], csv[:, 3:6], csv[:, 7:]]
        log = np.load(OUT / f"{dance}_nominal.npz")
        done = log["qpos"][log["phase"] == 1]
        fps = len(done) / ds.OWN_DANCES[dance]
        print(dance, f"(model log at {fps:.0f} Hz)")
        a = describe("reference", foot_paths(model, wanted), wanted, 60)
        b = describe("model", foot_paths(model, done), done, fps)
        t = np.linspace(0, 1, 600)
        same = [np.corrcoef(np.interp(t, np.linspace(0, 1, len(a)), a[:, k]), np.interp(t, np.linspace(0, 1, len(b)), b[:, k]))[0, 1] for k in range(2)]
        print("  foot height like the reference (1 = same):", np.round(same, 2))


if __name__ == "__main__":
    main()
