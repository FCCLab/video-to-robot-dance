"""Dance with the waist and arms only (MuJoCo): the legs stay with a balance controller, as with rt/arm_sdk on the G1.

The real robot's own leg controller is closed, so Unitree's open standing policy plays its part here.
A weight goes 0 -> 1 before the dance and 1 -> 0 after it (or at --stop): 0 = the balance controller has every joint.

  python upper_body_sim.py hai_doa_hoa_mua_xuan --video [--sound music.wav]
  ... --trials 20 [--push 0.3]          random friction, weight, delay, sensor noise
  ... --stops                           stop at every half second of the dance
"""

import argparse
import json
import subprocess
from pathlib import Path

import dance_sim as ds
import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
UPPER = np.arange(12, 29)  # waist 12-14, arms 15-28
KP = np.array([60.0] * 3 + ([80.0] * 4 + [40.0] * 3) * 2)  # arms: gains of controller_arm.py on the robot
KD = np.array([1.5] * 3 + ([3.0] * 4 + [1.5] * 3) * 2)
RAMP_S = 0.5
STAND_S, END_S = 1.5, 2.5


def load(name):
    data = np.loadtxt(HERE / "out" / name / f"{name}_60hz.csv", delimiter=",")
    q = data[:, 7:][:, UPPER]
    return q, np.gradient(q, 1 / 60, axis=0)


def run(sim, walk, q, dq, seed=None, push=0.0, stop=None, blind=True, on_frame=None):
    rng = None if seed is None else np.random.default_rng(seed)
    m, d = sim.m, sim.d
    feet = [m.body(s + "_ankle_roll_link").id for s in ("left", "right")]
    m.geom_friction[:], m.body_mass[:] = sim.friction0, sim.mass0
    delay = 0
    if rng is not None:
        m.geom_friction[:, 0] = rng.uniform(0.5, 1.2)
        m.body_mass[sim.torso] += rng.uniform(-1, 3)
        delay = int(rng.integers(0, 11))
    mujoco.mj_resetData(m, d)
    d.qpos[2] = 0.80
    d.qpos[7:][walk.ids] = walk.default
    mujoco.mj_forward(m, d)
    if isinstance(walk, FixedLegs):  # start with the soles on the floor
        d.qpos[2] -= min(d.geom_xpos[g, 2] - m.geom_size[g, 0] for g in range(m.ngeom) if m.geom_bodyid[g] in feet and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_SPHERE)
        mujoco.mj_forward(m, d)
    walk.reset()
    rest = np.zeros(29)
    rest[walk.ids] = walk.default
    length = len(q) / 60
    leave = STAND_S + (length if stop is None else stop)
    next_push, sub = STAND_S + 1.0, round(walk.dt / ds.PHYSICS_DT)
    log = {k: [] for k in ("t", "qpos", "want", "weight", "torque", "contact", "lift")}
    fall = None
    for k in range(round((leave + END_S) / walk.dt)):
        t = k * walk.dt
        weight = np.clip(min((t - STAND_S + RAMP_S) / RAMP_S, (leave + RAMP_S - t) / RAMP_S), 0, 1)
        s = sim.state(rng)
        if blind:  # the leg controller does not know about the dance: it sees its own arm pose
            s["q"][UPPER] = weight * rest[UPPER] + (1 - weight) * s["q"][UPPER]
            s["dq"][UPPER] *= 1 - weight
        target = walk.step(s)
        kp, kd = np.array(sim_order(walk.kp)), np.array(sim_order(walk.kd))
        x = np.clip((min(t, leave) - STAND_S) * 60, 0, len(q) - 1.001)
        i, w = int(x), x - int(x)
        want, speed = q[i] * (1 - w) + q[i + 1] * w, dq[i] * (1 - w) + dq[i + 1] * w
        if not STAND_S <= t < leave:
            speed = speed * 0
        kp[UPPER] = (1 - weight) * kp[UPPER] + weight * KP
        kd[UPPER] = (1 - weight) * kd[UPPER] + weight * KD
        target[UPPER] = (1 - weight) * target[UPPER] + weight * want + weight * KD / KP * speed
        if push and STAND_S < t < leave and t >= next_push:
            a = rng.uniform(0, 2 * np.pi)
            d.qvel[:2] += push * np.array([np.cos(a), np.sin(a)])
            next_push = t + rng.uniform(1, 3)
        for j in range(sub):
            if j == min(delay, sub - 1):
                sim.gains(kp, kd)
                d.ctrl[:] = target
            mujoco.mj_step(m, d)
        bodies = m.geom_bodyid[d.contact.geom[: d.ncon]] if d.ncon else np.zeros((0, 2), int)
        touch = int(((bodies > 0).all(axis=1)).sum()) if len(bodies) else 0
        for key, value in zip(log, (t, d.qpos.copy(), want, weight, d.qfrc_actuator[6:].copy(), touch, d.xpos[feet, 2] > 0.055)):
            log[key].append(value)
        if on_frame:
            on_frame(t)
        if fall is None and sim.fallen():
            fall = t
            if on_frame is None:
                break
    log = {k: np.array(v) for k, v in log.items()}
    on = (log["t"] >= STAND_S) & (log["t"] < leave)
    if not on.any():  # fell before the dance
        on[:] = True
    err = np.degrees(np.abs(log["qpos"][on][:, 7:][:, UPPER] - log["want"][on]))
    foot = np.linalg.norm(log["qpos"][on, :2] - log["qpos"][on][0, :2], axis=1)
    limit = m.jnt_actfrcrange[1:, 1]
    up = [ds.quat_to_mat(p)[2, 2] for p in log["qpos"][on, 3:7]]
    return {
        "fell": fall is not None,
        "fall_s": None if fall is None else round(fall - STAND_S, 2),
        "arm_error_mean_deg": round(float(err[:, 3:].mean()), 1),
        "arm_error_p95_deg": round(float(np.percentile(err[:, 3:], 95)), 1),
        "steps_taken": int((np.diff(log["lift"][on].astype(int), axis=0) == 1).sum()),
        "waist_error_mean_deg": round(float(err[:, :3].mean()), 1),
        "pelvis_tilt_max_deg": round(float(np.degrees(np.arccos(np.clip(np.min(up), -1, 1)))), 1),
        "pelvis_moved_max_cm": round(float(100 * foot.max()), 1),
        "torque_max_pct": round(float(100 * (np.abs(log["torque"][on]) / limit).max()), 0),
        "torque_max_joint": int((np.abs(log["torque"][on]) / limit).max(axis=0).argmax()),
        "self_contact_steps": int(log["contact"][on].sum()),
    }, log


