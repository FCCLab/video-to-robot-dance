"""Designed dance (dance_tet.yaml) -> G1 joints, with inverse kinematics that keeps the arms off the body.

  python choreograph.py [--sound dance.mp4] [--beside skeleton.mp4]

Same solver as GMR (mink), but the targets are poses made for this robot, timed on the beat.
Writes out/skeleton/huongly_g1_design.npz / _60hz.csv / .mp4.
"""

import argparse
import os
import subprocess
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import mink
import mujoco
import numpy as np
import yaml
from general_motion_retargeting import ROBOT_XML_DICT
from scipy.interpolate import BSpline, make_interp_spline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

HERE = Path(__file__).parent
OUT = HERE / "out/skeleton"
FPS = 60
SHOULDER_HEIGHT = 1.1  # m, robot standing
SHOULDERS = np.array([0.004, 0, 0.246])  # their middle, in the torso frame
TORSO = np.array([-0.004, 0, 0.044])  # torso frame from the pelvis
STAND = 0.765  # pelvis height with slightly bent knees


def hand_rotation(spec, side):
    """Link axes: x along the fingers, z to the thumb; the left palm looks to -y, the right palm to +y."""
    flip = np.array([1, 1 if side == "left" else -1, 1])
    fingers = np.array(spec["fingers"], float) * flip
    palm = np.array(spec["palm"], float) * flip
    x = fingers / np.linalg.norm(fingers)
    palm = palm - palm @ x * x
    y = -palm / np.linalg.norm(palm) * flip[1]
    return Rotation.from_matrix(np.stack([x, y, np.cross(x, y)], axis=1))


def robot_model():
    spec = mujoco.MjSpec.from_file(str(ROBOT_XML_DICT["unitree_g1"]))
    for side in ("left", "right"):  # the rubber hand has no collision shape in this model
        body = spec.body(f"{side}_wrist_yaw_link")
        body.add_geom(
            name=f"{side}_hand_capsule",
            type=mujoco.mjtGeom.mjGEOM_CAPSULE,
            fromto=[0.05, 0, 0, 0.14, 0, 0],
            size=[0.03, 0, 0],
            group=3,
            rgba=[1, 0, 0, 0],
        )
    spec.visual.global_.offwidth, spec.visual.global_.offheight = 720, 1280
    return spec.compile()


def collision_geoms(model, words):
    found = []
    for g in range(model.ngeom):
        body = model.body(model.geom_bodyid[g]).name
        if model.geom_contype[g] and any(word in body for word in words):
            found.append(g)
    return found


def flow(keys, values, at, exact):
    """One smooth curve through the poses: it never stops at a pose, speed and acceleration have no jumps.

    exact 1 passes through every pose (swings wide), 0 cuts the corners (soft)."""
    values = np.asarray(values, float)
    through = make_interp_spline(keys, values, k=3)
    soft = 0.5 * (values + through(greville(through.t, 3)))
    soft = BSpline(through.t, exact * through.c + (1 - exact) * soft, 3)
    return soft(np.clip(at, keys[0], keys[-1]))


def greville(knots, degree):
    return np.array([knots[i + 1 : i + degree + 1].mean() for i in range(len(knots) - degree - 1)])


def timeline(plan):
    """For every frame: the beat count, lean and turn of the chest, and the hips."""
    beat = 60 / plan["bpm"]
    beats = (np.arange(round(plan["seconds"] * FPS)) / FPS - plan["first_beat"]) / beat
    keys = np.array(sorted(plan["poses"]), float)
    body = np.array([plan["poses"][k][2:] for k in sorted(plan["poses"])], float)
    groove = plan["groove"]
    lean, face = flow(keys, body, beats + groove["lead"], groove["exact"]).T
    size = np.clip((beats + 1) / 2, 0, 1) * np.where(beats < groove["quiet_beats"], 0.5, 1.0)
    size = gaussian_filter1d(size, 0.5 * beat * FPS)
    dip = size * groove["dip"] * (0.5 + 0.5 * np.cos(2 * np.pi * beats))  # lowest on the beat
    sway = size * groove["sway"] * np.cos(np.pi * beats)
    return beats, lean, face, dip, sway


