"""How a dance went on the real robot: python read_run.py <run.f32> [picture.png]. Columns: Record() in dance.cpp."""

import sys

import numpy as np

JOINTS = ["hip pitch", "hip roll", "hip yaw", "knee", "ankle pitch", "ankle roll"]
ARM = ["shoulder pitch", "shoulder roll", "shoulder yaw", "elbow", "wrist roll", "wrist pitch", "wrist yaw"]
NAMES = [f"{s} {j}" for s in ("left", "right") for j in JOINTS] + ["waist yaw", "waist roll", "waist pitch"]
NAMES += [f"{s} {j}" for s in ("left", "right") for j in ARM]
LIMIT = np.array([88, 139, 88, 139, 50, 50] * 2 + [88, 50, 50] + [25, 25, 25, 25, 25, 5, 5] * 2, float)  # Nm


def load(path):
    rows = np.fromfile(path, np.float32).reshape(-1, 9 + 7 * 29).astype(float)
    run = {"t": rows[:, 0], "phase": rows[:, 1], "quat": rows[:, 2:6], "gyro": rows[:, 6:9]}
    for i, key in enumerate(("q", "dq", "torque", "want", "target", "motor_q", "motor_kp")):
        run[key] = rows[:, 9 + 29 * i : 38 + 29 * i]
    return run


def tilt(quat):
    _, x, y, _ = quat.T
    return np.degrees(np.arccos(np.clip(1 - 2 * (x * x + y * y), -1, 1)))


def main():
    run = load(sys.argv[1])
    t, on, after = run["t"], run["phase"] == 1, run["phase"] == 2
    err = np.degrees(run["q"] - run["want"])
    dance = on & (t > t[on][0] + 3.0) & (t < t[on][0] + 21.5)
    print(f"dance {t[on][-1] - t[on][0]:.1f} s, mean joint error {np.abs(err[dance]).mean():.1f} deg,"
          f" 95 % below {np.percentile(np.abs(err[dance]), 95):.1f} deg")
    for i in np.argsort(-np.abs(err[dance]).mean(0))[:8]:
        print(f"  {NAMES[i]:22s} mean {np.abs(err[dance][:, i]).mean():5.1f}  largest {np.abs(err[dance][:, i]).max():5.1f} deg")
    lean = tilt(run["quat"])
    print(f"lean: before {lean[~on & ~after].mean():.1f}, dance mean {lean[dance].mean():.1f}, largest {lean[on].max():.1f} deg")
    part = np.abs(run["torque"][on]) / LIMIT * 100
    for i in np.argsort(-part.max(0))[:5]:
        print(f"  torque {NAMES[i]:22s} {part[:, i].max():.0f} % of the limit")
    dq = run["dq"]
    acc = np.abs(np.diff(dq, axis=0)) / 0.02
    tm = t[1:]
    for name, a, b in (("take", t[on][0] - 0.3, t[on][0] + 0.7), ("dance", t[dance][0], t[dance][-1]),
                       ("end", t[on][-1] - 0.7, t[on][-1] + 0.3), ("mode change", t[on][-1] + 0.02, t[on][-1] + 4)):
        w = (tm > a) & (tm < b)
        i = np.unravel_index(acc[w].argmax(), acc[w].shape)
        d = (t > a) & (t < b)
        print(f"{name:12s} fastest joint {np.abs(dq[d]).max():5.1f} rad/s, largest jump {acc[w].max():6.0f} rad/s2 in {NAMES[i[1]]}"
              f" at {tm[w][i[0]] - t[on][0]:.2f} s, lean {lean[d].max():.1f}, turning {np.abs(run['gyro'][d]).max():.2f} rad/s")
    kp = run["motor_kp"]
    base = np.median(kp[dance], axis=0)
    print("gains of the dance      ", base[[0, 1, 3, 4, 12, 13, 15, 20]].round(1))
    last = None
    for i in np.where(t > t[on][-1] - 1.2)[0]:
        now = kp[i].round(1)
        differ = np.abs(run["motor_q"][i] - run["target"][i - 1]).max() if on[i] else np.nan
        state = (now[0], now[3], now[15])
        if last is None or state != last:
            print(f"  {t[i] - t[on][-1]:+.2f} s phase {run['phase'][i]:.0f} gains {now[[0, 1, 3, 4, 12, 13, 15, 20]]}, motor_q off by {differ:.3f}")
        last = state
    off = np.array([np.abs(run["motor_q"][i] - run["target"][i - 1]).max() for i in np.where(on)[0]])
    late = t[on] - t[on][-1]
    print("motor_q against our command, every 0.1 s of the last 1 s:", [round(float(off[(late > a) & (late <= a + 0.1)].max()), 3) for a in np.arange(-1.0, -0.01, 0.1)],
          "median in the dance", round(float(np.median(off)), 4))


if __name__ == "__main__":
    main()
