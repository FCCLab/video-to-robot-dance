"""Give every move of a finished dance its character: crisp moves go fast and then hold, fluid moves never stop dead.

  python dynamics.py huongly_g1_v20 --plan hai_doa_hoa_mua_xuan_luc.yaml --name huongly_g1_v21

The arms keep their path, only the time along it changes, so shapes and palms stay as they were corrected.
Plan: a list of [from s, to s, crisp | fluid, strength 0..1]. What is not listed stays as it is.
  crisp: between two stops the arms wait a little, go fast, arrive early and hold.
  fluid: the speed is spread over the move; elbow and wrist follow the shoulder a little later, like a wave.
"""

import argparse
from pathlib import Path

import choreograph as ch
import numpy as np
import polish as po
import yaml
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

LAG = np.array([0, 0, 0.01, 0.03, 0.05, 0.075, 0.075])  # s, shoulder ... wrist, at strength 1


def smooth_step(u):
    u = np.clip(u, 0, 1)
    return u**3 * (10 - 15 * u + 6 * u**2)


def crisp(clock, speed, a, b, strength):
    """Between the stops of both arms: wait, go, arrive early."""
    v = gaussian_filter1d(speed, 2)[a : b + 1]
    low, _ = find_peaks(-v, prominence=0.12 * v.max(), distance=round(0.2 * ch.FPS))
    stops = [0, *[i for i in low if 9 < i < len(v) - 10], len(v) - 1]
    for i, j in zip(stops, stops[1:]):
        u = np.linspace(0, 1, j - i + 1)
        bent = (1 - strength) * u + strength * smooth_step((u - 0.08) / 0.72)
        clock[a + i : a + j + 1] = a + i + bent * (j - i)
    print(f"crisp {a / ch.FPS:.2f}-{b / ch.FPS:.2f}: stops at", [round((a + i) / ch.FPS, 2) for i in stops])


def fluid(clock, speed, a, b, strength):
    """The same way in the same time, with a more even speed."""
    v = speed[a : b + 1] + 1e-3
    even = gaussian_filter1d(v, 0.22 * ch.FPS, mode="nearest")
    edge = smooth_step(np.minimum(np.arange(len(v)), np.arange(len(v))[::-1]) / (0.2 * ch.FPS))
    wanted = v + strength * edge * (even - v)
    way, new = np.r_[0, np.cumsum(v[1:])], np.r_[0, np.cumsum(wanted[1:])]
    clock[a : b + 1] = a + np.interp(new / new[-1] * way[-1], way, np.arange(len(v)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance")
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--sound", type=Path)
    args = parser.parse_args()
    model = ch.robot_model()
    q = np.load(ch.OUT / f"{args.dance}.npz")["qpos"]
    arms = q[:, po.ARM :]
    speed = np.linalg.norm(np.gradient(arms, axis=0), axis=1) * ch.FPS
    frames = np.arange(len(q), dtype=float)
    clock, lag = frames.copy(), np.zeros(len(q))
    for start, end, kind, strength in yaml.safe_load(args.plan.read_text()):
        a, b = round(start * ch.FPS), min(round(end * ch.FPS), len(q) - 1)
        {"crisp": crisp, "fluid": fluid}[kind](clock, speed, a, b, strength)
        if kind == "fluid":
            lag[a : b + 1] = strength
    clock = gaussian_filter1d(clock, 1.2)
    lag = gaussian_filter1d(lag, 0.08 * ch.FPS) * ch.FPS
    new = q.copy()
    for k in range(14):
        new[:, po.ARM + k] = np.interp(clock - lag * LAG[k % 7], frames, arms[:, k])
    settings = argparse.Namespace(gap=0.03, accel=400.0, jerk=20000.0, damping=60.0, steps=40)
    new, goals = po.polish(model, new, settings)
    po.check(model, new, goals, settings.gap)
    ch.report(model, new)
    after = np.linalg.norm(np.gradient(new[:, po.ARM :], axis=0), axis=1) * ch.FPS
    for start, end, kind, _ in yaml.safe_load(args.plan.read_text()):
        part = slice(round(start * ch.FPS), round(end * ch.FPS))
        old_v, new_v = speed[part], after[part]
        print(
            f"{start:5.2f}-{end:5.2f} {kind}: top speed {old_v.max():.1f} -> {new_v.max():.1f} rad/s, "
            f"at rest {100 * (old_v < 1).mean():.0f} -> {100 * (new_v < 1).mean():.0f} %"
        )
    target = ch.OUT / args.name
    np.savez(f"{target}.npz", qpos=new, fps=ch.FPS)
    np.savetxt(f"{target}_60hz.csv", np.hstack([new[:, :3], new[:, [4, 5, 6, 3]], new[:, 7:]]), delimiter=",", fmt="%.6f")
    ch.video(model, new, Path(f"{target}.mp4"), args.sound, None)


if __name__ == "__main__":
    main()