def shake(plan, beats):
    """Hands shaken in time with the music: once a beat the palm opens to the front and turns back, the wrist waves."""
    arms = np.zeros((len(beats), 14))
    for part in plan.get("shakes", []):
        inside = np.clip(np.minimum(beats - part["from"], part["to"] - beats) / 0.6, 0, 1)
        swing = np.sin(np.pi / 2 * inside) ** 2 * np.cos(2 * np.pi * (beats - part["open_at"]))
        for first, sign in ((0, 1), (7, -1)):
            arms[:, first + 4] += sign * np.radians(part["twist"]) * swing
            arms[:, first + 6] += sign * np.radians(part["wave"]) * swing
    return arms


class Solver:
    """Whole-body inverse kinematics: feet fixed, hips and chest led, wrists placed and turned, arms off the body."""

    def __init__(self, model):
        self.model = model
        self.setup = mink.Configuration(model)
        self.names = {model.joint(j).name: model.jnt_qposadr[j] for j in range(1, model.njnt)}
        q = model.qpos0.copy()
        start = {"hip_pitch": -0.25, "knee": 0.5, "ankle_pitch": -0.25, "elbow": 0.6, "shoulder_pitch": 0.1}
        for name, index in self.names.items():
            for word, value in start.items():
                if word in name:
                    q[index] = value
        q[self.names["left_shoulder_roll_joint"]], q[self.names["right_shoulder_roll_joint"]] = 0.25, -0.25
        q[2] = STAND
        self.natural = q

        def task(body, place, turn):
            return mink.FrameTask(body, "body", position_cost=place, orientation_cost=turn, lm_damping=0.5)

        self.pelvis, self.torso = task("pelvis", 20, 8), task("torso_link", 0, 8)
        self.feet = {s: task(f"{s}_ankle_roll_link", 100, 40) for s in ("left", "right")}
        self.wrists = {s: task(f"{s}_wrist_yaw_link", 12, 2.5) for s in ("left", "right")}
        cost = np.full(model.nv, 0.05)
        cost[:6] = 0
        self.loose = mink.PostureTask(model, cost=cost)
        trunk = collision_geoms(model, ("torso", "pelvis", "hip"))
        arms, uppers = {}, {}
        for s in ("left", "right"):
            arms[s] = collision_geoms(model, (f"{s}_elbow", f"{s}_wrist")) + [model.geom(f"{s}_hand_capsule").id]
            uppers[s] = collision_geoms(model, (f"{s}_shoulder_yaw",))
        pairs = [(arms["left"] + arms["right"], trunk), (arms["left"], arms["right"])]
        pairs += [(arms["left"], uppers["right"]), (arms["right"], uppers["left"])]
        self.limits = [
            mink.ConfigurationLimit(model),
            mink.CollisionAvoidanceLimit(
                model, pairs, minimum_distance_from_collisions=0.008, collision_detection_distance=0.06
            ),
        ]
        for s, sign in (("left", 1), ("right", -1)):
            place = np.array([0, 0.115 * sign, 0.036])
            self.feet[s].set_target(mink.SE3.from_rotation_and_translation(mink.SO3.identity(), place))

    def aim(self, hips, hip_turn, chest_turn, hands):
        def target(place, turn):
            return mink.SE3.from_rotation_and_translation(mink.SO3(turn.as_quat(scalar_first=True)), place)

        chest = hips + hip_turn.apply(TORSO)
        self.pelvis.set_target(target(hips, hip_turn))
        self.torso.set_target(target(chest, chest_turn))
        self.goals = {}
        for s, (place, turn) in hands.items():
            self.goals[s] = (chest + chest_turn.apply(SHOULDERS + place), chest_turn * turn)
            self.wrists[s].set_target(target(*self.goals[s]))

    def run(self, posture, steps, arms=True):
        tasks = [self.pelvis, self.torso, *self.feet.values(), posture]
        tasks += self.wrists.values() if arms else []
        limits = self.limits if arms else self.limits[:1]
        for _ in range(steps):
            speed = mink.solve_ik(self.setup, tasks, 0.05, "daqp", 1e-3, limits=limits)
            self.setup.integrate_inplace(speed, 0.05)
        return self.setup.q.copy()

    def miss(self):
        row = []
        for s in ("right", "left"):
            link = self.setup.data.body(f"{s}_wrist_yaw_link")
            turned = Rotation.from_matrix(link.xmat.reshape(3, 3)).inv() * self.goals[s][1]
            row += [np.linalg.norm(link.xpos - self.goals[s][0]) * 100, np.degrees(turned.magnitude())]
        return row


