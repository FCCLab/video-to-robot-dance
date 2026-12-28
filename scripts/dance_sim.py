"""Run a Unitree G1 whole-body dance policy in MuJoCo (CPU, no robot, no DDS).

Same order as Unitree's deploy code (unitree_rl_lab/deploy/robots/g1_29dof). Both the lab and the robot model come from ../setup.sh.
stand with the velocity policy -> dance policy -> velocity policy again.

  python dance_sim.py gangnam_style --video            # one nominal run + video
  python dance_sim.py gangnam_style --trials 20        # randomised runs, success count
"""

import argparse
import json
import os
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")

import mujoco
import numpy as np
import onnxruntime as ort
import yaml

THIRD_PARTY = Path(__file__).resolve().parents[1] / "third_party"
DEPLOY = Path(os.environ.get("UNITREE_RL_LAB") or THIRD_PARTY / "unitree_rl_lab") / "deploy/robots/g1_29dof"
MODEL_XML = Path(os.environ.get("G1_MODEL_XML") or THIRD_PARTY / "RoboJuDo/assets/robots/g1/g1_29dof_rev_1_0.xml")
PHYSICS_DT = 0.002
FALL_TILT_RAD = 1.0  # same limit as the deploy code (bad_orientation)
FALL_HEIGHT_M = 0.45

# Motor armatures used in training (unitree_rl_lab assets/robots/unitree.py).
ARM_5020, ARM_7520_14, ARM_7520_22, ARM_4010 = 0.003609725, 0.01017752, 0.025101925, 0.00425
LEG = [ARM_7520_14, ARM_7520_22, ARM_7520_14, ARM_7520_22, 2 * ARM_5020, 2 * ARM_5020]
ARM = [ARM_5020] * 5 + [ARM_4010] * 2
ARMATURE = np.array(LEG + LEG + [ARM_7520_14, 2 * ARM_5020, 2 * ARM_5020] + ARM + ARM)


