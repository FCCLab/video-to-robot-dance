"""whole_body.py for a dance that walks: foot steps, balance, hips and chest by a body plan, then the arms by an arm plan.

  cd .
  export MUJOCO_GL=egl OMP_NUM_THREADS=2
  nice -n 10 python whole_body_steps.py gieo_que_ao_den_g1_follow_polished \\
      --body than.yaml --arms tay.yaml --out out/v10.npz

What is different from whole_body.py (it keeps both feet at one place):
  than.yaml   also has foot steps (which foot, when it lifts and lands, where, how high, flat or on the heel) and an
              empty cell (null) where a part of the body does not turn at that time
  balance.py  the standing foot never moves; the weight goes over the standing foot before the other one lifts; the
              point where the floor pushes (ZMP, from the whole robot model, arm swings included) stays in the soles
  tay.yaml    named poses, arms by directions, shapes that belong to the chest, real holds (arms_stage.py)
  the end     the arms go straight to rest, the robot stands still
"""

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DANCE = Path("../../../scripts")
sys.path[:0] = [str(HERE), str(DANCE)]

import balance  # noqa: E402
import body_stage  # noqa: E402
import choreograph as ch  # noqa: E402
import numpy as np  # noqa: E402
import polish as po  # noqa: E402
import polish_fast  # noqa: E402
import route_fast  # noqa: E402
import yaml  # noqa: E402
from add_ending import glide  # noqa: E402
from arms_stage import arm_goals, look, rest_arms  # noqa: E402
from scipy.ndimage import gaussian_filter1d  # noqa: E402


def tail_to_rest(model, q, goals, elbows, start, seconds):
    """From start the arms glide to rest in joint space; the wanted hands there are what the glide gives."""
    a = round(start * ch.FPS)
    arms = glide(q[: a + 1, po.ARM :], [(seconds, rest_arms(model))], seconds, len(q) / ch.FPS)[: len(q) - a - 1]
    q = q.copy()
    q[a + 1 :, po.ARM :] = arms
    for i, row in enumerate(look(model, q[a + 1 :]), a + 1):
        goals[i] = list(row[4])
        elbows[i] = [(row[3][0], 0.0), (row[3][1], 0.0)]
    return q, goals, elbows


def misses(model, q, goals, plan_times):
    """How far the hands are from the plan at its keys (cm, deg)."""
    rows = []
    for t in plan_times:
        i = min(round(t * ch.FPS), len(q) - 1)
        hands = look(model, q[i : i + 1])[0][4]
        row = [t]
        for (p, r), (to, facing) in zip(hands, goals[i]):
            angle = np.degrees(np.arccos(np.clip((np.trace(r.T @ facing) - 1) / 2, -1, 1)))
            row += [np.linalg.norm(p - to) * 100, angle]
        rows.append(row)
    return np.array(rows)