def dancer_hands(plan, keys):
    """Where the dancer's wrists are on each beat, seen from the front: (outward, up) from the shoulders, robot metres."""
    flat = np.load(HERE / plan["dancer"])["smooth"] * [1, -1]
    middle = flat[:, [5, 6]].mean(1)
    height = np.median(np.linalg.norm(middle - flat[:, [15, 16]].mean(1), axis=1))
    frames = np.round((plan["first_beat"] + np.array(keys) * 60 / plan["bpm"]) * 30).astype(int)
    hands = {}
    for s, wrist, sign in (("left", 91, 1), ("right", 112, -1)):
        path = gaussian_filter1d((flat[:, wrist] - middle) / height, 1, axis=0) * SHOULDER_HEIGHT
        hands[s] = path[np.clip(frames, 0, len(path) - 1)] * [sign, 1]
    return hands


def key_shapes(solver, plan, tries=14):
    """An arm shape for every beat: many starting points, then the chain that is exact, natural and moves least."""
    keys = sorted(plan["poses"])
    random = np.random.default_rng(1)
    still = Rotation.identity()
    solver.loose.set_target(solver.natural)
    options = []
    seen, follow = dancer_hands(plan, keys), plan["follow_dancer"]
    for number, k in enumerate(keys):
        pair = plan["poses"][k][:2]
        hands = {}
        for name, s in zip(pair, ("right", "left")):
            place = np.array(plan["hands"][name]["hand"])
            place[1:] += plan["hands"][name].get("follow", follow) * (seen[s][number] - place[1:])
            place[1] *= 1 if s == "left" else -1
            hands[s] = (place, hand_rotation(plan["hands"][name], s))
        found = []
        for n in range(tries):
            q = solver.natural.copy()
            if n:
                q[22:] += random.normal(0, 0.7, 14)
                low, high = solver.model.jnt_range[16:].T
                q[22:] = np.clip(q[22:], low + 0.05, high - 0.05)
            solver.setup.update(q)
            solver.aim(np.array([0.02, 0, STAND]), still, still, hands)
            q = solver.run(solver.loose, 70)
            row = solver.miss()
            strain = np.abs((q - solver.natural)[22:])[[0, 1, 2, 7, 8, 9]].sum()
            solver.loose.set_target(solver.natural)
            found.append((0.4 * (row[0] + row[2]) + 0.06 * (row[1] + row[3]) + 0.25 * strain, q))
        found.sort(key=lambda f: f[0])
        options.append(found[:6])
        solver.setup.update(found[0][1])
        row = solver.miss()
        if max(row[0], row[2]) > 2 or max(row[1], row[3]) > 8:
            print(f"  beat {k}: {pair[0]} / {pair[1]}: right {row[0]:.1f} cm {row[1]:.0f} deg, left {row[2]:.1f} cm {row[3]:.0f} deg")
    total, back = [np.array([c for c, _ in options[0]])], []
    for before, after in zip(options, options[1:]):
        step = np.array([[0.4 * np.abs((a - b)[22:]).sum() for _, b in before] for _, a in after])
        sums = step + total[-1]
        back.append(sums.argmin(1))
        total.append(sums.min(1) + [c for c, _ in after])
    path = [int(total[-1].argmin())]
    for link in back[::-1]:
        path.append(int(link[path[-1]]))
    return np.array([o[i][1] for o, i in zip(options, path[::-1])])


def solve(model, plan):
    """The arms go from shape to shape in joint angles; hips, waist and legs are solved for the groove."""
    beats, lean, face, dip, sway = timeline(plan)
    solver = Solver(model)
    shapes = key_shapes(solver, plan)
    solver.setup.update(shapes[0])
    keys = np.array(sorted(plan["poses"]), float)
    arms = np.empty((len(beats), 14))
    for j in range(14):  # the shoulder leads, the wrist follows: the hand trails like a brush
        ahead = plan["groove"]["lead"] * (0.5 if j % 7 < 3 else 0 if j % 7 == 3 else -0.5)
        arms[:, j] = flow(keys, shapes[:, 22 + j], beats + ahead, plan["groove"]["exact"])
    arms += shake(plan, beats)
    low, high = model.jnt_range[16:].T
    arms = np.clip(arms, low + 0.02, high - 0.02)
    poses = []
    for i in range(len(lean)):
        hip_turn = Rotation.from_euler("xz", [np.radians(-60 * sway[i]), np.radians(0.3 * face[i])])
        chest_turn = Rotation.from_euler("zx", [np.radians(face[i]), np.radians(-lean[i])])
        solver.aim(np.array([0.02, sway[i], STAND - dip[i]]), hip_turn, chest_turn, {})
        q = solver.setup.q.copy()
        q[22:] = arms[i]
        solver.setup.update(q)
        solver.loose.set_target(np.r_[solver.natural[:22], q[22:]])
        legs = solver.run(solver.loose, 60 if i == 0 else 12, arms=False)
        poses.append(np.r_[legs[:22], q[22:]])
    return np.array(poses)