def rot_x(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def quat_to_mat(q_wxyz):
    out = np.zeros(9)
    mujoco.mju_quat2Mat(out, np.asarray(q_wxyz, dtype=float))
    return out.reshape(3, 3)


def yaw_only(rot):
    return rot_z(np.arctan2(rot[1, 0], rot[0, 0]))


def torso_rot(root, q):
    return root @ rot_z(q[12]) @ rot_x(q[13]) @ rot_y(q[14])


class Policy:
    """ONNX policy + its deploy.yaml. Joint order inside the policy differs from the SDK order."""

    def __init__(self, folder):
        cfg = yaml.safe_load((folder / "params/deploy.yaml").read_text())
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        self.net = ort.InferenceSession(
            str(folder / "exported/policy.onnx"), opts, providers=["CPUExecutionProvider"]
        )
        self.input = self.net.get_inputs()[0]
        self.ids = np.array(cfg["joint_ids_map"])
        self.kp = np.array(cfg["stiffness"])
        self.kd = np.array(cfg["damping"])
        self.default = np.array(cfg["default_joint_pos"])
        self.scale = np.array(cfg["actions"]["JointPositionAction"]["scale"])
        self.offset = np.array(cfg["actions"]["JointPositionAction"]["offset"])
        self.dt = cfg["step_dt"]
        self.last = np.zeros(29)

    def act(self, obs):
        out = self.net.run(None, {self.input.name: obs.astype(np.float32)[None]})[0][0]
        self.last = out.astype(float)
        target = np.zeros(29)
        target[self.ids] = self.last * self.scale + self.offset
        return target


class WalkPolicy(Policy):
    """Velocity policy with zero command: stands in place."""

    def reset(self):
        self.last = np.zeros(29)
        self.history = None

    def step(self, s):
        terms = [
            s["gyro"] * 0.2,
            s["root"].T @ np.array([0, 0, -1.0]),
            np.zeros(3),
            s["q"][self.ids] - self.default,
            s["dq"][self.ids] * 0.05,
            self.last,
        ]
        if self.history is None:
            self.history = [[t] * 5 for t in terms]
        else:
            self.history = [h[1:] + [t] for h, t in zip(self.history, terms)]
        return self.act(np.concatenate([np.concatenate(h) for h in self.history]))


class DancePolicy(Policy):
    def __init__(self, folder, fsm):
        super().__init__(folder)
        data = np.loadtxt(DEPLOY / fsm["motion_file"], delimiter=",")
        self.fps = float(fsm["fps"])
        self.t0, self.t1 = float(fsm["time_start"]), float(fsm["time_end"])
        self.root_pos = data[:, :3]
        self.root_quat = data[:, [6, 3, 4, 5]]
        self.q = data[:, 7:]
        vel = np.diff(self.q, axis=0) * self.fps
        self.dq = np.vstack([vel, vel[-1:]])

    def reference(self, t):
        x = np.clip(t * self.fps, 0, len(self.q) - 1.001)
        i, w = int(x), x - int(x)
        a, b = self.root_quat[i], self.root_quat[i + 1]
        quat = a * (1 - w) + (b if a @ b >= 0 else -b) * w
        return {
            "pos": self.root_pos[i] * (1 - w) + self.root_pos[i + 1] * w,
            "root": quat_to_mat(quat / np.linalg.norm(quat)),
            "q": self.q[i] * (1 - w) + self.q[i + 1] * w,
            "dq": self.dq[i] * (1 - w) + self.dq[i + 1] * w,
        }

    def reset(self, s):
        self.last = np.zeros(29)
        robot_yaw = yaw_only(torso_rot(s["root"], s["q"]))
        self.align = robot_yaw @ yaw_only(self.reference(self.t0)["root"]).T

    def step(self, s, t):
        ref = self.reference(self.t0 + t)
        rel = torso_rot(s["root"], s["q"]).T @ self.align @ torso_rot(ref["root"], ref["q"])
        obs = np.concatenate(
            [
                ref["q"][self.ids],
                ref["dq"][self.ids],
                rel[:, :2].reshape(-1),
                s["gyro"],
                s["q"][self.ids] - self.default,
                s["dq"][self.ids],
                self.last,
            ]
        )
        return self.act(obs), ref


class Sim:
    def __init__(self):
        self.m = mujoco.MjModel.from_xml_path(str(MODEL_XML))
        self.m.opt.timestep = PHYSICS_DT
        self.m.opt.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
        self.m.dof_armature[6:] = ARMATURE
        self.m.actuator_gaintype[:] = mujoco.mjtGain.mjGAIN_FIXED
        self.m.actuator_biastype[:] = mujoco.mjtBias.mjBIAS_AFFINE
        self.m.actuator_ctrllimited[:] = 0
        self.d = mujoco.MjData(self.m)
        self.torso = self.m.body("torso_link").id
        self.friction0 = self.m.geom_friction.copy()
        self.mass0 = self.m.body_mass.copy()

    def gains(self, kp, kd):
        self.m.actuator_gainprm[:, 0] = kp
        self.m.actuator_biasprm[:, 1] = -kp
        self.m.actuator_biasprm[:, 2] = -kd

    def state(self, rng=None):
        s = {
            "root": quat_to_mat(self.d.qpos[3:7]),
            "gyro": self.d.qvel[3:6].copy(),
            "q": self.d.qpos[7:].copy(),
            "dq": self.d.qvel[6:].copy(),
        }
        if rng is not None:  # the noise levels of the training config
            s["gyro"] += rng.uniform(-0.2, 0.2, 3)
            s["q"] += rng.uniform(-0.01, 0.01, 29)
            s["dq"] += rng.uniform(-0.5, 0.5, 29)
        return s

    def fallen(self):
        up = quat_to_mat(self.d.qpos[3:7])[2, 2]
        return bool(np.arccos(np.clip(up, -1, 1)) > FALL_TILT_RAD or self.d.qpos[2] < FALL_HEIGHT_M)


def run(sim, dance, walk, stand_s, end_s, seed=None, push=0.0, on_frame=None):
    rng = None if seed is None else np.random.default_rng(seed)
    m, d = sim.m, sim.d
    m.geom_friction[:] = sim.friction0
    m.body_mass[:] = sim.mass0
    delay = 0
    info = {}
    if rng is not None:
        info = {
            "friction": float(rng.uniform(0.5, 1.2)),
            "torso_extra_kg": float(rng.uniform(-1, 3)),
            "delay_ms": int(rng.integers(0, 11)) * 2,
            "push_m_s": push,
        }
        m.geom_friction[:, 0] = info["friction"]
        m.body_mass[sim.torso] += info["torso_extra_kg"]
        delay = info["delay_ms"] // 2
    mujoco.mj_resetData(m, d)
    d.qpos[2] = 0.80
    d.qpos[7:][walk.ids] = walk.default
    d.ctrl[:] = d.qpos[7:]
    mujoco.mj_forward(m, d)

    dance_s = dance.t1 - dance.t0
    total = stand_s + dance_s + end_s
    steps, sub = round(total / walk.dt), round(walk.dt / PHYSICS_DT)
    keys = ("t", "phase", "qpos", "qref", "torque", "root_ref", "target")
    log = {k: [] for k in keys}
    phase, fall_t = None, None
    next_push = stand_s + 1.0
    limit = m.jnt_actfrcrange[1:, 1]
    origin = align = None
    for k in range(steps):
        t = k * walk.dt
        new = "stand" if t < stand_s else "dance" if t < stand_s + dance_s else "end"
        s = sim.state(rng)
        if new != phase:
            phase = new
            policy = dance if phase == "dance" else walk
            sim.gains(policy.kp, policy.kd)
            if phase == "dance":
                dance.reset(s)
                origin = d.qpos[:3].copy()
                align = dance.align
                ref_origin = dance.reference(dance.t0)["pos"]
            else:
                walk.reset()
        qref, root_ref = np.full(29, np.nan), np.full(3, np.nan)
        if phase == "dance":
            target, ref = dance.step(s, t - stand_s)
            qref = ref["q"]
            root_ref = align @ (ref["pos"] - ref_origin) + origin
            root_ref[2] = ref["pos"][2]
        else:
            target = walk.step(s)
        if push and phase == "dance" and t >= next_push:
            angle = rng.uniform(0, 2 * np.pi)
            d.qvel[:2] += push * np.array([np.cos(angle), np.sin(angle)])
            next_push = t + rng.uniform(1.0, 3.0)
        for i in range(sub):
            if i == delay or (delay >= sub and i == sub - 1):
                d.ctrl[:] = target
            mujoco.mj_step(m, d)
        values = (t, ("stand", "dance", "end").index(phase), d.qpos.copy(), qref)
        values += (d.qfrc_actuator[6:].copy(), root_ref, target)
        for key, value in zip(keys, values):
            log[key].append(value)
        if on_frame:
            on_frame(t, phase)
        if fall_t is None and sim.fallen():
            fall_t = t
            if on_frame is None:
                break
    log = {k: np.array(v) for k, v in log.items()}
    on = log["phase"] == 1
    err = np.abs(log["qpos"][on, 7:] - log["qref"][on])
    drift = np.linalg.norm(log["qpos"][on, :2] - log["root_ref"][on, :2], axis=1)
    info |= {
        "fell": fall_t is not None,
        "fall_time_s": fall_t,
        "fall_phase": None if fall_t is None else ("stand", "dance", "end")[int(log["phase"][int(round(fall_t / walk.dt))])],
        "joint_error_mean_deg": float(np.degrees(err.mean())),
        "joint_error_p95_deg": float(np.degrees(np.percentile(err, 95))),
        "drift_max_m": float(drift.max()),
        "pelvis_height_min_m": float(log["qpos"][on, 2].min()),
        "torque_at_limit_pct": float(100 * (np.abs(log["torque"][on]) > 0.98 * limit).mean()),
        "floor_area_m": np.ptp(log["qpos"][on, :2], axis=0).round(2).tolist(),
    }
    return info, log


def seconds(dance):
    """Length of one of our own dances: out/<dance>/<dance>_60hz.csv."""
    with open(Path(__file__).parent / "out" / dance / f"{dance}_60hz.csv") as rows:
        return (sum(1 for _ in rows) - 1) / 60


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dance", help="gangnam_style, dance_102 (Unitree's) or the name of a folder in out/")
    ap.add_argument("--video", action="store_true")
    ap.add_argument("--trials", type=int, default=0)
    ap.add_argument("--push", type=float, default=0.0, help="random push every 1-3 s, m/s")
    ap.add_argument("--stand", type=float, default=2.0)
    ap.add_argument("--end", type=float, default=3.0)
    args = ap.parse_args()

    out = Path(__file__).parent / "out"
    out.mkdir(exist_ok=True)
    fsm = yaml.safe_load((DEPLOY / "config/config.yaml").read_text())["FSM"]
    names = {"gangnam_style": "Mimic_Gangnam_Style", "dance_102": "Mimic_Dance_102"}
    if args.dance in names:
        cfg = fsm[names[args.dance]]
    else:  # our own dances: out/<name>/ holds the motion and the trained policy (train/export_policy.py)
        folder = out.resolve() / args.dance
        cfg = {"policy_dir": folder / "policy", "motion_file": folder / f"{args.dance}_60hz.csv", "fps": 60}
        cfg |= {"time_start": 0.0, "time_end": seconds(args.dance)}
    dance = DancePolicy(DEPLOY / cfg["policy_dir"], cfg)
    walk = WalkPolicy(DEPLOY / "config/policy/velocity/v0")
    sim = Sim()

    if args.trials:
        results = []
        for seed in range(args.trials):
            info, _ = run(sim, dance, walk, args.stand, args.end, seed=seed, push=args.push)
            results.append({"seed": seed} | info)
        path = out / f"{args.dance}_trials_push{args.push:g}.json"
        path.write_text(json.dumps(results, indent=1))
        falls = [r for r in results if r["fell"]]
        print(json.dumps({"trials": len(results), "falls": len(falls), "push": args.push, "fallen": falls}))
        return

    hook, writer = None, None
    if args.video:
        import imageio

        sim.m.vis.global_.offwidth, sim.m.vis.global_.offheight = 1280, 720
        renderer = mujoco.Renderer(sim.m, 720, 1280)
        cam = mujoco.MjvCamera()
        cam.distance, cam.elevation, cam.azimuth = 3.0, -10, 180
        cam.lookat[:] = [0, 0, 0.75]
        writer = imageio.get_writer(
            out / f"{args.dance}.mp4", fps=50, codec="libx264", quality=None, output_params=["-crf", "21"]
        )

        def hook(t, phase):
            cam.lookat[:2] += 0.05 * (sim.d.qpos[:2] - cam.lookat[:2])
            renderer.update_scene(sim.d, cam)
            writer.append_data(renderer.render())

    info, log = run(sim, dance, walk, args.stand, args.end, on_frame=hook)
    if writer:
        writer.close()
    np.savez_compressed(out / f"{args.dance}_nominal.npz", **log)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