def sim_order(values):
    """kp / kd in deploy.yaml are already in motor order."""
    return values


class FixedLegs:
    """Both feet stay on the floor: stiff legs in one pose, ankles and hips push the centre of mass back to the middle.

    Uses the simulator's exact centre of mass, so it shows the best case, not a controller ready for the robot.
    """

    dt = 0.02
    ids = np.arange(29)
    kp = np.array([200.0, 200, 200, 300, 200, 200] * 2 + [200.0] * 3 + [40.0] * 14)
    kd = np.array([5.0, 5, 5, 6, 8, 8] * 2 + [5.0] * 3 + [2.0] * 14)

    def __init__(self, sim, pose):
        self.sim, self.default = sim, pose
        self.feet = [sim.m.body(s + "_ankle_roll_link").id for s in ("left", "right")]

    def reset(self):
        self.old = None

    def step(self, _):
        d = self.sim.d
        mujoco.mj_subtreeVel(self.sim.m, d)
        middle = d.xpos[self.feet].mean(axis=0)[:2] + [0.035, 0]
        off = d.subtree_com[1][:2] - middle
        speed = d.subtree_linvel[1][:2]
        x = np.clip(3.0 * off[0] + 0.5 * speed[0], -0.3, 0.3)
        y = np.clip(0.5 * off[1] + 0.1 * speed[1], -0.2, 0.2)
        target = self.default.copy()
        target[[4, 10]] += x  # toes down when the mass is too far forward
        target[[1, 7]] += y  # hips move back over the feet
        target[[5, 11]] -= y
        return target


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dance")
    parser.add_argument("--video", action="store_true")
    parser.add_argument("--sound", type=Path)
    parser.add_argument("--trials", type=int, default=0)
    parser.add_argument("--push", type=float, default=0.0)
    parser.add_argument("--stops", action="store_true")
    parser.add_argument("--legs", choices=["fixed", "walk"], default="fixed")
    parser.add_argument("--waist", type=float, default=1.0, help="size of the waist motion: 1 as designed, 0 waist still")
    parser.add_argument("--waist-gain", type=float, nargs=2, default=[200.0, 5.0], help="kp kd of the three waist joints")
    parser.add_argument("--sees-arms", action="store_true", help="the leg controller reads the real arm and waist angles")
    args = parser.parse_args()
    q, dq = load(args.dance)
    q[:, :3], dq[:, :3] = args.waist * q[:, :3], args.waist * dq[:, :3]
    KP[:3], KD[:3] = args.waist_gain
    sim = ds.Sim()
    if args.legs == "fixed":
        walk = FixedLegs(sim, np.loadtxt(HERE / "out" / args.dance / f"{args.dance}_60hz.csv", delimiter=",", max_rows=1)[7:])
    else:
        walk = ds.WalkPolicy(ds.DEPLOY / "config/policy/velocity/v0")
    blind = not args.sees_arms
    if args.trials or args.stops:
        jobs = [(s, None) for s in range(args.trials)]
        jobs += [(k, float(x)) for k, x in enumerate(np.arange(0.5, len(q) / 60, 0.5))] if args.stops else []
        found = [{"seed": s, "stop": x} | run(sim, walk, q, dq, s, args.push, x, blind)[0] for s, x in jobs]
        falls = [f for f in found if f["fell"]]
        worst = {k: max(f[k] for f in found) for k in ("arm_error_mean_deg", "pelvis_tilt_max_deg", "pelvis_moved_max_cm", "torque_max_pct", "self_contact_steps", "steps_taken")}
        print(json.dumps({"runs": len(found), "falls": len(falls), "push": args.push, "worst": worst, "fallen": falls[:8]}))
        return
    hook = encoder = None
    if args.video:
        sim.m.vis.global_.offwidth, sim.m.vis.global_.offheight = 720, 1280
        renderer, camera = mujoco.Renderer(sim.m, 1280, 720), mujoco.MjvCamera()
        camera.azimuth, camera.elevation, camera.distance = 180, -6, 2.3
        camera.lookat[:] = [0, 0, 0.70]
        target = HERE / "out" / args.dance / f"{args.dance}_upper_body.mp4"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "720x1280", "-r", "50", "-i", "-"]
        if args.sound:
            cmd += ["-i", str(args.sound), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)]
        encoder = subprocess.Popen(cmd, stdin=subprocess.PIPE)

        def hook(t):
            if t >= STAND_S - 1e-6:
                renderer.update_scene(sim.d, camera)
                encoder.stdin.write(renderer.render().tobytes())

    info, _ = run(sim, walk, q, dq, blind=blind, on_frame=hook)
    if encoder:
        encoder.stdin.close()
        encoder.wait()
    print(json.dumps(info))


if __name__ == "__main__":
    main()