def report(model, q):
    data = mujoco.MjData(model)
    names = [model.joint(j).name for j in range(1, model.njnt)]
    speed = np.abs(np.gradient(q[:, 7:], axis=0)) * FPS
    arms = np.linalg.norm(np.gradient(q[:, 22:], axis=0) * FPS, axis=1)
    pushes = np.gradient(np.gradient(q[:, 7:], axis=0), axis=0) * FPS**2
    print(f"arms almost still {np.mean(arms[2 * FPS:-FPS] < 0.15 * np.median(arms[2 * FPS:-FPS])):.0%} of the time, joint acceleration rms {np.sqrt((pushes**2).mean()):.0f} rad/s2")
    print("fastest (rad/s):", {names[j]: round(float(speed[:, j].max()), 1) for j in np.argsort(-speed.max(0))[:5]})
    touching, balance = [], []
    for i, pose in enumerate(q):
        data.qpos[:] = pose
        mujoco.mj_forward(model, data)
        bodies = [(model.body(model.geom_bodyid[c.geom1]).name, model.body(model.geom_bodyid[c.geom2]).name, c.dist) for c in data.contact]
        for a, b, d in bodies:
            if d < -0.003 and "world" not in (a, b) and ("elbow" in a + b or "wrist" in a + b):
                touching.append((i, a.replace("_link", ""), b.replace("_link", ""), round(-d * 1000)))
        balance.append(data.subtree_com[0].copy())
    balance = np.array(balance)
    worst = {}
    for i, a, b, d in touching:
        worst[(a, b)] = max(worst.get((a, b), (0, 0)), (d, round(i / FPS, 1)))
    print(f"arm touches the body in {len({row[0] for row in touching})} of {len(q)} frames; deepest (mm, at s): {worst}")
    print("centre of mass over the feet: x", balance[:, 0].min().round(3), balance[:, 0].max().round(3), "y", balance[:, 1].min().round(3), balance[:, 1].max().round(3))


def video(model, q, target, sound, beside):
    data = mujoco.MjData(model)
    renderer = mujoco.Renderer(model, 1280, 720)
    camera = mujoco.MjvCamera()
    camera.azimuth, camera.elevation, camera.distance = 180, -6, 2.3
    camera.lookat[:] = [0, 0, 0.70]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "720x1280", "-r", str(FPS), "-i", "-"]
    picture, count = "0:v", 1
    if beside:
        cmd += ["-i", str(beside)]
        cmd += ["-filter_complex", "[1:v]fps=60,scale=720:1280[s];[s][0:v]hstack[v]"]
        picture, count = "[v]", 2
    if sound:
        cmd[cmd.index("-") + 1 : cmd.index("-") + 1] = []
        at = cmd.index("-filter_complex") if beside else len(cmd)
        cmd[at:at] = ["-i", str(sound)]
        cmd += ["-map", f"{count}:a", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-map", picture, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)]
    encoder = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    follow = gaussian_filter1d(q[:, 1], 0.8 * FPS)  # the camera goes along when the robot walks sideways
    for pose, camera.lookat[1] in zip(q, follow):
        data.qpos[:] = pose
        mujoco.mj_forward(model, data)
        renderer.update_scene(data, camera)
        encoder.stdin.write(renderer.render().tobytes())
    encoder.stdin.close()
    encoder.wait()
    print(target)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--name", default="huongly_g1_design")
    parser.add_argument("--sound", type=Path)
    parser.add_argument("--beside", type=Path, help="720x1280 video shown on the left")
    args = parser.parse_args()
    plan = yaml.safe_load(args.plan.read_text())
    model = robot_model()
    q = solve(model, plan)
    q = np.hstack([q[:, :7], gaussian_filter1d(q[:, 7:], 1.0, axis=0)])
    report(model, q)
    np.savez(OUT / f"{args.name}.npz", qpos=q, fps=FPS)
    np.savetxt(OUT / f"{args.name}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
    video(model, q, OUT / f"{args.name}.mp4", args.sound, args.beside)


if __name__ == "__main__":
    main()