def print_misses(model, q, base, arm_plan):
    keys = [t for t in sorted(arm_plan["keys"]) if t < arm_plan.get("rest", [1e9])[0]]
    goals, _ = arm_goals(model, q, base, arm_plan, flow=0.0)
    table = misses(model, q, goals, keys)
    place, turn = table[:, [1, 3]], table[:, [2, 4]]
    print(f"hands at the keys: median {np.median(place):.1f} cm {np.median(turn):.0f} deg, 90% {np.quantile(place, 0.9):.1f} cm {np.quantile(turn, 0.9):.0f} deg; worst:")
    worst = np.argsort(-(np.maximum(table[:, 1], table[:, 3]) / 5 + np.maximum(table[:, 2], table[:, 4]) / 20))[:24]
    for row in table[np.sort(worst)]:
        print(f"   {row[0]:6.2f} s  left {row[1]:4.1f} cm {row[2]:3.0f} deg   right {row[3]:4.1f} cm {row[4]:3.0f} deg")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance", help="base motion: hands and arms wherever the arm plan is silent")
    parser.add_argument("--body", type=Path, required=True)
    parser.add_argument("--arms", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--start", type=Path, help="earlier result: its arm solution is the first guess (no route)")
    parser.add_argument("--body-from", type=Path, help="stages file of an earlier run: its first body pass is used again")
    parser.add_argument("--only-arms", action="store_true", help="stop after the arms (for trying keys)")
    parser.add_argument("--steps", type=int, default=90)
    parser.add_argument("--accel", type=float, default=380.0)
    parser.add_argument("--jerk", type=float, default=14000.0)
    parser.add_argument("--soft", type=float, default=0.02, help="s, last blur of the arm joints")
    args = parser.parse_args()
    clock = time.time()
    say = lambda *words: print(f"[{time.time() - clock:4.0f} s]", *words, flush=True)  # noqa: E731
    model = ch.robot_model()
    body_plan, arm_plan = yaml.safe_load(args.body.read_text()), yaml.safe_load(args.arms.read_text())
    n = round(body_plan["seconds"] * ch.FPS)
    base = np.load(ch.OUT / f"{args.dance}.npz")["qpos"]
    arms = base[np.minimum(np.arange(n), len(base) - 1), po.ARM :]
    if args.start:
        old = np.load(args.start)["qpos"]
        arms = old[np.minimum(np.arange(n), len(old) - 1), po.ARM :]

    stages = {}
    if args.body_from:
        q = np.load(args.body_from)["body"]
        q[:, po.ARM :] = arms
        say("body and feet of", args.body_from)
    else:
        q, _ = body_stage.move_body(model, body_plan, arms, rounds=5, verbose=False)
        say("body and feet, first pass")
    stages["body"] = q.copy()
    goals, elbows = arm_goals(model, q, base, arm_plan, flow=arm_plan.get("flow", 0.04))
    if not args.start:
        q = route_fast.route(q, goals, elbows)
        say("arm solutions chosen")
    stages["route"] = q.copy()
    settings = argparse.Namespace(gap=0.03, accel=args.accel, jerk=args.jerk, damping=60.0, steps=args.steps, place=0.05, loose=1.5)
    settings.elbows = elbows
    q = polish_fast.polish_calm(model, q, settings, goals, stages=stages)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(args.out.with_name(args.out.stem + "_stages.npz"), **stages, arms=q)
    say("arms smooth and free of contact")
    if args.only_arms:
        np.savez(args.out, qpos=q, fps=ch.FPS, source_time=np.arange(n) / ch.FPS)
        print_misses(model, q, base, arm_plan)
        return
    if "rest" in arm_plan:
        q, goals, elbows = tail_to_rest(model, q, goals, elbows, *arm_plan["rest"])

    q, info = body_stage.move_body(model, body_plan, q[:, po.ARM :], rounds=6, verbose=False)
    say("balance with the new arms")
    q[:, po.ARM :] = gaussian_filter1d(q[:, po.ARM :], args.soft * ch.FPS, axis=0, mode="nearest")
    last = argparse.Namespace(gap=0.03, accel=args.accel, jerk=args.jerk, damping=60.0, steps=50, place=0.05, loose=1.5)
    rows = look(model, q)
    last.elbows = [[(r[3][0], 0.0), (r[3][1], 0.0)] for r in rows]
    q = polish_fast.polish(model, q, last, [list(r[4]) for r in rows])
    q, info = body_stage.move_body(model, body_plan, q[:, po.ARM :], rounds=6)
    say("done")

    source = np.minimum(np.arange(n) / ch.FPS, arm_plan.get("dancer_until", 1e9))
    np.savez(args.out, qpos=q, fps=ch.FPS, source_time=source)
    tracks = {f"{s}_{k}": v for s, x in info["tracks"].items() for k, v in x.items()}
    np.savez(args.out.with_name(args.out.stem + "_info.npz"), zmp=info["zmp"], up=info["up"], torque=info["torque"], **tracks)
    print_misses(model, q, base, arm_plan)
    ch.report(model, q)
    balance.close_pool()
    print(args.out)


if __name__ == "__main__":
    main()
